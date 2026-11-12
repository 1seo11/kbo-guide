"""Position-adjust first, then compare annual pay in broad career/contract groups."""
import collections,statistics
from compare_value_candidates import evaluate

POSITION_PRIOR=10

def evaluate_broad(scores,players):
    role_pools=collections.defaultdict(list);positions=collections.defaultdict(list)
    for r in scores:
        if r['performance_score'] and r.get('primary_position_status')=='verified_official_season_usage' and r.get('primary_position'):
            key=(r['season'],r['role']);role_pools[key].append(float(r['performance_score']))
            positions[key+(r['primary_position'],)].append(float(r['performance_score']))
    transformed=[];evidence=[];original={}
    for r in scores:
        copy=dict(r);key=(r['player_id'],r['season'],r['role']);original[key]=r;offset=0;n=0;role_mean='';position_mean=''
        if r['performance_score'] and r.get('primary_position_status')=='verified_official_season_usage' and r.get('primary_position'):
            group=positions[(r['season'],r['role'],r['primary_position'])];n=len(group)
            role_mean=statistics.mean(role_pools[(r['season'],r['role'])]);position_mean=statistics.mean(group)
            if r['role']=='batter':offset=(position_mean-role_mean)*n/(n+POSITION_PRIOR)
            copy['performance_score']=str(float(r['performance_score'])-offset)
            copy['primary_position']='ALL_POSITIONS'
        transformed.append(copy)
        evidence.append(dict(player_id=r['player_id'],season=r['season'],role=r['role'],primary_position=r.get('primary_position',''),performance_score=r['performance_score'],position_sample=n,role_mean=role_mean,position_mean=position_mean,position_prior=POSITION_PRIOR,position_adjustment=offset if r['performance_score'] else '',value_performance_score=copy['performance_score']))
    rows,diagnostics=evaluate(transformed,players,performance_reference_all=True)
    ev={(r['player_id'],r['season'],r['role']):r for r in evidence}
    position_ranks=collections.defaultdict(list)
    for r in rows:
        key=(r['player_id'],r['season'],r['role']);s=original[key];e=ev[key]
        r.update(primary_position=s.get('primary_position',''),performance_score=s['performance_score'],value_performance_score=e['value_performance_score'],position_adjustment=e['position_adjustment'],position_sample=e['position_sample'],value_method='broad_cohort_position_adjusted_v1',position_value_rank='',position_value_n='')
        if r['standardized_gap']!='':position_ranks[(r['season'],r['role'],r['primary_position'])].append(r)
    for group in position_ranks.values():
        for r in group:r.update(position_value_rank=1+sum(x['standardized_gap']>r['standardized_gap'] for x in group),position_value_n=len(group))
    return rows,diagnostics,evidence
