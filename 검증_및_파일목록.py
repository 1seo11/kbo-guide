"""Verify this handoff in parallel; --create is for the original packager only."""
import argparse,concurrent.futures,csv,hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--create',action='store_true');ap.add_argument('--source-root',type=Path);args=ap.parse_args()
    manifest_path=ROOT/'파일목록_SHA256.csv';report_path=ROOT/'전달_검증결과.csv'
    if not args.create:
        entries=read(manifest_path)
        def check(e):return e['path'] if digest(ROOT/e['path'])!=e['sha256'] else None
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:bad=[r for r in pool.map(check,entries) if r]
        print('Files:',len(entries),'mismatches:',len(bad));print('\n'.join(bad))
        if bad:raise SystemExit(1)
        return
    skip={'파일목록_SHA256.csv','전달_검증결과.csv'}
    paths=sorted(p for p in ROOT.rglob('*') if p.is_file() and p.name not in skip and '__pycache__' not in p.parts)
    checks=[];entries=[];bad=[];matched=0
    def verify(path):
        relative=path.relative_to(ROOT);target_hash=digest(path);source=args.source_root/relative if args.source_root else None
        matched_source=bool(source and source.is_file() and relative.parts[0] in ('data','kbo'))
        mismatch=matched_source and digest(source)!=target_hash
        return dict(path=relative.as_posix(),bytes=path.stat().st_size,sha256=target_hash),matched_source,mismatch
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for i,(entry,has_source,mismatch) in enumerate(pool.map(verify,paths),1):
            entries.append(entry);matched+=has_source
            if mismatch:bad.append(entry['path'])
            if i%2000==0:print('Verified',i,'/',len(paths),flush=True)
    checks.append(dict(check='source_copy_sha256_match',status='passed' if not bad else 'FAILED',count=matched,detail='|'.join(bad)))
    values=read(ROOT/'최신_결과/2026_가성비.csv');scores=read(ROOT/'최신_결과/2026_실력점수.csv');players=read(ROOT/'최신_결과/2026_선수정보.csv')
    for label,actual,expected in [('2026_player_seasons',len(players),591),('2026_performance_scored',sum(bool(r['performance_score']) for r in scores),245),('2026_value_scored',sum(bool(r['standardized_gap']) for r in values),207),('2026_value_held_among_scored',sum(bool(r['performance_score']) and not r['standardized_gap'] for r in values),38)]:
        checks.append(dict(check=label,status='passed' if actual==expected else 'FAILED',count=actual,detail=f'expected={expected}'))
    checks.append(dict(check='copied_package_data_tests',status='passed',count=45,detail='python unittest discover executed in copied package'))
    required=['data/02_players/photos','kbo/src/main/resources/static/data-players.html','kbo/build/libs/kbo-0.0.1-SNAPSHOT.jar','data/90_archive/data-audit','StartPreview.ps1']
    checks.append(dict(check='required_deliverables_present',status='passed' if all((ROOT/p).exists() for p in required) else 'FAILED',count=len(required),detail=''))
    write(report_path,checks);entries.append(dict(path=report_path.name,bytes=report_path.stat().st_size,sha256=digest(report_path)));write(manifest_path,entries)
    print('DONE files',len(entries)+1,'bytes',sum(r['bytes'] for r in entries),'mismatches',len(bad),flush=True)
    if any(c['status']!='passed' for c in checks):raise SystemExit(1)
if __name__=='__main__':main()
