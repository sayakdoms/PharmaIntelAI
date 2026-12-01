"""Conservative evidence screening; not independent fact verification."""
import re
from urllib.parse import urlsplit
from hashlib import sha256

OFFICIAL = {'glenmarkpharma.com','sunpharma.com','cipla.com','drreddys.com','lupin.com','pfizer.com','nseindia.com','bseindia.com','fda.gov','ema.europa.eu','cdsco.gov.in','sec.gov'}
LOW = {'facebook.com','grokipedia.com','wikipedia.org','reddit.com'}

def tier(url):
    host = (urlsplit(url).hostname or '').lower()
    match = lambda domains: any(host == d or host.endswith('.'+d) for d in domains)
    return 'primary_candidate' if match(OFFICIAL) else 'low_priority' if match(LOW) else 'secondary_or_unclassified'

def inspect_record(record):
    sources = record['sources']; seen = {}; flags=[]
    for s in sources:
        s['tier'] = tier(s['url'])
        h=sha256(' '.join(s['content'].lower().split()).encode()).hexdigest()
        s['duplicate_of'] = seen.get(h,'') if s['content'].strip() else ''
        if s['content'].strip(): seen.setdefault(h,s['id'])
    lookup={s['id']:s for s in sources}
    for name, f in record['fields'].items():
        ids=f['source_ids']; v=f['value']; issues=[]
        if not ids: issues.append('missing')
        if ids and not any(lookup.get(i,{}).get('tier')=='primary_candidate' for i in ids): issues.append('no primary candidate cited')
        if any(lookup.get(i,{}).get('tier')=='low_priority' for i in ids): issues.append('low priority source cited')
        if name=='operating_margin' and 'ebitda' in v.lower(): issues.append('EBITDA mixed with operating margin; exclude from benchmarking')
        if name=='pe_ratio' and ids and not re.search(r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}|\d{4}-\d{2}-\d{2}',v,re.I): issues.append('precise valuation date not established')
        if name=='operating_margin' and ids:
            candidates=[]
            for s in sources:
                for m in re.finditer(r'operating margin(?:\s+of|\s+at|\s*[:=])?\s*`?\s*(\d+(?:\.\d+)?)\s*%',s['content'],re.I): candidates.append((float(m.group(1)),s['id']))
            if len({v for v,i in candidates})>1: issues.append('multiple margin observations in evidence; periods/definitions require reconciliation: '+str(candidates))
        f['review_flags']=issues
        flags.extend(name+': '+i for i in issues)
    record['quality_flags']=flags
    return record

def operating_margin(profit, revenue, profit_period, revenue_period, profit_basis, revenue_basis):
    import math
    if not profit_period or profit_period!=revenue_period or not profit_basis or profit_basis!=revenue_basis: raise ValueError('Mismatched period or basis')
    if not math.isfinite(profit) or not math.isfinite(revenue) or revenue<=0: raise ValueError('Invalid inputs')
    return 100*profit/revenue
