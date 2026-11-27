import json,hashlib,math,sys
from pathlib import Path
from datetime import datetime,timezone
P=Path(__file__).parent
R=json.loads((P/'video-case-analysis.json').read_text())['records']
def save(file):
 out=P/'tech-stack-video-b.json';payload=json.loads(out.read_text()) if out.exists() else {'records':[]};existing={r['video_id']:r for r in payload['records']}
 for draft in json.loads(Path(file).read_text()):
  index=draft['index'];assert 100<=index<200
  base=R[index];s=json.loads((P/'transcripts'/(base['video_id']+'.json')).read_text());text=s['text'];sha=hashlib.sha256(text.encode()).hexdigest();assert sha==s['sha256']==base['transcript_sha256'];assert s['format']!='short';tools=[]
  for g in draft.get('groups',[]):
   quote=g['excerpt'];assert len(quote.split())<=25;pos=text.find(quote);assert pos>=0,(index,quote)
   offset=0;seg=None
   for q in s['segments']:
    if offset<=pos<offset+len(q['text']):seg=q;break
    offset+=len(q['text'])+1
   assert seg
   ev={'excerpt':quote,'start':seg['start'],'source_url':'https://www.youtube.com/watch?v='+s['video_id']+'&t='+str(math.floor(seg['start']))+'s'}
   items=g.get('tools') or [n.split('|',1)+[g.get('status','used'),g['context']] for n in g.get('names',[])]
   for t in items:
    tools.append(dict(zip(['name','role','status','context'],t))|{'evidence':ev.copy()})
  existing[s['video_id']]={'video_id':s['video_id'],'transcript_sha256':sha,'review_status':'stack_passages_reviewed','tools':tools,'note':draft.get('note','Stack/build passages reviewed in context; source-period usage claims, not independent verification or a complete cost inventory.')}
 payload['records']=sorted(existing.values(),key=lambda x:next(i for i,r in enumerate(R) if r['video_id']==x['video_id']));payload['updated_at']=datetime.now(timezone.utc).isoformat();tmp=out.with_suffix('.json.tmp');tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2));tmp.replace(out);print(len(payload['records']))
if __name__=='__main__':save(sys.argv[1])
