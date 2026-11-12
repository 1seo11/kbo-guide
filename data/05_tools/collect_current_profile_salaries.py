"""Collect an explicitly selected current-season KBO profile salary snapshot."""
import argparse, concurrent.futures, datetime, hashlib, html, re, time, urllib.request
from assign_value_cohorts import DATA,read,write

def field(source,suffix):
    m=re.search(r'<span[^>]*id="[^"]*_'+suffix+r'"[^>]*>(.*?)</span>',source,re.S)
    return html.unescape(re.sub('<[^>]+>','',m[1])).strip() if m else ''

def money(raw):
    text=re.sub(r'[\s,]','',raw)
    for pattern,currency,multiplier in [(r'(\d+(?:\.\d+)?)만원','KRW',10000),(r'(\d+(?:\.\d+)?)달러','USD',1),(r'(\d+(?:\.\d+)?)엔','JPY',1),(r'(\d+(?:\.\d+)?)원','KRW',1)]:
        m=re.fullmatch(pattern,text)
        if m:
            from decimal import Decimal
            value=Decimal(m[1])*multiplier
            if value>0 and value==int(value):return str(int(value)),currency
    return '',''

def collect(p,season,folder):
    kid=p['kbo_id'];url=f'https://www.koreabaseball.com/Record/Player/HitterDetail/Basic.aspx?playerId={kid}'
    path=folder/f'{kid}.html';fetched=folder/f'{kid}.fetched.txt'
    result=dict(player_id=p['player_id'],season=str(season),name=p['season_name'],kbo_id=kid,profile_name='',profile_birth='',salary_raw='',salary_amount='',salary_currency='',source_url=url,source_file='',source_sha256='',collected_at='',status='',error='')
    try:
        if not kid:result['status']='identity_missing';return result
        if not path.exists():
            for attempt in range(3):
                try:
                    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
                    with urllib.request.urlopen(req,timeout=30) as response:payload=response.read()
                    path.write_bytes(payload);fetched.write_text(datetime.datetime.now(datetime.timezone.utc).isoformat(),encoding='utf-8');break
                except Exception:
                    if attempt==2:raise
                    time.sleep(1+attempt)
        payload=path.read_bytes();source=payload.decode('utf-8-sig')
        name=field(source,'lblName');birth=''.join(re.findall(r'\d+',field(source,'lblBirthday')))
        # Pad month/day independently; raw profile is Korean yyyy년 m월 d일.
        nums=re.findall(r'\d+',field(source,'lblBirthday'))
        birth=f'{int(nums[0]):04}{int(nums[1]):02}{int(nums[2]):02}' if len(nums)==3 else ''
        raw=field(source,'lblSalary');amount,currency=money(raw)
        result.update(profile_name=name,profile_birth=birth,salary_raw=raw,salary_amount=amount,salary_currency=currency,source_file=path.relative_to(DATA).as_posix(),source_sha256=hashlib.sha256(payload).hexdigest(),collected_at=fetched.read_text(encoding='utf-8') if fetched.exists() else '')
        if p['identity_status']!='verified_id_name_birth' or birth!=p['birth'] or name not in (p['season_name'],p['current_name']):result['status']='identity_review'
        elif not re.search(fr'<h6[^>]*>\s*{season}\s*성적\s*</h6>',source):result['status']='season_heading_missing'
        elif not raw or raw=='-':result['status']='salary_missing'
        elif not amount:result['status']='salary_format_review'
        else:result['status']='verified_current_profile_snapshot'
    except Exception as exc:result.update(status='fetch_error',error=str(exc))
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--season',type=int,required=True);args=ap.parse_args()
    if args.season!=datetime.datetime.now().year:raise ValueError('Current profile must never be imported as a historical salary')
    folder=DATA/f'02_players/contract_sources/profiles-{args.season}';folder.mkdir(parents=True,exist_ok=True)
    players=[p for p in read(DATA/'02_players/player_seasons.csv') if p['season']==str(args.season)]
    rows=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(collect,p,args.season,folder) for p in players]
        for future in concurrent.futures.as_completed(futures):
            rows.append(future.result())
            if len(rows)%50==0:print('Collected',len(rows),'/',len(players),flush=True)
    rows.sort(key=lambda r:r['player_id']);write(DATA/f'02_players/profile_salary_evidence_{args.season}.csv',rows)
    from collections import Counter
    print(Counter(r['status'] for r in rows),flush=True)
if __name__=='__main__':main()
