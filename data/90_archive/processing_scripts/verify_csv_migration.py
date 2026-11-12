"""One-time migration audit against preserved pre-CSV snapshots."""
import csv,json,math
from pathlib import Path
from calculate_scores_csv import read,write,DEFAULT

def main():
    audit=DEFAULT.parent/'data-audit';checks=[]
    expected=json.loads((audit/'player-dataset/player_seasons.json').read_text(encoding='utf-8'))
    actual=read(DEFAULT/'player_seasons.csv')
    lookup={(r['player_id'],int(r['season'])):r for r in actual}
    assert len(lookup)==len(expected)==len(actual)
    for r in expected:
        a=lookup[(r['player_id'],r['season'])]
        for f in ('season_name','first_pro_join_year','elapsed_years','salary_amount','salary_currency','photo_url'):
            assert a[f]==('' if r[f] is None else str(r[f])),(r['player_id'],f)
    checks.append({'check':'player_values_and_nulls','status':'passed','rows':len(actual)})
    source=json.loads((audit/'play-score-v2/player_scores.json').read_text(encoding='utf-8'))
    scores=read(DEFAULT/'performance_scores.csv');sl={(r['player_id'],r['season'],r['role']):r for r in scores}
    assert len(sl)==len(source)==len(scores)
    for r in source:
        a=sl[(r['player_id'],r['season'],r['role'])]
        for f in ('performance_score','performance_percentile'):
            if r[f] is None:assert a[f]==''
            else:assert math.isclose(float(a[f]),r[f],rel_tol=1e-12,abs_tol=1e-10)
        assert a['ROI']==a['tier']==''
    checks.append({'check':'default_CSV_recalculation_matches_v2','status':'passed','rows':len(scores)})
    for p in DEFAULT.glob('*.csv'):
        assert p.read_bytes().startswith(b'\xef\xbb\xbf')
        with p.open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.reader(f));assert rows and all(len(r)==len(rows[0]) for r in rows)
    checks.append({'check':'utf8_BOM_and_column_widths','status':'passed','rows':len(list(DEFAULT.glob('*.csv')))})
    write(DEFAULT/'migration_validation.csv',checks)
    print(checks)
if __name__=='__main__':main()
