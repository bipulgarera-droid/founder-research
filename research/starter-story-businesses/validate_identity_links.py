"""Offline provenance validation for the manually adjudicated identity links."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent

def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()

def validate():
    document=json.loads((ROOT/'identity-links.json').read_text())
    written={r['id']:r for r in json.loads((ROOT/'case-studies.json').read_text())['records']}
    videos={r['video_id']:r for r in json.loads((ROOT/'video-case-analysis.json').read_text())['records']}
    links=document['links'];unresolved=document['unresolved']
    assert len({r['video_id'] for r in links})==len(links)
    assert len({r['video_id'] for r in unresolved})==len(unresolved)
    assert not {r['video_id'] for r in links}.intersection(r['video_id'] for r in unresolved)
    total=len(links)+len(unresolved)
    assert total==document['scope']['reviewed_video_records']
    evidence_count=0
    for link in links:
        source=written[link['written_source_id']]
        transcript=json.loads((ROOT/'transcripts'/f"{link['video_id']}.json").read_text())
        assert link['video_id'] in videos
        assert link['written_source_url']==source['source_url']
        assert link['canonical_name'] and link['canonical_founder'] and link['basis']
        domain_withheld=link.get('domain_status')=='withheld_metadata_conflict'
        if domain_withheld:
            assert link['business_domain'] is None and link.get('domain_note')
            assert source['id']=='story-excelformulabot', 'Any newly withheld domain needs manual provenance review'
        elif source.get('business_domain'):
            assert link['business_domain']==source['business_domain']
        if domain_withheld:
            pass
        elif source.get('business_url'):
            assert (urlparse(source['business_url']).hostname or '').removeprefix('www.')==link['business_domain']
        elif link['business_domain'] is not None:
            assert any(e.get('hash_field')=='content_sha256' and source['sections'][e['section_index']]['text'][e['char_start']:e['char_end']]==link['business_domain'] for e in link['evidence']), 'Domain must be explicitly present in pinned written prose'
        assert sha(transcript['text'])==transcript['sha256']
        assert ' '.join(s['text'] for s in transcript['segments'])==transcript['text']
        assert hashlib.sha256((ROOT/source['raw_text_path']).read_bytes()).hexdigest()==source['content_sha256']
        kinds=set()
        for evidence in link['evidence']:
            assert evidence['matching_fact'] and evidence['field_or_section']
            kind=evidence.get('hash_field');kinds.add(kind)
            if kind=='transcript_sha256':
                assert evidence['source_sha256']==transcript['sha256']
                text=transcript['text'];assert f"watch?v={link['video_id']}&t=" in evidence['source_url']
                assert evidence['segment_start']<=evidence['segment_end']<len(transcript['segments'])
            elif kind=='content_sha256':
                assert evidence['source_sha256']==source['content_sha256']
                section=source['sections'][evidence['section_index']];text=section['text']
                assert evidence['source_url']==section['source_url']
                assert evidence['field_or_section']==section['heading']
            else:
                assert evidence['record_sha256']==sha(json.dumps(source,sort_keys=True,ensure_ascii=False,separators=(',',':')))
                continue
            assert 0<=evidence['char_start']<evidence['char_end']<=len(text)
            assert sha(text[evidence['char_start']:evidence['char_end']])==evidence['support_sha256']
            evidence_count+=1
        assert {'transcript_sha256','content_sha256'}.issubset(kinds)
    for row in unresolved:
        assert row['merge_allowed'] is False and row['reason_code'] and row['reason']
    return {'links':len(links),'unresolved':len(unresolved),'source_span_references_validated':evidence_count,'snapshot_video_count':total,'current_video_count':len(videos),'new_reviews_since_snapshot':len(set(videos)-{r['video_id'] for r in links+unresolved}),'result':'passed','limitation':'Integrity validation; identities were manually adjudicated and source claims remain unaudited.'}

if __name__=='__main__':
    print(json.dumps(validate(),indent=2))
