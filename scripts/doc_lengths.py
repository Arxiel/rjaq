"""Report physical Markdown lengths by locale without enforcing the proposed limits."""
import json
from pathlib import Path
import sys

from doc_pairs import INVENTORY, discover


# A removed or renamed entry must not silently become an uncapped page.
OVERVIEW = "docs/ai-benchmarks.md"
READER_PAGES = ("README.md", "docs/roadmap.md", "docs/guide.md", OVERVIEW)


def unique(fields):
    result = {}
    for name, value in fields:
        if name in result:
            raise ValueError(f"{INVENTORY.name}: duplicate key {name}")
        result[name] = value
    return result


def policy():
    data = json.loads(INVENTORY.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if (not isinstance(data, dict) or not isinstance(data.get("required"), list)
            or not all(isinstance(name, str) for name in data["required"])
            or not isinstance(data.get("pending"), dict)):
        raise ValueError(f"{INVENTORY.name}: invalid documentation inventory")
    limits = data.get("proposed_lines")
    if not isinstance(limits, dict) or limits.keys() != set(READER_PAGES):
        raise ValueError(f"{INVENTORY.name}: expected proposed_lines for {', '.join(READER_PAGES)}")
    for name, limit in limits.items():
        if type(limit) is not int or limit <= 0:
            raise ValueError(f"{INVENTORY.name}: {name} needs a positive integer in proposed_lines")
        if name not in data["required"] and name not in data["pending"]:
            raise ValueError(f"{INVENTORY.name}: unregistered reader page {name}")
    return limits, data["pending"]


def counts(path):
    # Universal newlines and splitlines() would also split on a lone CR or
    # Unicode separators inside a code example. A trailing CR is whitespace.
    text = Path(path).read_bytes().decode("utf-8")
    lines = sum(bool(line.strip()) for line in text.split("\n"))
    return lines, sum(not c.isspace() for c in text)


def report():
    limits, pending = policy()
    pages, _ = discover(False)
    others = sorted(name for name in pages if name not in limits and not name.endswith(".zh-CN.md"))
    print("Documentation length (advisory only). Characters exclude whitespace.")
    print("Locale  Nonblank  Characters  Proposed  Margin          Path")
    for en in (*READER_PAGES, *others):
        for locale, path in (("en", en), ("zh-CN", en.removesuffix(".md") + ".zh-CN.md")):
            limit = limits.get(en)
            if en in pending and locale == "zh-CN":
                lines, chars, margin = "-", "-", f"pending #{pending[en]}"
            else:
                lines, chars = counts(path)
                margin = "uncapped"
                if limit is not None:
                    margin = f"{limit - lines} left" if lines <= limit else f"{lines - limit} over"
            note = ""
            if en == OVERVIEW and en in pending and locale == "en":
                note = " (shared history, proposal for the future overview)"
            elif en == "docs/stable-comparison.md":
                note = " (generated comparison)"
            print(f"{locale:<6}  {lines:>8}  {chars:>10}  {limit or '-':>8}  {margin:<14}  {path}{note}")


if __name__ == "__main__":
    try:
        report()
    except (OSError, ValueError) as error:
        sys.exit(f"Documentation length report: {error}")
