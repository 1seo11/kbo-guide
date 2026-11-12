"""Recompute experimental performance from CSV only; no database or web calls."""
import argparse,collections as C,csv,math,statistics
from pathlib import Path
from assign_value_cohorts import cohort

CANONICAL=Path(__file__).resolve().parents[2]/'data'/'04_scores'
DEFAULT=CANONICAL if CANONICAL.exists() else Path(__file__).resolve().parents[1]/'data-csv'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def number(v):
    if v=='':return None
    n=float(v)
    if not math.isfinite(n):raise ValueError('Non-finite number')
    return n
def calculate(rows,settings):
    weight=settings['context_weight'];assert 0<=weight<=1
    assert 0<=settings['minimum_context_coverage']<=1 and settings['minimum_risp_opportunities']>=0
    groups=C.defaultdict(list);output=[];keys=set()
    for source in rows:
        r=dict(source);key=(r['player_id'],r['season'],r['role'])
        r['value_cohort'],r['value_cohort_status']=cohort(r.get('contract_category',''),r.get('contract_category_status',''),r.get('elapsed_years',''))
        r['value_comparison_key']='|'.join((r['season'],r['role'],r.get('primary_position',''),r['value_cohort'])) if r.get('primary_position') and r['value_cohort'] else ''
        if key in keys:raise ValueError('Duplicate player-season-role')
        keys.add(key)
        for k in ('base_raw','context_raw','context_PA_coverage','risp_opportunities'):r[k]=number(r[k])
        reasons=[s for s in r['score_hold_reasons'].split('|') if s]
        if r['score_eligible'] not in ('true','false'):raise ValueError('Invalid eligibility')
        if r['score_eligible']=='false':reasons.append('upstream_sample_or_evidence_ineligible')
        if r['base_raw'] is None or r['context_raw'] is None:reasons.append('missing_component')
        if r['context_PA_coverage'] is None or not settings['minimum_context_coverage']<=r['context_PA_coverage']<=1:reasons.append('context_coverage')
        if r['risp_opportunities'] is None or r['risp_opportunities']<settings['minimum_risp_opportunities']:reasons.append('RISP_sample')
        r.update(performance_score=None,performance_percentile=None,base_z=None,context_z=None,context_weight=weight,
            ROI=None,tier=None,ROI_status='salary_position_contract_cohort_validation_required',calculation_hold_reasons='|'.join(dict.fromkeys(reasons)))
        output.append(r)
        if not reasons:groups[(r['season'],r['role'])].append(r)
    for group in groups.values():
        if len(group)<2:
            for r in group:r['calculation_hold_reasons']='insufficient_comparison_group'
            continue
        bm=statistics.mean(r['base_raw'] for r in group);bs=statistics.pstdev(r['base_raw'] for r in group)
        cm=statistics.mean(r['context_raw'] for r in group);cs=statistics.pstdev(r['context_raw'] for r in group)
        if not bs or not cs:
            for r in group:r['calculation_hold_reasons']='zero_group_variance'
            continue
        for r in group:
            r['base_z']=(r['base_raw']-bm)/bs;r['context_z']=(r['context_raw']-cm)/cs
            r['performance_score']=settings['score_center']+settings['score_scale']*((1-weight)*r['base_z']+weight*r['context_z'])
        for r in group:
            r['performance_percentile']=100*(sum(x['performance_score']<r['performance_score'] for x in group)+.5*sum(x['performance_score']==r['performance_score'] for x in group))/len(group)
    return output
def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--directory',type=Path,default=DEFAULT);args=ap.parse_args()
    settings={r['parameter']:float(r['value']) for r in read(args.directory/'score_settings.csv')}
    result=calculate(read(args.directory/'performance_inputs.csv'),settings)
    write(args.directory/'performance_scores.csv',result)
    summary=[]
    for year,role in sorted({(r['season'],r['role']) for r in result}):
        group=[r for r in result if (r['season'],r['role'])==(year,role)]
        summary.append({'season':year,'role':role,'rows':len(group),'scored':sum(r['performance_score'] is not None for r in group),'ROI_scored':0,'tier_assigned':0})
    write(args.directory/'score_summary.csv',summary)
    print(f'CSV inputs -> {len(result)} rows, {sum(r["performance_score"] is not None for r in result)} scores')
if __name__=='__main__':main()
