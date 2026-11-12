"""Cache KBO profile observations; never interpret a current salary as historical."""
import argparse,concurrent.futures,datetime as dt,gzip,hashlib,html,json,re,time,urllib.request
from validate_raw_games import OUT,dump

DEST=OUT/'player-master';CACHE=DEST/'profile-cache'
def parse_profile(text):
    def field(name):
        m=re.search(r'<span[^>]*id="[^"]*_'+name+r'"[^>]*>(.*?)</span>',text,re.S)
        return html.unescape(re.sub('<[^>]+>','',m[1])).strip() if m else None
    values={k:field(v) for k,v in {'name':'lblName','birthday':'lblBirthday','position':'lblPosition','career':'lblCareer','signing_bonus_raw':'lblPayment','salary_raw':'lblSalary','draft':'lblDraft','join_info':'lblJoinInfo'}.items()}
    values['birth']=re.sub(r'\D','',values['birthday'] or '') or None
    m=re.search(r'<img[^>]*id="[^"]*_imgProgile"[^>]*\ssrc="([^"]+)"',text)
    photo=html.unescape(m[1]) if m else None
    values['photo_url']='https:'+photo if photo and photo.startswith('//') else photo
    m=re.search(r'/middle/(\d{4})/',photo or '');values['photo_season']=int(m[1]) if m else None
    m=re.search(r'<h4[^>]*id="h4Team"[^>]*>(.*?)</h4>',text,re.S)
    values['observed_team']=html.unescape(re.sub('<[^>]+>','',m[1])).strip() if m else None
    m=re.match(r'^(\d{2}|\d{4})(?=[^\d]|$)',values['join_info'] or '')
    if m:
        n=int(m[1]);values['join_year']=n if len(m[1])==4 else 1900+n if n>=82 else 2000+n
    else:values['join_year']=None
    salary=(values['salary_raw'] or '').replace(',','').replace(' ','')
    m=re.fullmatch(r'(\d+(?:\.\d+)?)(만원|달러)',salary)
    values['salary_amount']=round(float(m[1])*(10000 if m[2]=='만원' else 1)) if m else None
    values['salary_currency']=('KRW' if m[2]=='만원' else 'USD') if m else None
    values['salary_season']=None
    return values

def fetch(item):
    code,role=item;path=CACHE/(code+'.json.gz')
    if path.exists():return True
    url=f'https://www.koreabaseball.com/Record/Player/{role}Detail/Basic.aspx?playerId={code}'
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r:raw=r.read()
            text=raw.decode('utf-8-sig');profile=parse_profile(text)
            if not profile['name']:raise ValueError('Profile name unavailable')
            env={'candidate_kbo_id':code,'url':url,'fetched_at':dt.datetime.now(dt.timezone.utc).isoformat(),'sha256':hashlib.sha256(raw).hexdigest(),'profile':profile,'html':text}
            path.write_bytes(gzip.compress(json.dumps(env,ensure_ascii=False).encode('utf-8')));time.sleep(.25);return True
        except Exception as exc:
            if attempt==2:return {'candidate_kbo_id':code,'url':url,'error':str(exc)}
            time.sleep(attempt+1)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--fetch',action='store_true');args=ap.parse_args();CACHE.mkdir(parents=True,exist_ok=True)
    roles={}
    for line in (OUT/'identity-stage/rosters.jsonl').open(encoding='utf-8'):
        r=json.loads(line);roles[r['source_player_id']]='Pitcher' if r['role']=='pitcher' else 'Hitter'
    if args.fetch:
        errors=[]
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            for n,result in enumerate(pool.map(fetch,sorted(roles.items())),1):
                if result is not True:errors.append(result)
                if n%50==0:print('profiles',n,'/',len(roles),flush=True)
        dump(DEST/'fetch_errors.json',errors)
    players=json.loads((OUT/'identity-stage/players.json').read_text(encoding='utf-8'));aliases=json.loads((OUT/'identity-stage/verified_aliases.json').read_text(encoding='utf-8'))
    known={a['source_player_id']:a['official_name'] for a in aliases if a['status']=='verified_id_and_birth'};observations=[]
    for player in players:
        code=player['source_player_id'];path=CACHE/(code+'.json.gz')
        if not path.exists():continue
        env=json.loads(gzip.decompress(path.read_bytes()));p=env['profile'];names=set(player['names'])|{known.get(code)}
        verified=p['birth'] in player['births'] and p['name'] in names
        observations.append({'player_id':player['player_id'],'source_player_id':code,'identity_status':'verified_id_name_birth' if verified else 'review_required',
            **{k:v for k,v in env.items() if k!='html'}})
    dump(DEST/'profile_observations.json',observations)
    print(json.dumps({'observed':len(observations),'verified':sum(o['identity_status']=='verified_id_name_birth' for o in observations)},ensure_ascii=False))

if __name__=='__main__':main()
