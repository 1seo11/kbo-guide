import datetime as dt
import unittest
from build_player_dataset import career_evidence, make_row, year_prefix

def observation(join,draft):
    return {'identity_status':'verified_id_name_birth','profile':{'join_info':join,'draft':draft}}

class PlayerDatasetTests(unittest.TestCase):
    def test_first_pro_not_equal_to_foreign_players_KBO_entry(self):
        r=career_evidence(observation('24한화','24 한화 자유선발'))
        self.assertIsNone(r['first_pro_join_year'])
    def test_conflicting_entry_is_not_replaced_by_draft(self):
        r=career_evidence(observation('22NC','17 NC 육성선수'))
        self.assertIsNone(r['first_pro_join_year'])
        self.assertEqual((r['profile_join_year'],r['draft_year']),(2022,2017))
    def test_overseas_entry_is_preserved_for_review(self):
        r=career_evidence(observation('09애리조나','15 KT 2차 특별 13순위'))
        self.assertEqual(r['profile_join_year'],2009)
        self.assertIsNone(r['first_pro_join_year'])
    def test_agreeing_domestic_fields(self):
        self.assertEqual(career_evidence(observation('18한화','18 한화 2차 3라운드 24순위'))['first_pro_join_year'],2018)
    def test_unverified_identity_never_sets_career(self):
        o=observation('18한화','18 한화 2차 3라운드 24순위');o['identity_status']='conflict'
        self.assertIsNone(career_evidence(o)['first_pro_join_year'])
    def test_four_digit_year(self):
        self.assertEqual(year_prefix('2018한화'),2018)
        self.assertEqual(year_prefix('99삼성'),1999)
        self.assertIsNone(year_prefix('없음'))

if __name__=='__main__':unittest.main()
