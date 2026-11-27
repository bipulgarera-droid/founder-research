"""Offline checks of official publication metadata evidence, without network."""
import datetime,hashlib,json,re
from pathlib import Path
R=Path(__file__).resolve().parent
D=json.loads((R/'youtube-publication-dates.json').read_text());errors=[];expected={};hashes={}
for filename,fmt in [('youtube-catalogue.json','regular'),('youtube-shorts.json','short')]:
 p=R/'raw'/filename;hashes[str(p.relative_to(R))]=hashlib.sha256(p.read_bytes()).hexdigest()
 for i,x in enumerate(json.loads(p.read_text())['entries']):expected[x['id']]=(fmt,i)
seen=set();counts={};difference=[];format_counts={};verified=0
for row in D['records']:
 vid=row['video_id'];status=row['status'];counts[status]=counts.get(status,0)+1
 try:
  assert vid in expected and vid not in seen,'missing/unexpected/duplicate ID';seen.add(vid)
  assert (row['format'],row['catalogue_index'])==expected[vid],'catalogue assignment mismatch'
  assert row['source_url']=='https://www.youtube.com/watch?v='+vid,'canonical source URL mismatch'
  if status!='verified_source_metadata':
   assert row['published_at'] is None and row['publication_date'] is None,'unverified date populated'
   continue
  ref=row['evidence'];p=R/ref['path'];raw=p.read_bytes()
  assert hashlib.sha256(raw).hexdigest()==ref['sha256'],'evidence file hash mismatch'
  ev=json.loads(raw);snippet=ev['microformat_json']
  assert hashlib.sha256(snippet.encode()).hexdigest()==ev['microformat_sha256'],'microformat hash mismatch'
  micro=json.loads(snippet)['playerMicroformatRenderer']
  assert ev['player_video_id']==vid==ref['player_video_id']==ev['video_id'],'player identity mismatch'
  assert micro.get('externalVideoId')==vid,'raw microformat video identity mismatch'
  assert micro.get('canonicalUrl') in ('https://www.youtube.com/watch?v='+vid,'https://www.youtube.com/shorts/'+vid),'raw canonical URL mismatch'
  assert ev['source_url']==row['source_url'] and ev['http_status']==200,'source response mismatch'
  assert re.fullmatch('[0-9a-f]{64}',ev['response_sha256']) and ev['response_sha256']==ref['response_sha256'],'response hash malformed'
  pub=micro['publishDate'];upload=micro.get('uploadDate')
  assert row['publish_timestamp']==pub==ev['publishDate'],'publication timestamp mismatch'
  assert row['upload_timestamp']==upload==ev['uploadDate'],'upload timestamp mismatch'
  assert row['published_at']==pub[:10]==row['publication_date'],'source day changed'
  datetime.date.fromisoformat(row['publication_date']);datetime.datetime.fromisoformat(row['retrieved_at'])
  assert row['precision']=='day','unsupported displayed precision'
  if pub!=upload:difference.append({'video_id':vid,'publishDate':pub,'uploadDate':upload})
  verified+=1;format_counts[row['format']]=format_counts.get(row['format'],0)+1
 except Exception as e:errors.append({'video_id':vid,'error':str(e)})
if seen!=set(expected):errors.append({'error':'catalogue coverage mismatch'})
report={'validated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'catalogue_total':len(expected),'record_count':len(D['records']),'verified_with_matching_evidence':verified,'verified_by_format':format_counts,'status_counts':counts,'publication_upload_differences':difference,'source_catalogue_sha256':hashes,'errors':errors,'limitations':['Official public metadata reports publication time as retrieved; it is not an independent audit of historical availability.','A publication date is not the date of the founder metrics or claims in the video.','Source timezone calendar day is retained; no date inferred from relative ages, transcript content or catalogue order.']}
p=R/'youtube-publication-dates-validation.json';temp=p.with_suffix('.json.tmp');temp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');temp.replace(p)
print(json.dumps({k:v for k,v in report.items() if k not in ['source_catalogue_sha256','limitations','publication_upload_differences']},indent=2));print('upload/publication differences',len(difference))
