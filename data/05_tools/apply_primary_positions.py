"""Confirm most-played defense position and identify DH from official starts."""
import collections as C,html,json,re
from fractions import Fraction
from pathlib import Path
from assign_value_cohorts import DATA,read,write
TEAMS={'LG':'LG','KT':'KT','삼성':'SS','KIA':'HT','두산':'OB','SSG':'SK','롯데':'LT','NC':'NC','한화':'HH','키움':'WO'}
def outs(ip):
    n=sum((Fraction(p) for p in ip.split()),Fraction())*3
    if n.denominator!=1 or n<0:raise ValueError('Invalid innings '+ip)
    return int(n)
def clean(s):return html.unescape(re.sub('<[^>]+>','',s)).strip()
def main():
    players=read(DATA/'02_players/player_seasons.csv');lookup={(p['kbo_id'],p['season']):p for p in players if p['kbo_id']};byid={(p['player_id'],p['season']):p for p in players}
    rows=read(DATA/'02_players/defensive_innings.csv');sums=C.defaultdict(C.Counter);perplayer=C.defaultdict(C.Counter);starts=C.Counter();seen=set();linked=[];unmatched=[]
    for r in rows:
        k=(r['season'],r['kbo_id'],r['팀명'],r['POS']);assert k not in seen,'Duplicate defense row';seen.add(k)
        n=outs(r['IP']);team=TEAMS[r['팀명']];sums[(r['season'],'LEAGUE')][r['POS']]+=n
        p=lookup.get((r['kbo_id'],r['season']));r=dict(r,defensive_outs=n,player_id=p['player_id'] if p else '')
        if not p:unmatched.append(r);continue
        r['source_team_label_status']='matches_season_roster' if team in p['teams'].split('|') else 'current_team_label_differs_from_season_roster'
        key=(p['player_id'],p['season']);perplayer[key][r['POS']]+=n;starts[key]+=int(r['GS']);linked.append(r)
    # All nine fielding positions must cover exactly the same innings within each club-season.
    checks=[]
    for (year,team),v in sorted(sums.items()):
        assert len(v)==9 and len(set(v.values()))==1,(year,team,v)
        checks.append({'season':year,'team':team,'pitcher_outs':v['투수'],'all_nine_positions_match':'true','position_count':9})
    write(DATA/'02_players/defense_team_checks.csv',checks)
    # Match official DH starters by game-side name, retaining rename aliases.
    archive=DATA/'90_archive/data-audit';names=C.defaultdict(set)
    aliases={r['source_player_id']:r['official_name'] for r in json.loads((archive/'identity-stage/verified_aliases.json').read_text(encoding='utf-8')) if r['status']=='verified_id_and_birth'}
    with (archive/'identity-stage/rosters.jsonl').open(encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r['role']=='batter':
                names[(r['game_id'][:13],int(r['side']),r['name'])].add(r['player_id'])
                if r['source_player_id'] in aliases:names[(r['game_id'][:13],int(r['side']),aliases[r['source_player_id']])].add(r['player_id'])
    homonyms={(r['game_id'][:13],r['side'],r['official_name'],r['batting_order'],r['AB'],r['H']):r['player_id'] for r in json.loads((archive/'curated-pa-v2/official_homonym_batter_links.json').read_text(encoding='utf-8'))}
    dh=C.Counter();dhrows=[];unknown=[]
    for path in sorted((archive/'boxscore-cache').glob('*.json')):
        env=json.loads(path.read_text(encoding='utf-8'))
        if 'data' not in env or 'arrHitter' not in env['data']:continue
        gid=path.stem;year=gid[:4]
        for side,obj in enumerate(env['data']['arrHitter']):
            for row,stats in zip(json.loads(obj['table1'])['rows'],json.loads(obj['table3'])['rows']):
                cells=[clean(c['Text']) for c in row['row']]
                if not re.fullmatch('[1-9]',cells[0]) or cells[1]!='지':continue
                ids=names[(gid,side,cells[-1])]
                if len(ids)!=1:
                    vals=[clean(c['Text']) for c in stats['row']];pid=homonyms.get((gid,side,cells[-1],cells[0],vals[0],vals[1]))
                    if pid:ids={pid}
                if len(ids)!=1:unknown.append({'game_id':gid,'side':side,'name':cells[-1],'issue':'DH_starter_identity_ambiguous'});continue
                pid=next(iter(ids));dh[(pid,year)]+=1;dhrows.append({'game_id':gid,'side':side,'season':year,'player_id':pid,'name':cells[-1],'source_file':path.relative_to(DATA).as_posix()})
    write(DATA/'02_players/DH_starts.csv',dhrows)
    decisions=[]
    for p in players:
        key=(p['player_id'],p['season']);counts=perplayer[key];ranked=counts.most_common();method='no_official_defensive_appearance';position=''
        if p['identity_status']!='verified_id_name_birth':method='identity_review'
        elif dh[key]>starts[key]:position='지명타자';method='official_DH_starts_exceed_all_defensive_starts'
        elif ranked and ranked[0][1]>0 and (len(ranked)==1 or ranked[0][1]>ranked[1][1]):position=ranked[0][0];method='maximum_official_defensive_outs'
        elif ranked:method='tied_or_zero_defensive_outs'
        p.update(primary_position=position,primary_position_status='verified_official_season_usage' if position else method)
        p['primary_position_source_url']='https://www.koreabaseball.com/Record/Player/Defense/Basic.aspx' if position else ''
        decisions.append({'player_id':p['player_id'],'season':p['season'],'name':p['season_name'],'primary_position':position,'method':method,'max_position_outs':ranked[0][1] if ranked else '', 'all_defensive_outs':sum(counts.values()),'official_defensive_starts':starts[key],'official_DH_starts':dh[key]})
    write(DATA/'02_players/defensive_innings_linked.csv',linked);write(DATA/'02_players/primary_position_evidence.csv',decisions)
    write(DATA/'02_players/player_seasons.csv',players)
    for name in ['performance_inputs.csv','performance_scores.csv']:
        path=DATA/'04_scores'/name;rs=read(path)
        for r in rs:
            p=byid[(r['player_id'],r['season'])];r['primary_position']=p['primary_position'];r['primary_position_status']=p['primary_position_status']
        write(path,rs)
    import csv
    with (DATA/'02_players/defense_unmatched.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=list(rows[0])+['defensive_outs','player_id'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(unmatched)
    with (DATA/'02_players/DH_identity_issues.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['game_id','side','name','issue']);w.writeheader();w.writerows(unknown)
    print('Defense rows',len(rows),'linked',len(linked),'unmatched',len(unmatched),'DH identity issues',len(unknown))
    print('Primary positions',sum(bool(p['primary_position']) for p in players),dict(C.Counter(p['primary_position'] or 'unassigned' for p in players)))
if __name__=='__main__':main()
