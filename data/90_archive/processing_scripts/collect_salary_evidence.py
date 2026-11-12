"""Extract explicitly season-labelled salary evidence from an official club release."""
import datetime as dt,hashlib,html,json,re,urllib.request
from validate_raw_games import OUT,dump
DEST=OUT/'player-master'
URL='https://www.lg.co.kr/media/release/28591'
def main():
    p=DEST/'salary-source-lg-2025.html'
    if not p.exists():
        with urllib.request.urlopen(urllib.request.Request(URL,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r:p.write_bytes(r.read())
    raw=p.read_bytes();text=raw.decode('utf-8');rows=[]
    def clean(s):return html.unescape(re.sub('<[^>]+>','',s)).strip().replace('\xa0',' ')
    for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>',text,re.S|re.I):
        cells=[clean(c) for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',tr,re.S|re.I)]
        if len(cells)!=5 or not re.fullmatch(r'[가-힣]{2,5}',cells[0]):continue
        if not all(re.fullmatch(r'[\d,]+',v.strip()) for v in cells[1:3]):continue
        for year,col in ((2024,1),(2025,2)):
            value=cells[col].strip()
            rows.append({'season':year,'team':'LG','name':cells[0],'amount':int(value.replace(',',''))*1000,'currency':'KRW',
                'amount_raw':value,'source_unit':'천원','compensation_type':'annual_salary','source_url':URL,'source_date':'2025-01-21',
                'source_sha256':hashlib.sha256(raw).hexdigest(),'normalization_flags':[] if re.fullmatch(r'\d{1,3}(,\d{3})*',value) else ['nonstandard_thousands_separator']})
    if len(rows)!=50:raise ValueError(f'Expected 25 players x 2 years, got {len(rows)}')
    dump(DEST/'salary_evidence.json',rows);print('salary observations',len(rows))
if __name__=='__main__':main()
