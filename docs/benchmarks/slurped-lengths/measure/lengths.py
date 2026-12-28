"""Synthetic length totals with compact LF-delimited JSON."""
from hashlib import sha256
import json


FIELDS = ("messages", "question", "turns")
PUBLIC = {"messages": "swe-messages", "question": "bfcl-turns"}
LARGE = {"smaller": 1024, "larger": 8388608}


def digest(data):
    return sha256(data).hexdigest()


def line(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"


def shape(field, key):
    """Return the wire bytes, count and whether JSON parsing should succeed."""
    def row(items):
        return line({field: items})

    elem = {"role": "user", "content": "snow 雪"}
    if key in LARGE:
        return row([{"content": "x" * LARGE[key]}]), 1, True
    if key == "many":
        return row([{"content": "x"}] * 131072), 131072, True
    if key == "simple":
        return row([elem, elem, elem]) + row([elem, elem]), 5, True
    if key == "turns":
        return row([[elem, elem], [elem]]) + row([[elem], [elem], [elem]]), 5, True
    if key == "empty-array":
        return row([]), 0, True
    if key == "nested":
        return row([[], [1, 2], {"deep": [3]}]), 3, True
    if key == "duplicate":
        escaped = ("\\u%04x" % ord(field[0])) + field[1:]
        return ('{"%s":[1,2,3],"%s":[4]}\n' % (field, escaped)).encode(), 1, True
    if key == "bad-selected":
        return row([elem]) + ('{"%s":[[2,]]}\n' % field).encode(), None, False
    if key == "bad-sibling":
        return row([elem]) + ('{"%s":[],"skip":[1,]}\n' % field).encode(), None, False
    if key == "boolean":
        return row(True), None, True
    if key == "empty":
        return b"", None, True
    raise KeyError(key)


PROBES = ("simple", "turns", "empty-array", "nested", "duplicate",
          "bad-selected", "bad-sibling", "boolean", "empty")


def expected(name, amount):
    if name == "qsv":
        return line([{"n": amount}]).rstrip(b"\n")
    if name == "dsq":
        return line([{"t": amount}])
    return line(amount)


def commands(tools, cli, field):
    """Use the reviewed queries. The turns column substitutes only the name."""
    query = f"map(.{field} | length) | add"
    for name in cli:
        yield name, name, ["-c", "-s", query], "stdin-file", None
    for name in ("tq", "qq", "fq"):
        yield name + "-cli", name, ["-c", "-s", query], "stdin-file", None
    yield "rjaq-file", "rjaq", ["-c", "-s", query, "{input}"], "file", None
    key = PUBLIC.get(field, "swe-messages")
    for name in sorted(set(tools) - set(cli)):
        q = tools["tq" if name == "tq-raised" else name]["queries"][key]
        args = q["args"].copy()
        if field == "turns":
            args = [x.replace("messages", field) for x in args]
        if name == "tq-raised":
            args = ["--max-token-bytes", "134217728", *args]
        yield name, name, args, q.get("input", "file"), q.get("reason")
