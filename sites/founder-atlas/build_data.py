from tech_stack import attach_tech_stack
from business_briefs import attach_business_briefs
from source_dates import publication_fields, latest_source_publication, calendar_day
from collections import Counter
"""Build a private static research snapshot from archived sources. No network or API calls."""
import json, re, hashlib, shutil, gzip
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit, parse_qs, urlencode

ROOT=Path(__file__).resolve().parent
RESEARCH=ROOT.parent.parent/'research'/'starter-story-businesses'
DIST=ROOT/'dist'
SHARED_HOSTS={'youtube.com','youtu.be','instagram.com','facebook.com','linkedin.com','x.com','twitter.com','linktr.ee','github.com','gumroad.com','etsy.com','amazon.com','medium.com','substack.com','tiktok.com','notion.so','producthunt.com','buymeacoffee.com','patreon.com','apps.apple.com','play.google.com'}
METRIC_DEFINITIONS={'acquisition_cost':'CAC / conversion cost','ltv':'Customer lifetime value','roas':'Return on ad spend','profit_margin':'Profit / margin','retention':'Churn / retention','operating_cost':'Operating costs','recurring_revenue':'Recurring revenue'}

def metric_dimensions(metrics):
    found=set()
    patterns={'acquisition_cost':r'\bcac\b|acquisition cost|cost per (?:customer|conversion)|conversion cost','ltv':r'\bltv\b|lifetime value','roas':r'\broas\b|return on ad spend','profit_margin':r'profit|margin','retention':r'churn|retention','operating_cost':r'expense|payroll|hosting cost|server cost|api cost|operating cost','recurring_revenue':r'recurring revenue|\bmrr\b|\barr\b'}
    for m in metrics:
        if not isinstance(m.get('value'),(int,float,dict,list)) or isinstance(m.get('value'),bool):continue
        context=' '.join(str(m.get(k) or '') for k in ('metric','period','qualifier')).lower()
        if re.search(r'forecast|target|projection|projected|goal|hypothetical|expected|planned',context):continue
        name=m.get('metric','').lower()
        for dimension,pattern in patterns.items():
            if re.search(pattern,name):found.add(dimension)
    return sorted(found)

def read(name,default=None):
    p=RESEARCH/name
    if not p.exists():return {} if default is None else default
    return json.loads(p.read_text())

def domain(url):
    if not url:return None
    try:
        value=url.strip()
        if '://' not in value:value='https://'+value
        if value.count('://')>1 or re.search(r'\s',value):return None
        host=urlsplit(value).hostname
        if host and ('.' not in host or host.lower().endswith(('https','http'))):return None
        return host.lower().removeprefix('www.') if host else None
    except ValueError:return None

def norm(value):return re.sub(r'[^a-z0-9]','',value.lower())
def ident(value):return 'b-'+hashlib.sha256(value.encode()).hexdigest()[:16]
def business_key(url,source_url):
    d=domain(url)
    if not d:return 'source:'+source_url
    if d not in SHARED_HOSTS:return 'domain:'+d
    p=urlsplit(url.strip() if '://' in url else 'https://'+url.strip())
    if not p.path.strip('/'):return 'source:'+source_url
    query=parse_qs(p.query)
    identity_query=urlencode({k:query[k][0] for k in ('id','v') if k in query})
    return 'account:'+d+p.path.rstrip('/')+('?' + identity_query if identity_query else '')
def array(value):return value if isinstance(value,list) else [value] if value else []
def normalize_metric(metric):
    m=dict(metric);value=m.get('value')
    if isinstance(value,list) and len(value)==2:
        m['value']={'min':value[0],'max':value[1]}
    elif isinstance(value,str):
        match=re.fullmatch(r'\s*([\d,]+(?:\.\d+)?)\s*[-–—]\s*([\d,]+(?:\.\d+)?)\s*',value)
        if match:
            m['source_value']=value
            m['value']={'min':float(match[1].replace(',','')),'max':float(match[2].replace(',',''))}
    return m
def normalize_analysis(a):
    result=dict(a)
    for field in ('replication_notes','advantages','evidence_gaps','acquisition','reported_metrics'):
        result[field]=array(result.get(field))
    result['reported_metrics']=[normalize_metric(m) for m in result['reported_metrics']]
    return result
def channel_group(value):
    v=value.lower()
    if 'apple' in v and 'ad' in v:return 'App-store ads'
    if any(x in v for x in ('google ads','google search ads','search ads','ppc')):return 'Search ads'
    if any(x in v for x in ('meta ads','instagram ads','tiktok ads','paid social')):return 'Paid social'
    if any(x in v for x in ('influencer','creator','ugc')):return 'Creators & influencers'
    if any(x in v for x in ('founder audience','existing youtube audience','existing audience')):return 'Existing audience'
    if any(x in v for x in ('word of mouth','customer referral','visible local adoption')):return 'Referrals & word of mouth'
    if any(x in v for x in ('cold outreach','direct outreach','cold email')):return 'Cold outreach'
    if any(x in v for x in ('reddit','facebook groups','community','hacker news')):return 'Communities'
    if any(x in v for x in ('organic social','instagram','x / twitter','linkedin','founder-led social','evergreen social')):return 'Organic social'
    if any(x in v for x in ('content marketing','content & newsletter')):return 'Content marketing'
    if any(x in v for x in ('door-to-door','direct sales')):return 'Direct sales'
    if any(x in v for x in ('partnership','guest-host')):return 'Partnerships'
    if any(x in v for x in ('marketplace','chrome web store','appsumo')):return 'Marketplaces & app stores'
    if 'product-led' in v:return 'Product-led growth'
    return value

def channel_groups(value):
    """Coarse retrieval labels; original wording and outcomes stay in the review."""
    v=value.lower()
    groups=set()
    paid=bool(re.search(r'\bads\b|advertising|\bppc\b|\bpaid\b|\bsem\b',v))
    if paid:
        if re.search(r'google|bing|search|\bppc\b|\bsem\b',v):groups.add('Search ads')
        if re.search(r'facebook|instagram|meta|tiktok|social|twitter',v):groups.add('Paid social')
        if 'apple' in v or 'app store' in v:groups.add('App-store ads')
        if not groups:groups.add('Other paid promotion')
    patterns={
        'SEO & organic search':r'\bseo\b|organic search|search.intent|search.discovery|search/content|search / llm',
        'Content & education':r'content|blog|educational|tutorial|newsletter|podcast|youtube|webinar',
        'Email & lifecycle':r'email|newsletter|lifecycle',
        'Cold outreach & direct sales':r'cold|outbound|direct sales|direct outreach|prospecting|sales calls|door.to.door',
        'Communities':r'communit|discord|reddit|forum|facebook group|hacker news|indie hacker|slack offer',
        'Referrals & advocacy':r'referral|word.of.mouth|advoca|recommendation|introductions',
        'Affiliates & partners':r'affiliat|partner|cross.promo',
        'Creators & sponsorships':r'influencer|creator|\bugc\b|sponsor|meme page|streamer',
        'Product Hunt & launches':r'product hunt|launch|presale|preorder|waitlist',
        'Marketplaces & directories':r'marketplace|appsumo|setapp|director|app.store|amazon|upwork|retail|distributor',
        'Events & professional network':r'event|conference|expo|trade show|professional|network|accelerator',
        'Existing audience & customers':r'existing|prior customer|founder audience|personal brand|past.client|cross.sell',
        'Product-led & free tools':r'product.led|freemium|free tool|free utility|onboarding|product sharing|dogfood|own.product',
        'Support & retention':r'support|retention|customer service|customer feedback|customer conversations|customer feature|personal.*follow.up',
        'PR & earned media':r'\bpr\b|\bpress\b|publicity|earned|journalist|wikipedia',
        'Pricing & offers':r'pricing|price offer|discount|black friday|upsell',
        'Offline promotion':r'flyer|door hanger|print|outdoor',
    }
    for group,pattern in patterns.items():
        if re.search(pattern,v):groups.add(group)
    if (not paid or 'organic' in v) and re.search(r'social|linkedin|twitter|tiktok|instagram|facebook|pinterest|\bx\b|build in public',v):groups.add('Organic social & founder content')
    return sorted(groups or {'Other source-specific tactic'})
def monthly_metric(metrics):
    # Never turn annual, lifetime, forecast or a last-28-day receipt into MRR.
    ordered=sorted(metrics,key=lambda m:(bool(re.search(r'earlier|previous|before|initial|at launch|first month|\bpeak\b',' '.join(str(m.get(k) or '') for k in ('metric','period')),re.I)), 'recurring' not in m.get('metric','').lower()))
    for m in ordered:
        metric=m.get('metric','').lower()
        period=m.get('period','').lower()
        if str(m.get('unit') or '').lower() in {'percent','percentage','%','multiple','ratio'}:continue
        if re.search(r'\bgrowth\b|\bchange\b|\bshare\b|\bpercentage\b',metric):continue
        context=' '.join(str(m.get(k) or '') for k in ('metric','period','qualifier')).lower()
        if re.search(r'forecast|target|projection|projected|goal|hypothetical|expected|planned',context):continue
        if re.search(r'incremental|added per month|new referral mrr|net new mrr',context):continue
        if any(k in metric for k in ('profit','forecast','target','spend','cost','projection','income','cumulative','lifetime','annual','yearly')):continue
        if any(k in period for k in ('28 days','cumulative','lifetime','annual','yearly')):continue
        monthly=bool(re.search(r'\bmonthly\b|\bmrr\b|per month',metric)) or period in ('monthly','per month','one recent month','current month as described','monthly run rate','monthly over the past year','last month','last 30 days / monthly')
        if not monthly:continue
        if not re.search(r'\brevenue\b|\bsales\b|\bturnover\b|\bmrr\b',metric):continue
        value=m.get('value')
        if isinstance(value,list) and len(value)==2:value={'min':value[0],'max':value[1]}
        if not isinstance(value,(int,float,dict)):continue
        return {'value':value,'currency':m.get('currency') or 'unspecified','kind':'mrr' if ('recurring' in metric or re.search(r'\bmrr\b',metric)) else 'revenue','label':'Interview: '+m['period'],'qualifier':m.get('qualifier'),'as_of':m.get('as_of'),'source_url':m.get('source_url')}
    return None

def dated_review_revenue(analyses):
    for analysis in sorted(analyses,key=lambda a:a.get('source_published_at') or '',reverse=True):
        if not analysis.get('source_published_at'):continue
        metric=monthly_metric(analysis.get('reported_metrics',[]))
        if metric:
            metric['source_published_at']=analysis['source_published_at']
            metric['label']='Published '+analysis['source_published_at'][:10]+': '+metric['label'].removeprefix('Interview: ')
            return metric
    return None

def empty_business(key,name):
    return {'id':ident(key),'name':name,'description':'','category':None,'category_basis':None,'model':None,'location':None,'founders':None,'employees':None,'founder':None,'website':None,'revenue':None,'published_at':None,'channels':[],'sources':[],'analyses':[],'reviewed':False,'software':False,'source_count':0,'search_text':''}

def closure_notice(text):
    # Only the publisher's explicit opening annotation, never generic failure talk.
    match=re.match(r'Introduction\s+Note: This business is no longer running\. It was started in\s*(\d{4})? and ended in (\d{4})\.(?: Reason for closure: ([^\n]+))?',text)
    if not match:return None
    reason=match[3] or ''
    # The publisher also uses this banner for acquisitions and rebrands.
    status=('acquired' if re.search(r'\bacquired\b',reason,re.I) else
            'renamed' if re.search(r'known as|change business name',reason,re.I) else
            'closed' if re.search(r'shut down',reason,re.I) else 'ended_unspecified')
    return {'status':status,'year':int(match[2]),'reason':reason,'basis':'Publisher status annotation in archived page; current operation unverified'}

def main():
    source=read('dashboard-records.json',{'records':[],'coverage':{}})
    written_dates={r['source_url']:r for r in read('date-audit/written-publication-date-audit.json',{'records':[]})['records']}
    video_dates={r['video_id']:r for r in read('youtube-publication-dates.json',{'records':[]})['records']}
    for video_id,audit in video_dates.items():
        if audit.get('status')!='verified_source_metadata':continue
        evidence=audit.get('evidence') or {}
        evidence_path=RESEARCH/evidence.get('path','')
        if evidence.get('player_video_id')!=video_id or not evidence_path.is_file() or hashlib.sha256(evidence_path.read_bytes()).hexdigest()!=evidence.get('sha256'):raise ValueError('Invalid video date evidence: '+video_id)
        if calendar_day(audit.get('publish_timestamp'))!=audit.get('published_at'):raise ValueError('Mismatched video publication day: '+video_id)
    for row in source['records']:
        audit=written_dates.get(row['source_url'])
        if audit and audit.get('source_content_sha256')!=row.get('content_sha256'):raise ValueError('Stale date audit: '+row['source_url'])
    article_reviews=read('article-case-analysis.json',{'records':[]})['records']+read('additional-article-case-analysis.json',{'records':[]})['records']+read('software-article-analysis.json',{'records':[]})['records']
    article_reviews += [json.loads(p.read_text()) for p in sorted((RESEARCH/'written-reviews').glob('*.json'))]
    if len({a['source_url'] for a in article_reviews}) != len(article_reviews):raise ValueError('Duplicate written-source reviews')
    # Longer source accounts provide product identity; a thin later update must
    # not replace the core description with a revenue-only update summary.
    article_reviews.sort(key=lambda a:(a.get('source_word_count',1000),a.get('source_published_at') or ''))
    identity_conflicts={a['source_url']:a for a in article_reviews if a.get('profile_identity_conflict') and a.get('reviewed_business_name')}
    video_reviews=read('video-case-analysis.json',{'records':[]})['records']
    identity_links={r['video_id']:r for r in read('identity-links.json',{'links':[]})['links'] if r.get('decision')=='manual_same_business'}
    businesses={};source_map={};domain_map={}
    # Newer source controls the display, but every original record remains linked.
    for s in sorted(source['records'],key=lambda x:x.get('published_at') or '',reverse=True):
        if s.get('collection_status')!='collected':continue
        d=domain(s.get('business_url') or s.get('business_domain'))
        key=business_key(s.get('business_url') or s.get('business_domain'),s['source_url'])
        conflict=identity_conflicts.get(s['source_url'])
        if conflict:
            if conflict.get('content_sha256')!=s.get('content_sha256'):raise ValueError('Stale identity review: '+s['source_url'])
            key='reviewed-identity:'+norm(conflict['reviewed_business_name'])
        b=businesses.setdefault(key,empty_business(key,s.get('business_name') or s['title']))
        if not b['sources']:
            b.update(description=s.get('product_description_excerpt') or s.get('business_idea') or s['title'],description_is_excerpt=bool(s.get('product_description_excerpt')),website=(s.get('business_url') or '').strip() if d else None,category=s.get('business_idea') or ('Source tag: '+s['category'] if s.get('category') else None),category_basis='Explicit business-idea label' if s.get('business_idea') else 'Unreviewed Starter Story tag',location=s.get('location'),founders=s.get('founders') or None,employees=s.get('employees'),founder=s.get('founder'),published_at=s.get('published_at'),model=s.get('model'))
            val=s.get('current_profile_revenue_usd_month')
            if val is not None:b['revenue']={'value':val,'currency':'USD','kind':'revenue','label':'Site profile amount · measurement period not supplied','as_of':s.get('current_profile_revenue_as_of'),'source_url':s['source_url']}
            if conflict:
                b['profile_context']={k:b.get(k) for k in ('name','website','revenue','founder','founders','employees','location')}
                b['profile_context']['note']=conflict.get('domain_note') or 'Reviewed interview identity conflicts with the current page profile.'
                b['name']=conflict['reviewed_business_name']
                for field in ('website','revenue','founder','founders','employees','location'):b[field]=None
        b['sources'].append({'url':s['source_url'],'title':s['title'],'type':'Brief written update' if s.get('case_study_format')=='brief_update' else 'Written case study / update',**publication_fields(s,written_dates.get(s['source_url'])),'excerpt':s.get('acquisition_excerpt'),'acquisition_sections':s.get('acquisition_sections',[]),'content_sha256':s.get('content_sha256')})
        raw_path=RESEARCH/s['raw_text_path'] if s.get('raw_text_path') else None
        if raw_path and raw_path.exists():
            raw=raw_path.read_bytes()
            notice=closure_notice(raw.decode())
            if notice:
                if hashlib.sha256(raw).hexdigest()!=s.get('content_sha256'):raise ValueError('Stale closure source: '+s['source_url'])
                b.setdefault('closure_notices',[]).append({**notice,'source_url':s['source_url'],'content_sha256':s['content_sha256']})
        if not b.get('description_is_excerpt') and s.get('product_description_excerpt'):
            b['description']=s['product_description_excerpt'];b['description_is_excerpt']=True
            b['description_source_url']=s['source_url']
        elif b.get('description_is_excerpt') and not b.get('description_source_url'):
            b['description_source_url']=s['source_url']
        b['channels']+= [m['channel'] for m in s.get('channel_mentions',[])]
        source_map[s['source_url']]=key
        if d and d not in SHARED_HOSTS and not conflict:domain_map[d]=key
    for a in article_reviews:
        key=source_map.get(a['source_url']) or domain_map.get(domain(a.get('business_domain')))
        if not key:continue
        linked=next((s for s in businesses[key]['sources'] if s['url']==a['source_url']),None)
        if a.get('content_sha256') and (not linked or a['content_sha256']!=linked.get('content_sha256')):raise ValueError('Stale written review: '+a['source_url'])
        b=businesses[key];analysis=normalize_analysis({**a,'source_type':'article','source_published_at':linked.get('published_at') if linked else None,'publication_date_status':linked.get('publication_date_status') if linked else 'not_collected'})
        analysis['pricing']={'summary':a['pricing_at_source_date']} if a.get('pricing_at_source_date') else None
        b['analyses'].append(analysis);b['reviewed']=True
        b['revenue']=b['revenue'] or monthly_metric(analysis['reported_metrics'])
        b['description']=a.get('description') or b['description']
        b['description_is_excerpt']=False
        if a.get('business_model'):b['model']=a['business_model']
        if a.get('reviewed_category'):
            b.setdefault('source_category',b['category'])
            b['category']=a['reviewed_category'];b['category_basis']=a.get('category_note') or 'Full-source review'
        # Generic extraction is not the evidence shown for a reviewed source.
        for s in b['sources']:
            if s['url']==a['source_url']:s['excerpt']=None
        b['channels']+=[m['channel'] for m in a.get('acquisition',[]) if m.get('status')!='not_used']
    catalogue=[]
    for file,fmt in [('raw/youtube-catalogue.json','video'),('raw/youtube-shorts.json','short')]:
        catalogue.extend({**v,'format':fmt} for v in read(file,{'entries':[]})['entries'])
    for v in catalogue:v.update(publication_fields(v,video_dates.get(v['id']),video=True))
    video_by_id={v['id']:v for v in catalogue}
    reviews_by_id={a['video_id']:a for a in video_reviews}
    for a in video_reviews:
        d=domain(a.get('website'));key=domain_map.get(d) if d and a.get('record_type')!='portfolio_episode' else None
        identity=identity_links.get(a['video_id'])
        if identity and identity['written_source_url'] in source_map:
            candidate=source_map[identity['written_source_url']]
            evidence=identity.get('evidence',[])
            video_bound=any(e.get('hash_field')=='transcript_sha256' and e.get('source_sha256')==a.get('transcript_sha256') for e in evidence)
            written_hashes={s.get('content_sha256') for s in businesses[candidate]['sources'] if s['url']==identity['written_source_url']}
            written_bound=any(e.get('hash_field')=='content_sha256' and e.get('source_sha256') in written_hashes for e in evidence)
            if video_bound and written_bound:key=candidate
        # No fuzzy merge: caption variants or unnamed products stay separate.
        if not key:key='video:'+a['video_id']
        display_name=a.get('business_name') or ((a.get('category') or 'Business')+' · name not stated')
        b=businesses.setdefault(key,empty_business(key,display_name))
        if identity and key==source_map.get(identity['written_source_url']):
            if identity.get('domain_status')=='withheld_metadata_conflict':
                b['profile_context']={k:b.get(k) for k in ('name','website','revenue','founders','employees','location')}
                b['profile_context']['note']=identity.get('domain_note')
                for field in ('website','revenue','founders','employees','location'):b[field]=None
            b['name']=identity['canonical_name'];b['founder']=identity.get('canonical_founder') or b['founder']
            b.setdefault('identity_matches',[]).append({'video_id':a['video_id'],'basis':identity['basis'],'domain_note':identity.get('domain_note')})
        b['description']=a.get('description') or b['description']
        b['description_is_excerpt']=False
        b['founder']=b['founder'] or a.get('founder')
        for field in ('founders','employees'):
            val=(a.get('team') or {}).get(field)
            if b[field] is None and isinstance(val,int) and val>=(1 if field=='founders' else 0):b[field]=val
        b['website']=b['website'] or a.get('website')
        b['category']=a.get('category') or b['category'];b['category_basis']='Interview interpretation; caption identities may need corroboration'
        b['model']=a.get('model') or b['model'];b['reviewed']=True
        b['analyses'].append(normalize_analysis({**a,'source_type':'video','source_published_at':video_by_id.get(a['video_id'],{}).get('published_at'),'publication_date_status':video_by_id.get(a['video_id'],{}).get('publication_date_status')}))
        b['revenue']=b['revenue'] or monthly_metric(a.get('reported_metrics',[]))
        b['channels']+=[m['channel'] for m in a.get('acquisition',[]) if m.get('status')!='not_used']
        b['sources'].append({'url':a['source_url'],'title':a.get('source_title') or video_by_id.get(a['video_id'],{}).get('title',a['video_id']),'type':'Video interview',**publication_fields({},video_dates.get(a['video_id']),video=True),'video_id':a['video_id'],'content_sha256':a.get('transcript_sha256')})
    enrichment=read('research-enrichment.json',{'records':[],'dimension_definitions':{}})
    enriched_by_url={e['source_url']:e for e in enrichment['records']}
    output=[]
    for b in businesses.values():
        b['latest_source_publication']=latest_source_publication(b['sources'])
        b['published_at']=(b['latest_source_publication'] or {}).get('published_at')
        b['channel_details']=sorted(set(b['channels']))
        b['channels']=sorted({group for c in b['channels'] for group in channel_groups(c)});b['source_count']=len(b['sources'])
        b['discussions']={};b['models']=[];b['customer_types']=[];b['ad_outcomes']=[]
        for s in b['sources']:
            e=enriched_by_url.get(s['url'])
            if not e or e.get('content_sha256')!=s.get('content_sha256'):continue
            for name,found in e.get('discussion_flags',{}).items():
                if found:
                    target=b['discussions'].setdefault(name,[])
                    for ref in e.get('discussion_evidence',{}).get(name,[])[:2]:
                        item={'section':ref.get('section'),'source_url':ref.get('source_url')}
                        if item not in target and len(target)<4:target.append(item)
            b['models']+=[m['value'] for m in e.get('broad_models',[])]
            ct=e.get('customer_type',{}).get('value')
            if ct:b['customer_types'].append(ct)
        b['models']=sorted(set(b['models']));b['customer_types']=sorted(set(b['customer_types']))
        for a in b['analyses']:
            for m in a.get('acquisition',[]):
                if re.search(r'\b(ads|advertising|paid|ppc)\b',m.get('channel',''),re.I):b['ad_outcomes'].append(m.get('status','unclear'))
        b['ad_outcomes']=sorted(set(b['ad_outcomes']))
        b['numeric_evidence']=metric_dimensions([m for a in b['analyses'] for m in a.get('reported_metrics',[])])
        b['analyses'].sort(key=lambda a:a.get('source_published_at') or '',reverse=True)
        b['business_types']=sorted({a['business_type'] for a in b['analyses'] if a.get('business_type')})
        b['written_source_count']=sum(not s.get('video_id') for s in b['sources'])
        b['written_review_count']=sum(a.get('source_type')=='article' for a in b['analyses'])
        dated_revenue=dated_review_revenue(b['analyses'])
        if dated_revenue:
            if b.get('revenue',{} ) and b['revenue'].get('label','').startswith('Site profile'):b['profile_revenue']=b['revenue']
            b['revenue']=dated_revenue
        if b.get('revenue'):
            revenue_source=next((s for s in b['sources'] if s['url']==(b['revenue'].get('source_url') or '').split('#')[0]),None)
            b['revenue']['source_published_at']=b['revenue'].get('source_published_at') or (revenue_source or {}).get('published_at')
        warnings=[{'note':a['profile_revenue_warning'],'source_url':a['source_url']} for a in b['analyses'] if a.get('profile_revenue_warning')]
        if warnings:
            b['profile_revenue_warnings']=warnings
            if b.get('revenue') and b['revenue'].get('label','').startswith('Site profile'):
                b['profile_revenue']=b['revenue'];b['revenue']=None
        cues=' '.join(str(b.get(k) or '') for k in ('name','description','category','model'))
        b['software']=bool(re.search(r'\b(saas|software|app|apps|api|platform|developer|plugin)\b',cues,re.I))
        if b['business_types']:
            b['software']='software_product' in b['business_types'] or ('marketplace' in b['business_types'] and b['software'])
        b['search_text']=' '.join([b['name'],b['description'],b.get('founder') or '',b.get('location') or '',b.get('model') or '',b.get('category') or '',' '.join(b['channels']),' '.join(b['channel_details'])]+[a.get(k) or '' for a in b['analyses'] for k in ('customer','problem')]+[m.get('tactic') or '' for a in b['analyses'] for m in a.get('acquisition',[])])
        output.append(b)
    short_reviews={a['video_id']:a for a in read('short-source-analysis.json',{'records':[]})['records']}
    failures={f['id']:f for f in read('transcript-failures.json',[]) if f.get('id')}
    videos=[];(DIST/'transcripts').mkdir(exist_ok=True)
    for v in catalogue:
        p=RESEARCH/'transcripts'/(v['id']+'.json');t=json.loads(p.read_text()) if p.exists() else None
        if t:
            t['word_count']=len(t['text'].split());shutil.copyfile(p,DIST/'transcripts'/p.name)
        short=short_reviews.get(v['id'])
        if short and (not t or short.get('transcript_sha256')!=t.get('sha256')):short=None
        unavailable=not t and 'no captions' in failures.get(v['id'],{}).get('message','').lower()
        videos.append({'id':v['id'],'title':v['title'],'url':v['url'],'format':v['format'],'status':'retrieved' if t else 'unavailable' if unavailable else 'pending','status_detail':'YouTubeToTranscript.com reports no captions for this video.' if unavailable else None,'word_count':t['word_count'] if t else None,'reviewed':v['id'] in reviews_by_id,'business_name':reviews_by_id.get(v['id'],{}).get('business_name') or (short or {}).get('business_name'),'short_review':short,**publication_fields({},video_dates.get(v['id']),video=True)})
    c=source.get('coverage',{});coverage={'built_at':datetime.now(timezone.utc).isoformat(),'written_target':2600,'member_directory_at_start':c.get('member_home_displayed_case_studies_at_start'),'written_discovered':c.get('story_urls_in_public_sitemap',0),'written_checked':c.get('attempted',0),'written_inventory_complete':c.get('complete_public_story_inventory_attempted',False),'written_collected':len(source['records']),'written_interviews':c.get('written_qa_case_studies',0),'written_updates':c.get('founder_updates_or_stories',0),'brief_updates':c.get('brief_updates',0),'explicit_follow_up_updates':c.get('explicit_follow_up_updates',0),'written_sources_reviewed':len(article_reviews),'transcripts_retrieved':sum(v['status']=='retrieved' for v in videos),'collection_complete':bool(c.get('complete_public_story_inventory_attempted')) and all(v['status'] in ('retrieved','unavailable') for v in videos),'note':c.get('note'),'written_collection_statuses':c.get('statuses',{}),'api_spend_inr':0,'transcript_collection_status':('All catalogued transcripts captured through YouTubeToTranscript.com' if all(v['status']=='retrieved' for v in videos) else ('Collection in progress through YouTubeToTranscript.com' if read('session-status.json').get('transcript_collection')=='collecting' else 'Paused: YouTubeToTranscript.com requires security verification' if read('session-status.json').get('transcript_collection')=='paused_for_site_security_verification' else 'Collection pass finished; unavailable captions are labeled in the video library')),'csv_download_test':'Browser permission blocked the automated download test'}
    payload={'schema_version':1,'coverage':coverage,'dimension_definitions':enrichment.get('dimension_definitions',{}),'metric_definitions':METRIC_DEFINITIONS,'businesses':output,'videos':videos}
    payload['written_review_progress']=read('written-review-progress.json',{})
    payload['blog_resources']=read('blog-resources.json', {'records':[], 'coverage':{}})
    for blog in payload['blog_resources']['records']:
        audit=written_dates.get(blog['url'])
        if audit and audit.get('source_content_sha256')!=blog.get('content_sha256'):raise ValueError('Stale blog date audit: '+blog['url'])
        blog.update(publication_fields(blog,audit))
    coverage['publication_dates']={'written_dated':sum(bool(s.get('published_at')) for b in output for s in b['sources'] if not s.get('video_id')), 'blogs_dated':sum(bool(b.get('published_at')) for b in payload['blog_resources']['records']), 'videos_dated':sum(bool(v.get('published_at')) for v in videos), 'videos_total':len(videos), 'written_audit_statuses':dict(Counter(r['status'] for r in written_dates.values())), 'video_date_statuses':dict(Counter(v['publication_date_status'] for v in videos)), 'businesses_without_source_date':sum(not b.get('published_at') for b in output)}
    attach_tech_stack(payload, RESEARCH)
    attach_business_briefs(payload)
    temporary=DIST/'data.json.tmp'
    temporary.write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')))
    temporary.replace(DIST/'data.json')
    compressed=DIST/'data.json.gz.tmp'
    compressed.write_bytes(gzip.compress((DIST/'data.json').read_bytes(),compresslevel=6,mtime=0))
    compressed.replace(DIST/'data.json.gz')
    # Version local assets so a normal refresh loads the current implementation.
    app=DIST/'app.js'
    app_text=app.read_text()
    for name in ('briefs.js','dates.js','economics.js'):
        digest=hashlib.sha256((DIST/name).read_bytes()).hexdigest()[:12]
        app_text=re.sub(r"'\./"+re.escape(name)+r"(?:\?v=[^']*)?'", "'./"+name+'?v='+digest+"'", app_text)
    app.write_text(app_text)
    index=DIST/'index.html'
    index_text=index.read_text()
    for name in ('app.js','styles.css'):
        digest=hashlib.sha256((DIST/name).read_bytes()).hexdigest()[:12]
        index_text=re.sub(re.escape(name)+r'(?:\?v=[^"]*)?', name+'?v='+digest, index_text)
    index.write_text(index_text)
    print(json.dumps({'businesses':len(output),'sources':len(source['records']),'transcripts':coverage['transcripts_retrieved'],'reviews':sum(b['reviewed'] for b in output),'data_bytes':(DIST/'data.json').stat().st_size}))

if __name__=='__main__':main()
