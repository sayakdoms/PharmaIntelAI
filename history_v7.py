"""Local report history. No credentials stored; SQLite is not cloud durable."""
import sqlite3,json,hashlib
from pathlib import Path

def connect(path):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(path,timeout=10)
    con.execute('CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY, digest TEXT UNIQUE, company TEXT NOT NULL, retrieved TEXT, payload TEXT NOT NULL)')
    return con

def save(path,records):
    with connect(path) as con:
        for r in records:
            payload=json.dumps(r,ensure_ascii=False,sort_keys=True)
            con.execute('INSERT OR IGNORE INTO reports(digest,company,retrieved,payload) VALUES(?,?,?,?)',(hashlib.sha256(payload.encode()).hexdigest(),r['company'],r.get('retrieved_at_utc',''),payload))

def read(path):
    with connect(path) as con:
        return [json.loads(x[0]) for x in con.execute('SELECT payload FROM reports ORDER BY retrieved,id')]
