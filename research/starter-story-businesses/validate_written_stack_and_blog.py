"""Offline evidence integrity and coverage checks, not verification of source claims."""
import hashlib,json,re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
P=Path(__file__).resolve().parent
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
raw={r['source_url']:r for r in json.loads((P/'case-studies.json').read_text())['records']}
expected={r['source_url'] for f in ['article-case-analysis.json','additional-article-case-analysis.json','software-article-analysis.json'] for r in json.loads((P/f).read_text())['records']}
doc=json.loads((P/'tech-stack-written.json').read_text());recs=doc['records'];assert len(recs)==len(expected)==53
assert {r['source_url'] for r in recs}==expected
count=0;statuses=Counter()
for r in recs:
 s=raw[r['source_url']];assert r['content_sha256']==s['content_sha256']==hashlib.sha256((P/s['raw_text_path']).read_bytes()).hexdigest()
 assert r['review_status']=='stack_passages_reviewed' and r['note']
 quotes=set()
 for t in r['tools']:
  assert t['name'] and t['role'] and t['context'];assert t['status'] in {'used','former','planned','mentioned','unclear'}
  e=t['evidence'];idx=e['section_index'];assert idx in r['reviewed_section_indices'];sec=s['sections'][idx];text=sec['text']
  assert e['section']==sec['heading'] and e['source_url']==sec['source_url'] and e['section_sha256']==sha(text)
  assert 0<=e['char_start']<e['char_end']<=len(text)
  assert sha(text[e['char_start']:e['char_end']])==e['support_sha256']
  if e['excerpt']:
   assert e['excerpt'] in text and len(e['excerpt'].split())<=20;quotes.add(e['excerpt'])
  count+=1;statuses[t['status']]+=1
 assert sum(len(q.split()) for q in quotes)<=25
 assert not quotes, 'Do not add quote words to existing written-source budgets'
blog=json.loads((P/'blog-resources.json').read_text());urls={u for u in json.loads((P/'sitemap-urls.json').read_text()) if urlparse(u).path.startswith('/blog/')}
assert len(urls)==86 and {r['url'] for r in blog['records']}==urls and len(blog['records'])==86
for r in blog['records']:
 s=json.loads((P/'blog-archive/records'/(urlparse(r['url']).path.rsplit('/',1)[1]+'.json')).read_text())
 assert r['status']==s['collection_status'] and r['source_kind']=='blog_resource'
 if r['status']!='collected':continue
 text=(P/'blog-archive'/s['raw_text_path']).read_text();assert sha(text)==r['content_sha256']==s['content_sha256']
 assert r['headings']==[x['heading'] for x in s['sections']]
 assert r['excerpt'] and len(r['excerpt'].split())<=20 and r['excerpt'] in ' '.join(text.split())
 assert (P/'blog-archive/html'/(urlparse(r['url']).path.rsplit('/',1)[1]+'.html')).exists()
result={'result':'passed','written_sources':len(recs),'written_sources_with_named_tools':sum(bool(r['tools']) for r in recs),'tool_evidence_references':count,'tool_status_counts':dict(statuses),'additional_quoted_words':0,'blog_checked':len(blog['records']),'blog_collected':sum(r['status']=='collected' for r in blog['records']),'limitation':'Offline hash, location and coverage validation. Stack interpretation was manual; source assertions and present-day usage are not independently verified.'}
(P/'tech-stack-written-validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
