import unittest
from assign_value_cohorts import cohort
class CohortTests(unittest.TestCase):
    def test_foreign_ignores_career(self):
        for years in ('',0,20):self.assertEqual(cohort('foreign','verified',years),('foreign','assigned'))
    def test_asia_quota_separate(self):
        self.assertEqual(cohort('asia_quota','verified',''),('asia_quota','assigned'))
    def test_domestic_bands(self):
        for n,b in [(0,'0-2'),(2,'0-2'),(3,'3-5'),(5,'3-5'),(6,'6-8'),(8,'6-8'),(9,'9+')]:self.assertEqual(cohort('domestic','verified',n)[0],'domestic_'+b)
    def test_unknown_not_assumed_domestic(self):
        self.assertEqual(cohort('','not_verified',3)[0],'')
        self.assertEqual(cohort('foreign','not_verified',3)[0],'')
    def test_missing_domestic_year(self):self.assertEqual(cohort('domestic','verified','')[1],'career_years_missing')
if __name__=='__main__':unittest.main()
