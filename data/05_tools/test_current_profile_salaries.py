import unittest
from collect_current_profile_salaries import money
from apply_current_profile_salaries import apply

class ProfileSalaryTests(unittest.TestCase):
    def test_units(self):
        self.assertEqual(money('9,600만원'),('96000000','KRW'))
        self.assertEqual(money('300000달러'),('300000','USD'))
        self.assertEqual(money('28332000엔'),('28332000','JPY'))
        for raw in ('-','','0만원','3억원','총액 100000달러','3000만원+옵션'):self.assertEqual(money(raw),('',''))
    def fixture(self):
        players=[dict(player_id='a',season=str(y),salary_amount='',salary_currency='',salary_type='') for y in (2025,2026)]
        evidence=[dict(player_id='a',season='2026',salary_amount='96000000',salary_currency='KRW',status='verified_current_profile_snapshot',source_url='official')]
        return players,evidence
    def test_only_target_season(self):
        p,e=self.fixture();apply(p,e,2026)
        self.assertEqual(p[0]['salary_amount'],'');self.assertEqual(p[1]['salary_amount'],'96000000')
    def test_conflict_retained(self):
        p,e=self.fixture();p[1]['salary_amount']='100';p[1]['salary_currency']='KRW'
        result=apply(p,e,2026);self.assertEqual(p[1]['salary_amount'],'100');self.assertEqual(result[0]['application_status'],'conflict_existing_retained')
    def test_bad_identity_held(self):
        p,e=self.fixture();e[0]['status']='identity_review';apply(p,e,2026);self.assertEqual(p[1]['salary_amount'],'')
    def test_wrong_season_rejected(self):
        p,e=self.fixture()
        with self.assertRaises(ValueError):apply(p,e,2025)
if __name__=='__main__':unittest.main()
