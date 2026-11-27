"""Free public /blog collection, isolated from founder-case records and UI content."""
import hashlib,json,time,sys
from pathlib import Path
from urllib.parse import urlparse
import requests
import collect_cases as parser
P=Path(__file__).resolve().parent;A=P/'blog-archive';H=A/'html';R=A/'records'
H.mkdir(parents=True,exist_ok=True);R.mkdir(parents=True,exist_ok=True)
parser.ROOT=A;parser.ARTICLES=A/'articles'
urls=sorted({u for u in json.loads((P/'sitemap-urls.json').read_text()) if urlparse(u).scheme=='https' and urlparse(u).hostname=='www.starterstory.com' and urlparse(u).path.startswith('/blog/')})
assert len(urls)==86

def export():
    rows=[]
    for u in urls:
        f=R/(urlparse(u).path.rsplit('/',1)[1]+'.json')
        if not f.exists():continue
        r=json.loads(f.read_text());sections=r.get('sections',[]);first=next((s['text'] for s in sections if s.get('text')),None)
        excerpt=' '.join(first.split()[:20]) if first else None
        rows.append({'url':u,'title':r.get('title'),'published_at':r.get('published_at'),'headings':[s['heading'] for s in sections],'excerpt':excerpt,'status':r['collection_status'],'content_sha256':r.get('content_sha256'),'retrieved_at':r.get('retrieved_at'),'http_status':r.get('http_status'),'source_kind':'blog_resource','note':'Public blog resource, not a newly identified founder business. Full text remains in the local research archive.'})
    counts={}
    for r in rows:counts[r['status']]=counts.get(r['status'],0)+1
    payload={'records':rows,'coverage':{'discovered':len(urls),'checked':len(rows),'collected':sum(r['status']=='collected' for r in rows),'remaining_unchecked':len(urls)-len(rows),'statuses':counts,'api_spend_inr':0,'scope':'86 /blog/ article URLs in saved public sitemap; /blog index and other website sections are outside this bounded collection.','complete_site_coverage_verified':False}}
    parser.atomic_json(P/'blog-resources.json',payload);return payload['coverage']

last=0
for n,u in enumerate(urls):
    slug=urlparse(u).path.rsplit('/',1)[1];target=R/(slug+'.json');htmlpath=H/(slug+'.html')
    if target.exists() and ('--retry-errors' not in sys.argv or json.loads(target.read_text()).get('collection_status')!='fetch_error'):continue
    if htmlpath.exists():
        body=htmlpath.read_text();r=parser.extract(body,u);r['http_status']=200;r['archive_origin']='Saved public HTTP response from this collection'
    else:
        time.sleep(max(0,last+1.7-time.monotonic()));last=time.monotonic()
        try:
            resp=requests.get(u,timeout=(12,35),headers={'User-Agent':'Mozilla/5.0 (compatible; personal case study research)'})
            if resp.status_code in [401,403,429]:
                r={'source_url':u,'collection_status':'access_or_rate_limit','http_status':resp.status_code,'retrieved_at':parser.now()};parser.atomic_json(target,r);export();print(json.dumps({'stopped':r}),flush=True);break
            elif resp.status_code!=200:r={'source_url':u,'collection_status':'http_error','http_status':resp.status_code,'retrieved_at':parser.now()}
            else:
                htmlpath.write_text(resp.text);r=parser.extract(resp.text,u);r['http_status']=resp.status_code;r['response_url']=resp.url
        except requests.RequestException as e:r={'source_url':u,'collection_status':'fetch_error','error':type(e).__name__,'retrieved_at':parser.now()}
    r['source_type']='blog_resource';parser.atomic_json(target,r)
    if (n+1)%10==0:print(json.dumps(export()),flush=True)
print(json.dumps(export()),flush=True)
