"""Differential checks for slurped lengths, including scalar and duplicate fallbacks."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from lengths import FIELDS, PROBES, digest, line, shape


def cases():
    for key in FIELDS:
        query=f"map(.{key} | length) | add"
        for item in PROBES:
            raw, expected, valid=shape(key, item)
            yield key, item, query, raw
        for j, value in enumerate([None, -2, 0, -0.25, True, False, "汉\U0001f30d", {}, {"k":2}, [[],{},[1]]]):
            yield key, f"type-{j}", query, line({key:value})
        for j, bare in enumerate([b'-9223372036854775808', b'-9223372036854775810', b'1e2', b'1.01', b'b"abc"', b'"\xff"', b'NaN']):
            yield key, f"numeric-or-bytes-{j}",query,b'{"'+key.encode()+b'":'+bare+b'}\n'
        for j,value in enumerate([None, "text", True, [], {}, [[0,1]], {"d": True}, -1.2]):
            row=line({key:value})
            escaped=("\\u%04x" % ord(key[0])+key[1:]).encode()
            alt=b'{"'+escaped+b'":[1,[2,3]]}\n'
            yield key,f"duplicate-after-{j}",query,alt[:-2]+b','+row[1:]
            yield key,f"duplicate-before-{j}",query,row[:-2]+b','+alt[1:]
        for j,source in enumerate([b"[]", b"true", b"false", b"{}", b"null",b"1",b'[{"x":5}]',b'"x"']):
            yield key,f"root-{j}",query,source
        valid=line({key:[1, [], [0, 1]]})
        for j,syntax in enumerate([b'["\\q"]', b'[0,]',b'[1e+]',b'[{"x":}]',b'[true',b'['*560+b']'*560]):
            row=b'{"'+key.encode()+b'":'+syntax+b'}\n'
            yield key, f"malformed-{j}",query,row
            yield key, f"error-order-{j}",query,valid+line({key:True})+row
        for j,q in enumerate([f"map(.{key} | length) | sum", f"add(.[] | .{key} | length)",f"sum(.[] | .{key} | length)",
                              f"map(.{key} | length) | length",f"map(.{key}? | length) | add", f"map(.{key}[] | length) | add",f"map(select(.ok) | .{key} | length) | add",f"map(.{key} | length) | add // 0",f"def length: 17; map(.{key} | length) | add"]):
            yield key,f"related-{j}",q,valid+line({key:[1,2], "ok":True})
    for offset in (-3,-2,-1,0,1,2,3):
        for edge in [8192,16384]:
            n=edge+offset
            prefix=b'{"messages":["'.ljust(n,b'x')
            for title,suffix in [('good',br'\u96ea",2]}'),('bad',br'\u96e!"]}'),('split','雪",{}]}'.encode())]:
                yield "messages", f"{title}-{n}", "map(.messages | length) | add", prefix+suffix
            prefix=b'{"messages":true,'.ljust(n,b' ')
            yield "messages",f"duplicate-key-{n}", "map(.messages | length) | add", prefix+br'"m\u0065ssages":[1,2]}'
    yield "messages","adjacent-records","map(.messages | length) | add",b'{"messages":[1]}{}{"messages":[2,3]}'
    yield "messages","repeated-array","map(.messages | length) | add",line({"messages":[None]*2048})*4


def invoke(exe, args, stdin=None, cwd=None):
    run=subprocess.run([exe,*args],input=stdin,capture_output=True,cwd=cwd,timeout=25)
    return run.returncode, run.stdout, run.stderr


def compare(src,name,expected,actual):
    if expected!=actual:
        raise AssertionError((src,name,[(r[0],r[1][:90],r[2][:190]) for r in (expected,actual)]))


def check(program,output,prior):
    old=json.loads(prior.read_bytes()) if prior else None
    record=[]
    for key,name,query,data in cases():
        for structured in (False,True):
            flags=["-cs"]+(["--json-errors"] if structured else [])
            ref=invoke(program, [*flags, f"def ordinary: .; ordinary | ({query})"], data)
            obs=invoke(program,[*flags,query],data)
            compare(key,name,ref,obs)
            assert obs[0] in (0,5) and not (obs[0] and obs[1]),(key,name,obs)
            entry=dict(field=key,name=name,query=query,structured=structured,input_sha256=digest(data),
                       status=obs[0],stdout_bytes=len(obs[1]),stdout=digest(obs[1]),
                       stderr_bytes=len(obs[2]),stderr=digest(obs[2]))
            if old:
                assert entry==old["cases"][len(record)],(key,name)
            record.append(entry)
    report=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for field in FIELDS:
            q=f"map(.{field} | length) | add"
            for tag,raw,ok in [('valid',line({field:[0,{},[1]]}),True),('error',line({field:True}),False),('tail',line({field:True})+b'{"bad":[1,]}',False)]:
                path=root/'input.jsonl'
                path.write_bytes(raw)
                status,out,err=invoke(program,['-cs','--json-errors','-i',q,path.name],cwd=root)
                assert not out and ((status==0 and not err and path.read_bytes()==b"3\n") if ok else
                                    (status==5 and err and path.read_bytes()==raw)), (field,tag,status,out[:100],err[:120])
                assert list(root.iterdir())==[path]
                report.append(dict(field=field,extra=tag,status=status,stdout=digest(out),stderr=digest(err),after=digest(path.read_bytes())))
    if old:
        assert len(record)==len(old['cases']) and report==old['in_place']
    output.write_bytes(line(dict(program=digest(program.read_bytes()),cases=record,in_place=report)))
    print(len(record),'differential cases,',sum(int(t['status']==5) for t in record),'errors and',len(report),'in-place cases')


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("program", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--prior",type=Path)
    a=p.parse_args()
    check(a.program.resolve(strict=True),a.output,a.prior)
