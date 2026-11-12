import collections,math,unittest
from assign_value_cohorts import DATA,read
from build_context_v4 import eligible,rate_effect,feature_status,WEIGHTS

class UniversalScoreTests(unittest.TestCase):
    def test_threshold_boundaries(self):
        self.assertFalse(eligible('batter',249,0));self.assertTrue(eligible('batter',250,0))
        for role in ('starter','reliever'):
            self.assertFalse(eligible(role,0,89));self.assertTrue(eligible(role,0,90))
    def test_small_opportunities_are_not_disqualifying(self):
        self.assertEqual(feature_status(1,1),('observed',1))
        self.assertGreater(rate_effect(1,0,1,50),0)
        self.assertLess(rate_effect(1,0,1,50),rate_effect(100,0,100,50))
    def test_zero_and_unknown_are_distinct(self):
        self.assertEqual(feature_status(0,1),('no_opportunity_neutral',0))
        self.assertEqual(feature_status(0,None),('unverified_neutral',0))
        self.assertEqual(feature_status(30,.8),('unverified_neutral',0))
        self.assertEqual(feature_status(30,1.1),('unverified_neutral',0))
    def test_fixed_weights_and_inherited_exclusion(self):
        for weights in WEIGHTS.values():
            self.assertAlmostEqual(sum(weights.values()),1)
            self.assertNotIn('inherited_stranding',weights)
    def test_all_independently_qualified_players_scored(self):
        pa=collections.Counter();outs=collections.Counter()
        for r in read(DATA/'03_curated_games/official_metrics.csv'):
            if r['role']=='batter' and r['metric']=='PA':pa[(r['player_id'],r['season'])]=int(r['value'])
        for r in read(DATA/'03_curated_games/pitcher_appearances.csv'):outs[(r['player_id'],r['season'])]+=int(r['outs'])
        rows=read(DATA/'04_scores/context_v4/performance_scores_v4.csv')
        keys={(r['player_id'],r['season'],r['role']) for r in rows}
        self.assertEqual(len(keys),len(rows))
        batter_keys={(r['player_id'],r['season']) for r in rows if r['role']=='batter'}
        pitcher_keys={(r['player_id'],r['season']) for r in rows if r['role']!='batter'}
        self.assertFalse({k for k,v in pa.items() if v>=250}-batter_keys)
        self.assertFalse({k for k,v in outs.items() if v>=90}-pitcher_keys)
        for r in rows:
            key=(r['player_id'],r['season']);qual=eligible(r['role'],pa[key],outs[key])
            self.assertEqual(bool(r['performance_score']),qual)
            if qual:self.assertTrue(math.isfinite(float(r['performance_score'])))
            self.assertAlmostEqual(sum(float(r[k]) for k in ('context_observed_weight','context_missing_weight','context_no_opportunity_weight')),1)
    def test_neutral_features_do_not_shift_score(self):
        for f in read(DATA/'04_scores/context_v4/feature_contributions.csv'):
            if f['status']!='observed':self.assertEqual(float(f['weighted_contribution']),0)
    def test_fixed_formula_matches_output(self):
        for r in read(DATA/'04_scores/context_v4/performance_scores_v4.csv'):
            if r['performance_score']:
                self.assertAlmostEqual(float(r['performance_score']),50+10*(.8*float(r['base_z'])+.2*float(r['context_raw'])))
                self.assertEqual(r['ROI'],'');self.assertEqual(r['tier'],'')
if __name__=='__main__':unittest.main()
