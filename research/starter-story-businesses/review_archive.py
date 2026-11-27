"""Bind manually read written-case reviews to exact archived source locations."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from save_software_article_reviews import reference

ROOT = Path(__file__).resolve().parent

def bind(draft):
    data = dict(draft)
    slug = data.pop('slug')
    source = json.loads((ROOT/'case-records'/f'{slug}.json').read_text())
    assert source['collection_status'] == 'collected'
    assert hashlib.sha256((ROOT/source['raw_text_path']).read_bytes()).hexdigest() == source['content_sha256']
    required = {'description','customer','problem','business_model','pricing_at_source_date','acquisition','reported_metrics','build','advantages','replication_notes','evidence_gaps'}
    assert required <= set(data), (slug, required-set(data))
    row = {key:source.get(key) for key in ['id','business_name','business_domain','source_url','content_sha256']}
    row.update(source_published_at=source.get('published_at'),source_word_count=source['word_count'],review_status='assistant_read_full_source',reviewed_at=datetime.now(timezone.utc).isoformat())
    row.update(source_format=source.get('case_study_format'),source_is_follow_up_update=source.get('is_follow_up_update',False))
    row['description_source'] = reference(source, data.pop('description_section',0))
    tools = data.pop('tools', [])
    stack = []
    for tool in tools:
        tool = dict(tool)
        assert tool['status'] in {'used','former','planned','mentioned','unclear'}
        ref = reference(source, tool.pop('section_index'), tool.pop('support'))
        tool['evidence'] = {**ref,'excerpt':None}
        stack.append(tool)
    row['tech_stack_review'] = {'source_url':source['source_url'],'content_sha256':source['content_sha256'],'review_status':'stack_passages_reviewed','tools':stack,'note':data.pop('stack_note','')}
    for item in data['acquisition']:
        assert item['status'] in {'used','used_unprofitable','stopped','not_used','planned','unclear'}
        item.update(reference(source,item.pop('section_index'),item.pop('support',None)))
        item['excerpt'] = None
    for item in data['reported_metrics']:
        assert isinstance(item['value'], (int,float,dict)), (slug,'numeric metric value required')
        assert item.get('period') and item.get('metric') and item.get('unit')
        item.update(reference(source,item.pop('section_index'),item.pop('support')))
        item.setdefault('as_of', 'At source date; measurement date not independently established')
        item.setdefault('qualifier', 'Self-reported; not independently audited')
        item['source_published_at'] = source.get('published_at')
        item['excerpt'] = None
    if data['build']:
        data['build'].update(reference(source,data['build'].pop('section_index'),data['build'].pop('support',None)))
    row.update(data)
    row.update(quote_word_budget=0, display_instruction='Preserve source date, uncertainty and product scope. Paraphrases are interpretations of founder reports.')
    return row

def save(drafts):
    target = ROOT/'written-reviews'
    target.mkdir(exist_ok=True)
    for draft in drafts:
        row = bind(draft)
        path = target/(draft['slug']+'.json')
        if path.exists():
            raise ValueError('Review already exists: '+str(path))
        tmp = path.with_suffix('.json.tmp')
        tmp.write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n')
        tmp.replace(path)
    print(json.dumps({'new_source_reviews_saved':len(drafts)}))

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('drafts')
    save(json.loads(Path(parser.parse_args().drafts).read_text()))
