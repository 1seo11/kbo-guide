"""Verify organized CSV conversions and complete archive inventory."""
import csv,json,itertools
from pathlib import Path
from organize_data_folder import ROOT,DEST,AUDIT,flat,objects,sha

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def cell(v):
    if v is None:return ''
    if isinstance(v,bool):return 'true' if v else 'false'
    return str(v)
def main():
    manifest=read(DEST/'file_manifest.csv');paths={r['path'] for r in manifest}
    assert len(paths)==len(manifest)
    archived={r['source'] for r in manifest if r['path'].replace('\\','/').startswith('90_archive/data-audit/')}
    expected={str(p.relative_to(ROOT)) for p in AUDIT.rglob('*') if p.is_file()}
    assert archived==expected, 'Archive inventory differs'
    checks=[{'check':'all_prior_audit_files_archived','status':'passed','count':len(expected)}]
    converted_rows=0
    for r in manifest:
        target=DEST/r['path'];assert target.exists() and target.stat().st_size==int(r['bytes'])
        if r['operation']=='json_to_csv':
            assert sha(target)==r['sha256'];count=0
            with target.open(encoding='utf-8-sig',newline='') as f:
                for original,row in itertools.zip_longest(objects(ROOT/r['source']),csv.DictReader(f)):
                    assert original is not None and row is not None
                    original=flat(original)
                    assert all(row[k]==cell(v) for k,v in original.items())
                    assert all(v=='' for k,v in row.items() if k not in original)
                    count+=1
            assert count==int(r['rows']);converted_rows+=count
    checks.append({'check':'converted_CSV_every_value_matches_source','status':'passed','count':converted_rows})
    players=read(DEST/'02_players/player_seasons.csv');teams=read(DEST/'02_players/player_season_teams.csv');scores=read(DEST/'04_scores/performance_scores.csv')
    keys={(p['player_id'],p['season']) for p in players};assert len(keys)==len(players)
    assert all((r['player_id'],r['season']) in keys for r in teams+scores)
    scorekeys={(r['player_id'],r['season'],r['role']) for r in scores};assert len(scorekeys)==len(scores)
    assert all(r['ROI']==r['tier']=='' for r in scores)
    checks.append({'check':'player_season_team_score_keys','status':'passed','count':len(scores)})
    checks.append({'check':'files_verified_during_copy_and_inventory','status':'passed','count':len(manifest)})
    with (DEST/'organization_validation.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['check','status','count']);w.writeheader();w.writerows(checks)
    print(json.dumps({'checks':checks,'bytes':sum(int(r['bytes']) for r in manifest)},ensure_ascii=False))
if __name__=='__main__':main()
