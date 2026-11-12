"""Verify specific cross-provider pitcher identities against KBO profile birth/name."""
import datetime as dt,hashlib,html,json,re,urllib.request
from validate_raw_games import OUT,dump

TARGETS={'76430':('김상수','19880102'),'69645':('장지수','20000525'),'68419':('최채흥','19950122'),'68403':('김윤수','19991208')}
HITTERS={'67504':('김민수','19980318'),'50115':('김태우','19971019'),'54444':('카데나스','19971010'),'55326':('스톤 개랫','19951122')}
TARGETS.update(HITTERS)

def main():
    dest=OUT/'identity-stage/kbo-profile-cache';dest.mkdir(parents=True,exist_ok=True);records=[]
    for code,(old,birth) in TARGETS.items():
        role='HitterDetail' if code in HITTERS else 'PitcherDetail'
        url=f'https://www.koreabaseball.com/Record/Player/{role}/Basic.aspx?playerId={code}'
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r:raw=r.read()
        (dest/(code+'.html')).write_bytes(raw);text=raw.decode('utf-8-sig')
        def field(name):
            m=re.search(r'<span[^>]*id="[^"]*_'+name+r'"[^>]*>(.*?)</span>',text,re.S)
            return html.unescape(re.sub('<[^>]+>','',m[1])).strip() if m else None
        name=field('lblName');birthday=field('lblBirthday');digits=re.sub(r'\D','',birthday or '')
        records.append({'source_namespace':'naver','source_player_id':code,'kbo_player_id':code,
            'historical_name':old,'official_name':name,'birth':birth,'profile_birth':digits,
            'status':'verified_id_and_birth' if name and digits==birth else 'unverified',
            'url':url,'fetched_at':dt.datetime.now(dt.timezone.utc).isoformat(),'profile_sha256':hashlib.sha256(raw).hexdigest()})
    dump(OUT/'identity-stage/verified_aliases.json',records)
    print(json.dumps(records,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
