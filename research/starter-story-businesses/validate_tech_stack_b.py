import hashlib,json,math
from pathlib import Path
from datetime import datetime,timezone
P=Path(__file__).parent
base=json.loads((P/'video-case-analysis.json').read_text())['records'][100:200]
expected={r['video_id']:r for r in base}
path=P/'tech-stack-video-b.json'
data=json.loads(path.read_text())
issues=[];seen=set();tools_count=0;quotes=set();statuses={};empty=[]
for r in data['records']:
 vid=r['video_id']
 try:
  assert vid in expected and vid not in seen,'scope or duplicate'
  seen.add(vid)
  s=json.loads((P/'transcripts'/(vid+'.json')).read_text());t=s['text']
  assert s['format']!='short','not regular'
  assert ' '.join(z['text'] for z in s['segments'])==t,'segment text'
  assert hashlib.sha256(t.encode()).hexdigest()==s['sha256']==r['transcript_sha256']==expected[vid]['transcript_sha256'],'hash'
  assert r['review_status']=='stack_passages_reviewed'
  assert isinstance(r['note'],str) and r['note']
  if not r['tools']:empty.append(vid)
  names=set()
  for tool in r['tools']:
   tools_count+=1
   for key in ['name','role','context']:assert isinstance(tool[key],str) and tool[key].strip(),key
   assert tool['name'].casefold() not in names,'duplicate tool';names.add(tool['name'].casefold())
   assert tool['status'] in ['used','former','planned','mentioned','unclear'],'status'
   statuses[tool['status']]=statuses.get(tool['status'],0)+1
   ev=tool['evidence'];q=ev['excerpt'];assert q and len(q.split())<=25,'quote budget';pos=t.find(q);assert pos>=0,'quote exact'
   offset=0;segment=None
   for z in s['segments']:
    if offset<=pos<offset+len(z['text']):segment=z;break
    offset+=len(z['text'])+1
   assert segment and ev['start']==segment['start'],'containing segment timestamp'
   assert ev['source_url']=='https://www.youtube.com/watch?v='+vid+'&t='+str(math.floor(ev['start']))+'s','timestamp URL'
   quotes.add((vid,q))
 except (AssertionError,KeyError,TypeError,IndexError) as e:issues.append({'video_id':vid,'issue':str(e)})
missing=set(expected)-seen
if missing:issues.append({'missing_ids':sorted(missing)})
out={'validated_at':datetime.now(timezone.utc).isoformat(),'source_record_slice':[100,200],'expected_records':100,'reviewed_records':len(data['records']),'complete_scoped_coverage':seen==set(expected),'hashes_checked':len(seen),'tool_entries_checked':tools_count,'unique_evidence_excerpts_checked':len(quotes),'statuses':statuses,'records_with_no_established_tools':len(empty),'empty_tool_video_ids':empty,'issues':issues,'valid':not issues,'analysis_file_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'method':'Assistant reviewed retrieved build/tool passages in context. Integrity validation checks hashes, exact excerpts, source scope and timestamp links; it does not independently verify usage claims or caption normalization.','paid_calls':0,'network_requests':0}
f=P/'tech-stack-video-b-validation.json';tmp=f.with_suffix('.json.tmp');tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2));tmp.replace(f)
print(json.dumps({k:v for k,v in out.items() if k!='empty_tool_video_ids'}))
if issues:raise SystemExit(1)
