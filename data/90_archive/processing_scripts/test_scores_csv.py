import unittest
from calculate_scores_csv import calculate

SETTINGS={'context_weight':.2,'score_center':50,'score_scale':10,'minimum_context_coverage':.95,'minimum_risp_opportunities':20}
def sample(pid,base,context):
    return dict(player_id=pid,season='2025',role='batter',base_raw=str(base),context_raw=str(context),context_PA_coverage='1',risp_opportunities='30',score_eligible='true',score_hold_reasons='')
class CsvScoreTests(unittest.TestCase):
    def test_missing_is_not_zero(self):
        r=sample('a',1,2);r['base_raw']=''
        self.assertIsNone(calculate([r],SETTINGS)[0]['performance_score'])
    def test_duplicate_key_rejected(self):
        with self.assertRaises(ValueError):calculate([sample('a',1,2)]*2,SETTINGS)
    def test_weight_changes_ranking(self):
        data=[sample('a',10,0),sample('b',0,10)]
        a=calculate(data,SETTINGS);b=calculate(data,dict(SETTINGS,context_weight=.8))
        self.assertGreater(a[0]['performance_score'],a[1]['performance_score'])
        self.assertLess(b[0]['performance_score'],b[1]['performance_score'])
    def test_unverified_stays_unscored(self):
        data=[sample('a',10,0),sample('b',0,10)];data[0]['score_eligible']='false'
        self.assertTrue(all(r['performance_score'] is None for r in calculate(data,SETTINGS)))
    def test_ties_use_mid_percentile(self):
        out=calculate([sample('a',0,0),sample('b',0,0),sample('c',1,1)],SETTINGS)
        self.assertAlmostEqual(out[0]['performance_percentile'],100/3)

if __name__=='__main__':unittest.main()
