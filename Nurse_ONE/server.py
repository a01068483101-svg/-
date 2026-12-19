from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import re,sys,webbrowser,zipfile,io,json, threading, socket
P=Path(__file__).resolve().parent
F=P/'database.json'; lock=threading.Lock()
if not F.exists(): F.write_text(json.dumps({'rev':0,'db':json.loads((P/'seed.json').read_text(encoding='utf-8'))},ensure_ascii=False),encoding='utf-8')
class Handler(BaseHTTPRequestHandler):
 def send(self,code,data,kind='application/json'):
  self.send_response(code); self.send_header('Content-Type',kind+'; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
 def do_GET(self):
  if self.path=='/': self.send(200,(P/'index.html').read_bytes(),'text/html')
  elif self.path=='/link': self.send(200,json.dumps(dict(url=lan)).encode())
  elif self.path=='/Nurse_ONE.zip':
   out=io.BytesIO()
   with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for f in ['index.html','server.py','seed.json','start.bat','README.txt']:z.write(P/f,'Nurse_ONE/'+f)
   self.send(200,out.getvalue(),'application/zip')
  elif self.path=='/api/data':
   with lock: self.send(200,F.read_bytes())
  else: self.send(404,b'{}')
 def do_PUT(self):
  if self.path!='/api/data': return self.send(404,b'{}')
  try:
   n=int(self.headers.get('Content-Length','0')); assert 0<n<=10000000
   x=json.loads(self.rfile.read(n)); d=x['db']; assert isinstance(d['staff'],list) and isinstance(d['records'],list)
   ids=[s['id'] for s in d['staff']]; assert len(ids)==len(set(ids)) and all(r['staff'] in ids for r in d['records'])
   if not ids or any(not re.fullmatch('[A-Za-z0-9_-]+',i['id']) for i in d['staff']+d['records']): raise ValueError()
   for r in d['records']:
    if not isinstance(r['n'],(float,int)) or not 0<=r['n']<100000: raise ValueError()
    for k in ('date','due'):
     if not re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}',r[k]):raise ValueError()
   for i in d['staff']:
    if not isinstance(i['leave'],(int,float)) or not 0<=i['leave']<100000:raise ValueError()
   with lock:
    old=json.loads(F.read_text(encoding='utf-8'))
    if x['rev']!=old['rev']: return self.send(409,b'{}')
    new=json.dumps({'rev':old['rev']+1,'db':d},ensure_ascii=False).encode(); tmp=F.with_suffix('.tmp'); tmp.write_bytes(new); tmp.replace(F); self.send(200,new)
  except (ValueError,KeyError,TypeError,AssertionError): self.send(400,b'{}')
if __name__=='__main__':
 port=3000 if '--cloud' in sys.argv else 8000
 server=ThreadingHTTPServer(('0.0.0.0',port),Handler)
 lan=''
 local='http://localhost:'+str(port)
 print('Nurse ONE:',local,flush=True)
 if port==8000:
  try:
   with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
    sock.connect(('192.0.2.1',80))
    lan='http://'+sock.getsockname()[0]+':8000'
    print('LAN:',lan,flush=True)
  except OSError:pass
 if '--open' in sys.argv:webbrowser.open(local)
 print('Demo only. Ctrl+C to stop.',flush=True)
 server.serve_forever()
