import unittest
from reconcile_curated_pa import metrics,select_pitcher
from reconstruct_pa import box_outcome,terminal

class CuratedTests(unittest.TestCase):
    def test_dropped_third_strike_notation(self):
        self.assertEqual(box_outcome('스낫'),'SO')
        self.assertEqual(box_outcome('3삼중'),'OUT')
        self.assertEqual(terminal('포수 스트라이크 낫 아웃 (포수 태그아웃)',0,2,True)[0],'SO')

    def test_non_at_bat_results(self):
        for outcome in ('BB','HBP','SF','SH','CI'):
            self.assertEqual(metrics(outcome)['PA'],1)
            self.assertEqual(metrics(outcome)['AB'],0)
        self.assertEqual(metrics('HR')['H'],1)
        self.assertEqual(metrics('SO')['AB'],1)
        self.assertFalse(metrics('INCOMPLETE_NO_PA'))

    def test_homonym_requires_order_and_stats(self):
        base={'role':'pitcher','side':0,'name':'동명이인','birth':'19900101'}
        stats={'seqno':1,'ballCount':20,'hit':1,'hr':0,'kk':2,'bb':1,'hbp':0}
        rows=[dict(base,source_player_id='1',source_stats=stats),dict(base,source_player_id='2',source_stats=dict(stats,seqno=2))]
        official={'side':0,'name':'동명이인','pitches':20,'H':1,'HR':0,'SO':2,'BB_HBP':1}
        self.assertEqual(select_pitcher(rows,official,{},2)[0]['source_player_id'],'2')
        self.assertIsNone(select_pitcher(rows,dict(official,pitches=21),{},2)[0])
        self.assertIsNone(select_pitcher(rows,official,{},3)[0])

if __name__=='__main__':unittest.main()
