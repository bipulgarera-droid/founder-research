"""Offline provenance/progress audit for the manually read lane 3 reviews."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def main():
    queue = [r for r in json.loads((ROOT / 'written-review-queue-3.json').read_text())['records'] if r['priority'] == 'software_candidate']
    reserved = {r['slug'] for path in ROOT.glob('written-review-root-assignment*.json')
                for r in json.loads(path.read_text())['records']}
    owned = [r for r in queue if r['slug'] not in reserved]
    done, issues = [], []
    words = references = 0
    for entry in owned:
        path = ROOT / 'written-reviews' / (entry['slug'] + '.json')
        if not path.exists():
            continue
        try:
            row = json.loads(path.read_text())
            source = json.loads((ROOT / entry['source_path']).read_text())
            assert row['content_sha256'] == source['content_sha256'] == hashlib.sha256((ROOT / source['raw_text_path']).read_bytes()).hexdigest(), 'source hash'
            assert row['source_url'] == source['source_url'], 'source URL'
            assert row['source_published_at'] == source.get('published_at'), 'source date'
            assert row['review_status'] == 'assistant_read_full_source', 'review status'
            assert row['source_word_count'] == source['word_count'], 'word count'
            for item in walk(row):
                assert not item.get('excerpt'), 'additional quotation'
                if 'evidence_location' not in item:
                    continue
                loc = item['evidence_location']
                section = source['sections'][loc['section_index']]
                assert 0 <= loc['char_start'] < loc['char_end'] <= len(section['text']), 'source bounds'
                support = section['text'][loc['char_start']:loc['char_end']]
                assert hashlib.sha256(support.encode()).hexdigest() == loc['support_sha256'], 'support hash'
                assert item['section'] == section['heading'], 'section heading'
                assert item['source_url'] == section['source_url'], 'section URL'
                references += 1
            done.append(entry['slug'])
            words += source['word_count']
        except (AssertionError, KeyError, ValueError, TypeError, IndexError) as exc:
            issues.append({'slug': entry['slug'], 'issue': str(exc)})
    remaining = [r['slug'] for r in owned if r['slug'] not in done]
    report = dict(updated_at=datetime.now(timezone.utc).isoformat(), lane=3,
                  queue_software_candidates=len(queue), delegated_to_root=len(queue)-len(owned),
                  owned_target=len(owned), completed=len(done), remaining=len(remaining),
                  source_words_read=words, source_references_checked=references,
                  issues=issues, passed=not issues, next_slug=remaining[0] if remaining else None,
                  remaining_slugs=remaining, spend_inr=0,
                  scope='Source integrity only; founder commercial claims remain self-reported.')
    target = ROOT / 'lane3-written-review-progress.json'
    temporary = target.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(report, indent=2) + '\n')
    temporary.replace(target)
    print(json.dumps({k: v for k, v in report.items() if k != 'remaining_slugs'}))
    if issues:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
