"""Collect complete regular-season KBO defense tables using actual form pagination."""
import argparse,csv,datetime as dt,hashlib,html,http.cookiejar,re,time,urllib.parse,urllib.request
from html.parser import HTMLParser
from pathlib import Path
from assign_value_cohorts import DATA,write,read
URL='https://www.koreabaseball.com/Record/Player/Defense/Basic.aspx'
DEST=DATA/'02_players/defense_sources'
class Inputs(HTMLParser):
    def __init__(self):super().__init__();self.fields={};self.select=None;self.controls={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='input' and a.get('name') and a.get('type')=='hidden':self.fields[a['name']]=a.get('value','')
        if tag=='select':self.select=a.get('name');self.controls[self.select]=[]
        if tag=='option' and self.select:
            self.controls[self.select].append(a.get('value',''))
            if 'selected' in a:self.fields[self.select]=a.get('value','')
    def handle_endtag(self,tag):
        if tag=='select':
            if self.select not in self.fields and self.controls.get(self.select):self.fields[self.select]=self.controls[self.select][0]
            self.select=None
def form(text):p=Inputs();p.feed(text);return p.fields
def clean(x):return html.unescape(re.sub('<[^>]+>','',x)).strip()
def table(text):
    m=re.search(r'<table\b.*?</table>',text,re.S);assert m
    headers=[clean(t) for t in re.findall(r'<th\b[^>]*>(.*?)</th>',m[0],re.S)]
    result=[]
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',m[0],re.S):
        cells=re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.S)
        if not cells:continue
        if len(cells)!=len(headers):raise ValueError('Table column mismatch')
        pid=re.search(r'playerId=(\d+)',row)
        if not pid:raise ValueError('Missing KBO player ID')
        result.append(dict(zip(headers,map(clean,cells)),kbo_id=pid[1]))
    return result
def current_page(text):
    m=re.search(r'<a[^>]*ucPager_btnNo\d+[^>]*class="on"[^>]*>(\d+)</a>',text);assert m,'Missing selected page';return int(m[1])
def pages(text):
    return [(int(clean(body)),html.unescape(href)) for href,body in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',text,re.S) if re.fullmatch(r'\d+',clean(body)) and 'ucPager' in href]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repair-2025',action='store_true');args=ap.parse_args()
    DEST.mkdir(exist_ok=True);allrows=[];sources=[]
    tasks=[(y,'') for y in (2024,2025,2026)]
    if args.repair_2025:
        allrows=[r for r in read(DATA/'02_players/defensive_innings.csv') if r['season']!='2025']
        sources=read(DATA/'02_players/defense_source_manifest.csv')
        tasks=[(2025,t) for t in ['LG','KT','SS','HT','OB','SK','LT','NC','HH','WO']]
    for year,team in tasks:
        op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def request(payload=None):
            req=urllib.request.Request(URL,data=urllib.parse.urlencode(payload).encode() if payload else None,headers={'User-Agent':'Mozilla/5.0'})
            for attempt in range(3):
                try:
                    with op.open(req,timeout=30) as r:return r.read().decode('utf-8-sig')
                except Exception:
                    if attempt==2:raise
                    time.sleep(attempt+1)
        text=request();fields=form(text);season=next(k for k in fields if '$ddlSeason$' in k);series=next(k for k in fields if '$ddlSeries$' in k)
        teamfield=next(k for k in fields if '$ddlTeam$' in k)
        fields.update({season:str(year),series:'0',teamfield:team,'__EVENTTARGET':season,'__EVENTARGUMENT':''});text=request(fields)
        if team:
            fields=form(text);fields.update({teamfield:team,'__EVENTTARGET':teamfield,'__EVENTARGUMENT':''});text=request(fields)
        seen=set();page=1
        while True:
            fields=form(text);assert fields[season]==str(year) and fields[series]=='0' and fields[teamfield]==team and current_page(text)==page
            raw=text.encode();path=DEST/f'{year}-{team+"-" if team else ""}{page:03}.html';path.write_bytes(raw)
            chunk=table(text);signature=tuple((r['kbo_id'],r['팀명'],r['POS']) for r in chunk)
            if signature in seen:raise ValueError('Pagination repeats')
            seen.add(signature)
            for r in chunk:allrows.append({'season':year,**r,'source_file':path.relative_to(DATA).as_posix(),'source_url':URL,'page':page})
            sources.append({'season':year,'page':page,'rows':len(chunk),'source_file':path.relative_to(DATA).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'fetched_at':dt.datetime.now(dt.timezone.utc).isoformat()})
            print(year,'page',page,'rows',len(chunk),flush=True)
            links=pages(text);nextlink=next((href for n,href in links if n==page+1),None)
            if nextlink is None and any(n>page for n,_ in links):raise ValueError('Non-contiguous pagination')
            if nextlink is None:
                # Next-group button only advances when page 5/10/... is the end of a visible block.
                m=re.search(r'<a[^>]*id="[^"]*ucPager_btnNext"[^>]*href="([^"]+)"',text)
                if m:
                    test=form(text);target=re.search(r"__doPostBack\('([^']+)'",html.unescape(m[1]));assert target
                    test.update(__EVENTTARGET=target[1],__EVENTARGUMENT='');new=request(test)
                    if current_page(new)==page:break
                    if current_page(new)!=page+1:raise ValueError('Next group skips pages')
                    text=new;page+=1;continue
                break
            target=re.search(r"__doPostBack\('([^']+)'",nextlink);assert target
            fields.update(__EVENTTARGET=target[1],__EVENTARGUMENT='');text=request(fields);page+=1;time.sleep(.15)
            if page>100:raise ValueError('Unexpected pagination size')
    write(DATA/'02_players/defensive_innings.csv',allrows);write(DATA/'02_players/defense_source_manifest.csv',sources)
    print('TOTAL',len(allrows),flush=True)
if __name__=='__main__':main()
