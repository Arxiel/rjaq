"""One-core JSON reference probes for #276. Never invokes either rjaq build."""
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
import ctypes, errno, socket
import argparse, hashlib, json, os, platform, random, re, shutil, signal, sys
import tempfile, subprocess, time

HERE = Path(__file__).resolve().parent
COMMANDS = 'dc170195fe1210204b7e06c6ff3e93758001efc8b9a9a65d93066676dab68c3c'
CASES = '315fe8062066bb82481423d0a46bcc9b325903820a134be1ea417dfb07c36aaa'
LIMIT = (4 << 20)
SEED = 617
WALL = 120
KINDS = ('default', 'event', 'value', 'full')
WIDTHS = (8, 64)
EMPTY = sha256(b'').hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def encode(o):
    return json.dumps(o, sort_keys=True, allow_nan=False, separators=(',', ':')).encode('ascii')


def file_sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


# Block external sockets and connections but permit local socketpair writes.
# asyncio needs its private self-pipe to signal completion.
def isolate():
    # Apply only to this process and its children. Do not export any caller credentials.
    syslib = Path("/lib64/libseccomp.so.2")
    lib = ctypes.CDLL(str(syslib) if syslib.is_file() else "libseccomp.so.2")
    c = ctypes
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_load.argtypes = lib.seccomp_release.argtypes = [c.c_void_p]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint]
    ctx = lib.seccomp_init(0x7FFF0000)
    check(ctx, "libseccomp initialization failed")
    try:
        for name in (b"socket", b"connect", b"sendmsg", b"sendmmsg", b"io_uring_setup"):
            n = lib.seccomp_syscall_resolve_name(name)
            check(n >= 0 and not lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, n, 0), "network filter")
        check(lib.seccomp_load(ctx) == 0, "network filter not applied")
    finally:
        lib.seccomp_release(ctx)


    for family in (socket.AF_INET,socket.AF_INET6):
        try:
            socket.socket(family,socket.SOCK_STREAM).close()
        except PermissionError:
            continue
        raise ValueError("network restriction inactive")


def modules(root):
    check(file_sha(HERE / 'commands.json') == COMMANDS, 'command digest')
    check(file_sha(root/'scripts/paired_cases.py') == CASES, 'paired case digest')
    sys.path[:0] = [str(root/'scripts')]
    import paired_cases, stable_trials, stable_evidence, release_bench
    return paired_cases, stable_trials, stable_evidence, release_bench


def runtime(root, paths, work, script):
    cases, trials, evidence, bounds = modules(root)
    isolate()
    cmds = evidence.read_json((HERE/'commands.json').read_bytes())
    pinned = root/'docs/benchmarks/stable-tools.json'
    check(file_sha(pinned) == cmds['stable'], 'peer inventory')
    tools = evidence.read_json(pinned.read_bytes())
    evidence.check_peers(root, tools)
    runtime = evidence.read_json(paths.read_bytes())
    extra = Path(runtime.pop('extra')).resolve(strict=True)
    runtime = {k: {f: Path(s).resolve(strict=True) for f,s in v.items()} for k,v in runtime.items()}
    ex = cmds['extra']
    def verify():
        evidence.check_programs(tools, runtime)
        for key, item in [('jonq','launcher_sha256'),('flatjsonl','binary_sha256'),('jq','sha256')]:
            check(file_sha(extra/'bin'/key) == ex[key][item], 'extra runtime identity')
        check(file_sha(Path('/usr/bin/python3.11')) == ex['python']['sha256'], 'Python identity')
        site = {str(p.relative_to(extra)):file_sha(p) for p in (extra/'site').rglob('*') if p.is_file()}
        check(sha256(encode(site)).hexdigest() == ex['site_sha256'], 'wheel tree identity')
        check(file_sha(Path(__file__)) == script, 'sampler changed')
    verify()
    prefixes = {k: trials.prefix(k,t,runtime[k],work) for k,t in tools.items()}
    prefixes.update({k:[str(extra/'bin'/k)] for k in ('jonq','flatjsonl')})
    check(set(prefixes)==set(cmds['profiles']), 'program list')
    return cmds, prefixes, trials.polars_root(runtime['polars'],work), verify


def fixture_set(cases, work):
    controls, shapes = {}, {}
    def fixture(key, data, wanted, status='ok', flags=None):
        src = cases.source(work, key, [data])
        controls[key] = dict(source=src, expected=cases.fingerprint([wanted]), status=status, flags=flags)
    tiny = next(cases.cases(False, work))
    controls['missing'] = dict(source=tiny.source, expected=tiny.expected, status='ok', flags=None)
    for x in cases.json_cases(work, 8192):
        controls[x.name.split('-')[-1]] = dict(source=x.source, expected=x.expected, status='ok', flags=None)
    fixture('typed', b'{"messages":[{"usage":{"total_tokens":"false"}}]}\n{"messages":[{"usage":{"total_tokens":null}}]}\n{"messages":[{"usage":{"total_tokens":false}}]}\n', b'"false"\n0\n0\n')
    fixture('escaped', b'{"messages":[{"usage":{"total\\u005ftokens":314}}]}\n', b'314\n')
    fixture('zero', b'{"messages":[{"usage":{"total_tokens":0}}]}\n', b'0\n')
    fixture('absent', b'{"messages":[]}\n', b'0\n')
    fixture('escaped-value', b'{"messages":[{"usage":{"total_tokens":314},"content":"line\\n\\"x\\t"}]}\n', b'"line\\n\\"x\\t"\n')
    fixture('tail', b'{"messages":[{"usage":{"total_tokens":314},"content":"x",}]}\n', b'', 'reject')
    fixture('skipped-invalid', b'{"messages":[{"usage":{"total_tokens":314},"content":"x","tail":[1,]}]}\n', b'', 'reject')
    fixture('shape', b'{"a":[0,{}],"a":2}\n', b'[["a",0],0]\n[["a",1],{}]\n[["a",1]]\n[["a"],2]\n[["a"]]\n', flags=['--stream','-c','.'])
    fixture('malformed',b'{"a":[1,]}\n',b'[["a",0],1]\n','prefix',['--stream','-c','.'])
    fixture('signed',b'{"messages":[{"usage":{"total_tokens":314},"nested":[{"total_tokens":2}],"total_tokens":3}],"meta":{"total_tokens":99}}\n',b'314\n2\n3\n')
    for w in WIDTHS:
        for x in cases.json_cases(work,w<<20):
            shapes[x.name.split('-')[-1]+str(w)] = dict(source=x.source,expected=x.expected,status='ok',flags=None)
    return controls,shapes


def selected(kind):
    return dict(default=['default','missing','typed','escaped','tail','zero','absent','skipped-invalid'],
                event=['event','shape','malformed','signed'],value=['value','escaped-value','tail','skipped-invalid'],
                full=['full','tail','skipped-invalid'])[kind]


def wrappers(cases, profile, kind, name, spec):
    # A typed output field is an explicit separate contract. Never parse the program's output to build an oracle.
    if spec['status']!='ok' or kind not in ('default','value'):
        return None
    if profile not in ('qsv','logq','jonq') or (profile=='jonq' and kind!='value'):
        return None
    if kind=='value':
        if name=='escaped-value':
            values=(b'"line\\n\\"x\\t"',)
        else:
            n=8192 if name=='value' else int(name[5:]) << 20
            values=(b'"',*cases.payload(n),b'"')
        field = b'content' if profile=='jonq' else b't'
        chunks=[b'{"'+field+b'":', *values, b'}']
    else:
        tokens={'missing':[b'0',b'0'],'typed':[b'"false"',b'0',b'0'],'zero':[b'0'],'absent':[b'0']}.get(name,[b'314'])
        chunks=[(b',' if profile=='logq' else b'\n').join(b'{"t":'+x+b'}' for x in tokens)]
    return cases.fingerprint([b'[',*chunks,b']\n'] if profile=='logq' else [*chunks,b'\n'])


def inventory(cases, cmds, controls, shapes):
    result={}
    for tool, commands in cmds['profiles'].items():
        for kind in KINDS:
            argv = commands[kind]
            if argv is None:
                continue
            for name in selected(kind) + [kind+str(w) for w in WIDTHS]:
                spec = controls[name] if name in controls else shapes[name]
                actual = argv if not spec['flags'] else (argv[:2] if tool=='tq-raised' else []) + spec['flags']
                result[f'{tool}/{kind}/{name}'] = dict(profile=tool,kind=kind,name=name,argv=actual,
                    source=spec['source'],expected=spec['expected'],status=spec['status'],
                    wrapped=wrappers(cases,tool,kind,name,spec))
    return result


def reason(data, folder):
    # Only a short, scrubbed diagnostic line. Preserve a count and the original digest independently.
    text=data.decode('utf-8','replace').replace(str(folder),'{work}').strip()
    text=next((s for s in text.splitlines() if s.strip()),'')
    text=re.sub(r'\x1b\[[\d;]*m','',text)
    text=re.sub(r'(?<!\w)/(?:[^\s:])+','{path}',text)
    text=re.sub(r'x{12,}','[payload]',text)
    text=re.sub(r'0x[0-9a-f]+','[address]',text)
    if any(t in text for t in ('/mnt/', '/home/', '/tmp/', '{"messages"')): return 'redacted diagnostic'
    return text[:156]


def execute(job, env, cpu, src, command, folder, index, bounds, cases):
    filename=folder/'input.jsonl'
    os.link(src,filename)
    st=src.stat()
    for var in ('TMP','TEMP','SQLITE_TMPDIR','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_RUNTIME_DIR','XDG_STATE_HOME'):
        env[var]=str(folder)
    argv=['/usr/bin/prlimit','--core=0','--as=25769803776','--fsize=1073741824','--']
    output, err, rss=(folder/f for f in ('out','err','rss'))
    timed=index>=0
    if timed:
        argv+=['/usr/bin/time','-q','-f','%M %I %O','-o',rss,'--']
    as_file=any('{input}' in v for v in job['argv'])
    elapsed=usage=limit=None
    check(os.sched_getaffinity(0)=={cpu},'CPU affinity changed')
    with src.open('rb') as source, output.open('xb') as out, err.open('xb') as error:
        t0=time.perf_counter_ns()
        with subprocess.Popen(argv+command,stdin=subprocess.DEVNULL if as_file else source,stdout=out,
                              stderr=error,env=env,cwd=folder,start_new_session=True) as proc:
            try:
                if timed:
                    bounds.wait_bounded(proc,WALL)
                else:
                    # No clocks recorded during qualification. Bound the reader itself.
                    while proc.poll() is None:
                        try:
                            resident=int(Path(f'/proc/{proc.pid}/statm').read_text().split()[1])
                            if resident*os.sysconf('SC_PAGE_SIZE')>LIMIT*1024:
                                raise ValueError('RSS limit')
                        except (FileNotFoundError, ProcessLookupError, IndexError):
                            pass
                        if time.perf_counter_ns()-t0>WALL*10**9: raise ValueError('timeout')
                        try:proc.wait(.05)
                        except subprocess.TimeoutExpired:pass
            except BaseException as e:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGKILL)
                    proc.wait()
                if not isinstance(e,ValueError): raise
                limit='memory' if 'RSS' in str(e) else 'timeout'
            if timed:
                elapsed=time.perf_counter_ns()-t0
                if not limit and elapsed>WALL*10**9:limit='timeout'
    if timed and not limit:
        text=rss.read_text()
        check(re.fullmatch(r'[0-9]+ [0-9]+ [0-9]+\n',text),'bad GNU time record')
        usage=list(map(int,text.split()))
        if usage[0]>LIMIT: limit='memory'
        if not usage[0]:limit='no RSS'
    check(src.samefile(filename) and st.st_size==src.stat().st_size and st.st_mtime_ns==src.stat().st_mtime_ns,
          'input modified during trial')
    with output.open('rb') as f:
        result=cases.fingerprint(iter(lambda:f.read(65536),b''))
    size=err.stat().st_size
    entry=dict(exit=proc.returncode,stdout=result,stderr_bytes=size,stderr=file_sha(err),limit=limit)
    if size:
        with err.open('rb') as f:entry['message']=reason(f.read(512),folder)
    if timed:entry.update(wall_ns=elapsed,usage=usage)
    return entry


def verdict(job,row):
    exp=job['expected']; out=row['stdout']; status=job['status']
    if row['limit']: return row['limit']
    if status in ('reject','prefix'):
        valid=(0<row['exit']<126 if status=='reject' else row['exit']==5)
        if valid and row['stderr_bytes'] and out==exp:return 'pass'
        return 'accepted-invalid' if row['exit']==0 else 'wrong-error'
    if row['exit']: return 'exit'
    if row['stderr_bytes']:return 'stderr'
    if out==exp:return 'pass'
    return 'wrapped' if out==job['wrapped'] else 'different'


def qualified(jobs, results):
    eligible={}
    for key,job in jobs.items():
        kind,tool,name=job['kind'],job['profile'],job['name']
        if name not in {kind+str(w) for w in WIDTHS}:continue
        issues=[]
        for probe in [*selected(kind),name]:
            identifier=f'{tool}/{kind}/{probe}'
            row=results[identifier]
            status=verdict(jobs[identifier],row)
            if status not in ('pass','wrapped'):issues.append([probe,status])
        eligible[key]=issues
    return eligible


def order(keys, count):
    generator=random.Random(SEED)
    for i in range(count):
        group=sorted(keys)
        generator.shuffle(group)
        for key in group:
            yield key,i


def run(args):
    root=args.repo.resolve(strict=True)
    cpu,=os.sched_getaffinity(0)
    script=file_sha(Path(__file__))
    cases,trials,evidence,bounds=modules(root)
    args.out.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        cmds,prefixes,polars,verify=runtime(root,args.paths,work,script)
        controls,shapes=fixture_set(cases,work)
        jobs=inventory(cases,cmds,controls,shapes)
        mode=args.stage
        host=next(line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if 'model name' in line)
        manifest=dict(date=datetime.now(timezone.utc).isoformat(),cpu=cpu,host=host,platform=platform.machine(),
                      stage=mode,stable=cmds['stable'],runner=script,commands=COMMANDS,cases=CASES,
                      job_sha256=sha256(encode(jobs)).hexdigest(),seed=SEED,helpers={name:file_sha(root/name) for name in
                      ('scripts/stable_trials.py','scripts/stable_evidence.py','scripts/release_bench.py')},
                      inputs=shapes,controls=controls,gnu_time=file_sha(Path('/usr/bin/time')),repetitions=5)
        def digest_sources():
            for data in list(controls.values())+list(shapes.values()):
                check(file_sha(work/data['source']['key'])==data['source']['sha256'],'fixture hash')
        digest_sources()
        if mode=='screen':
            keys=sorted(jobs,key=lambda k:(jobs[k]['name'] in shapes,k))
            events=((k,-1) for k in keys)
        else:
            previous=evidence.read_json((args.screen/'manifest.json').read_bytes())
            for name,val in manifest.items():
                if name not in ('date','stage'):check(previous[name]==val,'screen changed '+name)
            assessments=(args.screen/'rows.jsonl').read_bytes()
            check(sha256(assessments).hexdigest()==previous['rows_sha256'],'screen results changed')
            manifest['screen_sha256']=previous['rows_sha256']
            data={k:r for k,i,r in map(evidence.read_json,assessments.splitlines()) if i==-1}
            check(data.keys()==jobs.keys() and len(data)==len(assessments.splitlines()),'screen incomplete')
            keys=[k for k,v in qualified(jobs,data).items() if not v]
            events=order(keys,6)
        print(mode,len(keys),'program/input pairs',flush=True)
        with (args.out/'rows.jsonl').open('xb') as log:
            for j,(key,i) in enumerate(events):
                job=jobs[key]
                command=prefixes[job['profile']]+[v.replace('{input}','input.jsonl').replace('{polars_root}',str(polars)) for v in job['argv']]
                if j%25==0:print(j,key,i,flush=True)
                check(shutil.disk_usage(work).free>6*(1<<30),'insufficient scratch storage')
                with tempfile.TemporaryDirectory(dir=work) as wd:
                    folder=Path(wd)
                    row=execute(job,trials.environment(folder),cpu,work/job['source']['key'],command,folder,i,bounds,cases)
                log.write(encode([key,i,row])+b'\n')
                log.flush()
        verify()
        digest_sources()
        manifest['rows_sha256']=file_sha(args.out/'rows.jsonl')
        (args.out/'manifest.json').write_bytes(encode(manifest)+b'\n')
    print('complete',mode,manifest['rows_sha256'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--paths',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--stage',choices=('screen','timing'),required=True)
    p.add_argument('--screen',type=Path)
    run(p.parse_args())
