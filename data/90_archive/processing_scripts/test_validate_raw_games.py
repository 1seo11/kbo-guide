import collections
import csv
import datetime
import json
import tempfile
import unittest
from pathlib import Path
import validate_raw_games as v

class AuditTests(unittest.TestCase):
    def test_official_url_ampersand_and_allstar(self):
        old=v.OUT
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as temp:
            v.OUT=Path(temp)
            v.dump(v.OUT/'official-cache/2025-07-regular.json', {'data':{'rows':[{'row':[{'Text':
                '<li class="dayNum">12</li><a href="unused"></a>'
                "<a href='/Schedule/GameCenter/Main.aspx?gameDate=20250712&gameId=20250712EAWE0&section=REVIEW'><li><b>1 : 2</b></li></a>"}]}]}})
            try:
                index,_,_=v.official_index()
                item=index[('2025','20250712EAWE0')][0]
                self.assertEqual(item['kind'],'allstar')
                self.assertTrue(item['completed'])
                self.assertIn('&section=REVIEW',item['url'])
            finally: v.OUT=old

    def test_same_inning_repeat_batter_and_gap(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as temp:
            p=Path(temp)/'2025_pitch_by_pitch_ALL_test.csv'
            gid='20250322WOSS02025'
            rows=[[gid,'1회초','0사 주자없음','투수',b,f'{n}구','직구','144','볼'] for b,n in [('가',1),('가',3),('나',1),('가',1)]]
            with p.open('w',encoding='utf-8',newline='') as f:
                w=csv.writer(f);w.writerow(v.HEADER);w.writerows(rows)
            before=p.read_bytes()
            summary,games,issues=v.audit(p,{},collections.defaultdict(list),set(),datetime.date(2026,10,16))
            self.assertEqual(games[0]['legacy_pa_collision_keys'],1)
            self.assertEqual(summary['issue_counts']['pitch_number_gap'],1)
            self.assertEqual(before,p.read_bytes())
            self.assertEqual(issues[0]['source_line'],3)

if __name__=='__main__': unittest.main()
