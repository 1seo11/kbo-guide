import unittest
from test_value_candidates import fixture
from evaluate_broad_cohorts import evaluate_broad

class BroadCohortTests(unittest.TestCase):
    def test_positions_combine_but_output_positions_preserved(self):
        s,p=fixture()
        for r in s[3:]:r['primary_position']='3루수'
        v,d,e=evaluate_broad(s,p)
        self.assertEqual(len(d),1);self.assertEqual({r['group_n'] for r in v},{6})
        self.assertEqual({r['primary_position'] for r in v},{'포수','3루수'})
        self.assertTrue(all(r['standardized_gap']!='' for r in v))
        self.assertEqual({r['position_value_n'] for r in v},{3})
    def test_contract_types_stay_separate(self):
        s,p=fixture();s[0]['value_cohort']='foreign';s[1]['value_cohort']='asia_quota'
        v,d,_=evaluate_broad(s,p);self.assertEqual(len(d),3)
        self.assertTrue(all(r['standardized_gap']=='' for r in v))
    def test_position_correction_shrinks_small_samples(self):
        s,p=fixture()
        for r in s[3:]:r['primary_position']='3루수'
        _,_,e=evaluate_broad(s,p)
        for r in e:
            raw=r['position_mean']-r['role_mean']
            self.assertAlmostEqual(r['position_adjustment'],raw*3/13)
    def test_missing_salary_does_not_change_performance_baseline(self):
        s,p=fixture(8);a,_,_=evaluate_broad(s,p);p[0]['salary_amount']='';b,_,_=evaluate_broad(s,p)
        for x,y in zip(a,b):self.assertEqual(x['value_performance_score'],y['value_performance_score'])
    def test_unverified_position_does_not_get_replaced(self):
        s,p=fixture();s[0]['primary_position']='';s[0]['primary_position_status']=''
        v,_,_=evaluate_broad(s,p);self.assertIn('position_missing',v[0]['hold_reasons']);self.assertEqual(v[0]['standardized_gap'],'')
if __name__=='__main__':unittest.main()
