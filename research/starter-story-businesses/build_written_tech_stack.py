"""Offline, manually reviewed technology passages; never infer a stack from a category."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
P=Path(__file__).resolve().parent
SOURCES=['article-case-analysis.json','additional-article-case-analysis.json','software-article-analysis.json']
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def source_order():
    return [r['source_url'] for fn in SOURCES for r in json.loads((P/fn).read_text())['records']]
def build():
    urls=source_order(); assert len(urls)==len(set(urls))==53
    raw={r['source_url']:r for r in json.loads((P/'case-studies.json').read_text())['records']}
    decisions=json.loads((P/'written-stack-decisions.json').read_text());records=[]
    for key,d in decisions.items():
        u=urls[int(key)];s=raw[u]; assert d['content_sha256']==s['content_sha256']
        assert hashlib.sha256((P/s['raw_text_path']).read_bytes()).hexdigest()==s['content_sha256']
        out=[]
        for name,role,status,context,idx,needle in d['tools']:
            assert status in {'used','former','planned','mentioned','unclear'}
            sec=s['sections'][idx];start=sec['text'].find(needle);assert start>=0,(s['id'],name,needle)
            out.append({'name':name,'role':role,'status':status,'context':context,'evidence':{'excerpt':None,'section':sec['heading'],'source_url':sec['source_url'],'section_index':idx,'char_start':start,'char_end':start+len(needle),'support_sha256':sha(needle),'section_sha256':sha(sec['text'])}})
        records.append({'source_url':u,'content_sha256':s['content_sha256'],'review_status':'stack_passages_reviewed','tools':out,'reviewed_section_indices':d['reviewed_sections'],'note':d['note']})
    payload={'schema_version':1,'reviewed_at':datetime.now(timezone.utc).isoformat(),'method':'Manual reading of full technology/build/operations passages in saved written sources. Status is source-dated; neither current usage nor source assertions are independently verified. Excerpts are null to avoid adding quotations to existing source quote budgets; section/offset/hash evidence supports paraphrases.','coverage':{'requested_written_sources':53,'reviewed_written_sources':len(records),'sources_with_named_tools':sum(bool(r['tools']) for r in records),'tool_entries':sum(len(r['tools']) for r in records),'source_quoted_words':0},'records':records}
    tmp=P/'tech-stack-written.json.tmp';tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2));tmp.replace(P/'tech-stack-written.json');print(json.dumps(payload['coverage']))
if __name__=='__main__':build()
