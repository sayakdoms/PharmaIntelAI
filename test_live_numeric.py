import unittest
from live_numeric import extract_fields, merge_fields

def record():
    return {'company':'Example Pharma','sources':[{'id':'S1','url':'https://example.org/financials'}], 'fields':{k:{'value':v,'source_ids':['S1']} for k,v in {
      'revenue':'Consolidated full-year 2025 revenue was $62.58B USD (or $62.6B) [S1]. Consolidated quarterly revenue was $17.56B USD for Q4 2025 and $14.45B USD for Q1 2026 [S1].',
      'operating_margin':'-9.36% for Q4 2025 and 21.94% for Q1 2026; full-year 2025 operating margin was 12.0% [S1]',
      'pe_ratio':'18.54 trailing P/E for period ending December 2025 [S1]; 41.4x trailing P/E as of November 6, 2026 [S1]; 17.7x forward P/E as of November 6, 2026 [S1].'}.items()}}
class NumericTests(unittest.TestCase):
    def test_periods_and_units(self):
        rows=extract_fields(record()); self.assertEqual(len(rows),9)
        self.assertEqual({r['value'] for r in rows if r['metric']=='revenue'},{62.58,17.56,14.45})
        self.assertTrue(all(r['unit']=='USD billion' for r in rows if r['metric']=='revenue'))
        self.assertIn(-9.36,[r['value'] for r in rows]); self.assertTrue(all(r['status']=='review_required' for r in rows))
        self.assertEqual(len({r['basis'] for r in rows if r['metric']=='pe_ratio'}),2)
    def test_missing_evidence(self):
        r=record(); r['sources']=[]; self.assertEqual(extract_fields(r),[])
    def test_forecast(self):
        r=record(); r['fields']['revenue']['value']='Forecast full-year 2025 revenue was $62.58B USD [S1]'; self.assertFalse(any(x['metric']=='revenue' for x in extract_fields(r)))
    def test_merge(self):
        r=record(); row=extract_fields(r)[0]; self.assertEqual(len(merge_fields(r,[row])),9)
