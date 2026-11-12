import unittest
from assign_value_cohorts import DATA,read
from apply_primary_positions import outs
class PrimaryPositionTests(unittest.TestCase):
    def test_fractional_innings(self):
        self.assertEqual(outs('1153 1/3'),3460)
        self.assertEqual(outs('0 2/3'),2)
        self.assertEqual(outs('0'),0)
        with self.assertRaises(ValueError):outs('1.1')
    def test_no_duplicate_defense_rows(self):
        rows=read(DATA/'02_players/defensive_innings.csv')
        self.assertEqual(len(rows),len({(r['season'],r['kbo_id'],r['팀명'],r['POS']) for r in rows}))
    def test_same_outs_all_positions(self):
        rows=read(DATA/'02_players/defense_team_checks.csv');self.assertEqual(len(rows),3)
        for r in rows:self.assertEqual(r['all_nine_positions_match'],'true')
    def test_dh_is_not_assigned_using_tiny_defensive_sample(self):
        rows=[r for r in read(DATA/'02_players/primary_position_evidence.csv') if r['name']=='최형우']
        self.assertEqual(len(rows),3)
        for r in rows:self.assertEqual(r['primary_position'],'지명타자')
    def test_linked_ids_match_profile_ids(self):
        players={(p['player_id'],p['season']):p for p in read(DATA/'02_players/player_seasons.csv')}
        for r in read(DATA/'02_players/defensive_innings_linked.csv'):
            self.assertEqual(players[(r['player_id'],r['season'])]['kbo_id'],r['kbo_id'])
if __name__=='__main__':unittest.main()
