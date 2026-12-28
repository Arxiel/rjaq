"""Read the JSON peer observations offline and regenerate per-cell decisions."""
import argparse
from collections import Counter
from datetime import datetime
from pathlib import Path
import re
from statistics import median
import sys
import run as R

check = R.check
BASE = Path(__file__).resolve().parent
HEX = re.compile('[a-f0-9]{64}')


def fields(row, names):
    check(type(row)==dict and row.keys()==set(names.split()), 'unexpected record shape')


def natural(n):
    return type(n)==int and 0<=n<2**63


def output(row):
    fields(row,'sha256 bytes rows')
    check(natural(row['bytes']) and natural(row['rows']) and row['rows']<=row['bytes']
          and HEX.fullmatch(row['sha256']) and (row['bytes']==0)==(row['sha256']==R.EMPTY),'output record')


def reading(rec,timed):
    names='exit limit stdout stderr stderr_bytes'
    if timed:names+=' wall_ns usage'
    if rec.get('stderr_bytes'):names+=' message'
    fields(rec,names)
    check(type(rec['exit'])==int and -255<=rec['exit']<=255 and natural(rec['stderr_bytes'])
         and HEX.fullmatch(rec['stderr']) and (rec['stderr']==R.EMPTY)==(rec['stderr_bytes']==0), 'process result')
    output(rec['stdout'])
    check(rec['limit'] in (None,'memory','timeout','no RSS'),'invalid limit')
    if rec['stderr_bytes']:
        s=rec['message']
        check(isinstance(s,str) and len(s)<=156 and not re.search(r'/mnt/|/home/|/tmp/',s),'unclean diagnostic')
    if timed:
        u=rec['usage']
        check(natural(rec['wall_ns']) and rec['wall_ns']>0 and (rec['limit']=='timeout' or rec['wall_ns']<=R.WALL*10**9),'wall')
        if u is None:
            check(rec['limit'] in ('timeout','memory'),'missing readings')
        else:
            check(type(u)==list and len(u)==3 and all(natural(x) for x in u) and
                  (0<u[0]<=R.LIMIT or rec['limit'] in ('memory','no RSS')),'usage')


def verify(root,screen,timing):
    cases, _, evidence, _ = R.modules(root)
    read=evidence.read_json
    cmds=read((BASE/'commands.json').read_bytes())
    controls,shapes=R.fixture_set(cases,None)
    jobs=R.inventory(cases,cmds,controls,shapes)
    check(len(jobs)==744, 'missing reader or workload')
    pinned=root/'docs/benchmarks/stable-tools.json'
    check(R.file_sha(pinned)==cmds['stable'],'stable identity')
    tools=read(pinned.read_bytes())
    evidence.check_peers(root,tools)
    check(set(cmds['profiles'])==set(tools)|{'jonq','flatjsonl'},'reader inventory')
    helpers={k:R.file_sha(root/'scripts'/k) for k in ('stable_trials.py','stable_evidence.py','release_bench.py')}
    fixed=dict(stable=cmds['stable'],runner=R.file_sha(BASE/'run.py'),commands=R.COMMANDS,cases=R.CASES,
               job_sha256=evidence.fingerprint(jobs),seed=617,helpers={'scripts/'+k:v for k,v in helpers.items()},
               inputs=shapes,controls=controls,repetitions=5)
    check(len([x for x in jobs.values() if x['name'] in shapes])==216, 'full-size inventory')
    def rows(dirname,stage,wanted):
        manifest=read((dirname/'manifest.json').read_bytes())
        check(manifest['stage']==stage,'stage')
        check(manifest.keys()==fixed.keys()|{'stage','date','rows_sha256','cpu','host','platform','gnu_time'},'manifest fields')
        check(R.encode({k:manifest[k]for k in fixed})==R.encode(fixed),'case or script identity')
        check(natural(manifest['cpu']) and manifest['platform']=='x86_64' and HEX.fullmatch(manifest['gnu_time']),'host')
        check(datetime.fromisoformat(manifest['date']).utcoffset().total_seconds()==0,'UTC')
        data=(dirname/'rows.jsonl').read_bytes()
        check(data.endswith(b'\n') and R.sha256(data).hexdigest()==manifest['rows_sha256'],'raw digest')
        parsed=[]
        for line,(target,idx) in zip(data[:-1].split(b'\n'),wanted,strict=True):
            value=read(line)
            check(R.encode(value)==line,'canonical JSON')
            k,i,r=value
            check(type(i)==int and i==idx and k==target,'order or case substitution')
            reading(r,stage=='timing')
            parsed.append((k,i,r))
        return manifest,parsed
    first,probes=rows(screen,'screen',((k,-1) for k in sorted(jobs,key=lambda k:(jobs[k]['name']in shapes,k))))
    results={k:r for k,i,r in probes}
    eligible=R.qualified(jobs,results)
    selected={k for k,v in eligible.items() if not v}
    fixed.update(screen_sha256=first['rows_sha256'])
    second,observed=rows(timing,'timing',R.order(selected,6))
    for h in ('cpu','host','gnu_time','platform'):
        check(first[h]==second[h],'changed host')
    check(first['date']<=second['date'],'time order')
    same = {c.name.split("-")[-1]:c.args for c in cases.json_cases(None,8192)}
    summary={}
    for tool,commands in cmds['profiles'].items():
        for kind in R.KINDS:
            for width in R.WIDTHS:
                name=kind+str(width)
                key=f'{tool}/{kind}/{name}'
                if commands[kind] is None:
                    check(kind=='event','missing command')
                    summary[key]=dict(protocol='none',reason=['no-signed-event-query'])
                    continue
                entry=jobs[key]
                state=R.verdict(entry,results[key])
                if entry['argv']==same[kind]:
                    category='same-cli'
                elif state=='wrapped':category='record'
                else:category='native'
                row=summary[key]=dict(protocol=category,transport='file' if any('{input}'in v for v in entry['argv'])else 'stdin-file',
                                      screened=state,reason=['/'.join(x) for x in eligible[key]])
                if key not in selected:continue
                trials=[r for k,i,r in observed if k==key]
                for i,r in enumerate(trials):
                    now=R.verdict(entry,r)
                    if now!=state:
                        row['reason'].append(f'round-{i}/{now}')
                if row['reason']:continue
                row['wall_ns']=median(r['wall_ns'] for r in trials[1:])
                row['peak_kib']=median(r['usage'][0] for r in trials[1:])
                row['peak_range_kib']=[min(r['usage'][0] for r in trials[1:]),max(r['usage'][0] for r in trials[1:])]
    check(len(summary)==256, 'incomplete grid')
    statuses=Counter('excluded' if item['reason'] else item['protocol'] for item in summary.values())
    return dict(date=second['date'][:10],screen_sha256=first['rows_sha256'],timing_sha256=second['rows_sha256'],
                profiles=32,screened=len(probes),eligible=len(selected),observations=len(observed),status=dict(statuses),cells=summary)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',required=True,type=Path)
    p.add_argument('--screen',type=Path,default=BASE/'screen')
    p.add_argument('--timing',type=Path,default=BASE/'timing')
    args=p.parse_args()
    doc=verify(args.repo.resolve(strict=True),args.screen,args.timing)
    sys.stdout.buffer.write(R.encode(doc)+b'\n')
