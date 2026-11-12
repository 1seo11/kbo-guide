import unittest
from integrate_situation_scores import above_average, stratum

class SituationScoreTests(unittest.TestCase):
    def test_no_opportunities_is_missing(self):
        self.assertIsNone(above_average(0,0,0,2,50))

    def test_average_performance_has_no_bonus(self):
        self.assertEqual(above_average(100,25,25,2,50),0)
        self.assertLess(above_average(100,20,25,2,50),0)

    def test_small_sample_is_shrunk_more(self):
        self.assertLess(above_average(10,3,2,2,50)/10,above_average(100,30,20,2,50)/100)

    def test_runner_and_outs_strata_are_distinct(self):
        a={'season':'2024','before':{'outs':1,'bases':[0,2,0]}}
        b={'season':'2024','before':{'outs':2,'bases':[1,0,3]}}
        self.assertEqual(stratum(a,'batter'),('2024','batter',1,2))
        self.assertEqual(stratum(b,'reliever'),('2024','reliever',2,5))

if __name__=='__main__':unittest.main()
