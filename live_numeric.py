"""Conservative structured-field fallback; no currency conversion or network access."""
import re

NUM = r'-?\d[\d,]*(?:\.\d+)?'
PER = r'(?:Q[1-4]\s+20\d{2}|(?:full-year\s+|FY\s*)20\d{2})'

def extract_fields(record):
    rows=[]
    sources={s['id']:s for s in record.get('sources',[])}
    def add(field, value, unit, period, basis, clause):
        f=record['fields'][field]
        ids=[i for i in re.findall(r'S\d+', ' '.join(re.findall(r'\[[^\]]+\]',clause))) if i in f.get('source_ids',[]) and i in sources]
        if not ids: return
        evidence=[{'source_id':i,'url':sources[i]['url']} for i in dict.fromkeys(ids)]
        period=re.sub(r'(?i)^(?:full-year\s+|FY\s*)','FY',period)
        rows.append(dict(company=record['company'],metric=field,value=float(value.replace(',','')),unit=unit,period=period,basis=basis,source_id=ids[0],url=sources[ids[0]]['url'],method='reported',status='review_required',note='Structured AI field; cited clause may contain multiple claims. Verify original source.',evidence=evidence))
    for field in ('revenue','operating_margin','pe_ratio'):
        text=record.get('fields',{}).get(field,{}).get('value','')
        # Split only after citation groups or semicolons, never decimal points.
        for clause in re.split(r'(?<=\])\s*\.\s*|;\s*',text):
            if re.search(r'\b(target|forecast|projected|expected|estimate[ds]?)\b',clause,re.I) and field!='pe_ratio': continue
            if field=='revenue':
                # Explicit USD scale and period, annual or quarterly. Skip alternative rounded figures.
                p=re.search(r'('+PER+r')\s+revenue\s+was\s+\$(' + NUM + r')\s*(B|M|billion|million)\s*USD\b',clause,re.I)
                if p: add(field,p[2], 'USD billion' if p[3].lower() in ('b','billion') else 'USD million',p[1],'structured field: consolidated revenue' if 'consolidated' in clause.lower() else 'structured field: reported revenue',clause)
                for m in re.finditer(r'\$(' + NUM + r')\s*(B|M|billion|million)\s*USD\s+for\s+('+PER+r')',clause,re.I):
                    add(field,m[1],'USD billion' if m[2].lower() in ('b','billion') else 'USD million',m[3],'structured field: consolidated revenue' if 'consolidated' in clause.lower() else 'structured field: reported revenue',clause)
            elif field=='operating_margin':
                # Citation at end of field can cover preceding semicolon clause; retain field-level ambiguity.
                cited=clause if '[' in clause else clause+' '+ ' '.join(re.findall(r'\[[^\]]+\]',text))
                for m in re.finditer(r'('+NUM+r')%\s+for\s+('+PER+r')',clause,re.I): add(field,m[1],'%',m[2],'structured field: operating margin',cited)
                for m in re.finditer(r'('+PER+r')\s+operating margin\s+was\s+('+NUM+r')%',clause,re.I): add(field,m[2],'%',m[1],'structured field: operating margin',cited)
            else:
                for m in re.finditer(r'('+NUM+r')\s*x?\s*(trailing|forward)\s+P/E\s+(?:as of|for period ending)\s+([A-Za-z]+\s+(?:\d{1,2},\s*)?20\d{2})',clause,re.I): add(field,m[1],'x',m[3],'structured field: '+m[2].lower()+' P/E',clause)

    # Additional explicit financial formats.
    for field in ('revenue', 'operating_margin', 'pe_ratio'):
        text = record.get('fields', {}).get(field, {}).get('value', '')
        for clause in re.split(r'(?<=\])\s*\.\s*|;\s*', text):
            if re.search(r'\b(target|forecast|projected|expected|estimate[ds]?)\b', clause, re.I) and field != 'pe_ratio':
                continue

            if field == 'revenue':
                pattern = r'\$?(' + NUM + r')\s*(billion|million|B|M)\s*USD\s*\(\s*(' + PER + r')\s*(?:consolidated\s+basis)?\s*\)'
                for m in re.finditer(pattern, clause, re.I):
                    unit = 'USD billion' if m[2].lower() in ('b', 'billion') else 'USD million'
                    basis = 'structured field: consolidated revenue' if 'consolidated' in m[0].lower() else 'structured field: reported revenue'
                    add(field, m[1], unit, m[3], basis, clause)

            elif field == 'operating_margin':
                pattern = r'(' + NUM + r')\s*%\s*\(\s*(' + PER + r')\s*\)'
                for m in re.finditer(pattern, clause, re.I):
                    add(field, m[1], '%', m[2], 'structured field: operating margin', clause)

            elif field == 'pe_ratio':
                date = r'([A-Za-z]+\s+(?:\d{1,2},\s*)?20\d{2})'
                pattern = r'(' + NUM + r')\s*x?\s*(trailing|forward)\s+basis\s+as of\s+(?:period ended\s+)?' + date
                for m in re.finditer(pattern, clause, re.I):
                    add(field, m[1], 'x', m[3], 'structured field: ' + m[2].lower() + ' P/E', clause)

                pattern = r'(trailing|forward)\s+P/E\s+is\s+(' + NUM + r')\s*x?\s+as of\s+' + date
                for m in re.finditer(pattern, clause, re.I):
                    add(field, m[2], 'x', m[3], 'structured field: ' + m[1].lower() + ' P/E', clause)

    unique = {}
    for row in rows:
        key = (row['metric'], row['value'], row['unit'], row['period'], row['basis'])
        unique.setdefault(key, row)
    rows = list(unique.values())
    return rows

def merge_fields(record, rows):
    # Existing parser wins for identical metric, unit, period, value and basis; preserve alternatives.
    seen={(r['metric'],r['unit'],r['period'],r['value']) for r in rows if r['metric']!='pe_ratio'}
    return list(rows)+[r for r in extract_fields(record) if (r['metric'],r['unit'],r['period'],r['value']) not in seen]
