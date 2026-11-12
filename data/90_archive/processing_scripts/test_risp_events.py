import unittest
from validate_risp_events import state,is_risp,scoring_rbi,crisis_success,extract
from build_identity_stage import uid

class RispTests(unittest.TestCase):
    def test_runner_state_is_required(self):
        self.assertIsNone(state({'currentGameState':{'out':'0'}}))
        self.assertFalse(is_risp({'bases':[1,0,0]}))
        self.assertTrue(is_risp({'bases':[0,2,0]}))

    def test_run_is_not_always_RBI(self):
        loaded={'bases':[1,2,3]}
        self.assertEqual(scoring_rbi('HR',4,'홈런 홈인',loaded),4)
        self.assertIsNone(scoring_rbi('1B',1,'1루타 실책으로 홈인',loaded))
        self.assertEqual(scoring_rbi('OUT',1,'병살타 홈인',loaded),0)
        self.assertEqual(scoring_rbi('BB',1,'볼넷 홈인',loaded),1)
        self.assertIsNone(scoring_rbi('SO',1,'삼진 폭투 홈인',loaded))

    def test_no_hit_walk_is_not_crisis_success(self):
        before={'outs':1};after={'outs':2}
        self.assertFalse(crisis_success('BB',before,after,0,False))
        self.assertFalse(crisis_success('SF',before,after,1,False))
        self.assertTrue(crisis_success('SO',before,after,0,False))
        self.assertIsNone(crisis_success('OUT',before,after,0,True))

    def test_delayed_cumulative_RBI_cannot_move_credit_to_next_PA(self):
        def opt(typ,seq,text,batter,bases,score,record=None):
            o={'type':typ,'seqno':seq,'text':text,'currentGameState':{'out':'0','homeScore':'0','awayScore':str(score),'base1':str(bases[0]),'base2':str(bases[1]),'base3':str(bases[2]),'batter':batter,'pitcher':'9'}}
            if typ==1:o.update(pitchNum=1,ptsPitchId=str(seq),speed='140',stuff='직구')
            if record:o['batterRecord']=record
            return o
        relays=[{'no':1,'inn':1,'homeOrAway':'0','textOptions':[
            opt(8,1,'1번타자 A','1',[0,0,0],0,{'pcode':'1','pa':1,'ab':1,'hit':1,'rbi':0}),opt(1,2,'1구 타격','1',[0,0,0],0),opt(13,3,'A : 2루타','1',[0,1,0],0)]},
            {'no':2,'inn':1,'homeOrAway':'0','textOptions':[
            opt(8,4,'2번타자 B','2',[0,1,0],0,{'pcode':'2','pa':1,'ab':1,'hit':1,'rbi':0}),opt(1,5,'1구 타격','2',[0,1,0],0),opt(23,6,'B : 1루타','2',[2,0,0],0),opt(24,7,'2루주자 A : 홈인','2',[2,0,0],1)]}]
        expected={(1,0,uid('1')):['2B'],(1,0,uid('2')):['1B']}
        bat={uid('1'):{'PA':1,'AB':1,'H':1,'RBI':0,'R':1},uid('2'):{'PA':1,'AB':1,'H':1,'RBI':1,'R':0}}
        pitch={uid('9'):{'pitches':2,'PA':2,'AB':2,'H':2,'HR':0,'BB_HBP':0,'SO':0}}
        result=extract('g2024',relays,expected,bat,pitch,[1,0]);event=result['events'][1]
        self.assertEqual(event['rbi_snapshot_delta'],0)
        self.assertEqual(event['rbi_delta'],1)
        self.assertTrue(event['rbi_hit_success'])
        self.assertTrue(event['risp'])
        self.assertEqual(event['before']['bases'],[0,1,0])
        self.assertEqual(event['after']['bases'],[2,0,0])
        self.assertTrue(event['pitcher_eligible'])
        pitch[uid('9')]['PA']=3
        self.assertFalse(extract('g2024',relays,expected,bat,pitch,[1,0])['events'][1]['pitcher_eligible'])
        pitch[uid('9')]['PA']=2
        relays[1]['textOptions'].insert(2,opt(1,8,'2구 타격','2',[0,1,0],0))
        relays[1]['textOptions'][1]['currentGameState']['pitcher']='8'
        mid_change=extract('g2024',relays,expected,bat,pitch,[1,0])['events'][1]
        self.assertFalse(mid_change['single_pitcher'])
        self.assertFalse(mid_change['pitcher_eligible'])
        relays[1]['textOptions'].pop(2)
        relays[1]['textOptions'][1]['currentGameState']['pitcher']='9'
        bat[uid('2')]['RBI']=0
        self.assertFalse(extract('g2024',relays,expected,bat,pitch,[1,0])['events'][1]['batter_eligible'])

if __name__=='__main__':unittest.main()
