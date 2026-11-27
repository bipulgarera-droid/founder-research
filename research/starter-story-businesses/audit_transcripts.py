"""Audit saved transcript integrity without network access or audio playback."""
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main():
    catalogue = {}
    for name, kind in [('youtube-catalogue.json', 'video'), ('youtube-shorts.json', 'short')]:
        for entry in json.loads((ROOT / 'raw' / name).read_text())['entries']:
            catalogue[entry['id']] = {**entry, 'format': kind}
    errors = []
    hashes = defaultdict(list)
    saved = []
    words = 0
    for path in sorted((ROOT / 'transcripts').glob('*.json')):
        try:
            record = json.loads(path.read_text())
            vid = record['video_id']
            assert vid == path.stem and vid in catalogue, 'video identity mismatch'
            assert record['provider'] == 'YouTubeToTranscript.com', 'unexpected provider'
            assert record['format'] == catalogue[vid]['format'], 'format mismatch'
            assert record['video_url'] == catalogue[vid]['url'], 'video URL mismatch'
            assert record['segments'], 'empty transcript'
            text = ' '.join(s['text'] for s in record['segments'])
            assert text == record['text'] == path.with_suffix('.txt').read_text(), 'text mismatch'
            digest = hashlib.sha256(text.encode()).hexdigest()
            assert digest == record['sha256'], 'hash mismatch'
            assert len(text.split()) == record['word_count'], 'word count mismatch'
            previous = -1
            for segment in record['segments']:
                start, duration = segment['start'], segment['duration']
                assert math.isfinite(start) and math.isfinite(duration), 'nonfinite timestamp'
                assert start >= previous and duration >= 0, 'invalid timestamp order or duration'
                previous = start
            hashes[digest].append(vid)
            words += len(text.split())
            saved.append(vid)
        except (AssertionError, KeyError, ValueError, TypeError, OSError) as exc:
            errors.append({'file': path.name, 'error': str(exc)})
    report = {
        'audited_at': datetime.now(timezone.utc).isoformat(),
        'catalogued': len(catalogue),
        'transcripts_saved': len(saved),
        'regular_transcripts': sum(catalogue[vid]['format'] == 'video' for vid in saved),
        'short_transcripts': sum(catalogue[vid]['format'] == 'short' for vid in saved),
        'word_count': words,
        'missing_ids': sorted(set(catalogue) - set(saved)),
        'duplicate_text_groups': [ids for ids in hashes.values() if len(ids) > 1],
        'errors': errors,
        'passed': not errors,
        'scope': 'File, text, hash and timestamp integrity only. Caption accuracy against audio and founder claims are not independently verified.',
        'api_spend_inr': 0,
    }
    target = ROOT / 'transcript-integrity-audit.json'
    temporary = target.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(report, indent=2))
    temporary.replace(target)
    print(json.dumps({k: v for k, v in report.items() if k != 'missing_ids'}))
    if errors:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
