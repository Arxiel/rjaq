"""Inputs and fixed byte oracles for the document reader comparison."""
from pathlib import Path
EMPTY=b''
ONE=b'{"id":7}\n'
TWO=ONE+b'{"id":8}\n'
cases={
  'plain': (b'id: 7',ONE,0),
  'explicit': (b'---\nid: 7\n...\n',ONE,0),
  'end-eof': (b'---\nid: 7\n...',ONE,0),
  'two': (b'---\nid: 7\n...\n---\nid: 8\n...\n',TWO,0),
  'adjacent': (b'id: 7\n---\nid: 8',TWO,0),
  'crlf': (b'---\r\nid: 7\r\n... # end\r\n---\r\nid: 8\r\n',TWO,0),
  'cr': (b'---\rid: 7\r...\r---\rid: 8\r',TWO,0),
  'bom': (b'\xef\xbb\xbf---\nid: 7\n\xef\xbb\xbf---\nid: 8\n',TWO,0),
  'directives': (b'%YAML 1.2\n# heading\n---\nid: 7\n...\n',ONE,0),
  'comments': (b'# first\n--- # begin\nid: 7 # value\n... # end\n# last\n',ONE,0),
  'attached': (b'---\nid: 7#x\n...\n',b'{"id":"7#x"}\n',0),
  'empty-docs': (b'---\n...\n---\n--- 7\n',b'null\nnull\n7\n',0),
  'comments-only': (b'# no value\n',EMPTY,0),
  'no-bytes': (EMPTY,EMPTY,0),
  'block': (b'---\nid: |-\n  ---\n  ...\n...\n',b'{"id":"---\\n..."}\n',0),
  'lookalike': (b'---x\n...x\n',b'"---x ...x"\n',0),
  'anchors': (b'--- [&a 1, *a]\n--- [&a 2, *a]\n',b'[1,1]\n[2,2]\n',0),
  'unknown-alias': (b'--- &a 7\n--- *a\n',b'7\n',5),
  'malformed': (b'---\nid: 7\n...\n--- [',ONE,5),
  'bad-end': (b'---\nid: 7\n... trailing\n',EMPTY,5),
  'utf8': (b'---\nid: 7\n...\n--- \xff',ONE,2)
}
held={
    'end':(b'---\nid: 7\n...\n',b'---\nid: 8\n...\n',TWO),
    'start':(b'---\nid: 7\n---\n',b'id: 8\n...\n',TWO),
    'separator':(b'---\nid: 7\n--- ',b'8\n...\n',ONE+b'8\n'),
}
sizes={'few':(128,2048),'many':(4096,2048),'wide':(1,8388608)}
def generate(key):
    n,width=sizes[key]
    data,stdout=bytearray(),bytearray()
    for i in range(n):
        head=f'---\nid: {i}\npad: '.encode()
        tail=b'\n...\n'
        data.extend(head+b'x'*(width-len(head)-len(tail))+tail)
        stdout.extend(f'{i}\n'.encode())
    assert len(data)==n*width
    return bytes(data),bytes(stdout)
if __name__=='__main__':
    import sys
    root=Path(sys.argv[1]);root.mkdir(exist_ok=False)
    for name,(data,stdout,exit_code) in cases.items():
        (root/(name+'.yaml')).write_bytes(data)
    for key in sizes:
        data,stdout=generate(key)
        (root/(key+'.yaml')).write_bytes(data)
        (root/(key+'.expected')).write_bytes(stdout)
