"""Integrity checks and reproducible input/output hashes for the derived release."""
import collections as C,hashlib,json
from validate_raw_games import ROOT,OUT,dump
from reconstruct_pa import official_batting_events
from reconcile_curated_pa import DEST,read,lines

def main():
    expected=read(OUT/'identity-stage/identity_override_source_hashes.json')
    sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*_pitch_by_pitch_ALL_*.csv')}
    if sources!=expected:raise ValueError('Original inputs changed')
    seen=set();references=set();counts=C.Counter();flags=C.Counter();attributions=0;corrections=0
    for s in lines(DEST/'plate_appearances.jsonl'):
        if s['pa_id'] in seen:raise ValueError('Duplicate PA id')
        seen.add(s['pa_id']);counts[s['game_id']]+=s['pitch_rows'];flags.update(s['flags'])
        if s['pitch_rows']!=len(s['source_lines']):raise ValueError('Pitch provenance count mismatch')
        for line in s['source_lines']:
            key=(s['source_file'],line)
            if key in references:raise ValueError('Pitch used by multiple segments')
            references.add(key)
        attributions+=bool(s.get('official_batter_attribution'));corrections+=len(s.get('result_corrections',[]))
    if sum(counts.values())!=662592:raise ValueError('Unexpected total pitches after four replacements')
    unknown=[]
    for g in read(DEST/'games.json'):
        gid=g['game_id'];box=read(OUT/'boxscore-cache'/(gid[:13]+'.json'))['data']
        events,_=official_batting_events(box)
        for (inning,batter),items in events.items():
            for e in items:
                if e['outcome'] is None:unknown.append(dict(game_id=gid,inning=inning,batter=batter,event=e))
    validation={'original_source_sha256':sources,'originals_unchanged':True,'unique_pa_ids':len(seen),
        'unique_pitch_references':len(references),'pitch_rows':sum(counts.values()),'unknown_official_event_tokens':unknown,
        'official_original_batter_attributions':attributions,'source_terminal_corrections':corrections,'review_flags':dict(flags),
        'output_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.glob('*') if p.is_file() and p.name!='integrity.json'}}
    dump(DEST/'integrity.json',validation)
    print(json.dumps({k:v for k,v in validation.items() if k not in ('original_source_sha256','output_sha256','review_flags')},ensure_ascii=False))

if __name__=='__main__':main()
