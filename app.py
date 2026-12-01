"""Phase 1–2 command-line entry point; Streamlit arrives in Phase 3."""
import argparse
import json
from pathlib import Path
from agent import build_agent, research_company, validate
from utils import read_companies, export_excel


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--company',action='append')
    group.add_argument('--input')
    parser.add_argument('--limit',type=int,default=3)
    args = parser.parse_args()
    if not 1 <= args.limit <= 20:
        parser.error('--limit must be between 1 and 20')
    companies = args.company or read_companies(args.input)
    companies = list(dict.fromkeys(c.strip() for c in companies if c.strip()))[:args.limit]
    if not companies:
        parser.error('No company names supplied')
    graph = build_agent()
    records = []
    out = Path('output_v2')
    out.mkdir(exist_ok=True)
    for i,c in enumerate(companies,1):
        print(f'[{i}/{len(companies)}] Researching {c}',flush=True)
        try:
            r = research_company(graph,c)
        except Exception as e:
            r = validate(c,None,[],[f'Company failed: {type(e).__name__}'])
        records.append(r)
        print(f"  {r['status']}: {r['coverage']}/9 fields; {len(r['sources'])} sources",flush=True)
        (out/'research.json').write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding='utf-8')
        (out/'pharma_intelligence_report.xlsx').write_bytes(export_excel(records))
    print('Saved JSON and Excel in output_v2/')
    return 0 if any(r['coverage'] for r in records) else 1

if __name__ == '__main__':
    raise SystemExit(main())
