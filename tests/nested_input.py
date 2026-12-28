"""Check nested input sums on Linux without changing the release stream inventory."""

import argparse
from functools import partial
from pathlib import Path
import tempfile

import stream_scale


def measurements(root):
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
            yield rows, f"rows{rows}.{name}", source, query, f"{rows}\n".encode()


def cases(root):
    """Keep the benchmark interface independent of scale diagnostics."""
    for _, name, source, query, expected in measurements(root):
        yield name, source, query, expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program")
    parser.add_argument("--raw-peaks", type=Path)
    args = parser.parse_args()
    raw = [] if args.raw_peaks else None
    with tempfile.TemporaryDirectory(prefix="rjaq-nested-") as tmp:
        pairs = {}
        for rows, name, source, query, expected in measurements(Path(tmp)):
            if query not in pairs:
                pairs[query] = stream_scale.InputPages(args.program), {}
            pages, peaks = pairs[query]
            try:
                peak, error = stream_scale.measure(args.program, source, ["-n"], query, expected,
                                                   observe=partial(pages, rows))
                peaks[rows] = peak
                if peak is not None:
                    stream_scale.report(name, peak, ["-n"], query, source=source, expected=expected, raw=raw)
                if error:
                    raise SystemExit(f"{name}, {query}: {error}")
                small = peaks[stream_scale.INPUT_ROWS[0]]
                growth = peak - small
                limit = stream_scale.MAX_GROWTH * 1024
                if growth > limit:
                    raise SystemExit(f"{name}, {query}: peak RSS grew from {small} to {peak} KiB "
                                     f"(growth {growth:+d} KiB, limit {limit} KiB)")
            except BaseException:
                pages.report_failure(peaks)
                raise
    stream_scale.save_peaks(args.raw_peaks, args.program, raw)


if __name__ == "__main__":
    main()
