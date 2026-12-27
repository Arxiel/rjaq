"""Verify the historical report's section map and both languages' routes to it offline.

The a40c9444 snapshot has 67 headings and 90 references to 86 files.
The map also covers later additions. Each heading slug records its level
and ordered links. Incoming routes use the English source key for both
languages, after resolving each actual URL. Keep repeated and shared links.
"""

import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from benchmark_history import DIRECTORY, LIVE, load_inventory
import doc_pairs as docs


MAP = Path("scripts/benchmark-sections.json")
REPORT = "docs/ai-benchmarks.md"
TEMPLATE = ".github/PULL_REQUEST_TEMPLATE.md"
FORM = ".github/ISSUE_TEMPLATE/performance.yml"
SURVEY = docs.REPOSITORY_BLOB + "main/" + REPORT + "#choosing-comparison-tools"


def unique(pairs):
    entries = {}
    for key, value in pairs:
        if key in entries:
            raise ValueError(f"{MAP}: duplicate entry {key}")
        entries[key] = value
    return entries


def expect(where, expected, actual):
    if isinstance(expected, list) and isinstance(actual, list):
        for i in range(max(len(expected), len(actual))):
            if expected[i:i+1] != actual[i:i+1]:
                raise ValueError(f"{where} entry {i+1}: expected {expected[i:i+1]!r}, found {actual[i:i+1]!r}")
    if expected != actual:
        raise ValueError(f"{where}: expected {expected!r}, found {actual!r}")


def check_locales(mapping):
    # doc_pairs has the independently reviewed targets at each revision.
    # In particular v0.6.0 (c92bbd5a) and v0.11.0 (a8b30b4f) had no Chinese
    # report. The guide at v0.14.0 (da4a9800) had both languages.
    archives = {}
    for ref, targets in docs.ARCHIVED_BLOBS.items():
        pages = sorted(t for t in targets if t.partition("#")[0].endswith(".md"))
        if pages:
            archives[ref] = [next((p for p in pages if (".zh-CN.md" in p) == zh), None)
                             for zh in (False, True)]
    expect(f"{MAP} historical locales", archives, mapping)


def check_editor():
    # These URLs are visible while drafting a PR and absent from rendered Markdown.
    comments = docs.COMMENT.findall(Path(TEMPLATE).read_text(encoding="utf-8"))
    urls = [url for text in comments for url in re.findall(r"https://[^\s<>]+", text)
            if "ai-benchmarks" in url]
    expect(f"{TEMPLATE} editor", [SURVEY], urls)

    # Only the comparisons field's literal description is displayed above the input.
    form = Path(FORM).read_text(encoding="utf-8")
    field = form.partition("\n  - type: textarea\n    id: comparisons\n    attributes:\n")[2]
    field = field.partition("\n  - type:")[0]
    description = field.partition("\n      description: |\n")[2]
    text = re.split(r"(?m)^ {0,7}\S", description, maxsplit=1)[0]
    # A complete fenced example cannot stand in for a rendered link.
    text = re.sub(r"(?ms)^ {8,11}(`{3,}|~{3,}).*?(?:^ {8,11}\1[ \t]*$|\Z)", "", text)
    links = [(bool(re.search(r"[\u4e00-\u9fff]", label)), url)
             for kind, label, url in docs.link_targets(docs.visible_text(text))
             if not kind and re.search(r"\w", label)]
    expect(f"{FORM} comparisons", [(False, SURVEY), (True, SURVEY)], links)


def targets(source, section, pairs, destinations):
    """Keep each occurrence. '#' is the report root and '@' is an immutable blob."""
    for kind, label, target in docs.link_targets(docs.visible_text(section.prose)):
        if kind not in ("", "a") or (not kind and not label.strip()):
            continue
        value = docs.resolve(source, target, label, pairs, destinations)
        if isinstance(value, str):
            if value.startswith(docs.REPOSITORY_BLOB) and (
                    source == REPORT or REPORT in value or source.removesuffix(".md").removesuffix(".zh-CN")
                    in ("docs/guide", "docs/roadmap")):
                yield "@" + value.removeprefix(docs.REPOSITORY_BLOB)
            continue
        path, query, _ = value
        if path == REPORT or (Path(path).is_relative_to(DIRECTORY) and path not in LIVE):
            if query or path != REPORT and urlsplit(target).fragment:
                raise ValueError(f"{source}: invalid benchmark target {target}")
            if source.startswith(".github/") and not target.startswith(docs.REPOSITORY_BLOB + "main/"):
                raise ValueError(f"{source}: expected an absolute main URL for {target}")
            yield "#" + unquote(urlsplit(target).fragment) if path == REPORT else path


def check_sections(inventory=None):
    """Use the checked-in map, never the current checkout as the expected inventory."""
    if inventory is None:
        inventory = load_inventory()
    mapping = json.loads(MAP.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(mapping, dict) or set(mapping) != {"report", "archives", "unlinked", "sections", "incoming"}:
        raise ValueError(f"{MAP}: expected a section map")
    expect(f"{MAP} report", {"en": REPORT, "zh-CN": None, "pending": 342}, mapping.get("report"))
    check_locales(mapping.get("archives"))
    pages, pairs = docs.discover(False)
    destinations = {name: docs.anchors(items) for name, items in pages.items()}
    if REPORT not in pages or REPORT in pairs:
        raise ValueError(f"{REPORT}: review the pending translation and section map in #342")
    report = pages[REPORT]
    slugs = destinations[REPORT]
    expected = mapping.get("sections")
    if not isinstance(expected, dict):
        raise ValueError(f"{MAP}: missing sections")
    expect(f"{REPORT} headings", list(expected), list(slugs))
    expect(f"{REPORT} heading count", len(expected), len(report) - 1)
    expect(f"{REPORT} preamble", [], list(targets(REPORT, report[0], pairs, destinations)))
    linked = []
    for index, (slug, row) in enumerate(expected.items(), 1):
        where = f"{REPORT}#{slug}"
        expect(where, index, slugs[slug])
        links = list(targets(REPORT, report[index], pairs, destinations))
        expect(where, row, [report[index].level, *links])
        linked.extend(link for link in links if link.startswith(f"{DIRECTORY}/"))
    expect(f"{MAP} unlinked files", mapping.get("unlinked"), sorted(inventory.keys() - set(linked)))
    if extra := set(linked) - inventory.keys():
        raise ValueError(f"{REPORT}: unregistered data {sorted(extra)}")

    # A translation of the report is pending #342. Both source languages still
    # point to its English fragments. Validate each URL before comparing routes.
    incoming = mapping.get("incoming")
    if not isinstance(incoming, dict):
        raise ValueError(f"{MAP}: missing incoming links")
    for source in incoming:
        if source not in pairs or source.endswith(".zh-CN.md"):
            raise ValueError(f"{MAP}: missing source pair for {source}")
    for source, items in pages.items():
        if source == REPORT:
            continue
        en = pairs[source] if source.endswith(".zh-CN.md") else source
        links = [link for item in items for link in targets(source, item, pairs, destinations)]
        # A verified homepage highlight links via the localized comparison page,
        # which always retains the three routes into the historical report.
        if en == "README.md" and not links and (DIRECTORY / "stable.json").is_file():
            page = "docs/stable-comparison" + source.removeprefix("README")
            if any(not kind and label.strip() and target == page for item in items
                   for kind, label, target in docs.link_targets(docs.visible_text(item.prose))):
                continue
        expect(source, incoming.get(en, []), links)
    check_editor()
    return len(report) - 1, len(linked), len(set(linked))
