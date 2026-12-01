"""Offline, conservative evidence extraction. No network calls."""
import re, math
from copy import deepcopy
from collections import defaultdict
from quantitative import extract
from quality import inspect_record
N=r'([\d,]+(?:\.\d+)?)'
def num(s): return float(s.replace(',',''))
def ratio(a,b):
    if not all(math.isfinite(x) for x in (a,b)) or b<=0: raise ValueError('invalid inputs')
    return round(100*a/b,2)
def screen(records):
    result=[inspect_record(deepcopy(r)) for r in records]
    for r in result:
        if 'Glenmark' in r['company']:
            f=r.get('fields',{}).get('regulatory_approvals',{})
            if 'August 18, 2026' in f.get('value','') and 'Inhalation Aerosol' in f.get('value',''):
                issue='Approval date and formulation may refer to different events; verify original regulatory record.'
                f.setdefault('review_flags',[]).append(issue); r.setdefault('quality_flags',[]).append('regulatory_approvals: '+issue)
    return result

def expand(records,saved=()):
    base,flags=extract(records); rows=list(saved)+base
    for r in records:
        for s in r.get('sources',[]):
            t=s.get('content',''); url=s.get('url','')
            def add(metric,value,unit,period,basis,method='reported',note='Source excerpt only; review required'):
                rows.append(dict(company=r['company'],metric=metric,value=float(value),unit=unit,period=period,basis=basis,source_id=s['id'],url=url,method=method,status='review_required',note=note))
            # Explicit annual consolidated table, preserving provider's pre-depreciation definition.
            header=re.search(r'\| Consolidated \| ((?:Mar20\d{2}\s*\|\s*)+)',t)
            if header:
                years=re.findall(r'Mar(20\d{2})',header[1]); series={}
                for label,metric in [('Revenues','revenue'),('Operating Profit (Excl OI)','operating_profit_excl_oi'),('Depreciation','depreciation'),('Consolidated Net Profit','net_profit_attributable')]:
                    m=re.search(r'\|\s*'+re.escape(label)+r'\s*\|([^\n]+)',t)
                    if not m: continue
                    vals=re.findall(r'₹\s*(-?[\d,]+(?:\.\d+)?)\s*Cr',m[1]);
                    if len(vals)!=len(years): continue
                    series[metric]=list(map(num,vals))
                    for y,v in zip(years,series[metric]): add(metric,v,'INR crore','FY'+y,'provider consolidated table')
                rev=series.get('revenue',[])
                for i,y in enumerate(years):
                    if i<len(rev)-1 and rev[i+1]>0: add('revenue_growth',ratio(rev[i]-rev[i+1],rev[i+1]),'%','FY'+y,'provider consolidated table YoY','calculated')
                    for key,metric in [('operating_profit_excl_oi','operating_margin_excl_oi'),('net_profit_attributable','net_margin_attributable')]:
                        if key in series and i<len(rev) and rev[i]>0: add(metric,ratio(series[key][i],rev[i]),'%','FY'+y,key+' / revenue (provider table)','calculated')
            # Explicit full-year narrative with identified metric, no forecasts.
            m=re.search(r'Full-year FY (20\d{2}) revenue landed at `?₹'+N+r' million`? with an operating margin of `?'+N+r'%`? and a net profit margin of `?'+N+r'%',t,re.I)
            if m:
                for key,v in [('operating_margin',m[3]),('net_margin',m[4])]: add(key,num(v),'%','FY'+m[1],'provider reported margin')
            m=re.search(r'latest consolidated financials for FY (20\d{2})-(\d{2}), the company reported a revenue of ₹'+N+r' Cr',t,re.I)
            if m: add('revenue',num(m[3]),'INR crore','FY'+m[1][:2]+m[2],'source-reported revenue')
            if 'FY 2025-26 FY 2024-25 Total Scope 1 emissions' in t:
                m=re.search(r'Total Scope 1 emissions[^\n]*?tCO2e '+N+r' '+N,t)
                if m:
                    for y,v in [('FY2026',m[1]),('FY2025',m[2])]: add('scope_1_emissions',num(v),'tCO2e',y,'reported emissions',note='Reporting boundary requires review')
            if 'FY2025-26' in t and '52.55% renewable energy in the BRSR' in t: add('renewable_energy_share',52.55,'%','FY2026','reported energy share',note='Check denominator and reporting boundary')
            m=re.search(r'FY26 \| FY25 \| Growth \(%\).*?\| Consolidated Revenue: \| ₹'+N+r' million \| ₹'+N+r' million \|',t,re.S)
            if m:
                a,b=map(num,m.groups()); add('revenue_growth',ratio(a-b,b),'%','FY2026','same-source consolidated revenue YoY','calculated')
                for label,metric,margin in [('EBITDA','ebitda','ebitda_margin'),('PAT','net_profit','net_margin')]:
                    v=re.search(r'\| '+label+r': \| ₹'+N+r' million',t)
                    if v: add(metric,num(v[1])/10,'INR crore','FY2026','provider reported FY26'); add(margin,ratio(num(v[1]),a),'%','FY2026',label+' / revenue','calculated')
            if 'September 30, 2026' in t and 'cumulative ANDA' in t:
                for pattern,metric in [(r'(\d+) cumulative ANDA filings','anda_filings'),(r'(\d+) ANDA approvals','anda_approvals'),(r'(\d+) cumulative NDA filings','nda_filings'),(r'(\d+) NDA approvals','nda_approvals')]:
                    m=re.search(pattern,t,re.I)
                    if m: add(metric,num(m[1]),'count','September 30, 2026','cumulative regulatory count')
    out={}
    for x in rows:
        key=tuple(x.get(k) for k in ('company','metric','period','unit','basis','value'))
        if key not in out: out[key]=dict(x,evidence=[])
        for e in x.get('evidence') or [{'source_id':x['source_id'],'url':x['url']}]:
            if e not in out[key]['evidence']: out[key]['evidence'].append(e)
    groups=defaultdict(set)
    for x in out.values(): groups[tuple(x[k] for k in ('company','metric','period','unit','basis'))].add(x['value'])
    for k,v in groups.items():
        if len(v)>1: flags.append(dict(company=k[0],issue=f'Competing {k[1]} {k[2]} {k[4]}: {sorted(v)}'))
    return list(out.values()),list({(f['company'],f['issue']):f for f in flags}.values())
