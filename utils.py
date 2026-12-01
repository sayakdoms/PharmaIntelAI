from io import BytesIO
from pathlib import Path
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from schemas import FIELDS


def read_companies(path):
    path = Path(path)
    if path.suffix.lower() == '.csv':
        df = pd.read_csv(path)
    elif path.suffix.lower() == '.xlsx':
        df = pd.read_excel(path)
    else:
        raise ValueError('Use CSV or XLSX')
    columns = {str(c).strip().lower():c for c in df.columns}
    if 'company name' not in columns:
        raise ValueError('Input needs a Company Name column')
    return list(dict.fromkeys(str(v).strip() for v in df[columns['company name']].dropna() if str(v).strip()))


def safe(value):
    if isinstance(value,str):
        value = ''.join(c for c in value if ord(c)>=32 or c in '\n\t\r')[:32767]
        if value.lstrip().startswith(('=','+','-','@')):
            return "'" + value[:32766]
    return value


def export_excel(records):
    rows, sources, audit = [], [], []
    for r in records:
        row = {'Company Name':r['company'],'Status':r['status'],'Retrieved UTC':r['retrieved_at_utc']}
        for k in FIELDS:
            f = r['fields'][k]
            row[k.replace('_',' ').title()] = f['value'] + (' | Evidence: '+', '.join(f['source_ids']) if f['source_ids'] else '')
        row['Source URLs'] = '\n'.join(s['url'] for s in r['sources'])
        rows.append(row)
        sources.extend({'Company':r['company'], **s} for s in r['sources'])
        audit.append({'Company':r['company'],'Status':r['status'],'Fields populated':r['coverage'],'Warnings':'\n'.join(r['warnings']),'Quality flags':'\n'.join(r.get('quality_flags',[]))})
    output = BytesIO()
    with pd.ExcelWriter(output,engine='openpyxl') as writer:
        for name, data in [('Intelligence',rows),('Evidence',sources),('Audit',audit)]:
            df = pd.DataFrame(data)
            df = df.apply(lambda col: col.map(safe))
            df.to_excel(writer,sheet_name=name,index=False)
            ws = writer.sheets[name]
            ws.freeze_panes = 'B2'
            ws.auto_filter.ref = ws.dimensions
            for cell in ws[1]:
                cell.font = Font(bold=True,color='FFFFFF')
                cell.fill = PatternFill('solid',fgColor='123C50')
                cell.alignment = Alignment(wrap_text=True,vertical='center')
            for col in ws.columns:
                width = min(65,max(15,max(len(str(c.value or '')) for c in col)+2))
                ws.column_dimensions[get_column_letter(col[0].column)].width = width
                for cell in col[1:]:
                    cell.alignment = Alignment(wrap_text=True,vertical='top')
    return output.getvalue()
