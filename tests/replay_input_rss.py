"""Replay the two Linux input-fold measurements. Print every pair as JSONL."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import stream_scale


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    parser.add_argument("--pairs", type=int, default=2, help="alternate small-first and large-first")
    parser.add_argument("--pages", action="store_true", help="sample child smaps_rollup when available")
    args = parser.parse_args()
    if args.pairs < 1:
        parser.error("--pairs must be positive")
    try:
        program = args.program.resolve()
        digest = hashlib.sha256(program.read_bytes()).hexdigest()
    except OSError:
        parser.error("cannot read executable")
    failed = False
    with tempfile.TemporaryDirectory(prefix="rjaq-fold-") as tmp:
        source = Path(tmp) / "counters.jsonl"
        order = stream_scale.INPUT_ROWS
        for pair in range(1, args.pairs + 1):
            pages = stream_scale.InputPages(program) if args.pages else None
            peaks, growth, error = stream_scale.input_pair(program, source, order, observe=pages)
            samples = [dict(rows=rows, peak_kib=peak) for rows, peak in peaks.items()]
            if pages is not None:
                for sample in samples:
                    sample["smaps_kib"] = pages.peaks.get(sample["rows"])
            print(json.dumps(dict(pair=pair, sha256=digest, samples=samples, growth_kib=growth,
                                  error=error or None)), flush=True)
            if error:
                failed = True
            order = order[::-1]
    try:
        if hashlib.sha256(program.read_bytes()).hexdigest() != digest:
            raise SystemExit("executable changed during replay")
    except OSError:
        raise SystemExit("cannot recheck executable") from None
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
