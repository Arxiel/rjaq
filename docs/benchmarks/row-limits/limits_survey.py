"""Probe logical-row limits with synthetic CSV and TSV. No timing or tool installation."""
from pathlib import Path
from datetime import datetime,timezone
from hashlib import sha256
import argparse,json,tempfile
from tools import Locked


def controls(fmt):
    delimiter = b',' if fmt=="csv" else b'\t'
    left = b'7' + delimiter
    earlier = b'0' + delimiter + b'ok\n'
    abc = left + b'abc'
    yield "exact-eof", abc, b'7\n'
    yield "exact-lf", abc+b'\n', b'7\n'
    yield "exact-crlf", abc+b'\r\n', b'7\n'
    yield "lone-cr", abc+b'\r', None
    yield "one-over", abc+b'z\n', None
    yield "two-valid", earlier+abc+b'\n', b'0\n7\n'
    yield "second-over", earlier+abc+b'z', None
    yield "multi-byte", left+'雪\n'.encode(), b'7\n'
    yield "extra-byte", left+'雪z\n'.encode(), None
    yield "six-byte-field", left + b'abcdef\n', None
    if fmt=="csv":
        yield "quoted", left+b'"a"\r\n', b'7\n'
        yield "embedded-lf", left+b'"a\nb"\n', None
        yield "embedded-crlf", left+b'"a\r\nb"\r\n', None
        yield "escaped-quote",left+b'""""\n', None
    else:
        yield "escaped-tab",left+b'a\\t\n', b'7\n'
        yield "escaped-over",left+b'ab\\t\n',None
        yield "escaped-newline",left+b'ab\\n\n',None
        yield "quoted-text",left+b'"aa"\n',None


def commands(fmt):
    sep = ',' if fmt=="csv" else '\t'
    yield 'published','rjaq',['--from', fmt, '-c', '.[0]'], 'stdin-file', b''
    yield 'mandatory-column','jaq',['--from', fmt, '-c', '.[0]'], 'stdin-file', b''
    yield 'record','mlr',['--i'+fmt,'--implicit-csv-header','put','-q','print $1'],'stdin-file', b''
    yield 'column','qsv',['select','-n','-d',sep,'1'],'stdin-file',b''
    yield 'csv-decoder','fq',['-cr','-d','csv','-o','comma='+sep,'.[] | .[0]'],'stdin-file',b''
    yield 'native','trdsql',['-icsv','-id',sep,'-oraw','select c1 from `{input}`'],'file',b''
    yield 'ingest','sq',['sql','--no-cache','--csv','--no-header','--ingest.driver','csv',
                         '--ingest.header=false','--driver.csv.delim',sep,'select A from data'],'stdin-file',b''
    code="""import sys
sys.path.insert(0,sys.argv[1])
import polars as pl
frame=pl.scan_csv(sys.argv[2],separator=sys.argv[3],has_header=False,infer_schema=False)
for v in frame.select(pl.nth(0)).collect().to_series():
    print(v)
"""
    yield 'scan_csv','polars',['-c',code,'{polars_root}','{input}',sep],'file',b''
    for threads,name in ((1,"duckdb-single"),(2,"duckdb"),(8,"duckdb-eight")):
        for size in (5,7):
            sql = (f"SET threads={threads}; SET memory_limit='2GB'; SELECT id FROM read_csv('{{input}}', "
                   f"header=false, auto_detect=false, delim='{sep}', columns={{'id':'VARCHAR','x':'VARCHAR'}}, "
                   f"max_line_size={size})")
            yield 'line-'+str(size),name,['-batch','-noheader','-list',':memory:', '-c', sql], 'file', b''
    for size in (5,7):
        yield 'line-'+str(size),'tq',['-i',fmt,'--max-line-bytes',str(size),'-c','.id'],'stdin-file',b'id'+sep.encode()+b'x\n'
    yield 'field','jello',['-Rclr',f'import csv,io\ncsv.field_size_limit(5)\n[row[0] for row in csv.reader(io.StringIO(_), delimiter={sep!r})]'],'stdin-file',b''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('root','runner','paths','output'):
        parser.add_argument('--'+n,required=True,type=Path)
    a=parser.parse_args()
    results=[]
    plans={}
    source={}
    with tempfile.TemporaryDirectory() as tmp:
        runner=Locked(a.root,a.runner,a.paths,Path(tmp))
        for fmt in ("csv","tsv"):
            fixtures=list(controls(fmt))
            for label,tool,args,transport,header in commands(fmt):
                key='/'.join((fmt,tool,label))
                plans[key]=dict(args=args,transport=transport,header=header.decode())
                for name,raw,want in fixtures:
                    sample=fmt+'/'+name
                    source[sample]=dict(stdin=raw.decode(),five_byte_result=want.decode() if want else None)
                    log,out,err=runner.invoke(tool,args,header+raw,transport,fmt)
                    cmd=dict(program=key,sample=sample,sha256=sha256(header+raw).hexdigest(),
                             **log,output=out.decode() if out in (b'',b'7\n',b'0\n',b'0\n7\n') else None)
                    results.append(cmd)
            print(fmt,len(results),flush=True)
        runner.verify()
    record=dict(**runner.meta,commands=plans,source=source,observations=results,
                source_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    with a.output.open('xb') as file:
        file.write((json.dumps(record,separators=(',',':'),ensure_ascii=False)+'\n').encode())


if __name__=='__main__':
    main()
