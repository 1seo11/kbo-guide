"""CSV-only contextual model, separate from v2. Conservative runner tracking."""
import collections as C,csv,json,statistics
from assign_value_cohorts import DATA,read,write

HITS={'1B','2B','3B','HR'}
def bases(r,which):return tuple(json.loads(r[which+'.bases']))
def removed_result(before,after,runs,out_delta,hr=False):
    """Return labels known to score/out; never guess mixed scoring/out removals."""
    removed=set(before)-set(after)-{0}
    if not removed:return {},''
    if runs==0 and out_delta>=len(removed):return {b:0 for b in removed},''
    if runs==len(removed)+int(hr) and out_delta==0:return {b:1 for b in removed},''
    return {},'ambiguous_runner_disappearance'

def third_success(r):
    b=bases(r,'before');a=bases(r,'after');runner=b[2]
    if runner in a:return 0
    if r['official_outcome']=='HR':return 1
    runs=int(r['runs_during_play']);delta=int(r['after.outs'])-int(r['before.outs'])
    result,_=removed_result(b,a,runs,delta,r['official_outcome']=='HR')
    if runner in result:return result[runner]
    # A sacrifice/out with RBI, no extra runner out and exactly one disappearing runner.
    gone=set(b)-set(a)-{0}
    if r['official_outcome'] in {'SF','SH','OUT'} and delta==1 and gone=={runner} and runs==1 and r['rbi_verified']=='true' and int(r['rbi_delta'])==1 and '병살' not in r['source_result_text']:return 1
    return None

def collect_events(rows,roles):
    features=[];third_review=[];segments=[];state={};active={}
    def finish(key,reason):
        seg=active.pop(key,None)
        if seg:
            seg['end_reason']=reason
            if seg['pending']:seg['issues'].add('unresolved_at_pitcher_exit')
            seg['status']='verified_PA_transition' if not seg['issues'] else 'held'
            seg['pending']='|'.join(map(str,sorted(seg['pending'])))
            seg['issues']='|'.join(sorted(seg['issues']));segments.append(seg)
    for r in rows:
        year=r['season'];pid=r['batter_player_id'];role=roles.get((r['event_pitcher_id'],year));b=bases(r,'before');a=bases(r,'after')
        if r['batter_eligible']=='true' and r['has_error']=='false' and '고의' not in r['source_result_text']:
            mask=sum(1<<i for i,v in enumerate(b) if v);outs=int(r['before.outs'])
            if outs<2 and b[0]:
                features.append(dict(event_id=r['event_id'],player_id=pid,season=year,role='batter',feature='gdp_avoidance',stratum=f'{outs}|{mask}',success=int('병살타' not in r['source_result_text']),source_file=r['source_inning_file']))
            if outs<2 and b[2]:
                success=third_success(r)
                if success is None:third_review.append(dict(event_id=r['event_id'],player_id=pid,season=year,role='batter',reason='third_runner_result_not_unique'))
                else:features.append(dict(event_id=r['event_id'],player_id=pid,season=year,role='batter',feature='third_conversion',stratum=f'{outs}|{mask}',success=success,source_file=r['source_inning_file']))
        key=(r['game_id'],r['inning'],r['batting_side']);prev=state.get(key)
        same_pitcher=prev and prev['event_pitcher_id']==r['event_pitcher_id']
        continuity=bool(prev and bases(prev,'after')==b and prev['after.outs']==r['before.outs'] and prev['after.home']==r['before.home'] and prev['after.away']==r['before.away'])
        if not same_pitcher:
            finish(key,'pitcher_changed')
            if any(b) and role=='reliever':
                seg=dict(segment_id=r['event_id'],player_id=r['event_pitcher_id'],season=year,role=role,stratum=f'{r["before.outs"]}|'+str(sum(1<<i for i,v in enumerate(b) if v)),opportunities=sum(bool(v) for v in b),successes=0,pending=set(b)-{0},issues=set(),source_file=r['source_inning_file'])
                if not continuity:seg['issues'].add('entry_state_gap')
                if r['single_pitcher']!='true':seg['issues'].add('mid_PA_pitcher_change')
                active[key]=seg
        seg=active.get(key)
        if seg:
            if same_pitcher and not continuity:seg['issues'].add('between_PA_state_gap')
            if r['pitcher_eligible']!='true':seg['issues'].add('unverified_PA_or_error')
            outcomes,issue=removed_result(b,a,int(r['runs_during_play']),int(r['after.outs'])-int(r['before.outs']),r['official_outcome']=='HR')
            disappeared=seg['pending'] & (set(b)-set(a))
            if disappeared and issue:seg['issues'].add(issue)
            for runner in disappeared:
                if runner in outcomes:
                    seg['successes']+=1-outcomes[runner];seg['pending'].remove(runner)
            if int(r['after.outs'])==3 and seg['pending']:
                # Remaining occupied bases at inning end are known stranded, unless prior gaps exist.
                seg['successes']+=len(seg['pending']);seg['pending'].clear()
            if not seg['pending']:finish(key,'inherited_runners_resolved')
        state[key]=r
    for key in list(active):finish(key,'half_inning_or_game_end')
    return features,third_review,segments

def main():
    root=DATA/'04_scores';out=root/'context_v3';out.mkdir(exist_ok=True)
    inputs=read(root/'performance_inputs.csv');roles={(r['player_id'],r['season']):r['role'] for r in inputs if r['role']!='batter'}
    with (DATA/'03_curated_games/situation_events.csv').open(encoding='utf-8-sig',newline='') as f:features,reviews,segments=collect_events(csv.DictReader(f),roles)
    write(out/'inherited_runner_segments.csv',segments)
    # Audit every inherited-runner opportunity, including rejected segments.
    for seg in segments:
        if seg['status']=='verified_PA_transition':features.append(dict(event_id=seg['segment_id'],player_id=seg['player_id'],season=seg['season'],role=seg['role'],feature='inherited_stranding',stratum=seg['stratum'],success=seg['successes']/seg['opportunities'],source_file=seg['source_file'],n=seg['opportunities']))
    for f in features:f.setdefault('n',1)
    # Seed a reusable CSV from already validated official boxscore extraction.
    appearance_path=DATA/'03_curated_games/pitcher_appearances.csv'
    if not appearance_path.exists():
        old=json.loads((DATA/'90_archive/data-audit/play-score-prototype/pitcher_appearances.json').read_text(encoding='utf-8'))
        write(appearance_path,[{k:r[k] for k in ('player_id','season','game_id','outs','ER','R','starter','source')} for r in old])
    appearances=read(appearance_path)
    for r in appearances:
        if r['starter']!='True':continue
        outs=int(r['outs']);runs=int(r['R'])
        # Smooth 5--7 inning workload credit, discounted by all runs allowed.
        quality=max(0,min(1,(outs-15)/6))*max(0,1-runs/4)
        features.append(dict(event_id=r['game_id']+':starter:'+r['player_id'],player_id=r['player_id'],season=r['season'],role=roles[(r['player_id'],r['season'])],feature='long_quality_start',stratum='starter_appearance',success=quality,source_file='03_curated_games/pitcher_appearances.csv',n=1))
    totals=C.defaultdict(C.Counter);pools=C.defaultdict(C.Counter)
    for f in features:
        key=(f['season'],f['role'],f['feature']);sk=key+(f['stratum'],)
        for d in (totals[sk],pools[key]):d['n']+=f['n'];d['success']+=f['success']*f['n']
    counts=C.defaultdict(C.Counter);audits=[]
    for f in features:
        key=(f['season'],f['role'],f['feature']);sk=key+(f['stratum'],);d=totals[sk] if totals[sk]['n']>=20 else pools[key];prob=d['success']/d['n']
        c=counts[(f['player_id'],f['season'],f['role'],f['feature'])];c['n']+=f['n'];c['success']+=f['success']*f['n'];c['expected']+=prob*f['n']
        audits.append(dict(f,baseline_probability=prob,baseline_n=d['n'],pooled_fallback=totals[sk]['n']<20))
    write(out/'feature_events.csv',audits)
    if reviews:write(out/'third_runner_review.csv',reviews)
    rows=[]
    for r in inputs:
        for feature in ('gdp_avoidance','third_conversion','inherited_stranding','long_quality_start'):
            c=counts[(r['player_id'],r['season'],r['role'],feature)];n=c['n'];prior=10 if feature=='long_quality_start' else 50
            rows.append(dict(player_id=r['player_id'],season=r['season'],role=r['role'],feature=feature,opportunities=n,successes=c['success'],expected_successes=c['expected'],centered_shrunk=(c['success']-c['expected'])*n/(n+prior) if n else '',prior=prior))
    write(out/'player_features.csv',rows)
    score_v3(inputs,rows,segments,reviews,out)
    from compare_value_candidates import evaluate
    players=read(DATA/'02_players/player_seasons.csv');disputed=set()
    for path in (DATA/'02_players').glob('profile_salary_review_*.csv'):
        disputed.update((e['player_id'],e['season']) for e in read(path) if e['application_status']=='conflict_existing_retained')
    for p in players:
        if (p['player_id'],p['season']) in disputed:p['salary_type']='unresolved_salary_evidence'
    values,diagnostics=evaluate(read(out/'performance_scores_v3.csv'),players)
    write(out/'value_candidates_v3.csv',values);write(out/'value_group_diagnostics_v3.csv',diagnostics)
    write(out/'value_candidates_2026_v3.csv',[r for r in values if r['season']=='2026'])
    summary=[dict(metric='feature_events',count=len(audits)),dict(metric='third_runner_held',count=len(reviews)),dict(metric='inherited_segments',count=len(segments)),dict(metric='inherited_segments_verified',count=sum(s['status']=='verified_PA_transition' for s in segments))]
    write(out/'validation_summary.csv',summary);print(summary)

def score_v3(inputs,features,segments,reviews,out):
    lookup={(r['player_id'],r['season'],r['role'],r['feature']):r for r in features}
    weights={'batter':{'two_strike':.5,'risp':.25,'gdp_avoidance':.125,'third_conversion':.125},'starter':{'risp':.5,'long_quality_start':.5},'reliever':{'risp':.5,'inherited_stranding':.5}}
    coverage=C.defaultdict(C.Counter)
    third_missing=C.Counter((r['player_id'],r['season'],r['role']) for r in reviews)
    for s in segments:
        c=coverage[(s['player_id'],s['season'],s['role'])];c['all']+=s['opportunities'];c['verified']+=s['opportunities']*(s['status']=='verified_PA_transition')
    result=[];groups=C.defaultdict(list)
    for old in inputs:
        r=dict(old);key=(r['player_id'],r['season'],r['role']);reason=[];values={}
        if r['score_eligible']!='true':reason.append('v2_base_sample_or_evidence_hold')
        for feature in weights[r['role']]:
            if feature in ('two_strike','risp'):value=r[feature+'_points'];n=None
            else:
                item=lookup[key+(feature,)];value=item['centered_shrunk'];n=item['opportunities']
                if feature=='third_conversion' and third_missing[key] and n/(n+third_missing[key])<.95:reason.append('third_tracking_coverage_below_95pct')
                if feature=='inherited_stranding':
                    c=coverage[key]
                    if c['all'] and c['verified']/c['all']<.95:reason.append('inherited_tracking_coverage_below_95pct')
                if n and n<(5 if feature=='long_quality_start' else 10):reason.append(feature+'_below_minimum_sample')
                if not n:
                    # Zero opportunities are neutral only if not lost to verification.
                    if feature=='inherited_stranding' and coverage[key]['all']:reason.append('inherited_feature_unavailable')
                    value=0
            if value=='':reason.append(feature+'_missing')
            values[feature]=float(value) if value!='' else None
        r.update(model_status='experimental_v3',performance_score='',performance_percentile='',context_raw='',ROI='',tier='',calculation_hold_reasons='|'.join(sorted(set(reason))))
        for feature in ('two_strike','risp','gdp_avoidance','third_conversion','inherited_stranding','long_quality_start'):r['v3_'+feature]=values.get(feature,'')
        result.append(r)
        if not reason:groups[(r['season'],r['role'])].append(r)
    for (_,role),group in groups.items():
        if len(group)<2:
            for r in group:r['calculation_hold_reasons']='insufficient_v3_role_group'
            continue
        columns=['base_raw']+['v3_'+f for f in weights[role]];zs={}
        for col in columns:
            vals=[float(r[col]) for r in group];mean=statistics.mean(vals);sd=statistics.pstdev(vals)
            zs[col]=[(v-mean)/sd if sd else 0 for v in vals]
        contexts=[sum(w*zs['v3_'+f][i] for f,w in weights[role].items()) for i in range(len(group))]
        cm=statistics.mean(contexts);cs=statistics.pstdev(contexts)
        for i,r in enumerate(group):
            r['context_raw']=contexts[i];r['v3_context_z']=(contexts[i]-cm)/cs if cs else 0
            r['performance_score']=50+10*(.8*zs['base_raw'][i]+.2*r['v3_context_z'])
        for r in group:r['performance_percentile']=100*(sum(x['performance_score']<r['performance_score'] for x in group)+.5*sum(x['performance_score']==r['performance_score'] for x in group))/len(group)
    for r in result:r.setdefault('v3_context_z','')
    write(out/'performance_scores_v3.csv',result)
    write(out/'score_summary.csv',[dict(season=y,role=role,rows=sum(r['season']==y and r['role']==role for r in result),scored=sum(r['season']==y and r['role']==role and r['performance_score']!='' for r in result)) for y,role in sorted({(r['season'],r['role']) for r in result})])
    print('v3 scored',sum(r['performance_score']!='' for r in result))
if __name__=='__main__':main()
