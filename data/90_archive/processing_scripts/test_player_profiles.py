import unittest
from collect_player_profiles import parse_profile

def page(**fields):
    return ''.join(f'<span id="test_{k}">{v}</span>' for k,v in fields.items())

class ProfileTests(unittest.TestCase):
    def test_historical_salary_never_inferred(self):
        p=parse_profile(page(lblName='선수',lblBirthday='1990년 01월 02일',lblJoinInfo='09LG',lblSalary='12,500만원'))
        self.assertEqual(p['join_year'],2009)
        self.assertEqual(p['birth'],'19900102')
        self.assertEqual(p['salary_amount'],125000000)
        self.assertEqual(p['salary_currency'],'KRW')
        self.assertIsNone(p['salary_season'])

    def test_currency_and_missing_not_zero(self):
        self.assertEqual(parse_profile(page(lblSalary='500000달러'))['salary_currency'],'USD')
        self.assertIsNone(parse_profile(page(lblSalary='-'))['salary_amount'])
        self.assertIsNone(parse_profile(page(lblJoinInfo=''))['join_year'])
        self.assertEqual(parse_profile(page(lblJoinInfo='1989삼성'))['join_year'],1989)
        self.assertEqual(parse_profile(page(lblJoinInfo='99LG'))['join_year'],1999)

    def test_photo_year_only_from_actual_path(self):
        p=parse_profile('<img id="x_imgProgile" src="//example.com/middle/2026/1.jpg" />')
        self.assertEqual(p['photo_season'],2026)
        self.assertEqual(p['photo_url'],'https://example.com/middle/2026/1.jpg')

if __name__=='__main__':unittest.main()
