"""Experimental within-cohort value models. Never writes canonical ROI/tier."""
import collections, math, statistics
from assign_value_cohorts import DATA, read, write

MIN_N=5
MIN_COVERAGE=.5
MODELS=('relative_ratio','standardized_gap','salary_residual')

def evaluate(scores, players, *, performance_reference_all=False):
    lookup={(p['player_id'],p['season']):p for p in players}
    groups=collections.defaultdict(list); output=[]; seen=set()
    for s in scores:
        identity=(s['player_id'],s['season'],s['role'])
        if identity in seen:raise ValueError('Duplicate player-season-role')
        seen.add(identity)
        p=lookup[identity[:2]]
        r={k:s.get(k,'') for k in ('player_id','season','role','name','primary_position','value_cohort','performance_score')}
        r.update(salary_amount=p['salary_amount'],salary_currency=p['salary_currency'],salary_type=p['salary_type'],group_key='',group_n='',salary_coverage='',hold_reasons='')
        for m in MODELS:r[m]='';r[m+'_rank']=''
        reasons=[]
        if not s['performance_score']:reasons.append('performance_unavailable')
        if not s.get('primary_position'):reasons.append('position_missing')
        if s.get('value_cohort_status')!='assigned':reasons.append('cohort_unverified')
        if s.get('primary_position_status')!='verified_official_season_usage':reasons.append('position_unverified')
        if reasons:r['hold_reasons']='|'.join(reasons)
        else:
            # Coverage denominator includes qualified players whose salary is missing.
            key=tuple(s[k] for k in ('season','role','primary_position','value_cohort'))
            groups[key].append(r)
        output.append(r)
    diagnostics=[]
    for base, rows in sorted(groups.items()):
        annual=[r for r in rows if r['salary_amount'] and r['salary_type']=='annual_salary' and r['salary_currency']]
        currencies=sorted({r['salary_currency'] for r in annual}) or ['']
        # All missing salaries remain in the denominator; conservative if currencies mix.
        for currency in currencies:
            peers=[r for r in annual if r['salary_currency']==currency and float(r['salary_amount'])>0]
            n=len(peers);coverage=n/len(rows);key='|'.join((*base,currency,'annual_salary'))
            reasons=[]
            if n<MIN_N:reasons.append('group_below_5')
            if coverage<MIN_COVERAGE:reasons.append('salary_coverage_below_50pct')
            ps=[float(r['performance_score']) for r in peers];logs=[math.log(float(r['salary_amount'])) for r in peers]
            pstd=statistics.pstdev(ps) if ps else 0;lstd=statistics.pstdev(logs) if logs else 0
            if not pstd or not lstd:reasons.append('zero_variance')
            if ps and min(ps)<=0:reasons.append('nonpositive_performance_ratio')
            diagnostics.append(dict(group_key=key,qualified_players=len(rows),annual_salary_known=n,salary_coverage=coverage,status='held' if reasons else 'experimental',hold_reasons='|'.join(reasons)))
            for r in peers:r.update(group_key=key,group_n=n,salary_coverage=coverage,hold_reasons='|'.join(reasons))
            if reasons:continue
            pm=statistics.mean(ps);lm=statistics.mean(logs);sm=statistics.mean(float(r['salary_amount']) for r in peers)
            reference=[float(r['performance_score']) for r in rows] if performance_reference_all else ps
            reference_mean=statistics.mean(reference);reference_std=statistics.pstdev(reference)
            slope=sum((l-lm)*(p-pm) for l,p in zip(logs,ps))/sum((l-lm)**2 for l in logs)
            for r,p,l in zip(peers,ps,logs):
                r['relative_ratio']=100*(p/pm)/(float(r['salary_amount'])/sm)
                r['standardized_gap']=(p-reference_mean)/reference_std-(l-lm)/lstd if reference_std else ''
                # Residual in performance SD units; descriptive fit, not causal value.
                r['salary_residual']=(p-(pm+slope*(l-lm)))/pstd
            for model in MODELS:
                for r in peers:r[model+'_rank']=1+sum(x[model]>r[model] for x in peers)
        for r in rows:
            if not r['salary_amount']:r['hold_reasons']='salary_missing'
            elif r['salary_type']!='annual_salary':r['hold_reasons']='partial_or_nonannual_salary'
            elif not r['salary_currency']:r['hold_reasons']='currency_missing'
            elif float(r['salary_amount'])<=0:r['hold_reasons']='nonpositive_salary'
    return output,diagnostics

def main():
    players=read(DATA/'02_players/player_seasons.csv')
    # Keep canonical salary evidence intact, but hold disputed amounts in experiments.
    disputed=set()
    for path in (DATA/'02_players').glob('profile_salary_review_*.csv'):
        disputed.update((e['player_id'],e['season']) for e in read(path) if e['application_status']=='conflict_existing_retained')
    for p in players:
        if (p['player_id'],p['season']) in disputed:p['salary_type']='unresolved_salary_evidence'
    rows,diagnostics=evaluate(read(DATA/'04_scores/performance_scores.csv'),players)
    write(DATA/'04_scores/value_candidates.csv',rows)
    current=max(r['season'] for r in rows)
    write(DATA/f'04_scores/value_candidates_{current}.csv',[r for r in rows if r['season']==current])
    write(DATA/'04_scores/value_group_diagnostics.csv',diagnostics)
    priorities=[]
    by_group={}
    for d in diagnostics:
        base='|'.join(d['group_key'].split('|')[:4])
        if base not in by_group or d['annual_salary_known']>by_group[base]['annual_salary_known']:by_group[base]=d
    for r in rows:
        if r['hold_reasons']!='salary_missing':continue
        base='|'.join(r[k] for k in ('season','role','primary_position','value_cohort'));d=by_group[base]
        target=max(MIN_N,math.ceil(MIN_COVERAGE*d['qualified_players']))
        priorities.append(dict(player_id=r['player_id'],season=r['season'],name=r['name'],role=r['role'],primary_position=r['primary_position'],value_cohort=r['value_cohort'],qualified_group_players=d['qualified_players'],largest_same_currency_salary_sample=d['annual_salary_known'],additional_same_currency_salaries_for_threshold=max(0,target-d['annual_salary_known']),priority='expand_existing_group' if d['status']=='experimental' else 'unlock_group',salary_source_url=lookup_source(players,r)))
    priorities.sort(key=lambda r:(r['additional_same_currency_salaries_for_threshold'],r['season'],r['name']))
    if priorities:write(DATA/'02_players/value_salary_collection_queue.csv',priorities)
    summary=[]
    for season in sorted({r['season'] for r in rows}):
        group=[r for r in rows if r['season']==season];scored=[r for r in group if r['standardized_gap']!='']
        summary.append(dict(season=season,player_role_rows=len(group),performance_available=sum(bool(r['performance_score']) for r in group),value_experimental=len(scored),group_count=len({r['group_key'] for r in scored}),rank_disagreement=sum(len({r[m+'_rank'] for m in MODELS})>1 for r in scored),official_ROI_written=0))
    write(DATA/'04_scores/value_candidate_summary.csv',summary)
    print(summary)

def lookup_source(players,row):
    return next(p.get('profile_url','') or p.get('salary_source_url','') for p in players if p['player_id']==row['player_id'] and p['season']==row['season'])
if __name__=='__main__':main()
