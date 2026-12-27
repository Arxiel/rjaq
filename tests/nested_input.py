"""Check nested input sums on Linux without changing the release stream inventory."""

import argparse
from pathlib import Path
import tempfile

import stream_scale


def cases(root):
    row = b'{"total_tokens":1,"usage":{"total_tokens":1},"body":"' + b"x" * 1024 + b'"}\n'
    for rows in stream_scale.INPUT_ROWS:
        source = root / f"{rows}.jsonl"
        with source.open("wb") as data:
            for _ in range(rows):
                data.write(row)
        for name, term in [
            ("nested", "$r.usage.total_tokens // 0"),
            ("flat", "$r.total_tokens // 0"),
            ("conditional", "if $r.usage.total_tokens then $r.usage.total_tokens else 0 end"),
        ]:
            query = f"reduce inputs as $r (0; . + ({term}))"
            yield f"rows{rows}.{name}", source, query, f"{rows}\n".encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="rjaq-nested-") as tmp:
        first_peaks = {}
        for name, source, query, expected in cases(Path(tmp)):
            peak, error = stream_scale.measure(args.program, source, ["-n"], query, expected)
            if peak is not None:
                stream_scale.report(name, peak, ["-n"], query)
            if error:
                raise SystemExit(f"{name}, {query}: {error}")
            small = first_peaks.setdefault(query, peak)
            growth = peak - small
            limit = stream_scale.MAX_GROWTH * 1024
            if growth > limit:
                raise SystemExit(f"{name}, {query}: peak RSS grew from {small} to {peak} KiB "
                                 f"(growth {growth:+d} KiB, limit {limit} KiB)")


if __name__ == "__main__":
    main()
