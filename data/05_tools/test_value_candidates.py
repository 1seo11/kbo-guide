import unittest
from compare_value_candidates import evaluate, MODELS

def fixture(n=6):
    scores=[];players=[]
    for i in range(n):
        scores.append(dict(player_id=str(i),season='2025',role='batter',name=str(i),primary_position='포수',primary_position_status='verified_official_season_usage',value_cohort='domestic_3-5',value_cohort_status='assigned',performance_score=str(40+i*3)))
        players.append(dict(player_id=str(i),season='2025',salary_amount=str(100+i*40),salary_currency='KRW',salary_type='annual_salary'))
    return scores,players

class ValueTests(unittest.TestCase):
    def test_currency_never_mixed(self):
        s,p=fixture();p[0]['salary_currency']='USD';r,d=evaluate(s,p)
        self.assertEqual(r[0]['standardized_gap'],'')
        self.assertIn('group_below_5',r[0]['hold_reasons'])
        self.assertEqual(len(d),2)
    def test_low_coverage_held(self):
        s,p=fixture(12)
        for x in p[5:]:x['salary_amount']=''
        r,d=evaluate(s,p)
        self.assertTrue(all(x['standardized_gap']=='' for x in r))
        self.assertIn('salary_coverage_below_50pct',d[0]['hold_reasons'])
    def test_remaining_salary_excluded(self):
        s,p=fixture();p[0]['salary_type']='remaining_season_salary';r,d=evaluate(s,p)
        self.assertEqual(r[0]['hold_reasons'],'partial_or_nonannual_salary')
        self.assertEqual(d[0]['annual_salary_known'],5)
    def test_groups_never_combined(self):
        s,p=fixture();s[0]['value_cohort']='foreign';r,d=evaluate(s,p)
        self.assertEqual(r[0]['standardized_gap'],'')
        self.assertEqual(len(d),2)
    def test_currency_unit_invariance_and_center(self):
        s,p=fixture();a,_=evaluate(s,p)
        for x in p:x['salary_amount']=str(float(x['salary_amount'])*10000)
        b,_=evaluate(s,p)
        for x,y in zip(a,b):
            for m in MODELS:self.assertAlmostEqual(x[m],y[m],places=9)
        self.assertAlmostEqual(sum(x['standardized_gap'] for x in a),0)
        self.assertAlmostEqual(sum(x['salary_residual'] for x in a),0)
    def test_duplicate_rejected(self):
        s,p=fixture();s.append(s[0].copy())
        with self.assertRaises(ValueError):evaluate(s,p)
if __name__=='__main__':unittest.main()
