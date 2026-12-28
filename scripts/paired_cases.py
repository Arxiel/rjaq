"""Deterministic regular-file workloads and byte oracles for compare_builds.py."""

from dataclasses import dataclass
import hashlib

LIMIT = 65536
BLOCK = 65536
COUNTERS = ("peak_bytes", "spill_bytes", "merge_passes")


def fingerprint(chunks, sink=None):
    """Describe a stream of LF-terminated records without retaining large values."""
    digest = hashlib.sha256()
    size = rows = 0
    for chunk in chunks:
        digest.update(chunk)
        size += len(chunk)
        rows += chunk.count(b"\n")
        if sink:
            sink.write(chunk)
    return dict(sha256=digest.hexdigest(), bytes=size, rows=rows)


def source(root, key, chunks):
    if root is None:  # readback regenerates the same hashes without writing files
        return dict(key=key, **fingerprint(chunks))
    path = root / key
    with path.open("xb") as target:
        info = fingerprint(chunks, target)
    path.chmod(0o400)
    return dict(key=key, **info)


def payload(size, letter=b"x"):
    block = letter * BLOCK
    for _ in range(size // BLOCK):
        yield block
    if size % BLOCK:
        yield block[:size % BLOCK]


@dataclass(frozen=True)
class Case:
    name: str
    args: list
    source: dict
    expected: dict
    groups: int = 0


def json_cases(root, width):
    # Match the two independent input shapes used by bench-queries.py.
    def message():
        yield b'{"messages":[{"usage":{"total_tokens":314},"content":"'
        yield from payload(width)
        yield b'"}]}\n'

    def events():
        yield b'{"messages":[{"content":"'
        yield from payload(width)
        yield b'","usage":{"total_tokens":314}},{"usage":{"total_tokens":2}}],"meta":{"usage":{"total_tokens":99}}}\n'

    def selected():
        yield b'"'
        yield from payload(width)
        yield b'"\n'

    key = f"json-{width}"
    data = source(root, key, message())
    yield Case(key + "-default", ["-c", ".messages[0].usage.total_tokens // 0"], data, fingerprint([b"314\n"]))
    yield Case(key + "-value", ["-c", ".messages[0].content"], data, fingerprint(selected()))
    yield Case(key + "-full", ["-c", "."], data, fingerprint(message()))
    event = 'select(length == 2 and .[0][0] == "messages" and .[0][-1] == "total_tokens") | .[1]'
    yield Case(key + "-event", ["--stream", "-c", event],
               source(root, key + "-event", events()), fingerprint([b"314\n2\n"]))


def row_cases(root, codec, width, large_first, tiny):
    delimiter = b"," if codec == "csv" else b"\t"
    rows = [(b"7", b"x")]
    if tiny:
        rows.append((b"9", b"y"))

    def records(output=False, selected=False):
        for digit, char in rows:
            if selected:
                yield b'"'
            elif output:
                yield b'["' if large_first else b"[" + digit + b',"'
            elif not large_first:
                yield digit + delimiter
            yield from payload(width, char)
            if selected:
                yield b'"\n'
            elif output:
                yield b'",' + digit + b"]\n" if large_first else b'"]\n'
            else:
                yield (delimiter + digit if large_first else b"") + (b"\r\n" if tiny else b"\n")

    key = f"{codec}-{width}-skip-" + ("before" if large_first else "after")
    data = source(root, key, records())
    flags = ["--from", codec, "-c"]
    small, big = (".[1]", ".[0]") if large_first else (".[0]", ".[1]")
    yield Case(key, flags + [small], data, fingerprint([digit + b"\n" for digit, _ in rows]))
    yield Case(key + "-length", flags + ["length"], data, fingerprint([b"2\n" * len(rows)]))
    yield Case(key + "-value", flags + [big], data, fingerprint(records(selected=True)))
    yield Case(key + "-full", flags + ["."], data, fingerprint(records(output=True)))


def grouping(root, repeats):
    def two():
        for _ in range(repeats):
            yield b'{"status":"ok"}\n{"status":"err"}\n{"status":"ok"}\n'

    def many():
        for i in reversed(range(3 * repeats)):
            yield b'{"status":"k%05d"}\n' % i

    # The two-key file starts with "ok". Sorted counts must put "err" first.
    for key, chunks, ordered in (("two", two(), [repeats, 2 * repeats]), ("many", many(), [1] * (3 * repeats))):
        data = source(root, key, chunks)
        answer = fingerprint([("[" + ",".join(map(str, ordered)) + "]\n").encode()])
        for policy in ("allow", "deny"):
            args = ["-cs", "--max-group-bytes", str(LIMIT), "--group-stats", "--json-errors"]
            if policy == "deny":
                args.append("--no-spill")
            args.append("group_by(.status) | map(length)")
            yield Case(f"{key}-{policy}", args, data, answer, len(ordered))


def cases(full, root=None):
    missing = b'{"messages":[{}]}\n{"messages":[{"usage":{"total_tokens":false}}]}\n'
    yield Case("missing", ["-c", ".messages[0].usage.total_tokens // 0"],
               source(root, "missing", [missing]), fingerprint([b"0\n0\n"]))
    for width in ((8 << 20, 64 << 20) if full else (8192,)):
        yield from json_cases(root, width)
    for codec in ("csv", "tsv"):
        for width in ((64 << 10, 2 << 20, 16 << 20) if full else (8192,)):
            for large_first in (False, True):
                yield from row_cases(root, codec, width, large_first, not full)
    yield from grouping(root, 10000 if full else 384)
