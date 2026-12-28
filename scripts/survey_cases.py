"""Small, ordered JSONL workloads and independent output oracles for local comparisons."""

from dataclasses import dataclass
from hashlib import sha256
import json


SEED = 617
PROJECT = ".usage.total_tokens"
SPARSE = "select(.status >= 400) | [.id, (.model | ascii_upcase), .usage.total_tokens]"
MAPPING = "[.id, (.model | ascii_upcase), (.usage.total_tokens * 3 + 7)]"


def lines(values):
    return b"".join((json.dumps(v, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
                    for v in values)


@dataclass(frozen=True)
class Case:
    name: str
    query: str
    source: bytes
    expected: bytes
    timed: bool = False
    exit: int = 0
    diagnostic: str = "empty"
    modes: tuple = ("file", "pipe")

    def manifest(self):
        return dict(id=self.name, query=self.query, modes=list(self.modes), timed=self.timed,
                    input_sha256=sha256(self.source).hexdigest(), input_bytes=len(self.source),
                    records=len(self.source.splitlines()), expected_sha256=sha256(self.expected).hexdigest(),
                    expected_bytes=len(self.expected), exit=self.exit, diagnostic=self.diagnostic)


def cases():
    # Neither an engine nor its output supplies the answer. IDs are deliberately out of order.
    rows, tokens, selected, mapped = [], [], [], []
    for i in range(97):
        ident = (SEED + 43 * i) % 97
        model = ("a10", "b20", "c30", "d40")[i % 4]
        n = (SEED + 37 * i) % 29
        status = 503 if i % 31 == 0 or i == 96 else 200
        rows.append(dict(id=ident, status=status, model=model, message='λ\\\t"中', usage=dict(total_tokens=n)))
        tokens.append(n)
        if status >= 400:
            selected.append([ident, model.upper(), n])
        mapped.append([ident, model.upper(), n * 3 + 7])
    source = lines(rows)
    typed = lines({"messages": [{"usage": {"total_tokens": x}}]}
                  for x in ("false", False, "null", None, 0, "0"))
    return (
        Case("projection", PROJECT, source, lines(tokens), True),
        Case("sparse", SPARSE, source, lines(selected), True),
        Case("mapping", MAPPING, source, lines(mapped), True),
        Case("empty", SPARSE, lines(rows[1:31]).rstrip(b"\n"), b""),
        Case("types", ".messages[0].usage.total_tokens // empty", typed, lines(["false", "null", 0, "0"])),
        Case("malformed", PROJECT, lines(rows[:1]) + b'{"usage":]}\n', lines(tokens[:1]), False, 5, "parse"),
        Case("tail", PROJECT, b'{"usage":{"total_tokens":314},"tail":[1,]}\n', b"", False, 5, "parse"),
        # Valid jq feature. A parser that rejects this query must supply evidence of that rejection.
        Case("bsearch", "bsearch(3)", b"[1,3,5]\n[2,4]", b"1\n-2\n"),
    )
