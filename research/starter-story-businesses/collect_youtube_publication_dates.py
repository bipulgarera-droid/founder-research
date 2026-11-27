"""Read only official YouTube HTML metadata, never video/audio/captions."""
import argparse,datetime,hashlib,json,re,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'youtube-publication-dates.json'
EVID=ROOT/'youtube-publication-date-evidence'

def utcnow():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(data):return hashlib.sha256(data).hexdigest()
def dump(path,data):
 temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');temp.replace(path)
def catalogue():
 rows=[]
 for name,fmt in [('youtube-catalogue.json','regular'),('youtube-shorts.json','short')]:
  for i,e in enumerate(json.loads((ROOT/'raw'/name).read_text())['entries']):
   rows.append({'video_id':e['id'],'format':fmt,'catalogue_index':i,'catalogue_title':e.get('title'),'source_url':'https://www.youtube.com/watch?v='+e['id'],'published_at':None,'publication_date':None,'precision':None,'status':'not_attempted','basis':None,'retrieved_at':None,'publish_timestamp':None,'upload_timestamp':None,'evidence':None})
 assert len(rows)==586 and len({x['video_id'] for x in rows})==586
 return rows

def extract(text):
 match=re.search(r'(?:var\s+)?ytInitialPlayerResponse\s*=\s*',text)
 if not match:return None,None
 obj,end=json.JSONDecoder().raw_decode(text[match.end():])
 raw=text[match.end():match.end()+end]
 m=re.search(r'"microformat"\s*:\s*',raw)
 raw_micro=None
 if m:
  _,n=json.JSONDecoder().raw_decode(raw[m.end():]);raw_micro=raw[m.end():m.end()+n]
 return obj,raw_micro

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--limit',type=int,default=586);parser.add_argument('--delay',type=float,default=1.5);args=parser.parse_args()
 rows=catalogue();EVID.mkdir(exist_ok=True)
 if OUT.exists():
  old={r['video_id']:r for r in json.loads(OUT.read_text())['records']}
  for row in rows:
   if row['video_id'] in old:row.update(old[row['video_id']])
 data={'schema_version':1,'scope':{'regular':201,'short':385,'total':586},'method':'Official YouTube watch-page microformat only; no media or transcript requested. Source identity checked against videoDetails.videoId. Public metadata is not an independent historical audit.','date_policy':'published_at and publication_date retain the source calendar day from publishDate without timezone conversion. Full publishDate and uploadDate are preserved separately.','records':rows,'updated_at':utcnow()}
 def persist():
  data['updated_at']=utcnow();data['counts']={s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})};dump(OUT,data)
 persist();attempted=0
 for row in rows:
  if row['status']=='verified_source_metadata':continue
  if attempted>=args.limit:break
  attempted+=1;url=row['source_url'];stamp=utcnow()
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept-Language':'en-US,en;q=0.8'})
   with urllib.request.urlopen(req,timeout=30) as response:
    body=response.read();status=response.status;resolved=response.url
   text=body.decode('utf-8');player,raw_micro=extract(text)
   play=(player or {}).get('playabilityStatus',{})
   reason=' '.join([str(play.get('reason',''))]+[str(x) for x in play.get('messages',[])])
   blocked=bool(re.search(r"confirm you.?re not a bot|unusual traffic|automated queries|<title>\s*Sorry",reason+' '+text[:20000],re.I))
   if blocked:
    row.update(status='blocked_verification',retrieved_at=stamp,basis='Official response requested verification; stopped without retry',error=reason[:300] or 'Verification response')
    data['stop_reason']='verification_boundary';persist();print(json.dumps({'stopped':'verification_boundary','video_id':row['video_id'],'reason':row['error']}),flush=True);break
   if not player:
    row.update(status='metadata_unavailable',retrieved_at=stamp,basis='No ytInitialPlayerResponse in official HTML',response_sha256=sha(body));persist();print(json.dumps({'video_id':row['video_id'],'status':row['status']}),flush=True);time.sleep(args.delay);continue
   details=player.get('videoDetails',{});identity=details.get('videoId');micro=player.get('microformat',{}).get('playerMicroformatRenderer',{})
   if identity!=row['video_id']:
    row.update(status='identity_unverified',retrieved_at=stamp,basis='Requested ID does not match official player videoDetails.videoId',observed_video_id=identity);persist();print(json.dumps({'video_id':row['video_id'],'status':row['status']}),flush=True);time.sleep(args.delay);continue
   publish=micro.get('publishDate');upload=micro.get('uploadDate')
   evidence={'video_id':row['video_id'],'source_url':url,'resolved_url':resolved,'retrieved_at':stamp,'http_status':status,'response_sha256':sha(body),'extraction':'ytInitialPlayerResponse.microformat.playerMicroformatRenderer','player_video_id':identity,'player_title':details.get('title'),'playability_status':play.get('status'),'playability_reason':reason or None,'microformat_json':raw_micro,'microformat_sha256':sha(raw_micro.encode()) if raw_micro else None,'publishDate':publish,'uploadDate':upload,'liveBroadcastDetails':micro.get('liveBroadcastDetails')}
   ep=EVID/(row['video_id']+'.json');dump(ep,evidence)
   row.update(retrieved_at=stamp,evidence={'path':str(ep.relative_to(ROOT)),'sha256':sha(ep.read_bytes()),'player_video_id':identity,'publish_field':'ytInitialPlayerResponse.microformat.playerMicroformatRenderer.publishDate','upload_field':'ytInitialPlayerResponse.microformat.playerMicroformatRenderer.uploadDate','response_sha256':sha(body)},publish_timestamp=publish,upload_timestamp=upload)
   if publish and re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:T.*)?',publish):
    day=publish[:10];datetime.date.fromisoformat(day)
    row.pop('error',None);row.update(published_at=day,publication_date=day,precision='day',status='verified_source_metadata',basis='Identity-checked official YouTube player microformat publishDate; source calendar day retained',source_timestamp_precision='second' if re.match(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',publish) else 'day',upload_publication_differ=publish!=upload if upload else None)
   else:row.update(status='publication_date_unavailable',basis='Identity matched but official microformat has no valid publishDate')
   persist();print(json.dumps({'video_id':row['video_id'],'status':row['status'],'published_at':row['published_at'],'verified':sum(r['status']=='verified_source_metadata' for r in rows)},ensure_ascii=False),flush=True)
  except urllib.error.HTTPError as e:
   row.update(status='blocked_http' if e.code in (403,429) else 'http_error',retrieved_at=stamp,basis='Official YouTube request failed',error='HTTP '+str(e.code));data['stop_reason']='http_'+str(e.code);persist();print(json.dumps({'stopped':data['stop_reason'],'video_id':row['video_id']}),flush=True);break
  except Exception as e:
   row.update(status='retrieval_error',retrieved_at=stamp,basis='Metadata request/extraction failed',error=type(e).__name__+': '+str(e)[:250]);data['stop_reason']='retrieval_error';persist();print(json.dumps({'stopped':'retrieval_error','video_id':row['video_id'],'error':row['error']}),flush=True);break
  time.sleep(args.delay)
 persist();print(json.dumps({'complete_attempt':'bounded_run','counts':data['counts'],'attempted_this_run':attempted}),flush=True)
if __name__=='__main__':main()
