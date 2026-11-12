import json,unittest
from build_context_v3 import third_success,removed_result,collect_events

def event(**changes):
    r=dict(event_id='g:1',game_id='g',inning='1',batting_side='0',season='2026',batter_player_id='b',event_pitcher_id='p',batter_eligible='true',pitcher_eligible='true',has_error='false',single_pitcher='true',official_outcome='SF',source_result_text='희생플라이',source_inning_file='cached',rbi_verified='true',rbi_delta='1',runs_during_play='1')
    r.update({'before.bases':json.dumps([0,0,3]),'after.bases':json.dumps([0,0,0]),'before.outs':'0','after.outs':'1','before.home':'0','after.home':'0','before.away':'0','after.away':'1'})
    r.update(changes);return r

class ContextTests(unittest.TestCase):
    def test_sacrifice_scores_third(self):self.assertEqual(third_success(event()),1)
    def test_walk_leaves_third(self):self.assertEqual(third_success(event(**{'after.bases':'[1,0,3]','official_outcome':'BB','runs_during_play':'0'})),0)
    def test_mixed_runner_out_and_score_not_guessed(self):self.assertEqual(removed_result([1,2,3],[0,0,0],1,2),({},'ambiguous_runner_disappearance'))
    def test_home_run_accounts_for_batter(self):self.assertEqual(removed_result([1,0,3],[0,0,0],3,0,True),({1:1,3:1},''))
    def test_no_gdp_opportunity_two_outs(self):
        f,_,_=collect_events([event(**{'before.outs':'2','before.bases':'[1,0,0]'})],{})
        self.assertFalse(any(x['feature']=='gdp_avoidance' for x in f))
    def test_ambiguous_inherited_entry_held(self):
        _,_,s=collect_events([event()],{('p','2026'):'reliever'})
        self.assertEqual(s[0]['status'],'held');self.assertIn('entry_state_gap',s[0]['issues'])
    def test_inherited_runner_stranded(self):
        first=event(event_id='g:0',event_pitcher_id='old',**{'after.bases':'[0,0,3]','after.outs':'1','after.away':'0','before.bases':'[0,0,0]','runs_during_play':'0'})
        second=event(**{'before.outs':'1','after.outs':'3','runs_during_play':'0','rbi_delta':'0','after.away':'0','official_outcome':'OUT'})
        _,_,s=collect_events([first,second],{('p','2026'):'reliever'})
        self.assertEqual(s[0]['status'],'verified_PA_transition');self.assertEqual(s[0]['successes'],1)
if __name__=='__main__':unittest.main()
