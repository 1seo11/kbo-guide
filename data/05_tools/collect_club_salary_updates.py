"""Collect reviewed club releases; preserve sources and explicit yearly values."""
import hashlib,html,re,urllib.request
from assign_value_cohorts import DATA,read,write
DEST=DATA/'02_players/contract_sources'
LG='https://www.lg.co.kr/media/release/29793'
SSG='https://www.shinsegaegroupnewsroom.com/ssg-landers-2025-season-player/'
def clean(x):return html.unescape(re.sub('<[^>]+>','',x)).replace('\xa0',' ').strip()
def main():
    evidence=[]
    for label,url in [('lg-2026',LG),('ssg-2025',SSG)]:
        path=DEST/(label+'.html')
        if not path.exists():
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r:path.write_bytes(r.read())
        raw=path.read_bytes();text=raw.decode('utf-8-sig');digest=hashlib.sha256(raw).hexdigest()
        def add(year,team,name,amount,locator):evidence.append({'season':year,'team':team,'name':name,'salary_amount':amount,'salary_currency':'KRW','source_url':url,'source_file':path.relative_to(DATA).as_posix(),'source_sha256':digest,'locator':locator,'salary_type':'annual_salary'})
        if label=='lg-2026':
            count=0
            for i,tr in enumerate(re.findall(r'<tr\b[^>]*>(.*?)</tr>',text,re.S|re.I),1):
                cells=[clean(c) for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',tr,re.S|re.I)]
                if len(cells)!=6 or not cells[0].isdigit() or not re.fullmatch('[가-힣]{2,5}',cells[1]):continue
                count+=1
                for year,col in [(2025,2),(2026,3)]:
                    value=cells[col].replace(',','').replace(' ','')
                    if value.isdigit():add(year,'LG',cells[1],int(value)*1000,f'table_row_{i}_column_{col+1}; source amounts in thousand KRW, reconciled with existing 2025 records')
            assert count==15,count
        else:
            # Facts explicitly described in the release, previous values either stated or uniquely subtractable.
            for name,a,b in [('박성한',300000000,370000000),('최지훈',250000000,300000000),('조병현',30000000,135000000),('고명준',30000000,80000000),('한두솔',32000000,80000000),('정준재',30000000,75000000),('박지환',30000000,62000000)]:
                assert name in clean(text)
                add(2024,'SK',name,a,'release_body_previous_salary_or_current_minus_stated_increase')
                add(2025,'SK',name,b,'release_body_2025_salary')
    write(DATA/'02_players/club_salary_updates.csv',evidence);print('Official club observations',len(evidence))
if __name__=='__main__':main()
