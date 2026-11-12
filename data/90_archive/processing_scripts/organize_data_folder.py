"""Non-destructive consolidation, CSV conversion, and SHA256 inventory."""
import csv,hashlib,json,shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];DEST=ROOT/'data';AUDIT=ROOT/'kbo/data-audit';CSV=ROOT/'kbo/data-csv'
ledger=[]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def copy(src,relative):
    dst=DEST/relative;dst.parent.mkdir(parents=True,exist_ok=True);digest=sha(src)
    if dst.exists():
        if sha(dst)!=digest:raise ValueError('Existing different file, preserved: '+str(dst))
    else:shutil.copy2(src,dst)
    if sha(dst)!=digest:raise ValueError('Copy verification failed '+str(dst))
    ledger.append({'path':str(dst.relative_to(DEST)),'source':str(src.relative_to(ROOT)),'bytes':dst.stat().st_size,'sha256':digest,'operation':'verified_copy','rows':''})
def flat(r,prefix=''):
    out={}
    for k,v in r.items():
        key=prefix+k
        if isinstance(v,dict):out.update(flat(v,key+'.'))
        elif isinstance(v,list):out[key]=json.dumps(v,ensure_ascii=False)
        else:out[key]=v
    return out
def objects(src):
    if src.suffix=='.jsonl':
        with src.open(encoding='utf-8') as f:
            for line in f:
                if line.strip():yield json.loads(line)
    else:
        data=json.loads(src.read_text(encoding='utf-8'))
        if not isinstance(data,list):raise ValueError('Expected records '+str(src))
        yield from data
def convert(src,relative):
    columns={};count=0
    for r in objects(src):columns.update(dict.fromkeys(flat(r)));count+=1
    dst=DEST/relative;dst.parent.mkdir(parents=True,exist_ok=True)
    temp=dst.with_suffix('.building.csv')
    with temp.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(columns));writer.writeheader()
        for r in objects(src):writer.writerow({k:('true' if v else 'false') if isinstance(v,bool) else v for k,v in flat(r).items()})
    with temp.open(encoding='utf-8-sig',newline='') as f:
        assert sum(1 for _ in csv.DictReader(f))==count
    if dst.exists() and sha(dst)!=sha(temp):raise ValueError('Existing different CSV preserved '+str(dst))
    temp.replace(dst)
    ledger.append({'path':str(dst.relative_to(DEST)),'source':str(src.relative_to(ROOT)),'bytes':dst.stat().st_size,'sha256':sha(dst),'operation':'json_to_csv','rows':count})
    print('converted',relative,count,flush=True)
def main():
    DEST.mkdir(exist_ok=True)
    if shutil.disk_usage(DEST).free<4*1024**3:raise ValueError('Need at least 4 GB free for verified copies')
    for p in ROOT.glob('*pitch_by_pitch*.csv'):copy(p,Path('01_raw_games')/p.name)
    for name in ['player_seasons.csv','player_season_teams.csv','career_evidence.csv','position_observations.csv','enrichment_queue.csv']:copy(CSV/name,Path('02_players')/name)
    copy(CSV/'official_metrics.csv',Path('03_curated_games/official_metrics.csv'))
    for name in ['performance_inputs.csv','score_settings.csv','performance_scores.csv','score_summary.csv']:copy(CSV/name,Path('04_scores')/name)
    copy(ROOT/'kbo/tools/calculate_scores_csv.py',Path('05_tools/calculate_scores_csv.py'))
    for source,target in [
        ('curated-pa-v2/plate_appearances.jsonl','plate_appearances.csv'),
        ('risp-validation/events.jsonl','situation_events.csv'),
        ('curated-pa-v2/games.json','games.csv'),
        ('curated-pa-v2/game_comparisons.json','game_comparisons.csv'),
        ('curated-pa-v2/batter_metric_eligibility.json','batter_metric_eligibility.csv'),
        ('curated-pa-v2/official_pitcher_season_totals.json','official_pitcher_season_totals.csv'),
        ('player-master/game_analysis_policy.json','game_analysis_policy.csv')]:
        convert(AUDIT/source,Path('03_curated_games')/target)
    convert(AUDIT/'play-score-v2/context_contributions.jsonl',Path('04_scores/context_contributions.csv'))
    convert(AUDIT/'play-score-v2/weight_sensitivity.json',Path('04_scores/weight_sensitivity.csv'))
    for name in ['KBO_Model.ipynb','kbo_player_roi_report.csv']:copy(ROOT/name,Path('90_archive/legacy_roi')/name)
    count=0
    for p in AUDIT.rglob('*'):
        if p.is_file():
            copy(p,Path('90_archive/data-audit')/p.relative_to(AUDIT));count+=1
            if count%2000==0:print('archived_verified',count,flush=True)
    for p in CSV.iterdir():
        if p.is_file():copy(p,Path('90_archive/csv_snapshot')/p.name)
    for p in (ROOT/'kbo/tools').iterdir():
        if p.is_file():copy(p,Path('90_archive/processing_scripts')/p.name)
    for p in (ROOT/'kbo/docs').glob('*.md'):copy(p,Path('90_archive/docs')/p.name)
    with (DEST/'file_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['path','source','bytes','sha256','operation','rows']);w.writeheader();w.writerows(ledger)
    print('DONE',len(ledger),'files',sum(r['bytes'] for r in ledger),'bytes',flush=True)
if __name__=='__main__':main()
