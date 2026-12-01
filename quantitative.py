"""Conservative offline extraction from saved evidence. No network calls."""
import re
from decimal import Decimal, InvalidOperation

NUM = r'([\d,]+(?:\.\d+)?)'

def number(s):
    return Decimal(s.replace(',', ''))

def ratio(numerator, denominator):
    n, d = Decimal(str(numerator)), Decimal(str(denominator))
    if not n.is_finite() or not d.is_finite() or d <= 0:
        raise ValueError('Invalid ratio inputs')
    return float(round(n / d * 100, 2))

def extract(records):
    rows, flags = [], []
    def add(r, metric, value, unit, period, basis, source, method, note=''):
        rows.append(dict(company=r['company'], metric=metric, value=float(value), unit=unit,
                         period=period, basis=basis, source_id=source['id'], url=source['url'],
                         method=method, status='review_required', note=note))
    for r in records:
        for s in r['sources']:
            t=s['content']; url=s['url']; low=t.lower()
            # Same-source, same-period explicit TTM income statement table.
            p=re.search(r'over the twelve months ended ([A-Za-z]+ \d{1,2}, \d{4})',t,re.I)
            if p:
                vals={}
                for key in ['Revenue','Operating Income','EBITDA','EBIT','Net Income']:
                    m=re.search(r'\|\s*'+key+r'\s*\|\s*'+NUM+r'\s*([BM])\s*\|',t,re.I)
                    if m: vals[key]=(number(m[1]),m[2].upper())
                for key,metric in [('Operating Income','operating_margin'),('EBITDA','ebitda_margin'),('EBIT','ebit_margin'),('Net Income','net_margin')]:
                    if key in vals and 'Revenue' in vals and vals[key][1]==vals['Revenue'][1]:
                        add(r,metric,ratio(vals[key][0],vals['Revenue'][0]),'%', 'TTM '+p[1],key+' / Revenue',s,'calculated','Currency not explicit; assumed common units within same table.')
            # Explicit full-year revenue in retrieved narrative (not arbitrary years).
            for m in re.finditer(r'full-year FY\s*(20\d{2}) revenue landed at\s*`?₹'+NUM+r'\s*million',t,re.I):
                add(r,'revenue',number(m[2])/10,'INR crore','FY'+m[1],'source-reported revenue',s,'reported')
            for m in re.finditer(r'consolidated revenue of ₹'+NUM+r'\s*crore',t,re.I):
                if re.search(r'FY26[^.\n]{0,100}consolidated revenue of ₹'+re.escape(m[1])+r'\s*crore',t,re.I):
                    add(r,'revenue',number(m[1]),'INR crore','FY2026','source-reported revenue',s,'reported','FY26 inferred from surrounding snippet; review linkage.')
            # Explicit FY2026 ESG observations, not targets or prior year values.
            for scope in (1,2,3):
                patterns=[rf'in FY2026, our Scope {scope} emissions stood at {NUM} tCO[₂2]e',rf'our Scope {scope} emissions for FY2026 were {NUM} tCO[₂2]e']
                for pattern in patterns:
                    m=re.search(pattern,t,re.I)
                    if m:
                        add(r,f'scope_{scope}_emissions',number(m[1]),'tCO2e','FY2026','reported emissions',s,'reported','Reporting boundary requires review.'); break
            if 'key highlights for fy2026' in low:
                m=re.search(NUM+r'% RE Share from',t,re.I)
                if m: add(r,'renewable_energy_share',number(m[1]),'%','FY2026','reported energy share',s,'reported','Check denominator and boundary.')
            m=re.search(r'as of ([A-Za-z]+ \d{1,2}, \d{4}).{0,150}?trailing price-to-earnings ratio of '+NUM,t,re.I)
            if m: add(r,'pe_ratio',number(m[2]),'x',m[1],'trailing P/E',s,'reported')
        # Explicitly retain missing/ambiguous data rather than promoting arbitrary numbers.
        for k,f in r['fields'].items():
            if not f.get('source_ids'): flags.append({'company':r['company'],'issue':'missing V1/V2 field: '+k})
    # Keep all competing observations; deduplicate identical rows from same URL.
    unique={tuple(x.items()):x for x in rows}; rows=list(unique.values())
    groups={}
    for x in rows: groups.setdefault((x['company'],x['metric'],x['period'],x['unit'],x['basis']),[]).append(x)
    for k, group in groups.items():
        values={x['value'] for x in group}
        if len(values)>1: flags.append({'company':k[0],'issue':f'Competing observations {k[1]} {k[2]}: {sorted(values)}'})
    for r in records:
        periods={x['period'] for x in rows if x['company']==r['company'] and x['metric'] in ('revenue','operating_margin','ebitda_margin')}
        if len(periods)>1: flags.append({'company':r['company'],'issue':'Mixed financial periods; do not benchmark as one snapshot.'})
    return rows, flags
