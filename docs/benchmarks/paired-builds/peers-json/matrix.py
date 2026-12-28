"""Format two validated decisions into a tab-separated 278-cell index. No commands are executed."""
import argparse, csv, json, sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--json', action='store_true')
p.add_argument('main', type=Path)
p.add_argument('supplement', type=Path)
args=p.parse_args()
base=json.loads(args.main.read_bytes())['cells']
supplement=json.loads(args.supplement.read_bytes())
commands=json.loads((Path(__file__).resolve().parent/'options-screen.json').read_bytes())['options']
if len(base)!=256 or len(supplement)!=22: raise ValueError('incomplete grid')
class Index:
    def __init__(self):
        self.rows=[]
        self.columns=None

    def writerow(self, row):
        if self.columns is None:
            self.columns=row
        else:
            self.rows.append({key:(None if value=='-' else int(value) if key=='MiB' else value)
                              for key,value in zip(self.columns,row,strict=True)})

out=Index() if args.json else csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
out.writerow('batch profile query MiB transport contract screening median_ns median_KiB exclusions'.split())
for batch,cells in [('main',base),('options',supplement)]:
    for key,d in sorted(cells.items(),key=lambda item:(item[0].split('/')[:2],item[0].endswith('64'))):
        name,query,case=key.split('/')
        transport=d.get('transport','-')
        if batch=='options':
            argv=commands[name+'/'+query][1]
            transport='file' if any('{input}' in s for s in argv) else 'stdin-file'
        out.writerow([batch,name,query,case[len(query):],transport,d['protocol'],d.get('screened','-'),
                      d.get('wall_ns','-'),d.get('peak_kib','-'),','.join(d['reason']) or '-'])
if args.json:
    json.dump(out.rows, sys.stdout, allow_nan=False, separators=(',',':'))
    print()
