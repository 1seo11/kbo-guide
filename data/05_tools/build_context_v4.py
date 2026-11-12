"""Universal PA/IP eligibility with neutral, auditable contextual imputation."""
import collections as C,csv,json,statistics,math
from assign_value_cohorts import DATA,read,write

WEIGHTS={'batter':{'two_strike':.5,'risp':.25,'gdp_avoidance':.125,'third_conversion':.125},'starter':{'risp':.5,'long_quality_start':.5},'reliever':{'risp':1.0}}

def eligible(role,pa,outs):return pa>=250 if role=='batter' else outs>=90

def rate_effect(success,expected,n,prior):
    return (success-expected)/(n+prior) if n else 0.0

def feature_status(n,coverage):
    if coverage is None or not .95<=coverage<=1:return 'unverified_neutral',0.0
    if not n:return 'no_opportunity_neutral',0.0
    return 'observed',min(1.0,coverage)

def standardize(vals):
    if not vals:return 0,0
    return statistics.mean(vals),statistics.pstdev(vals)

def main():
    root=DATA/'04_scores';v3=root/'context_v3';out=root/'context_v4';out.mkdir(exist_ok=True)
    inputs=read(root/'performance_inputs.csv');players=read(DATA/'02_players/player_seasons.csv')
    official=C.defaultdict(dict)
    for r in read(DATA/'03_curated_games/official_metrics.csv'):
        if r['role']=='batter':official[(r['player_id'],r['season'])][r['metric']]=float(r['value'])
    appearances=read(DATA/'03_curated_games/pitcher_appearances.csv');outs=C.Counter()
    for r in appearances:outs[(r['player_id'],r['season'])]+=int(r['outs'])
    # One-time CSV export of the previously validated two-strike counts.
    two_path=DATA/'03_curated_games/two_strike_player_counts.csv'
    if not two_path.exists():
        old=json.loads((DATA/'90_archive/data-audit/play-score-prototype/player_scores.json').read_text(encoding='utf-8'));export=[]
        for r in old:
            if r['role']!='batter':continue
            t=r['two_strike'];export.append(dict(player_id=r['player_id'],season=r['season'],opportunities=t.get('opportunities',0),successes=t.get('successes',0),verified_PA=t.get('verified_PA',0),source='validated_two_strike_pitch_reconstruction'))
        write(two_path,export)
    two=read(two_path);two_pools=C.defaultdict(C.Counter)
    for t in two:
        two_pools[t['season']]['n']+=int(t['opportunities']);two_pools[t['season']]['success']+=int(t['successes'])
    stats={}
    for t in two:
        n=int(t['opportunities']);pool=two_pools[t['season']]
        stats[(t['player_id'],t['season'],'batter','two_strike')]=dict(n=n,success=float(t['successes']),expected=n*pool['success']/pool['n'] if pool['n'] else 0,verified_PA=int(t['verified_PA']))
    risp=C.defaultdict(C.Counter)
    with (root/'context_contributions.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            c=risp[(r['player_id'],r['season'],r['role'],'risp')];c['n']+=1;c['success']+=float(r['success']);c['expected']+=float(r['baseline_probability'])
    stats.update(risp)
    for r in read(v3/'player_features.csv'):
        stats[(r['player_id'],r['season'],r['role'],r['feature'])]=dict(n=int(r['opportunities']),success=float(r['successes']),expected=float(r['expected_successes']))
    missing=C.Counter((r['player_id'],r['season'],r['role']) for r in read(v3/'third_runner_review.csv'))
    records=[];features=[];groups=C.defaultdict(list)
    for old in inputs:
        r=dict(old);key=(r['player_id'],r['season'],r['role']);pa=official[key[:2]].get('PA',0) if r['role']=='batter' else float(r['source_PA'] or 0)
        threshold=eligible(r['role'],pa,outs[key[:2]]);hold=[]
        if not threshold:hold.append('below_250_PA_or_90_outs')
        if not r['base_raw'] or not math.isfinite(float(r['base_raw'])):hold.append('base_unavailable')
        r.update(model_status='experimental_v4',official_PA=pa,official_outs=outs[key[:2]] if r['role']!='batter' else '',threshold_eligible=str(threshold).lower(),score_eligible=str(not hold).lower(),performance_score='',performance_percentile='',base_z='',context_raw='',ROI='',tier='',ROI_status='value_and_tier_not_finalized',calculation_hold_reasons='|'.join(hold),score_hold_reasons='|'.join(hold),context_observed_weight=0.0,context_missing_weight=0.0,context_no_opportunity_weight=0.0)
        row_features=[]
        for feature,weight in WEIGHTS[r['role']].items():
            c=stats.get(key+(feature,),{});n=c.get('n',0);prior=10 if feature=='long_quality_start' else 50
            coverage=float(old['context_PA_coverage']) if old['context_PA_coverage'] else None
            if feature=='two_strike':coverage=c.get('verified_PA',0)/pa if pa else None
            if feature=='third_conversion':coverage=(coverage*(n/(n+missing[key]))) if coverage is not None and n+missing[key] else coverage
            if feature=='long_quality_start':coverage=1.0
            status,reliability=feature_status(n,coverage)
            raw=rate_effect(c.get('success',0),c.get('expected',0),n,prior)
            f=dict(player_id=r['player_id'],season=r['season'],role=r['role'],feature=feature,opportunities=n,successes=c.get('success',''),expected_successes=c.get('expected',''),prior=prior,shrunk_rate_effect=raw if n else '',coverage=coverage if coverage is not None else '',status=status,reliability=reliability,weight=weight,feature_z='',weighted_contribution=0.0)
            row_features.append(f);features.append(f)
            bucket='context_observed_weight' if status=='observed' else 'context_no_opportunity_weight' if status=='no_opportunity_neutral' else 'context_missing_weight'
            r[bucket]+=weight
        r['_features']=row_features;records.append(r)
        if not hold:groups[(r['season'],r['role'])].append(r)
    for group in groups.values():
        mean,sd=standardize([float(r['base_raw']) for r in group])
        role=group[0]['role'];baselines={}
        for name in WEIGHTS[role]:
            vals=[float(f['shrunk_rate_effect']) for r in group for f in r['_features'] if f['feature']==name and f['status']=='observed']
            baselines[name]=standardize(vals)
        for r in group:
            r['base_z']=(float(r['base_raw'])-mean)/sd if sd else 0
            context=0.0
            for f in r['_features']:
                fm,fs=baselines[f['feature']]
                z=(float(f['shrunk_rate_effect'])-fm)/fs if f['status']=='observed' and fs else 0.0
                f['feature_z']=z;f['weighted_contribution']=f['weight']*f['reliability']*z;context+=f['weighted_contribution']
            # No recentering after imputation: absent evidence must remain neutral.
            r['context_raw']=context;r['performance_score']=50+10*(.8*r['base_z']+.2*context)
        for r in group:r['performance_percentile']=100*(sum(x['performance_score']<r['performance_score'] for x in group)+.5*sum(x['performance_score']==r['performance_score'] for x in group))/len(group)
    for r in records:del r['_features']
    write(out/'performance_scores_v4.csv',records);write(out/'feature_contributions.csv',features)
    write(out/'performance_scores_2026_v4.csv',[r for r in records if r['season']=='2026'])
    summary=[]
    for year,role in sorted({(r['season'],r['role']) for r in records}):
        group=[r for r in records if (r['season'],r['role'])==(year,role)]
        summary.append(dict(season=year,role=role,threshold_eligible=sum(r['threshold_eligible']=='true' for r in group),scored=sum(r['performance_score']!='' for r in group),with_neutral_imputation=sum(r['performance_score']!='' and r['context_missing_weight']>0 for r in group)))
    write(out/'score_summary.csv',summary)
    # Reference only: inherited runners have no weight in v4 scores.
    write(out/'inherited_runner_reference.csv',[r for r in read(v3/'player_features.csv') if r['feature']=='inherited_stranding'])
    from evaluate_broad_cohorts import evaluate_broad
    disputed=set()
    for path in (DATA/'02_players').glob('profile_salary_review_*.csv'):
        disputed.update((e['player_id'],e['season']) for e in read(path) if e['application_status']=='conflict_existing_retained')
    for p in players:
        if (p['player_id'],p['season']) in disputed:p['salary_type']='unresolved_salary_evidence'
    values,diagnostics,adjustments=evaluate_broad(records,players)
    write(out/'value_position_adjustments.csv',adjustments)
    record_lookup={(r['player_id'],r['season'],r['role']):r for r in records}
    for r in values:
        source=record_lookup[(r['player_id'],r['season'],r['role'])]
        for name in ('model_status','context_observed_weight','context_missing_weight','context_no_opportunity_weight'):r[name]=source[name]
    write(out/'value_candidates_v4.csv',values);write(out/'value_group_diagnostics_v4.csv',diagnostics)
    write(out/'value_candidates_2026_v4.csv',[r for r in values if r['season']=='2026'])
    print(summary);print('2026 value',sum(r['season']=='2026' and r['standardized_gap']!='' for r in values))
if __name__=='__main__':main()
