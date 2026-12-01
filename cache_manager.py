import json,time,hashlib
from pathlib import Path

def cached_search(query, search):
    folder=Path('.research_cache'); folder.mkdir(exist_ok=True)
    path=folder/(hashlib.sha256(('v2-basic-4:'+query).encode()).hexdigest()+'.json')
    try:
        if time.time()-path.stat().st_mtime<86400:
            return json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError): pass
    raw=search.invoke({'query':query})
    obj=json.loads(raw) if isinstance(raw,str) else raw
    if isinstance(obj,dict) and obj.get('results'):
        path.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')
    return raw
