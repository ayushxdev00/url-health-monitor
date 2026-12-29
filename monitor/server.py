import json, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from .core import Store, check_url

ROOT=Path(__file__).resolve().parents[1]
DB=os.environ.get('DATABASE_PATH', str(ROOT/'data'/'monitor.sqlite3'))
Path(DB).parent.mkdir(parents=True,exist_ok=True)
store=Store(DB)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'static'),**kw)
    def send_json(self, code, data):
        raw=json.dumps(data).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def body(self):
        n=int(self.headers.get('Content-Length','0'))
        if n>4096: raise ValueError('Request body too large')
        return json.loads(self.rfile.read(n) or b'{}')
    def do_GET(self):
        if self.path=='/api/monitors': return self.send_json(200,store.list())
        if self.path=='/api/health': return self.send_json(200,{'ok':True})
        return super().do_GET()
    def do_POST(self):
        try:
            data=self.body()
            if self.path=='/api/monitors':
                item=store.add(str(data.get('url',''))); return self.send_json(201,item)
            if self.path.startswith('/api/monitors/') and self.path.endswith('/check'):
                mid=int(self.path.split('/')[3]); item=store.get(mid)
                if not item: return self.send_json(404,{'error':'Monitor not found'})
                result=check_url(item['url']); return self.send_json(200,store.record(mid,*result))
            return self.send_json(404,{'error':'Not found'})
        except ValueError as e: return self.send_json(400,{'error':str(e)})
        except Exception: return self.send_json(500,{'error':'Internal server error'})
    def do_DELETE(self):
        try: mid=int(self.path.split('/')[3])
        except Exception: return self.send_json(400,{'error':'Invalid monitor id'})
        return self.send_json(200,{'deleted':True}) if store.delete(mid) else self.send_json(404,{'error':'Monitor not found'})
    def log_message(self,*args): pass

def main():
    port=int(os.environ.get('PORT','8000')); print(f'PulseCheck running at http://localhost:{port}')
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
if __name__=='__main__': main()
