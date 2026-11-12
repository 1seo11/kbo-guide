"""Keep defensive-position candidates separate from confirmed primary position."""
import collections as C
from assign_value_cohorts import DATA,read,write
DEFENSE={'포수','1루수','2루수','3루수','유격수','좌익수','중견수','우익수','투수'}
def main():
    positions=C.defaultdict(C.Counter);excluded=C.defaultdict(C.Counter)
    for r in read(DATA/'02_players/position_observations.csv'):
        if r['position'] in DEFENSE:positions[(r['player_id'],r['season'])][r['position']]+=int(r['roster_observations'])
        else:excluded[(r['player_id'],r['season'])][r['position']]+=int(r['roster_observations'])
    players=read(DATA/'02_players/player_seasons.csv');rows=[]
    for p in players:
        counts=positions[(p['player_id'],p['season'])];ranked=counts.most_common();total=sum(counts.values())
        candidate=ranked[0][0] if ranked and (len(ranked)==1 or ranked[0][1]>ranked[1][1]) else ''
        rows.append({'player_id':p['player_id'],'season':p['season'],'name':p['season_name'],'position_candidate':candidate,
            'candidate_observations':ranked[0][1] if candidate else '', 'all_defensive_position_observations':total,
            'candidate_share':ranked[0][1]/total if candidate else '',
            'candidate_status':'roster_frequency_only_not_confirmed' if candidate else 'tied_or_no_defensive_observations',
            'excluded_DH_observations':excluded[(p['player_id'],p['season'])]['지명타자'],
            'required_evidence':'season_defensive_innings','eligible_for_position_ROI':'false'})
    write(DATA/'02_players/primary_position_candidates.csv',rows)
    print('Position candidates',sum(bool(r['position_candidate']) for r in rows),'of',len(rows),'confirmed primary positions unchanged')
if __name__=='__main__':main()
