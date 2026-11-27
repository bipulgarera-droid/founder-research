"""Validate technology source binding without treating validation as a usage audit."""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main():
    issues, seen = [], set()
    checked_tools = 0
    for filename in ('tech-stack-video-a.json', 'tech-stack-video-b.json'):
        for row in json.loads((ROOT/filename).read_text())['records']:
            vid = row['video_id']
            try:
                assert vid not in seen, 'duplicate source'
                seen.add(vid)
                source = json.loads((ROOT/'transcripts'/f'{vid}.json').read_text())
                assert hashlib.sha256(source['text'].encode()).hexdigest() == row['transcript_sha256'], 'stale source hash'
                offsets, position = {}, 0
                for segment in source['segments']:
                    offsets.setdefault(segment['start'], []).append((position, position+len(segment['text'])))
                    position += len(segment['text'])+1
                for tool in row['tools']:
                    assert tool['name'] and tool['role']
                    assert tool['status'] in {'used','former','planned','mentioned','unclear'}
                    ev = tool['evidence']
                    assert 0 < len(ev['excerpt'].split()) <= 25, 'excerpt length'
                    assert ev['source_url'] == f"https://www.youtube.com/watch?v={vid}&t={math.floor(ev['start'])}s", 'timestamp link'
                    assert any(start <= source['text'].find(ev['excerpt'],start) < end for start,end in offsets.get(ev['start'], [])), 'excerpt/timestamp location'
                    checked_tools += 1
            except (AssertionError,KeyError,ValueError) as exc:
                issues.append({'video_id':vid,'issue':str(exc)})
    report = {'video_sources_checked':len(seen),'tool_evidence_checked':checked_tools,'issues':issues,'passed':not issues,'scope':'Hash, excerpt and timestamp integrity; usage classification remains a source interpretation.'}
    (ROOT/'tech-stack-integrity-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    if issues:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
