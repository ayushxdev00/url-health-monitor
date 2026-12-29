"""SQLite-backed URL monitoring primitives."""
import sqlite3, time, urllib.request, urllib.error
from urllib.parse import urlparse

SCHEMA = '''CREATE TABLE IF NOT EXISTS monitors (
 id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT NOT NULL UNIQUE,
 created_at INTEGER NOT NULL, last_checked INTEGER, status TEXT NOT NULL DEFAULT 'pending',
 status_code INTEGER, latency_ms INTEGER, error TEXT
)'''

def valid_url(url):
    try:
        p = urlparse(url.strip())
        return p.scheme in ('http', 'https') and bool(p.hostname) and not any(c.isspace() for c in url)
    except Exception:
        return False

class Store:
    def __init__(self, path='monitor.db'):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute(SCHEMA); self.db.commit()
    def add(self, url):
        url = url.strip().rstrip('/')
        if not valid_url(url): raise ValueError('Enter a valid http or https URL.')
        try:
            cur = self.db.execute('INSERT INTO monitors(url,created_at) VALUES(?,?)',(url,int(time.time())))
            self.db.commit(); return self.get(cur.lastrowid)
        except sqlite3.IntegrityError: raise ValueError('This URL is already being monitored.')
    def get(self, mid):
        row = self.db.execute('SELECT * FROM monitors WHERE id=?',(mid,)).fetchone()
        return dict(row) if row else None
    def list(self): return [dict(r) for r in self.db.execute('SELECT * FROM monitors ORDER BY id DESC')]
    def delete(self, mid):
        cur=self.db.execute('DELETE FROM monitors WHERE id=?',(mid,)); self.db.commit(); return cur.rowcount > 0
    def record(self, mid, status, code, latency, error):
        self.db.execute('UPDATE monitors SET last_checked=?,status=?,status_code=?,latency_ms=?,error=? WHERE id=?',
          (int(time.time()),status,code,latency,error,mid)); self.db.commit(); return self.get(mid)
    def close(self): self.db.close()

def check_url(url, timeout=8):
    if not valid_url(url): raise ValueError('Invalid URL')
    req=urllib.request.Request(url, headers={'User-Agent':'PulseCheck/1.0'}, method='GET')
    start=time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            code=res.status
    except urllib.error.HTTPError as exc:
        code=exc.code
    except Exception as exc:
        return ('down', None, round((time.monotonic()-start)*1000), str(exc)[:240])
    latency=round((time.monotonic()-start)*1000)
    return ('up' if 200 <= code < 400 else 'down', code, latency, None if 200 <= code < 400 else f'HTTP {code}')
