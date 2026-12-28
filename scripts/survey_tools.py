"""Local tools for a comparison. Plans contain identities and argv, never executable paths."""

from datetime import datetime
from pathlib import Path
import os
import re
import subprocess
from urllib.parse import urlsplit

from stable_evidence import (ASSET, CLI, MANIFEST, REPO, TOOLS, check_peers, check_programs,
                             digest, fingerprint, published, read_json, require, sha)
from stable_trials import check_version, prefix
from survey_cases import SEED, cases


ROOT = Path(__file__).resolve().parents[1]
BUILDS = ("rjaq-before", "rjaq-after")
SAME = BUILDS + CLI[1:]
INPUT = "{input}"
ENVELOPE = ("source", "version", "build", "sha256", "files")


def release(receipt, formula):
    """Validate a local release receipt against the matching formula, including for an older tag."""
    binary, record = receipt["rjaq"], receipt["release"]
    require(receipt["channel"] == "stable" and binary["build"] == "release" and binary["source"] == REPO
            and type(record) is dict and re.fullmatch("[a-f0-9]{40}", record["revision"]),
            "published stable receipt required")
    version = binary["version"]
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "invalid release version")
    published(record, "v" + version, binary["sha256"])
    fields = re.findall(r'^  (url|version|sha256) "([^"]+)"', formula.decode(), re.M)
    url = f"{REPO}/releases/download/v{version}/{ASSET}"
    require(binary["url"] == url and len(fields) == 3 and
            dict(fields) == dict(url=url, version=version, sha256=binary["sha256"]), "formula mismatch")
    return dict(source=REPO, version=version, build=record["revision"], sha256=binary["sha256"],
                files={}, url=url, formula_sha256=sha(formula), published_at=record["published_at"])


def yq_filter(case):
    # yq retains an empty array per unselected row and evaluates arithmetic differently.
    if case.name == "types":
        return '.messages[0].usage.total_tokens | select(tag != "!!null" and (tag != "!!bool" or . == true))'
    query = case.query.replace("ascii_upcase", "upcase").replace(
        "(.usage.total_tokens * 3 + 7)", "((.usage.total_tokens * 3) + 7)")
    if case.name in {"sparse", "empty"}:
        query += " | select(length > 0)"
    return query


def call(case, name, mode):
    args = ["-c", case.query] if name in SAME else ["-p", "json", "-o", "json", "-I=0", yq_filter(case)]
    return {"argv": args + ([INPUT] if mode == "file" else [])}


def public_url(value):
    if not isinstance(value, str):
        return False
    url = urlsplit(value)
    return url.scheme == "https" and url.hostname and url.username is None and not url.query and not url.fragment


def published_at(identity):
    value = identity.get("published_at")
    require(isinstance(value, str), "missing release timestamp")
    stamp = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    require(stamp.isoformat() + "Z" == value, "noncanonical release timestamp")
    return stamp


def validate(plan):
    suite = cases()
    require(set(plan) == {"schema", "seed", "cases", "tools"}, "unknown plan fields")
    require(type(plan["schema"]) is int and plan["schema"] == 1 and type(plan["seed"]) is int
            and plan["seed"] == SEED and fingerprint(plan["cases"]) == fingerprint([c.manifest() for c in suite]),
            "case inventory changed")
    require(set(SAME) <= plan["tools"].keys(), "missing required tool")
    before, after = (plan["tools"][name]["identity"] for name in BUILDS)
    require(published_at(before) < published_at(after), "expected older before release")
    for key in ("version", "build", "sha256"):
        require(before[key] != after[key], f"expected distinct release {key}")
    for name, tool in plan["tools"].items():
        ident = tool["identity"]
        require(set(tool) == {"identity", "group", "queries"} and set(ENVELOPE) <= ident.keys()
                <= {*ENVELOPE, "url", "formula_sha256", "published_at"}, f"{name} plan fields")
        require(re.fullmatch("[a-z][a-z0-9-]*", name) and public_url(ident["source"])
                and ("url" not in ident or public_url(ident["url"]))
                and all(isinstance(ident[k], str) and ident[k] for k in ENVELOPE[:-1])
                and digest(ident["sha256"]) and type(ident["files"]) is dict and "program" not in ident["files"]
                and all(re.fullmatch("[a-zA-Z0-9_.-]+", key) and digest(d)
                        for key, d in ident["files"].items()), f"{name} missing identity")
        require(tool["group"] == ("same-cli" if name in SAME else "native"), f"{name} cohort")
        require(tool["queries"].keys() == {c.name for c in suite}, f"{name} case coverage")
        for case in suite:
            modes = tool["queries"][case.name]
            require(modes.keys() == set(case.modes), f"{name} input modes")
            for mode, entry in modes.items():
                if name in SAME:
                    require(entry == call(case, name, mode), f"{name} changed shared command")
                if "argv" not in entry:
                    require(set(entry) == {"reason", "evidence"} and entry["reason"] in {"unsupported", "different"}
                            and isinstance(entry["evidence"], str) and entry["evidence"].strip(),
                            f"{name} missing exclusion evidence")
                    continue
                args = entry["argv"]
                require(set(entry) == {"argv"} and isinstance(args, list) and args
                        and all(isinstance(a, str) and "\0" not in a and not re.search(r"(^|=)/[^/]", a)
                                for a in args)
                        and any(INPUT in a for a in args) == (mode == "file"), f"{name} invalid argv")


def inventory(previous, formula, extra, root=ROOT):
    peers = read_json((root / "docs" / TOOLS).read_bytes())
    check_peers(root, peers)
    builds = {BUILDS[0]: release(previous, formula),
              BUILDS[1]: release(read_json((root / "docs" / MANIFEST).read_bytes()),
                                 (root / "Formula/rjaq.rb").read_bytes())}
    suite = cases()
    tools = {}
    for name in (*SAME, "yq"):
        identity = builds[name] if name in builds else {k: peers[name][k] for k in (*ENVELOPE, "url")}
        queries = {c.name: {mode: call(c, name, mode) for mode in c.modes} for c in suite}
        tools[name] = dict(identity=identity, group="same-cli" if name in SAME else "native", queries=queries)
    require(not (extra.keys() & tools.keys()), "duplicate tool")
    plan = dict(schema=1, seed=SEED, cases=[c.manifest() for c in suite], tools=tools | extra)
    validate(plan)
    return plan


def resolve(name, ident, files, work):
    """Never execute a changed file, even if it reports the same version."""
    needed = set(ident["files"]) | {"program"}
    if files is None:
        return None, "unavailable", "not mapped"
    require(files.keys() <= needed and all(Path(f).is_absolute() for f in files.values()),
            f"{name} requires absolute paths")
    if files.keys() != needed or any(not Path(f).is_file() for f in files.values()):
        return None, "unavailable", "missing file"
    try:
        paths = {k: Path(v).resolve(strict=True) for k, v in files.items()}
        check_programs({name: ident}, {name: paths})
        command = prefix(name, ident, paths, work)
        if not os.access(command[0], os.X_OK):
            return None, "unavailable", "not executable"
        if name in BUILDS:
            check_version(command[0], ident["version"], work)
        return command, None, None
    except (KeyError, ValueError, OSError, subprocess.SubprocessError):
        return None, "failed", "identity or loader check failed"
