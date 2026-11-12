import unittest
from resolve_ambiguous_players import match_ids

class MatchingTests(unittest.TestCase):
    def test_multiple_occurrences_same_identity_allowed_but_homonyms_not_collapsed(self):
        row={'이닝':'1회초','구수':'1구','타자':'타자','투수':'동명이인','구속':'140','구종':'직구'}
        pitch={'inning_label':'1회초','pitch_number':1,'batter_names':['타자'],'pitcher_names':['동명이인'],
            'speed_raw':140,'pitch_type':'직구','batter_source_id':'1','pitcher_source_id':'2','occurrence_id':'a'}
        self.assertEqual(match_ids(row,[pitch,dict(pitch,occurrence_id='b')])[0],('1','2'))
        self.assertIsNone(match_ids(row,[pitch,dict(pitch,pitcher_source_id='3')])[0])
        self.assertIsNone(match_ids(row,[dict(pitch,speed_raw=141)])[0])
        self.assertIsNone(match_ids(row,[dict(pitch,inning_label='1회말')])[0])

if __name__=='__main__':unittest.main()
