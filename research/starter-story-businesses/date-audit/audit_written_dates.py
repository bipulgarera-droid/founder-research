"""Offline date audit. Does not mutate archived evidence, reviews or app data."""
from pathlib import Path
from datetime import datetime,date,timezone
from collections import Counter,defaultdict
import json,re,hashlib
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(__file__).resolve().parent
AS_OF=date(2026,11,20)

def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,value):
 p=OUT/name;t=p.with_suffix('.tmp');t.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');t.replace(p)
def parse_iso(value):
 if not value:return None
 try:
  d=datetime.fromisoformat(value.replace('Z','+00:00'))
  if d.tzinfo is None:d=d.replace(tzinfo=timezone.utc)
  return d.astimezone(timezone.utc)
 except (ValueError,TypeError):return None

def parse_display(value):
 if not value:return None
 s=re.sub(r'(?<=\d)(st|nd|rd|th)\b','',value)
 s=re.sub(r'^(Published|Updated|Last updated)\s*:\s*','',s,flags=re.I).strip()
 for fmt in ['%B %d, %Y','%b %d, %Y','%Y-%m-%d']:
  try:return datetime.strptime(s,fmt).date().isoformat()
  except ValueError:pass
 return None

def display_role(value):
 if value and re.match(r'^(?:Updated|Last updated)\s*:',value,re.I):return 'modified'
 return 'published' if value else None

def normalize_url(s):return s.split('#')[0].rstrip('/') if s else None

def json_dates(obj,path='$'):
 if isinstance(obj,dict):
  for k,v in obj.items():
   p=path+'.'+k
   if k in ['datePublished','dateModified','dateCreated'] and isinstance(v,str):yield k,v,p
   if isinstance(v,(dict,list)):yield from json_dates(v,p)
 elif isinstance(obj,list):
  for i,v in enumerate(obj):yield from json_dates(v,f'{path}[{i}]')

htmls=defaultdict(list);html_inventory=[]
for path in list((ROOT/'raw').glob('*.html'))+list((ROOT/'blog-archive/html').glob('*.html')):
 raw=path.read_bytes();text=raw.decode('utf-8');soup=BeautifulSoup(text,'lxml')
 canonical=soup.select_one('link[rel=canonical]');canonical_url=normalize_url(canonical.get('href') if canonical else None)
 url=canonical_url
 if path.parent==ROOT/'blog-archive/html':
  source_record=ROOT/'blog-archive/records'/(path.stem+'.json')
  if source_record.exists():url=normalize_url(json.loads(source_record.read_text()).get('source_url'))
 if not url or not any(x in url for x in ['/stories/','/blog/']):continue
 ev=[]
 for tag in soup.find_all('meta'):
  prop=tag.get('property') or tag.get('name') or tag.get('itemprop')
  if prop in ['article:published_time','article:modified_time','datePublished','dateModified','dateCreated']:
   value=tag.get('content');ev.append({'kind':'html_meta','locator':f'meta[{"property" if tag.get("property") else "name" if tag.get("name") else "itemprop"}="{prop}"]','field':prop,'raw':value,'date':parse_iso(value).date().isoformat() if parse_iso(value) else None})
 article=soup.select_one('article[itemtype="http://schema.org/Article"]')
 for i,tag in enumerate((article or soup).select('.updated-info, time, [itemprop=datePublished], [itemprop=dateModified]')):
  value=' '.join(tag.get_text(' ',strip=True).split());ev.append({'kind':'html_visible','locator':'.updated-info' if 'updated-info' in tag.get('class',[]) else tag.name,'field':'displayed_date','date_role':display_role(value),'raw':value,'date':parse_display(value),'datetime_attribute':tag.get('datetime')})
 errors=[]
 for i,tag in enumerate(soup.select('script[type="application/ld+json"]')):
  try:
   for k,v,jpath in json_dates(json.loads(tag.get_text())):ev.append({'kind':'html_jsonld','locator':f'script[type="application/ld+json"][{i}] {jpath}','field':k,'raw':v,'date':parse_iso(v).date().isoformat() if parse_iso(v) else None})
  except (ValueError,TypeError) as e:errors.append({'script_index':i,'error':type(e).__name__})
 item={'source_url':url,'canonical_url':canonical_url,'html_path':str(path.relative_to(ROOT)),'html_sha256':sha(raw),'evidence':ev,'jsonld_parse_errors':errors}
 htmls[url].append(item);html_inventory.append(item)

rows=[];overrides=[]
for group,folder in [('written_case',ROOT/'case-records'),('blog',ROOT/'blog-archive/records')]:
 for path in sorted(folder.glob('*.json')):
  raw=path.read_bytes();r=json.loads(raw);url=normalize_url(r.get('source_url'));pub=parse_iso(r.get('published_at'));mod=parse_iso(r.get('modified_at'));ret=parse_iso(r.get('retrieved_at'));disp=parse_display(r.get('displayed_date'));matches=htmls.get(url,[])
  flags=[]
  for f in ['published_at','modified_at','retrieved_at']:
   if r.get(f) and not parse_iso(r[f]):flags.append(f+'_invalid')
  if r.get('displayed_date') and not disp:flags.append('displayed_date_unparsed')
  if pub and disp and display_role(r.get('displayed_date'))=='published' and pub.date().isoformat()!=disp:flags.append('publication_display_conflict')
  if mod and disp and display_role(r.get('displayed_date'))=='modified' and mod.date().isoformat()!=disp:flags.append('modified_display_conflict')
  if pub and pub.date()>AS_OF:flags.append('publication_future_as_of_audit')
  if pub and ret and pub.date()>ret.date():flags.append('publication_after_retrieval_day')
  if mod and mod.date()>AS_OF:flags.append('modified_future_as_of_audit')
  if mod and ret and mod>ret:flags.append('modified_after_retrieval')
  if mod and pub and mod<pub:flags.append('modified_before_publication')
  he=[]
  for m in matches:
   for e in m['evidence']:
    he.append({**e,'html_path':m['html_path'],'html_sha256':m['html_sha256']})
    if e['date'] and pub and e['field'] in ['article:published_time','datePublished','dateCreated'] and e['date']!=pub.date().isoformat():flags.append('saved_html_publication_conflict')
    if e['date'] and mod and e['field'] in ['article:modified_time','dateModified'] and e['date']!=mod.date().isoformat():flags.append('saved_html_modified_conflict')
    if e['kind']=='html_visible' and e.get('date_role')=='published' and e['date'] and pub and e['date']!=pub.date().isoformat():flags.append('saved_html_visible_publication_conflict')
    if e['kind']=='html_visible' and e.get('date_role')=='modified' and e['date'] and mod and e['date']!=mod.date().isoformat():flags.append('saved_html_visible_modified_conflict')
  available_pub_dates={e['date'] for e in he if e['date'] and e['field'] in ['article:published_time','datePublished']}
  pub_date=pub.date().isoformat() if pub else None
  effective_date=pub_date
  basis='archived_html_meta_field_only' if pub else 'missing_in_saved_record'
  if pub and disp and display_role(r.get('displayed_date'))=='published' and disp==pub_date:basis='saved_meta_and_displayed_label_agree'
  if pub and available_pub_dates=={pub_date}:basis='retained_html_metadata_confirms_saved_publication'
  if not pub and len(available_pub_dates)==1:
   effective_date=next(iter(available_pub_dates));basis='recovered_from_retained_html_publication_metadata'
   candidates=[e for e in he if e['field'] in ['article:published_time','datePublished'] and e['date']==effective_date]
   overrides.append({'source_url':url,'record_path':str(path.relative_to(ROOT)),'field':'published_at','archived_value':r.get('published_at'),'proposed_value':candidates[0]['raw'],'date':effective_date,'basis':basis,'scope':r.get('collection_status'),'evidence':candidates,'safe_for_collected_prose_display':r.get('collection_status')=='collected'})
  reviewed_path=ROOT/'written-reviews'/path.name if group=='written_case' else None
  review=None
  if reviewed_path and reviewed_path.exists():
   rv=json.loads(reviewed_path.read_text());review={'path':str(reviewed_path.relative_to(ROOT)),'source_published_at':rv.get('source_published_at'),'matches_archived_publication':rv.get('source_published_at')==r.get('published_at'),'metric_count':len(rv.get('reported_metrics',[])),'metrics_with_explicit_period':sum(bool(m.get('period')) for m in rv.get('reported_metrics',[])),'metrics_publication_mismatch':sum(m.get('source_published_at')!=r.get('published_at') for m in rv.get('reported_metrics',[]))}
   if not review['matches_archived_publication']:flags.append('review_source_publication_conflict')
   if review['metrics_publication_mismatch']:flags.append('review_metric_source_publication_conflict')
  evidence=[]
  for f in ['published_at','modified_at','displayed_date','retrieved_at']:
   if r.get(f):evidence.append({'kind':'saved_record','path':str(path.relative_to(ROOT)),'sha256':sha(raw),'json_pointer':'/'+f,'raw':r[f]})
  rows.append({'source_url':url,'source_group':group,'collection_status':r.get('collection_status'),'record_path':str(path.relative_to(ROOT)),'record_sha256':sha(raw),'content_sha256':r.get('content_sha256'),'publication':{'archived_value':r.get('published_at'),'date':pub_date,'suggested_date':effective_date,'precision':'day' if effective_date else None,'basis':basis,'independent_original_publication_verified':False},'displayed_date':{'raw':r.get('displayed_date'),'date':disp,'role':display_role(r.get('displayed_date'))},'modified':{'raw':r.get('modified_at'),'date':mod.date().isoformat() if mod else None,'meaning':'Publisher page-modification metadata; does not establish interview or revenue freshness'},'retrieved':{'raw':r.get('retrieved_at'),'date':ret.date().isoformat() if ret else None,'meaning':'Archive collection date; not publication or revenue measurement'},'profile_revenue':{'has_value':r.get('current_profile_revenue_usd_month') is not None,'measurement_date':r.get('current_profile_revenue_as_of'),'meaning':'Current profile revenue has no supplied measurement date when null; publication/retrieval must not be substituted'},'canonical_urls':[m['canonical_url'] for m in matches],'saved_html_count':len(matches),'source_evidence':evidence,'html_evidence':he,'review_audit':review,'flags':sorted(set(flags))})

summaries={}
for group in ['written_case','blog']:
 allrows=[r for r in rows if r['source_group']==group];collected=[r for r in allrows if r['collection_status']=='collected']
 def counts(a):
  return {'records':len(a),'publication_present':sum(bool(r['publication']['archived_value']) for r in a),'publication_missing':sum(not r['publication']['archived_value'] for r in a),'publication_valid':sum(bool(r['publication']['date']) for r in a),'displayed_date_present':sum(bool(r['displayed_date']['raw']) for r in a),'displayed_date_missing':sum(not r['displayed_date']['raw'] for r in a),'displayed_date_valid':sum(bool(r['displayed_date']['date']) for r in a),'visible_publication_labels':sum(r['displayed_date']['role']=='published' for r in a),'visible_modified_labels':sum(r['displayed_date']['role']=='modified' for r in a),'retained_html_available':sum(r['saved_html_count']>0 for r in a),'modified_present':sum(bool(r['modified']['raw']) for r in a),'retrieved_present':sum(bool(r['retrieved']['raw']) for r in a),'profile_revenue_with_unknown_measurement_date':sum(r['profile_revenue']['has_value'] and not r['profile_revenue']['measurement_date'] for r in a),'date_basis_counts':dict(Counter(r['publication']['basis'] for r in a)),'flag_counts':dict(Counter(f for r in a for f in r['flags']))}
 summaries[group]={'all_saved_records':counts(allrows),'collected_prose':counts(collected),'statuses':dict(Counter(r['collection_status'] for r in allrows)),'publication_years':dict(sorted(Counter(r['publication']['date'][:4] for r in collected if r['publication']['date']).items())),'modified_2026_with_publication_before_2025':sum((r['modified']['date'] or '').startswith('2026') and (r['publication']['date'] or '9999')<'2025' for r in collected)}
summary={'audited_at':datetime.now(timezone.utc).isoformat(),'audit_as_of_date':AS_OF.isoformat(),'scope':'Every saved case-record and blog record; all retained matching HTML; read-only review date consistency. No network or source mutation.','totals':summaries,'anomaly_records':sum(bool(r['flags']) for r in rows),'overrides_count':len(overrides),'collected_prose_override_count':sum(r['safe_for_collected_prose_display'] for r in overrides),'reviewed_cases_checked':sum(r['review_audit'] is not None for r in rows),'html_files_checked':len(html_inventory),'limitations':['Most written case HTML responses were not retained. Saved metadata and visible labels are publisher claims, not independent proof of first publication.','Matching HTML/meta/JSON-LD values are corroborating publisher fields, not independent sources.','Page modification does not prove updated interview claims, product pricing or revenue.','Publication may postdate the founder interview or describe historical stages; numeric metrics retain their own periods.','No automatic date is inferred from an article title, founder business start date, body year, sitemap or collection timestamp.']}
write('written-date-audit.json',{'summary':summary,'records':rows});write('written-date-overrides.json',{'audit_as_of_date':AS_OF.isoformat(),'records':overrides,'policy':'Only retained-HTML supported recoveries. No archived source or review changed. Non-prose recovered dates must not create founder cases.'});write('written-date-anomalies.json',{'summary':summary,'records':[r for r in rows if r['flags']]});write('written-html-date-evidence.json',{'records':html_inventory});write('written-date-summary.json',summary)

compact=[]
for r in rows:
 if r['collection_status']!='collected':continue
 conflict=[f for f in r['flags'] if 'conflict' in f]
 status='conflicting_source_dates' if conflict else 'invalid_source_date' if not r['publication']['date'] else 'corroborated_archive' if r['publication']['basis'] in ['saved_meta_and_displayed_label_agree','retained_html_metadata_confirms_saved_publication'] else 'publisher_metadata_only'
 raw_root=ROOT/'blog-archive' if r['source_group']=='blog' else ROOT
 src=json.loads((ROOT/r['record_path']).read_text());text_path=raw_root/src['raw_text_path'];text_matches=text_path.exists() and sha(text_path.read_bytes())==r['content_sha256']
 assert text_matches, r['source_url']+' source text hash mismatch'
 compact.append({'source_url':r['source_url'],'source_group':r['source_group'],'published_at':r['publication']['archived_value'],'publication_date':r['publication']['date'],'status':status,'basis':r['publication']['basis'],'source_content_sha256':r['content_sha256'],'source_record_path':r['record_path'],'source_record_sha256':r['record_sha256'],'source_text_hash_verified':text_matches,'modified_at':r['modified']['raw'],'retrieved_at':r['retrieved']['raw'],'displayed_date':r['displayed_date'],'conflicts':conflict,'anomalies':r['flags'],'canonical_urls':r['canonical_urls'],'provenance':r['source_evidence']+r['html_evidence'],'limitation':'Publisher-reported publication date, not independently verified first publication or revenue measurement date.'})
compact_summary={'as_of':AS_OF.isoformat(),'records':len(compact),'statuses':dict(Counter(r['status'] for r in compact)),'invalid_dates':sum(r['status']=='invalid_source_date' for r in compact),'conflicting_records':sum(bool(r['conflicts']) for r in compact),'future_publication_dates':sum('publication_future_as_of_audit' in r['anomalies'] for r in compact),'verified_source_text_hashes':sum(r['source_text_hash_verified'] for r in compact),'no_sources_changed':True,'network_requests':0,'api_spend_inr':0}
write('written-publication-date-audit.json',{'summary':compact_summary,'records':compact})
write('written-date-validation.json',compact_summary)
print(json.dumps(summary,indent=2));print(json.dumps(compact_summary))

