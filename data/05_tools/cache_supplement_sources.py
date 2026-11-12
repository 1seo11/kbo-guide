"""Preserve reviewed web source responses and their hashes without changing facts."""
import concurrent.futures as cf,datetime as dt,gzip,hashlib,time,urllib.request
from assign_value_cohorts import DATA,read,write
DEST=DATA/'02_players/contract_sources/supplements'
def fetch(url):
    code=hashlib.sha256(url.encode()).hexdigest()[:20];path=DEST/(code+'.bin.gz')
    r={'source_url':url,'local_path':'','sha256':'','fetched_at':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'','error':''}
    try:
        if path.exists():raw=gzip.decompress(path.read_bytes())
        else:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(req,timeout=20) as response:raw=response.read()
            path.write_bytes(gzip.compress(raw));time.sleep(.2)
        r.update(local_path=path.relative_to(DATA).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),status='cached')
    except Exception as exc:r.update(status='fetch_error',error=str(exc))
    return r
def main():
    DEST.mkdir(exist_ok=True);urls=sorted({r['source_url'] for r in read(DATA/'02_players/contract_supplement_evidence.csv')})
    with cf.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(fetch,urls))
    write(DATA/'02_players/contract_supplement_sources.csv',results)
    print('Source responses cached',sum(r['status']=='cached' for r in results),'/',len(results))
if __name__=='__main__':main()
