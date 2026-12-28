"""Offline #270 expected output check; never sort or recompute groups from measured stdout."""
from hashlib import sha256
from pathlib import Path
import gzip,json,sys
root=Path(__file__).resolve().parent
load=lambda name:json.loads((root/name).read_bytes())
digest=lambda b:sha256(b).hexdigest()
POSITIVE=('ok-err-ok','high','err-ok-ok','tiny','different-counts','escaped-keys')
NEGATIVE=('short-final','invalid-unused')
EXTRA=('mixed','duplicate-fields')
def expected(name,answer):
    """Native qsv, logq and dsq use their own exact record separators and final newline."""
    if name not in ('qsv','logq','dsq'):return answer
    counts=json.loads(answer)
    assert isinstance(counts,list) and all(type(n)==int and n>0 for n in counts)
    records=[b'{"n":'+str(n).encode()+b'}' for n in counts]
    sep=b',' if name in ('qsv','logq') else b',\n'
    tail=b']' if name=='qsv' else b']\n'
    return b'['+sep.join(records)+tail
def passed(name,answer,rc,out,err):
    if answer is None:
        return type(rc)==int and rc>0 and not out and bool(err)
    return rc==0 and not err and out==expected(name,answer)
def replay_passed(inputs):
    # Repeat every full input for the intermittent zq raw-line invocation.
    evidence = load('repeat.json')
    keys = ('ok-err-ok', 'high', 'err-ok-ok')
    expected_order = [(i, k) for i in range(6) for k in keys]
    assert [(r['replicate'], r['case']) for r in evidence] == expected_order
    for r in evidence:
        data, answer = inputs[r['case']]
        assert r['name'] == 'zq-lines' and r['source_sha256'] == digest(data)
        assert r['expected_sha256'] == digest(answer)
        assert type(r['rc']) is int and r['rc'] in (0, -11)
        out = answer if r['rc'] == 0 else b''
        assert (r['stdout_sha256'], r['stdout_bytes']) == (digest(out), len(out))
        assert (r['stderr_sha256'], r['stderr_bytes']) == (digest(b''), 0)
        assert r['passed'] is (r['rc'] == 0)
    return all(r['passed'] for r in evidence)

def main():
    if not __debug__:
        raise RuntimeError('Use Python without -O')
    sys.path.insert(0,str(root))
    from inputs import fixtures,manifest
    assert load('inputs.json')==manifest()
    forms=load('templates.json')['specs']
    info=load('decisions.json')
    inputs=fixtures()
    rows=[json.loads(line) for line in (root/'probes.jsonl').read_bytes().splitlines()]
    assert set(inputs)==set(POSITIVE+NEGATIVE+EXTRA)
    assert set(info)==set(forms)
    assert len(rows)==len(forms)*len(inputs)
    indexed={(r['name'],r['case']):r for r in rows}
    assert len(rows)==len(indexed)
    payload=root/'output-text.json.gz'
    if payload.is_file():
        raw=json.loads(gzip.decompress(payload.read_bytes()))
        for h,t in raw.items():assert digest(t.encode())==h
        seen=set()
        omitted=set()
        for r in rows:
            for stream in ('stdout','stderr'):
                h=r[stream+'_sha256']
                if h not in raw:
                    omitted.add((r['name'],r['case'],stream))
                    continue
                b=raw[h].encode()
                assert len(b)==r[stream+'_bytes']
                assert b[:140 if stream=='stdout' else 270].decode('utf-8','replace')==r[stream+'_prefix']
                seen.add(h)
        assert omitted=={('polars',k,'stderr') for k in NEGATIVE} and seen==set(raw)
    extra_ok = replay_passed(inputs)
    for i, n in enumerate((1, 2, 8)):
        item = load('controls.json')[i]
        assert item['tool'] == 'duckdb' and item['rc'] == 0 and item['stderr'] == ''
        assert item['stdout'] == f'{n}|1.8 GiB\n' and digest(item['stdout'].encode()) == item['stdout_sha256']
        spec = forms[item['name'].removesuffix('-config')]
        assert spec['requested_threads'] == n and spec['args'][:-1] == item['args'][:-1]
        assert spec['args'][-1].split('SELECT')[0] == item['args'][-1].split('SELECT')[0].rstrip() + ' '
    eligible=[]
    for name,config in forms.items():
        section=info[name]
        assert section['tool']==config['tool']
        checks={}
        for case,(data,answer) in inputs.items():
            r=indexed[name,case]
            assert r['source_sha256']==digest(data)
            assert r['answer_sha256']==(None if answer is None else digest(answer))
            if answer is None:
                ok=type(r['rc'])==int and r['rc']>0 and r['stdout_bytes']==0 and r['stdout_sha256']==digest(b'') and r['stderr_bytes']>0
            else:
                want=expected(name,answer)
                ok=(r['rc']==0 and r['stderr_bytes']==0 and r['stderr_sha256']==digest(b'')
                    and r['stdout_bytes']==len(want) and r['stdout_sha256']==digest(want))
            checks[case]=ok
            assert ok==(r['result'] in ('byte-match','n-column-match','rejected')),(name,case)
            if ok and name in ('qsv','logq','dsq') and answer is not None:
                assert r['normalized_sha256']==digest(answer)
        assert section['cases']==checks
        gate=config['group']!='capability' and all(checks[k] for k in POSITIVE+NEGATIVE)
        if name == 'zq-lines':
            gate = gate and extra_ok
        assert section['eligible_for_string_inputs'] is gate
        if gate:eligible.append(name)
    assert {v['tool'] for v in forms.values()}=={'rjaq'}|set(load('identities.json')['tools'])
    print(len(forms),'commands,',len(rows),'observations,',len(eligible),'valid configurations for the string-only inputs')
    print(' '.join(eligible))
if __name__=='__main__':main()
