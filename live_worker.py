"""One research request per isolated process. Credentials arrive via stdin only."""
import json
import sys
import urllib.request
import contextlib
import io

class TavilyClient:
    def __init__(self, key):
        self.key = key
    def invoke(self, args):
        body = json.dumps({'query': args['query'][:400], 'max_results': 4,
                           'search_depth': 'basic', 'include_answer': False,
                           'include_raw_content': False}).encode()
        req = urllib.request.Request('https://api.tavily.com/search', data=body,
              headers={'Authorization': 'Bearer '+self.key, 'Content-Type':'application/json'})
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.loads(response.read(2_000_000))

def redact(obj, secrets):
    if isinstance(obj, str):
        for key in secrets:
            if key: obj = obj.replace(key, '[REDACTED]')
        return obj
    if isinstance(obj, list): return [redact(v, secrets) for v in obj]
    if isinstance(obj, dict): return {k: redact(v, secrets) for k,v in obj.items()}
    return obj

def run(payload):
    from langchain_google_genai import ChatGoogleGenerativeAI
    from agent import build_agent, research_company
    from quantitative_v8 import expand
    from live_numeric import merge_fields
    google, tavily = payload['google'], payload['tavily']
    model = ChatGoogleGenerativeAI(model=payload['model'], google_api_key=google,
              vertexai=False, temperature=0, max_retries=0, timeout=30, max_output_tokens=4096)
    graph = build_agent(model=model, search=TavilyClient(tavily), use_cache=False, attempts=1, verbose=False)
    record = research_company(graph, payload['company'])
    try:
        rows, flags = expand([record])
    except Exception:
        rows, flags = [], [{'issue':'Numerical extraction failed; structured report retained.'}]
    try:
        rows = merge_fields(record, rows)
    except Exception:
        flags.append({'issue':'Structured-field fallback failed; original observations retained.'})
    for source in record['sources']:
        source.pop('content', None)
    return redact({'record':record,'observations':rows,'flags':flags}, [google,tavily])

if __name__ == '__main__':
    try:
        payload = json.load(sys.stdin)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result = run(payload)
        print(json.dumps({'ok':True,'result':result},ensure_ascii=True))
    except Exception:
        print(json.dumps({'ok':False,'error':'Research could not start or complete. Check API keys, model access and quota.'}))
