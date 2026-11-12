import unittest,json
from reconstruct_pa import reconstruct,terminal,official_pitchers,enrich,correct_inning,box_outcome

def row(batter,n,result,inning='1회초',pitcher='투수'):
    return {'이닝':inning,'타자':batter,'투수':pitcher,'구수':f'{n}구','타격결과':result,'필드상황':'0사 주자없음'}

class ReconstructionTests(unittest.TestCase):
    def fixture(self):
        return {'arrHitter':[{'table1':json.dumps({'rows':[{'row':[{'Text':'1'},{'Text':'유'},{'Text':'가'}]}]}),
            'table2':json.dumps({'headers':[{'row':[{'Text':'1'}]}],'rows':[{'row':[{'Text':'사구'}]}]})}]}

    def test_official_hbp_supplement_keeps_raw_result(self):
        seg=reconstruct('g',[(2,row('가',1,'볼'))])
        enrich(seg,self.fixture())
        self.assertEqual(seg[0]['reconstructed_outcome'],'UNRESOLVED')
        self.assertEqual(seg[0]['outcome'],'HBP')
        self.assertEqual(seg[0]['outcome_source'],'official_inning_batter_order')

    def test_inning_side_correction_does_not_change_source(self):
        source=[(2,row('가',1,'볼','1회'))]
        result,changes=correct_inning(source,self.fixture(),'g')
        self.assertEqual(source[0][1]['이닝'],'1회')
        self.assertEqual(result[0][1]['이닝'],'1회초')
        self.assertEqual(changes[0]['source_line'],2)

    def test_catcher_interference_and_sacrifice_error(self):
        self.assertEqual(terminal('포수 타격방해로 출루 (포수 실책)',0,0,True)[0],'CI')
        self.assertEqual(box_outcome('투희실'),'SH')
        self.assertEqual(box_outcome('우희실'),'SF')

    def test_ambiguous_event_count_is_not_forced(self):
        seg=reconstruct('g',[(2,row('가',1,'볼')),(3,row('가',1,'볼'))])
        enrich(seg,self.fixture())
        self.assertEqual([s['outcome'] for s in seg],['UNRESOLVED','UNRESOLVED'])
        self.assertTrue(all('official_pa_count_ambiguous' in s['flags'] for s in seg))

    def test_same_batter_two_pa_in_inning(self):
        rs=[row('가',1,'좌익수 앞 1루타'),row('나',1,'중견수 플라이 아웃'),row('가',1,'홈런')]
        result=reconstruct('g',list(enumerate(rs,2)))
        self.assertEqual([p['outcome'] for p in result],['1B','OUT','HR'])
        self.assertEqual(len({p['pa_id'] for p in result}),3)

    def test_infield_and_bunt_hits(self):
        for text in ['유격수 왼쪽 내야안타','투수 앞 번트안타']:
            self.assertEqual(terminal(text,0,0,True)[0],'1B')

    def test_two_strike_foul_and_bunt_foul(self):
        self.assertEqual(terminal('파울',0,2,True),(None,0,2))
        self.assertEqual(terminal('번트파울',0,2,True)[0],'SO')

    def test_gap_does_not_invent_strikeout(self):
        result=reconstruct('g',[(2,row('가',1,'스트라이크')),(3,row('가',3,'헛스윙'))])
        self.assertEqual(result[0]['outcome'],'UNRESOLVED')
        self.assertIn('pitch_sequence_gap_or_repeat',result[0]['flags'])

    def test_walk_and_strikeout(self):
        rs=[row('가',i,'볼') for i in range(1,5)]+[row('나',i,'헛스윙') for i in range(1,4)]
        self.assertEqual([s['outcome'] for s in reconstruct('g',list(enumerate(rs,2)))],['BB','SO'])

    def test_pinch_hitter_inherits_count(self):
        rs=[row('가',1,'스트라이크'),row('나',2,'스트라이크'),row('나',3,'헛스윙')]
        result=reconstruct('g',list(enumerate(rs,2)))
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['outcome'],'SO')
        self.assertIn('batter_changed_mid_count',result[0]['flags'])

    def test_unfinished_inning_is_not_a_completed_pa(self):
        rs=[row('가',1,'볼'),row('나',1,'홈런','1회말')]
        self.assertEqual([s['outcome'] for s in reconstruct('g',list(enumerate(rs,2)))],['UNRESOLVED','HR'])

if __name__=='__main__':unittest.main()
