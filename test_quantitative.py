import unittest
from quantitative import ratio, extract
class Tests(unittest.TestCase):
    def test_ratios(self):
        self.assertEqual(ratio('142.78','613.12'),23.29)
        self.assertEqual(ratio('153.21','613.12'),24.99)
    def test_zero(self):
        with self.assertRaises(ValueError): ratio(1,0)
    def test_missing(self):
        self.assertEqual(extract([{'company':'X','sources':[],'fields':{}}]),([],[]))
    def test_units(self):
        r={'company':'X','fields':{},'sources':[{'id':'S1','url':'https://example.com','content':'Over the twelve months ended September 30, 2026 | Revenue | 613.12B |\n| EBIT | 123.16M |'}]}
        self.assertEqual(extract([r])[0],[])
    def test_target_not_actual(self):
        r={'company':'X','fields':{},'sources':[{'id':'S1','url':'https://example.com','content':'Target 80% renewable electricity by 2030.'}]}
        self.assertEqual(extract([r])[0],[])
if __name__=='__main__': unittest.main()
