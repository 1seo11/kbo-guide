import unittest,tempfile,json,hashlib
from pathlib import Path
from unittest.mock import patch,MagicMock
import collect_relay_v2 as collector
from collect_relay_v2 import parse_responses,valid_inning,assess

def response(options,half='0',no=0):
    return {'result':{'textRelayData':{'gameId':'g','textRelays':[
        {'inn':1,'homeOrAway':half,'no':no,'title':'2번타자','textOptions':options}]}}}

def pitch(seq=1,pts='p1',text='1구 볼',speed='0'):
    return {'type':1,'seqno':seq,'ptsPitchId':pts,'pitchNum':1,'pitchResult':'B',
            'text':text,'speed':speed,'stuff':'직구',
            'currentGameState':{'pitcher':'10','batter':'20','out':'3'}}

class CollectorTests(unittest.TestCase):
    def test_complete_requires_present_unchanged_artifacts(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
            base=Path(tmp);run=base/'run';run.mkdir()
            hashes={}
            for name in ('pitches.jsonl','events.jsonl','players.json'):
                (run/name).write_text('{}',encoding='utf-8')
                hashes[name]=hashlib.sha256((run/name).read_bytes()).hexdigest()
            state={'state':'complete','collector_version':collector.VERSION,'output_run':'run','artifact_sha256':hashes}
            with patch.object(collector,'BASE',base):
                self.assertTrue(collector.can_skip(state))
                self.assertFalse(collector.can_skip(dict(state,state='partial')))
                (run/'pitches.jsonl').write_text('changed',encoding='utf-8')
                self.assertFalse(collector.can_skip(state))

    def test_request_retries_and_preserves_success_body(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
            target=Path(tmp)/'response.json'
            response=MagicMock();response.__enter__.return_value=response
            response.status=200;response.read.return_value=b'{"code":200,"success":true,"result":{}}'
            with patch.object(collector.urllib.request,'urlopen',side_effect=[TimeoutError('timeout'),response]),patch.object(collector.time,'sleep'):
                result=collector.request_json('https://example.invalid',target)
            self.assertTrue(result['success'])
            self.assertTrue(target.with_name('response.attempt-2.body').exists())
            self.assertEqual(len(json.loads(target.with_suffix('.errors.json').read_text(encoding='utf-8'))),1)

    def test_structured_half_unknown_names_and_zero_speed(self):
        p=parse_responses('g',[(1,response([pitch()]))])['pitches'][0]
        self.assertEqual(p['inning_label'],'1회초')
        self.assertEqual(p['pitcher_source_id'],'10')
        self.assertEqual(p['pitcher_names'],[])
        self.assertIsNone(p['speed_kmh'])
        self.assertEqual(p['speed_raw'],'0')
        self.assertEqual(p['state_snapshot']['out'],'3')
        self.assertNotEqual(p['state_timing'],'pre_pitch')

    def test_hbp_and_no_pitch_walk_are_preserved(self):
        opts=[pitch(),{'type':13,'seqno':2,'text':'선수 : 몸에 맞는 볼','currentGameState':{'batter':'20'}},
              {'type':8,'seqno':3,'text':'다음 타자'},
              {'type':13,'seqno':4,'text':'선수 : 자동 고의4구','currentGameState':{'batter':'30'}}]
        result=parse_responses('g',[(1,response(opts))])
        self.assertEqual(len(result['events']),4)
        self.assertEqual(len(result['pitches']),1)
        self.assertEqual(result['pitches'][0]['outcome_events'][0]['seqno'],2)

    def test_deduplicate_only_same_source_id_and_signature(self):
        data=response([pitch(),pitch(seq=2)])
        result=parse_responses('g',[(1,data)])
        self.assertEqual(len(result['pitches']),1)
        self.assertEqual(len(result['events']),2)
        self.assertEqual(len(result['duplicate_occurrences']),1)

    def test_conflicting_pitch_id_never_silently_drops_pitch(self):
        result=parse_responses('g',[(1,response([pitch(),pitch(seq=2,text='1구 타격')]))])
        self.assertEqual(len(result['pitches']),2)
        self.assertTrue(result['problems'])

    def test_identical_text_with_distinct_source_ids_is_preserved(self):
        result=parse_responses('g',[(1,response([pitch(),pitch(seq=2,pts='p2')]))])
        self.assertEqual(len(result['pitches']),2)

    def test_wrong_or_empty_inning_rejected(self):
        self.assertTrue(valid_inning(response([pitch()]),'g',1))
        self.assertFalse(valid_inning(response([pitch()]),'g',2))
        self.assertFalse(valid_inning(response([pitch()]),'other',1))
        self.assertFalse(valid_inning({'result':{}},'g',1))

    def test_partial_failure_cannot_be_complete(self):
        parsed=parse_responses('g',[(1,response([pitch()]))])
        self.assertEqual(assess(parsed,[0,1],[],True,[1],2)['state'],'partial')
        self.assertEqual(assess(parsed,[0,1],[{'error':'timeout'}],True,[1],1)['state'],'partial')
        self.assertEqual(assess(parsed,[0,2],[],True,[1],1)['state'],'partial')
        self.assertEqual(assess(parsed,[0,1],[],False,[1],1)['state'],'partial')
        self.assertEqual(assess(parsed,[0,1],[],True,[1],1)['state'],'complete')

if __name__=='__main__':unittest.main()
