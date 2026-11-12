"""Extract official salary tables, reconcile by season/team/name, retain conflicts."""
import collections as C,csv,hashlib,re
from pathlib import Path
import openpyxl
from assign_value_cohorts import read,write,DATA

SOURCES=DATA/'02_players/contract_sources'
URL={2024:'https://www.koreabaseball.com/MediaNews/Notice/View.aspx?bdSe=9985',2025:'https://www.koreabaseball.com/MediaNews/Notice/View.aspx?bdSe=11394',2026:'https://www.koreabaseball.com/MediaNews/Notice/View.aspx?bdSe=11861'}
TEAM={'KIA':'HT','삼성':'SS','LG':'LG','두산':'OB','KT':'KT','SSG':'SK','롯데':'LT','한화':'HH','NC':'NC','키움':'WO'}
def merged(sheet,row,col):
    value=sheet.cell(row,col).value
    if value is not None:return value
    for area in sheet.merged_cells.ranges:
        if area.min_row<=row<=area.max_row and area.min_col<=col<=area.max_col:return sheet.cell(area.min_row,area.min_col).value
    return None
def main():
    players=read(DATA/'02_players/player_seasons.csv');careers={r['player_id']:r for r in read(DATA/'02_players/career_evidence.csv')};evidence=[];categories=[]
    baseline=DATA/'02_players/player_seasons.before_contracts.csv'
    originals={(r['player_id'],r['season']):r for r in read(baseline)} if baseline.exists() else {}
    def match(year,team,name,abbreviated=False):
        normalize=lambda s:re.sub(r'\s+','',s)
        candidates=[p for p in players if int(p['season'])==year and TEAM.get(team,team) in p['teams'].split('|') and p['identity_status']=='verified_id_name_birth' and any(normalize(n)==normalize(name) or (abbreviated and n and normalize(n) in normalize(name)) for n in [p['season_name'],p['current_name']])]
        return candidates[0] if len(candidates)==1 else None
    def record(year,team,name,amount,currency,sheet,row,col,category,bonus=None):
        p=match(year,team,name,currency=='USD');src=SOURCES/f'kbo-{year}.xlsx'
        e={'season':year,'team':TEAM.get(team,team),'source_name':name,'player_id':p['player_id'] if p else '',
            'salary_amount':int(amount),'salary_currency':currency,'compensation_type':'annual_salary','signing_bonus_amount':int(bonus) if isinstance(bonus,(float,int)) else '',
            'contract_category':category,'source_url':URL[year],'source_file':src.relative_to(DATA).as_posix(),'sheet':sheet,'row':row,'salary_column':col,
            'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'identity_status':'unique_season_team_name' if p else 'unmatched_or_ambiguous'}
        evidence.append(e)
        if p:categories.append((p,category,URL[year],f'{sheet}!row{row}'))
    for year in (2024,2025,2026):
        wb=openpyxl.load_workbook(SOURCES/f'kbo-{year}.xlsx',data_only=True)
        for name,cat,count in [('05)' if year<2026 else '03)','foreign',30)]+([('04)','asia_quota',10)] if year==2026 else []):
            s=wb[name];found=0
            for i in range(6,6+count):
                team=merged(s,i,1);person=s.cell(i,2).value;amount=s.cell(i,8).value
                assert team in TEAM and isinstance(amount,(int,float)) and person
                record(year,team,str(person).split('\n')[0].strip(),amount,'USD',name,i,8,cat,s.cell(i,7).value);found+=1
            assert found==count
        name='11)' if year<2026 else '10)';s=wb[name]
        for i in range(7,27,2):
            team=s.cell(i,1).value;assert team in TEAM
            for j in range(3,8 if year<2026 else 6):
                names=s.cell(i,j).value;amount=s.cell(i+1,j).value
                if names is None:continue
                assert isinstance(amount,(float,int))
                for person in re.split(r'[,\n]+',str(names)):
                    if person.strip():record(year,team,person.strip(),amount*10000,'KRW',name,i+1,j,'domestic')
        # Current-year cells only: historical records in columns 5-7 are never imported.
        name='12)' if year<2026 else '11)';s=wb[name]
        for i in range(7,s.max_row+1):
            person=s.cell(i,2).value;team=merged(s,i,3);amount=merged(s,i,4)
            if person and team in TEAM and isinstance(amount,(int,float)):
                record(year,team,str(person).strip(),amount*10000,'KRW',name,i,4,'domestic')
    # Official profile draft route is evidence of domestic/Asia registration, not a nationality guess.
    for p in players:
        c=careers[p['player_id']];draft=c['draft_raw'];yr=re.match(r'^(\d{2})\s',draft)
        if p['identity_status']!='verified_id_name_birth':continue
        if '아시아쿼터' in draft and yr and int(p['season'])>=2000+int(yr[1]):categories.append((p,'asia_quota',c['source_url'],'profile_draft_explicit_asia_quota'))
        elif '외국인선수' in draft and yr and int(p['season'])==2000+int(yr[1]):categories.append((p,'foreign',c['source_url'],'profile_draft_explicit_foreign_replacement'))
        elif re.search(r'(라운드|순위|육성선수|\d차|우선지명|해외진출선수 특별지명)',draft):categories.append((p,'domestic',c['source_url'],'profile_domestic_draft_route'))
    catmap=C.defaultdict(list)
    for p,category,url,locator in categories:catmap[(p['player_id'],p['season'])].append((category,url,locator))
    salarymap=C.defaultdict(list)
    for e in evidence:
        if e['player_id']:salarymap[(e['player_id'],str(e['season']))].append(e)
    conflicts=[];applied=[]
    for p in players:
        key=(p['player_id'],p['season']);cats=catmap[key]
        if key in originals:
            for field in ['contract_category','contract_category_status','contract_category_source_url']:p[field]=originals[key].get(field,'')
        if cats:
            distinct={c[0] for c in cats}
            if len(distinct)==1:
                p['contract_category']=cats[0][0];p['contract_category_status']='verified';p['contract_category_source_url']=cats[0][1]
            else:
                p.update(contract_category='',contract_category_status='conflict',contract_category_source_url='')
                conflicts.append({'player_id':p['player_id'],'season':p['season'],'field':'contract_category','issue':str(sorted(distinct))})
        es=salarymap[key]
        if es:
            distinct={(e['salary_amount'],e['salary_currency']) for e in es}
            if p['salary_amount']:distinct.add((int(p['salary_amount']),p['salary_currency']))
            if len(distinct)==1:
                e=es[0];p.update(salary_amount=e['salary_amount'],salary_currency=e['salary_currency'],salary_type='annual_salary',salary_status='season_explicit_official_release',salary_source_url=e['source_url']);applied.append(key)
            else:conflicts.append({'player_id':p['player_id'],'season':p['season'],'field':'salary','issue':str(sorted(distinct))})
    supplemental=DATA/'02_players/contract_supplement_evidence.csv'
    if supplemental.exists():
        bykey={(p['player_id'],p['season']):p for p in players}
        for e in read(supplemental):
            p=bykey[(e['player_id'],e['season'])]
            assert p['identity_status']=='verified_id_name_birth' and p['season_name']==e['name'] and e['team'] in p['teams'].split('|')
            if p['contract_category_status']=='verified' and p['contract_category']!=e['category']:raise ValueError('Supplement contract conflict')
            p.update(contract_category=e['category'],contract_category_status='verified',contract_category_source_url=e['source_url'])
            categories.append((p,e['category'],e['source_url'],'reviewed_season_specific_supplement'))
            if e['salary_amount']:
                if p['salary_amount'] and (int(p['salary_amount'])!=int(e['salary_amount']) or p['salary_currency']!=e['salary_currency']):raise ValueError('Supplement salary conflict')
                p.update(salary_amount=e['salary_amount'],salary_currency=e['salary_currency'],salary_type=e['salary_type'],salary_status='season_explicit_club_announcement_reported',salary_source_url=e['source_url'])
    if not (DATA/'02_players/player_seasons.before_contracts.csv').exists():(DATA/'02_players/player_seasons.before_contracts.csv').write_bytes((DATA/'02_players/player_seasons.csv').read_bytes())
    write(DATA/'02_players/player_seasons.csv',players)
    write(DATA/'02_players/contract_salary_evidence.csv',evidence)
    write(DATA/'02_players/contract_classification_evidence.csv',[{'player_id':p['player_id'],'season':p['season'],'category':category,'source_url':url,'locator':locator} for p,category,url,locator in categories])
    with (DATA/'02_players/contract_conflicts.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['player_id','season','field','issue']);w.writeheader();w.writerows(conflicts)
    # Synchronize annual pay fields by UUID-season, retaining score values.
    lookup={(p['player_id'],p['season']):p for p in players}
    for name in ['performance_inputs.csv','performance_scores.csv']:
        path=DATA/'04_scores'/name;rows=read(path)
        for r in rows:
            p=lookup[(r['player_id'],r['season'])]
            for k in ['salary_amount','salary_currency']:r[k]=p[k]
        write(path,rows)
    summary=[]
    for year in (2024,2025,2026):
        ps=[p for p in players if p['season']==str(year)]
        summary.append({'season':year,'player_seasons':len(ps),'salary_known':sum(bool(p['salary_amount']) for p in ps),**{cat:sum(p['contract_category']==cat and p['contract_category_status']=='verified' for p in ps) for cat in ['domestic','foreign','asia_quota']},'category_unverified':sum(p['contract_category_status']!='verified' for p in ps)})
    write(DATA/'02_players/contract_enrichment_summary.csv',summary)
    print(summary);print('evidence',len(evidence),'unmatched',sum(not e['player_id'] for e in evidence),'conflicts',len(conflicts))
if __name__=='__main__':main()
