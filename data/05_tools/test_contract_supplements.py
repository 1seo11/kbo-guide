import unittest
from assign_value_cohorts import read,DATA
class ContractDataTests(unittest.TestCase):
    def test_shirakawa_changes_category_by_season(self):
        rs=[r for r in read(DATA/'02_players/player_seasons.csv') if r['season_name']=='시라카와']
        self.assertEqual({r['season']:r['contract_category'] for r in rs},{'2024':'foreign','2026':'asia_quota'})
        self.assertEqual(len({r['player_id'] for r in rs}),1)
    def test_gamboa_option_not_in_salary(self):
        r=next(r for r in read(DATA/'02_players/player_seasons.csv') if r['season']=='2025' and r['season_name']=='감보아')
        self.assertEqual(r['salary_amount'],'300000')
        e=next(e for e in read(DATA/'02_players/contract_supplement_evidence.csv') if e['name']=='감보아')
        self.assertEqual((e['option_amount'],e['transfer_fee_amount']),('30000','100000'))
    def test_mercedes_package_not_salary(self):
        r=next(r for r in read(DATA/'02_players/player_seasons.csv') if r['season']=='2025' and r['season_name']=='메르세데스')
        self.assertEqual(r['salary_amount'],'')
    def test_unverified_identity_stays_unclassified(self):
        rs=[r for r in read(DATA/'02_players/player_seasons.csv') if r['identity_status']!='verified_id_name_birth']
        self.assertTrue(rs)
        for r in rs:self.assertNotEqual(r['contract_category_status'],'verified')
    def test_performance_unchanged_after_enrichment(self):
        current=read(DATA/'04_scores/performance_scores.csv');old=read(DATA/'90_archive/csv_snapshot/performance_scores.csv')
        previous={(r['player_id'],r['season'],r['role']):r for r in old}
        for r in current:
            p=previous[(r['player_id'],r['season'],r['role'])]
            for k in ['performance_score','performance_percentile','base_raw','context_raw']:self.assertEqual(r[k],p[k])
if __name__=='__main__':unittest.main()
