"""Offline archive-to-review evidence integrity checks; no factual truth verdict."""
import json,hashlib,re
from pathlib import Path
R=Path(__file__).resolve().parent
p=R/'video-case-analysis.json';data=json.loads(p.read_text());records=data['records'];issues=[];count=0;words=0
norm=lambda s:re.sub(r'\s+',' ',s).strip()
def walk(x):
 if isinstance(x,dict):
  if 'excerpt' in x: yield x
  for y in x.values():yield from walk(y)
 elif isinstance(x,list):
  for y in x:yield from walk(y)
cat=json.loads((R/'raw/youtube-catalogue.json').read_text())['entries']
recovered_gaps={'1nfPvJKrYYQ','VfNRd5Rk0cM','MLAH5OZ5FO8'}
allowed_missing={'hCvy-Rt7Naw'}
last_index=max(i for i,v in enumerate(cat) if v['id'] in {r['video_id'] for r in records})
expected_ids=[v['id'] for v in cat[:last_index+1] if v['id'] not in allowed_missing]
if [r['video_id'] for r in records] != expected_ids:issues.append('Catalogue ordering or completeness mismatch')
for r in records:
 vid=r.get('video_id')
 for key in ['business_name','founder','website','description','customer','problem','model','category']:
  if r.get(key) is not None and not isinstance(r[key],str):issues.append(f'{vid}: invalid {key} type')
 for key in ['reported_metrics','acquisition','advantages','replication_notes','evidence_gaps']:
  if not isinstance(r.get(key),list):issues.append(f'{vid}: invalid {key} list')
 for key in ['pricing','build','team']:
  if r.get(key) is not None and not isinstance(r[key],dict):issues.append(f'{vid}: invalid {key} object')
 if r.get('review_status')!='assistant_read_full_transcript':issues.append(f'{vid}: invalid review status')
 for m in r['reported_metrics']:
  value=m.get('value')
  if isinstance(value,(int,float)):pass
  elif isinstance(value,list):
   if len(value)!=2 or not all(isinstance(v,(int,float)) for v in value) or value[0]>value[1]:issues.append(f'{vid}: invalid metric range')
  elif isinstance(value,dict):
   if set(value)!= {'min','max'} or not all(isinstance(value[k],(int,float)) for k in value) or value['min']>value['max']:issues.append(f'{vid}: invalid metric range object')
  else:issues.append(f'{vid}: invalid metric value')
  for key in ['metric','unit','period','as_of']:
   if not isinstance(m.get(key),str) or not m[key]:issues.append(f'{vid}: missing metric {key}')
 for a in r['acquisition']:
  if a.get('status') not in {'used','not_used','unclear'}:issues.append(f'{vid}: invalid channel status')
 vid=r['video_id'];d=json.loads((R/'transcripts'/f'{vid}.json').read_text());ss=d['segments'];words+=len(d['text'].split())
 if hashlib.sha256(d['text'].encode()).hexdigest()!=r['transcript_sha256']:issues.append(f'{vid}: source hash mismatch')
 for e in walk(r):
  count+=1;ex=norm(e['excerpt'])
  if ex not in norm(d['text']):issues.append(f'{vid}:{e.get("start")}: excerpt not contiguous in archive')
  starts=[i for i,s in enumerate(ss) if abs(s['start']-e['start'])<1e-7]
  ok=False
  for i in starts:
   for j in range(i,min(i+80,len(ss))):
    if norm(' '.join(s['text'] for s in ss[i:j+1]))==ex:
     ok=('end' not in e or abs(ss[j]['start']+ss[j]['duration']-e['end'])<1e-6)
     break
  if not ok:issues.append(f'{vid}:{e.get("start")}: segment boundaries mismatch')
  if e.get('source_url') and not e['source_url'].startswith(f'https://www.youtube.com/watch?v={vid}&t='):issues.append(f'{vid}: evidence URL mismatch')
preserved={}
for n,expected in [(20,'450f78118cbfa586cb673e5ac6c5330f795d76446175cf708672b2c7050076d6'),(40,'7234b6a743fcb54705cbceaa865145b7be8adfe7a3fbcc7412093719d155fb38'),(60,'5ea19b97dbf1d726e311153c2c47096f56e020303138fdeac6a398c027bf7785'),(100,'de191a83f177768c452f9d2c1804b0dca4c931c25a18fd8eed9f8ca87b1b8f65')]:
 if len(records)>=n:
  prior=json.dumps({'schema_version':1,'scope':f'First {n} regular-video transcripts; offline assistant reading','records':records[:n]},indent=2)
  preserved[str(n)]=hashlib.sha256(prior.encode()).hexdigest()==expected
  if not preserved[str(n)]:issues.append(f'First {n} checkpoint changed')
if len(records)>=138:
 prior=json.dumps({'schema_version':1,'scope':'Saved regular-video transcripts through catalogue index 140; offline assistant reading','records':[r for r in records if r['video_id'] not in recovered_gaps][:138]},indent=2)
 preserved['138']=hashlib.sha256(prior.encode()).hexdigest()=='476831b35b02a1a3030712bc4e20dc7398d2c994b6dfc1dd4b3fcdae00d1a3c3'
 if not preserved['138']:issues.append('First 138 checkpoint changed')
report={'previous_checkpoints_preserved':preserved,'reviewed_records':len(records),'regular_catalogue_last_index':last_index,'unavailable_video_ids_skipped':sorted(allowed_missing),'schema_shape_checked':True,'full_transcript_words_read':words,'evidence_items_checked':count,'source_hashes_checked':len(records),'issues':issues,'verification':'Offline source integrity only; no independent auditing of founder claims; no audio or visual verification','paid_api_calls':0,'external_provider_calls':0,'analysis_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(R/'video-case-analysis-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
assert not issues
