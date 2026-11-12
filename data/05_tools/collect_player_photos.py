"""Download KBO profile photos and match UUIDs; CSV metadata only."""
import concurrent.futures as cf,csv,datetime as dt,gzip,hashlib,html,io,re,time,urllib.request,urllib.parse
from pathlib import Path
from PIL import Image

DATA=Path(__file__).resolve().parents[1];PLAYERS=DATA/'02_players/player_seasons.csv';DEST=DATA/'02_players/photos';LOG=DATA/'02_players/photo_manifest.csv'
FIELDS=['player_id','kbo_id','name','profile_url','profile_name','profile_birth','photo_url','photo_season','photo_path','status','sha256','width','height','fetched_at','error']
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows,fields):
    tmp=p.with_suffix('.tmp.csv')
    with tmp.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    tmp.replace(p)
def request(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.koreabaseball.com/'}),timeout=25) as r:
                b=r.read(20*1024*1024+1)
                if len(b)>20*1024*1024:raise ValueError('Response too large')
                return b
        except Exception:
            if i==2:raise
            time.sleep(i+1)
def field(text,name):
    m=re.search(r'<span[^>]*id="[^"]*_'+name+r'"[^>]*>(.*?)</span>',text,re.S)
    return html.unescape(re.sub('<[^>]+>','',m[1])).strip() if m else ''
def fetch(p):
    r=dict.fromkeys(FIELDS,'');r.update(player_id=p['player_id'],kbo_id=p['kbo_id'],name=p['current_name'],profile_url=p['career_source_url'],fetched_at=dt.datetime.now(dt.timezone.utc).isoformat())
    if p['identity_status']!='verified_id_name_birth' or not p['kbo_id']:
        r['status']='identity_review';return r
    try:
        url=r['profile_url']
        if urllib.parse.urlparse(url).hostname!='www.koreabaseball.com':raise ValueError('Unexpected profile host')
        raw=request(url);text=raw.decode('utf-8-sig');r['profile_name']=field(text,'lblName');r['profile_birth']=re.sub(r'\D','',field(text,'lblBirthday'))
        (DEST/'profile_pages'/f"{p['player_id']}.html.gz").write_bytes(gzip.compress(raw))
        if r['profile_name']!=p['current_name'] or r['profile_birth']!=p['birth']:
            r['status']='profile_identity_changed';return r
        m=re.search(r'<img[^>]*id="[^"]*_imgProgile"[^>]*\ssrc="([^"]+)"',text)
        if not m:r['status']='photo_not_provided';return r
        photo=urllib.parse.urljoin(url,html.unescape(m[1]));r['photo_url']=photo
        parsed=urllib.parse.urlparse(photo);m=re.search(r'/middle/(\d{4})/(\d+)\.',parsed.path)
        if not m or m[2]!=p['kbo_id']:r['status']='placeholder_or_unmatched_photo';return r
        if parsed.scheme!='https' or not (parsed.hostname.endswith('.naverncp.com') or parsed.hostname.endswith('.ntruss.com') or parsed.hostname.endswith('.koreabaseball.com')):raise ValueError('Unexpected image host')
        r['photo_season']=m[1];image=request(photo)
        with Image.open(io.BytesIO(image)) as im:
            w,h=im.size;fmt=im.format;im.verify()
        if min(w,h)<40 or fmt not in ('JPEG','PNG','GIF','WEBP'):raise ValueError('Invalid portrait image')
        extension={'JPEG':'jpg','PNG':'png','GIF':'gif','WEBP':'webp'}[fmt]
        path=DEST/m[1]/(p['player_id']+'.'+extension);path.parent.mkdir(exist_ok=True);path.write_bytes(image)
        r.update(photo_path=path.relative_to(DATA).as_posix(),sha256=hashlib.sha256(image).hexdigest(),width=w,height=h,status='downloaded_verified_identity')
        time.sleep(.15)
    except Exception as exc:r.update(status='fetch_error',error=str(exc))
    return r
def main():
    (DEST/'profile_pages').mkdir(parents=True,exist_ok=True);rows=read(PLAYERS);people={r['player_id']:r for r in rows}
    results={r['player_id']:r for r in read(LOG)} if LOG.exists() else {}
    todo=[]
    for pid,p in people.items():
        r=results.get(pid);target=DATA/r['photo_path'] if r and r['photo_path'] else None
        if r and r['status']=='downloaded_verified_identity' and target and target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==r['sha256']:continue
        todo.append(p)
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        for n,r in enumerate(pool.map(fetch,todo),1):
            results[r['player_id']]=r
            if n%25==0:write(LOG,list(results.values()),FIELDS);print('photos',n,'/',len(todo),flush=True)
    # Shared bytes across different IDs may be a placeholder: keep for review, not automatic assignment.
    hashes={}
    for r in results.values():
        if r['status']=='downloaded_verified_identity':hashes.setdefault(r['sha256'],[]).append(r)
    for group in hashes.values():
        if len(group)>1:
            for r in group:r['status']='shared_image_review'
    write(LOG,list(results.values()),FIELDS)
    matches=[]
    for p in rows:
        r=results[p['player_id']];valid=r['status']=='downloaded_verified_identity';exact=valid and str(r['photo_season'])==p['season']
        p['photo_local_path']=r['photo_path'] if exact else ''
        p['display_photo_local_path']=r['photo_path'] if valid else ''
        p['display_photo_season']=r['photo_season'] if valid else ''
        p['photo_match_type']='season_photo' if exact else 'current_profile_fallback' if valid else r['status']
        matches.append({k:p[k] for k in ['player_id','season','season_name','kbo_id','photo_local_path','display_photo_local_path','display_photo_season','photo_match_type']})
    backup=PLAYERS.with_name('player_seasons.before_photos.csv')
    if not backup.exists():backup.write_bytes(PLAYERS.read_bytes())
    write(PLAYERS,rows,list(rows[0]));write(DATA/'02_players/player_photo_matches.csv',matches,list(matches[0]))
    counts={s:sum(r['status']==s for r in results.values()) for s in sorted({r['status'] for r in results.values()})}
    print(counts,flush=True)
    print('season_matches',sum(r['photo_match_type']=='season_photo' for r in matches),'fallbacks',sum(r['photo_match_type']=='current_profile_fallback' for r in matches),flush=True)
if __name__=='__main__':main()
