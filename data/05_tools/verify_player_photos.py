"""Verify downloaded bytes and every CSV photo association."""
import csv,hashlib,io
from pathlib import Path
from PIL import Image
DATA=Path(__file__).resolve().parents[1]
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def main():
    manifest=read(DATA/'02_players/photo_manifest.csv');people={r['player_id']:r for r in manifest};assert len(people)==len(manifest)
    valid={}
    for r in manifest:
        if r['status']!='downloaded_verified_identity':continue
        p=DATA/r['photo_path'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
        with Image.open(io.BytesIO(raw)) as im:
            assert im.size==(int(r['width']),int(r['height']));im.verify()
        assert r['player_id'] in p.name and '/'+r['photo_season']+'/' in r['photo_path']
        assert r['profile_name']==r['name'] and r['profile_birth']
        valid[r['player_id']]=r
    rows=read(DATA/'02_players/player_seasons.csv');before=read(DATA/'02_players/player_seasons.before_photos.csv');assert len(rows)==len(before)
    orig={(r['player_id'],r['season']):r for r in before};matches=read(DATA/'02_players/player_photo_matches.csv');lookup={(r['player_id'],r['season']):r for r in matches}
    assert len(lookup)==len(rows)
    for r in rows:
        key=(r['player_id'],r['season'])
        for k,v in orig[key].items():
            if k not in ('photo_local_path','display_photo_local_path','display_photo_season','photo_match_type'):assert r[k]==v
        for k,v in lookup[key].items():assert r[k]==v
        if r['display_photo_local_path']:
            m=valid[r['player_id']];assert r['display_photo_local_path']==m['photo_path'] and r['kbo_id']==m['kbo_id'] and r['birth']==m['profile_birth']
            assert r['photo_match_type']==('season_photo' if r['season']==m['photo_season'] else 'current_profile_fallback')
        if r['photo_local_path']:assert r['season']==r['display_photo_season'] and r['photo_match_type']=='season_photo'
    report=[{'check':'image_files_hash_and_decode','status':'passed','count':len(valid)},
        {'check':'all_season_photo_matches','status':'passed','count':len(rows)},
        {'check':'original_nonphoto_columns_preserved','status':'passed','count':len(rows)}]
    with (DATA/'02_players/photo_validation.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['check','status','count']);w.writeheader();w.writerows(report)
    print(report)
if __name__=='__main__':main()
