"""Integrity and progress checks for incremental, manually read case reviews."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def walk(value):
    if isinstance(value,dict):
        yield value
        for child in value.values():yield from walk(child)
    elif isinstance(value,list):
        for child in value:yield from walk(child)

def main():
    existing={r['source_url'] for name in ('article-case-analysis.json','additional-article-case-analysis.json','software-article-analysis.json') for r in json.loads((ROOT/name).read_text())['records']}
    plan=[r for i in range(1,4) for r in json.loads((ROOT/f'written-review-queue-{i}.json').read_text())['records']]
    planned={r['source_url']:r for r in plan}
    rows=[];issues=[];references=0;words=0
    for path in sorted((ROOT/'written-reviews').glob('*.json')):
        row=json.loads(path.read_text());rows.append(row)
        try:
            assert row['source_url'] not in existing, 'duplicate existing review'
            assert row['source_url'] in planned, 'source outside assigned queue'
            source=json.loads((ROOT/planned[row['source_url']]['source_path']).read_text())
            assert row['content_sha256']==source['content_sha256']==hashlib.sha256((ROOT/source['raw_text_path']).read_bytes()).hexdigest(), 'source hash'
            assert row['source_published_at']==source.get('published_at'), 'source date'
            assert row['source_word_count']==source['word_count'], 'word count'
            assert row['review_status']=='assistant_read_full_source', 'review label'
            assert row['source_url']==source['source_url'], 'source URL'
            words+=source['word_count']
            for item in walk(row):
                if 'evidence_location' in item:
                    loc=item['evidence_location'];sec=source['sections'][loc['section_index']]
                    assert item['section']==sec['heading'] and item['source_url']==sec['source_url'], 'section identity'
                    assert 0<=loc['char_start']<loc['char_end']<=len(sec['text']), 'source bounds'
                    assert hashlib.sha256(sec['text'][loc['char_start']:loc['char_end']].encode()).hexdigest()==loc['support_sha256'], 'support hash'
                    references+=1
                assert not item.get('excerpt'), 'new reviews must use paraphrases'
        except (AssertionError,KeyError,IndexError,TypeError,ValueError) as exc:issues.append({'file':path.name,'issue':str(exc)})
    urls={r['source_url'] for r in rows}
    if len(urls)!=len(rows):issues.append({'issue':'duplicate reviewed URLs'})
    software={r['source_url'] for r in plan if r['priority']=='software_candidate'}
    report={'updated_at':datetime.now(timezone.utc).isoformat(),'new_sources_reviewed':len(rows),'total_written_sources_reviewed':len(existing)+len(rows),'software_candidate_target':len(software),'software_candidate_reviews_completed':len(urls&software),'software_candidates_remaining':len(software-urls),'all_queued_sources_remaining':len(set(planned)-urls),'source_words_read':words,'source_references_checked':references,'issues':issues,'passed':not issues,'scope':'Archive, schema and source-location integrity. Commercial claims remain source reports, not independent audits.','spend_inr':0}
    p=ROOT/'written-review-progress.json';t=p.with_suffix('.json.tmp');t.write_text(json.dumps(report,indent=2)+'\n');t.replace(p)
    print(json.dumps(report))
    if issues:raise SystemExit(1)

if __name__=='__main__':main()
