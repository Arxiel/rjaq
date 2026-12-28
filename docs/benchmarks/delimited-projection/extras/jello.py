"""Reproduce the separately labelled increase of Python csv.reader field length."""
from pathlib import Path
import argparse
import tempfile
import sys

from rows import FORMATS, QUERIES, SIZES, digest, jsonl, output, probes, readers, synthetic
from paired import order, require, verdict
from tools import Locked, read


def argv(fmt, query, raised=True):
    args = next(args for label, tool, args in readers(fmt, query) if label == "jello")
    if raised:
        args[-1] = args[-1].replace("import csv,io\n", "import csv,io\ncsv.field_size_limit(33554432)\n")
    return args


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("runner", "root", "paths", "out", "main"):
        p.add_argument("--"+key, type=Path, required=True)
    a = p.parse_args()
    sys.path.insert(0, str(a.runner))
    from measure import topology
    meta = read(a.main/"manifest.json")
    jobs, fixtures = {}, {}
    for fmt in FORMATS:
        for side in range(2):
            for label, query in (("columns","length"), ("id",QUERIES[side+1])):
                guest = argv(fmt,query)
                for size in SIZES:
                    case = f"{fmt}/{side}/{size}"
                    key = f"{case}/{label}/peer/jello"
                    raw, answers = synthetic(fmt,side,size)
                    desc = meta["jobs"][key]
                    require(desc["args"] == argv(fmt,query,False) and desc["expected"] == digest(answers[QUERIES.index(query)])
                            and meta["inputs"][case]["sha256"] == digest(raw), key)
                    jobs[key] = dict(desc, args=guest)
                    fixtures[case] = raw
    machine = topology(True)
    require(machine == meta["machine"], "CPU or timer")
    rows = []
    with tempfile.TemporaryDirectory() as work:
        runner = Locked(a.root,a.runner,a.paths,Path(work))
        for k,v in runner.meta.items():
            require(meta[k] == v, k)
        for fmt in FORMATS:
            for side in range(2):
                for q in ("length", QUERIES[side+1]):
                    for case,data,values in probes(fmt,side):
                        r, out, err = runner.invoke("jello",argv(fmt,q),data,"stdin-file",fmt)
                        result = output(values,q)
                        ok = not (r["limit"] or r["exit"] or err) and out == result
                        rows.append(dict(format=fmt,side=side,query=q,case=case,expected=digest(result),
                                         input_sha256=digest(data),match=ok,**r))
                        require(ok or case not in ("one","two","final"), f"inapplicable {q}")
        measurements = []
        for round_ in range(-1,6):
            for key in order(jobs,round_):
                j = jobs[key]
                desc = meta["inputs"][j["case"]]
                command = runner.prefix["jello"] + j["args"]
                task = dict(input_sha256=desc["sha256"],transport=j["transport"],budget=False)
                with tempfile.TemporaryDirectory(dir=work) as wd:
                    folder = Path(wd)
                    (folder/desc["file"]).symlink_to("status.jsonl")
                    r = runner.run(task,command,fixtures[j["case"]],folder,runner.env.copy(),round_>=0,runner.wait)
                del r["event"]
                measurements.append(dict(key=key,round=round_,**r))
            print("separate raised field-size limit", round_, len(measurements), flush=True)
            if round_ == -1 and any(verdict(jobs[r["key"]],r,False)!="match" for r in measurements):
                break
        runner.verify()
    report = dict(label="jello-raised", update="csv.field_size_limit(33554432)", unit="Unicode code points per field",
                  source_manifest=digest((a.main/"manifest.json").read_bytes()), script=digest(Path(__file__).read_bytes()),
                  machine=machine, **runner.meta, jobs=jobs, probes=rows, observations=measurements)
    with a.out.open("xb") as dest:
        dest.write(jsonl([report]))
    require(len(measurements)==7*len(jobs) and all(verdict(jobs[r["key"]],r,r["round"]>=0)=="match"
                for r in measurements), "incomplete runs or changed output")


if __name__ == "__main__":
    main()
