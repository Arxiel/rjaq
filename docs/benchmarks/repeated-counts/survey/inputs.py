"""Fixed #270 JSONL workloads and untimed correctness controls; no third-party dependencies."""
from collections import Counter
import hashlib,json
from pathlib import Path

def digest(data):
    return hashlib.sha256(data).hexdigest()

def compact(value):
    return (json.dumps(value, ensure_ascii=False, separators=(',',':'))+'\n').encode()

def rows(statuses):
    return b''.join(compact({'status':x}) for x in statuses)

def strings(data):
    counts=Counter(json.loads(line)['status'] for line in data.splitlines())
    assert all(type(key) is str for key in counts)
    return compact([counts[key] for key in sorted(counts)])

def fixtures():
    low=rows(['ok','err','ok'])*10_000
    assert digest(low)=='c04a185d05fffbdc1552b46cf1871a2a352567e4d700371f6469dae6a7b17678'
    high=rows(f'k{index:05d}' for index in range(29999,-1,-1))
    ordered=rows(['b','z','b','a','b','a','c','b','z','a'])
    escaped=rows(['2','10','k','2','10','a'])+b'{"status":"\\u0032"}\n{"status":"\\u006b"}\n{"status":"k"}\n{"status":"k"}\n'
    dup=rows(['ok','err'])+b'{"status":"err","status":"ok"}\n'
    repeated=rows(['ok','err','ok'])
    mixed=rows([True,False,1,1,'1',None,{},[],True,1.0,True])+b'{}\n'
    values={
        'ok-err-ok': (low,strings(low)),
        'high': (high,strings(high)),
        'err-ok-ok': (rows(['err','ok','ok'])*10_000,compact([10000,20000])),
        'tiny': (repeated,compact([1,2])),
        'different-counts': (ordered,strings(ordered)),
        'escaped-keys': (escaped,strings(escaped)),
        'duplicate-fields': (dup,compact([1,2])),
        # null (including absent), false, true, number, string, array, object.
        'mixed': (mixed,compact([2,1,3,3,1,1,1])),
        'short-final': (repeated+b'{"status":',None),
        'invalid-unused': (repeated+b'{"status":"err","unused":[x]}\n',None),
    }
    assert values['ok-err-ok'][1]==b'[10000,20000]\n'
    assert values['different-counts'][1]==b'[3,4,1,2]\n'
    assert values['escaped-keys'][1]==b'[2,3,1,4]\n'
    assert values['high'][1]==compact([1]*30_000)
    return values

def manifest():
    return {k:{'input_sha256':digest(s),'bytes':len(s),'rows':len(s.splitlines()),
               'output_sha256':digest(e) if e is not None else None,
               'expected':e.decode() if e is not None and k!='high' else ('[1 × 30000] + LF' if k=='high' else 'non-zero, empty stdout, diagnostic on stderr')}
            for k,(s,e) in fixtures().items()}

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    root=parser.parse_args().output
    root.mkdir(parents=True,exist_ok=True)
    for name,(source,answer) in fixtures().items():
        p=root/name
        p.mkdir(exist_ok=True)
        (p/'status.jsonl').write_bytes(source)
        if answer is not None:
            (p/'answer.json').write_bytes(answer)
    print(json.dumps(manifest(),indent=2))
