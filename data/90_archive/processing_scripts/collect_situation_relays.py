"""Fetch missing inning responses for full-season situation/RBI validation."""
import concurrent.futures,json,time
from validate_raw_games import OUT,dump
from collect_review_events import fetch,DEST

def main():
    DEST.mkdir(parents=True,exist_ok=True)
    games=json.loads((OUT/'curated-pa-v2/games.json').read_text(encoding='utf-8'));tasks=[]
    for g in games:
        gid=g['game_id'];b=json.loads((OUT/'boxscore-cache'/(gid[:13]+'.json')).read_text(encoding='utf-8'))['data']
        tasks.extend((gid,n) for n in range(1,int(b['realMaxInning'])+1))
    errors=[];start=time.time();done=0
    for offset in range(0,len(tasks),100):
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            for result in pool.map(fetch,tasks[offset:offset+100]):
                done+=1
                if result is not True:errors.append(result)
        progress={'expected_innings':len(tasks),'processed':done,'errors':errors,'elapsed_seconds':round(time.time()-start)}
        dump(OUT/'situation-collection.json',progress)
        print(json.dumps({k:v for k,v in progress.items() if k!='errors'},ensure_ascii=False),'errors',len(errors),flush=True)
        if len(errors)>=10:raise RuntimeError('Collection stopped after 10 request failures; successful cache preserved')

if __name__=='__main__':main()
