"""Upgrade extracted records; remove recommendation/footer material from bodies."""
import hashlib,json,re
import collect_cases as C
from pathlib import Path
R=Path(__file__).parent
count=0
for p in (R/'case-records').glob('*.json'):
 d=json.loads(p.read_text())
 if d.get('collection_status')!='collected':continue
 keep=[]
 for b in d['sections']:
  if re.match(r'^(?:Discover Similar Business Ideas|More about .*:|More Case Studies)',b['heading'],re.I):break
  keep.append(b)
 d['sections']=keep
 names={b['heading'] for b in keep}
 for field in ['article_revenue_mentions','channel_mentions']:
  d[field]=[x for x in d.get(field,[]) if x['section'] in names]
 if d.get('source_type')=='founder_interview':d['source_type']='written_case_study'
 first_person=bool(keep and re.search(r"\b(?:I am|I'm|I’m|my name|I started|I built|I run)\b",keep[0]['text'],re.I))
 d['case_study_format']='brief_update' if d.get('brief_update') else 'first_person_qa' if first_person else 'narrated_or_mixed'
 d['is_follow_up_update']=bool(keep and 'This is a follow up story' in keep[0]['text'])
 d['original_interview_origin_verified']=False
 d['category_evidence']='unreviewed_site_tag'
 d.update(C.business_link(d.get('business_url_raw') or d.get('business_url')))
 if d.get('description','').startswith('Founder interview about '):d['description']=d['description'].replace('Founder interview about ','Written case study about ',1)
 txt='\n\n'.join(b['heading']+'\n'+b['text'] for b in keep)
 d['content_sha256']=hashlib.sha256(txt.encode()).hexdigest();d['word_count']=len(txt.split())
 (R/d['raw_text_path']).write_text(txt)
 tmp=p.with_suffix('.json.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2));tmp.replace(p)
 count+=1
print('Cleaned',count,'case records')
