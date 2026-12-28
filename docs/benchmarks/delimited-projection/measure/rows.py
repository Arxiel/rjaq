"""Headerless CSV/TSV workloads and native reader controls."""
import json
from hashlib import sha256

SIZES = (65536, 2097152, 16777216)
FORMATS = ("csv", "tsv")
QUERIES = ("length", ".[0]", ".[1]", ".")
SAME = ("rjaq", "jaq", "jq", "gojq", "sjq", "qj", "zq", "fq", "qq", "tq")
POLARS = """import sys
sys.path.insert(0, sys.argv[1])
import polars as pl
reader = pl.scan_csv(sys.argv[2], separator=sys.argv[3], has_header=False, infer_schema=False)
values = reader.select(EXPR).collect().to_series()
for value in values:
    print(value)
"""


def digest(raw):
    return sha256(raw).hexdigest()


def jsonl(lines):
    return b"".join(json.dumps(i, ensure_ascii=False, separators=(",", ":")).encode() + b"\n" for i in lines)


def separator(fmt):
    return {"csv": ",", "tsv": "\t"}[fmt]


def synthetic(fmt, side, size):
    x = b"x" * size
    pair = [b"7", x] if side == 0 else [x, b"7"]
    raw = separator(fmt).encode().join(pair) + b"\n"
    encoded = [b"7", b'"' + x + b'"'] if side == 0 else [b'"' + x + b'"', b"7"]
    return raw, (b"2\n", encoded[0] + b"\n", encoded[1] + b"\n", b"[" + b",".join(encoded) + b"]\n")


def probes(fmt, side):
    # The same numeric key is tested in both column positions, independent of type inference.
    d = separator(fmt).encode()
    def two(id, other):
        return d.join([id, other] if side == 0 else [other, id])

    def row(id, other):
        return [id, other] if side == 0 else [other, id]

    yield "one", two(b"7", b"xxx") + b"\n", [row(7, "xxx")]
    yield "two", two(b"7", b"abc") + b"\n" + two(b"0", b"yz") + b"\n", [row(7, "abc"), row(0, "yz")]
    yield "final", two(b"0", b"xyz") + b"\r\n" + two(b"7", b"abc"), [row(0, "xyz"), row(7, "abc")]
    yield "empty", b"", []
    yield "header", two(b"id", b"padding") + b"\n" + two(b"7", b"x") + b"\n", [row("id", "padding"), row(7, "x")]
    yield "null", two(b"", b"abc") + b"\n" + two(b"null", b"") + b"\n", [row(None, "abc"), row("null", None)]
    yield "ragged", d + b"7" + d + b"\n8\n", [[None, 7, None], [8]]
    if fmt == "csv":
        yield "quoted", two(b'"7"', b'"x""z"') + b'\n' + two(b'""', b'"a,b"') + b"\n", [row("7", 'x"z'), row("", "a,b")]
        yield "quoted-newline", two(b"7", b'"a,\r\nb"') + b"\r\n", [row(7, "a,\r\nb")]
        # The ordinary reader keeps an open quoted field at EOF.
        yield "open-quote", b'7,"a,\nb', [[7, "a,\nb"]]
    else:
        yield "escapes", two(b"7", b"a\\tb\\nc") + b"\r\n" + two(b"a\\tb", b"x") + b"\n", [row(7, "a\tb\nc"), row("a\tb", "x")]
        yield "quotes", two(b'"7"', b'""') + b'\n', [row('"7"', '""')]
        yield "dangling", b"7\tx\\", [[7, "x\\"]]


def output(rows, query):
    if query == "length":
        return jsonl(map(len, rows))
    if query == ".":
        return jsonl(rows)
    index = QUERIES.index(query) - 1
    return jsonl(row[index] if index < len(row) else None for row in rows)


def rjaq(fmt, query):
    return ["--from", fmt, "-c", query]


def readers(fmt, query):
    """Keep native numeric projections separate from JSON-typed output."""
    d = separator(fmt)
    count = query == "length"
    i = 0 if count else QUERIES.index(query) - 1
    for name in SAME:
        yield name, name, rjaq(fmt, query)
    for name in ("jq", "qj", "sjq", "zq", "gojq"):
        yield name + "-line", name, ["-Rc", "from" + fmt + " | " + query]
    yield "mlr", "mlr", ["--i" + fmt, "--implicit-csv-header", "put", "-q", "print " + ("NF" if count else f"${i+1}")]
    if count:
        yield "qsv", "qsv", ["luau", "map", "-r", "-n", "-d", d, "return #col"]
    else:
        yield "qsv", "qsv", ["select", "-n", "-d", d, str(i + 1)]
    yield "fq-native", "fq", ["-cr", "-d", "csv", "-o", "comma=" + d, ".[] | " + query]
    expr = "len(row)" if count else f"row[{i}]"
    code = f"import csv,io\n[{expr} for row in csv.reader(io.StringIO(_), delimiter={d!r})]"
    yield "jello", "jello", ["-Rclr", code]
    expr = "pl.concat_list(pl.all()).list.len()" if count else f"pl.nth({i})"
    yield "polars", "polars", ["-c", POLARS.replace("EXPR", expr), "{polars_root}", "{input}", d]
    for threads, label in ((1, "duckdb-single"), (2, "duckdb"), (8, "duckdb-eight")):
        for raised in (False, True):
            expr = "len([*COLUMNS(*)])" if count else f"column{i}"
            cap = ", max_line_size=33554432" if raised else ""
            sql = (f"SET threads={threads}; SET memory_limit='2GB'; SELECT {expr} FROM "
                   f"read_csv('{{input}}', header=false, delim='{d}', all_varchar=true{cap})")
            yield label + ("-raised" if raised else ""), label, ["-batch", "-noheader", "-list", ":memory:", "-c", sql]
    expr = "(select count(*) from pragma_table_info('{input}'))" if count else f"c{i+1}"
    yield "trdsql", "trdsql", ["-icsv", "-id", d, "-oraw", f"select {expr} from `{{input}}`"]
    expr = "(select count(*) from pragma_table_info('data'))" if count else "AB"[i]
    yield "sq", "sq", ["sql", "--no-cache", "--csv", "--no-header", "--ingest.driver", "csv",
                       "--ingest.header=false", "--driver.csv.delim", d, f"select {expr} from data"]


def formats(fmt):
    """Check format support and whether the first data row is retained."""
    d = separator(fmt)
    yield "yq", "yq", ["-p="+fmt, "-o=json", "-I=0", "."]
    yield "qq-native", "qq", ["-i", fmt, "-c", "."]
    yield "tq-native", "tq", ["-i", fmt, "-c", "."]
    yield "tq-raised", "tq-raised", ["--max-token-bytes", "134217728", "-i", fmt, "-c", "."]
    yield "dasel", "dasel", ["-i", "csv", "--read-flag", "csv-delimiter="+d, "-o", "json", "--compact"]
    yield "dsq", "dsq", ["{input}", "select * from {}"]
    yield "logq", "logq", ["query", "select * from it", "--table", "it:"+fmt+"={input}", "--output", "csv"]
    yield "jdx", "jdx", ["--non-interactive", "-i", fmt, "-o", "ndjson", "-Q", ".", "{input}"]
    yield "jg", "jg", ["--porcelain", "-f", fmt, "[*]", "{input}"]
    yield "fx", "fx", ["--strict", "{input}", "x=>x"]
    yield "jql", "jql", ["-i", "@", "{input}"]
    yield "jj", "jj", ["-n", "-u", "-i", "{input}"]
    yield "jp", "jp", ["-c", "-f", "{input}", "@"]
    yield "jsift", "jsift", ["--file", "{input}", "SELECT", "*"]


def transport(args):
    return "file" if any("{input}" in arg for arg in args) else "stdin-file"
