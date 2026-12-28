"""Resolve the pre-checked stable tool inventory in an isolated offline process."""
from pathlib import Path
import sys,json,os,tempfile
from datetime import datetime,timezone


def read(path):
    return json.loads(path.read_bytes())


class Locked:
    def __init__(self,root,reader,index,work):
        sys.path.insert(0,str(reader))
        from measure import run,isolate,hashfile
        from plan import policy
        sys.path.insert(0,str(root/'scripts'))
        from stable_trials import prefix,polars_root,check_version
        from stable_evidence import check_inventory,check_programs
        from release_bench import wait_bounded
        self.work=work
        self.run=run
        self.wait=wait_bounded
        self.check=check_programs
        self.sha=hashfile
        ids=read(reader/'survey/identities.json')
        registry=root/'docs/benchmarks/stable-tools.json'
        assert hashfile(registry)==ids['stable_inventory']
        self.tools=dict(read(registry),rjaq=ids['rjaq']['rjaq'])
        self.meta=dict(checked_utc=datetime.now(timezone.utc).date().isoformat(),
                       rjaq=ids['rjaq'],stable_inventory=ids['stable_inventory'])
        check_inventory(root,dict(ids['rjaq'],date=self.meta['checked_utc'],formula_sha256=ids['formula_sha256']),self.tools)
        self.paths={k:{n:Path(p).resolve(strict=True) for n,p in g.items()} for k,g in read(index).items()}
        for n in ('duckdb-single','duckdb-eight','tq-raised'):
            self.paths[n]=self.paths[n.split('-')[0]]
        self.verify()
        self.cpu=sorted(os.sched_getaffinity(0))
        self.env=policy(len(self.cpu),False,read(reader/'survey/templates.json'))['env']
        self.meta.update(cpus=self.cpu,environment=self.env)
        isolate()
        check_version(self.paths['rjaq']['program'],self.tools['rjaq']['version'],self.work)
        self.prefix={k:prefix(k,t,self.paths[k],work) for k,t in self.tools.items()}
        self.wheels=polars_root(self.paths["polars"],work)

    def verify(self):
        self.check(self.tools,self.paths)

    def invoke(self,name,args,data=b'',transport='stdin-file',fmt='csv'):
        with tempfile.TemporaryDirectory(dir=self.work) as wd:
            job=dict(transport=transport,input_sha256=__import__('hashlib').sha256(data).hexdigest(),budget=False)
            source='data.'+fmt
            (Path(wd)/source).symlink_to('status.jsonl')
            argv=self.prefix[name]+[x.replace('{input}',source).replace('{polars_root}',str(self.wheels)) for x in args]
            r=self.run(job,argv,data,Path(wd),dict(self.env),False,self.wait)
            text=[(Path(wd)/key).read_bytes() for key in ['stdout','stderr']]
            return {k:v for k,v in r.items() if k not in ('event','wall_ns','rss_kib')},*text
