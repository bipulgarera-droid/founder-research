"""Attach reviewed, hash-bound technology evidence without guessing business identity."""
import json
import re

STATUSES = {'used', 'former', 'planned', 'mentioned', 'unclear'}
CANONICAL = {re.sub(r'[^a-z0-9]', '', name.lower()): name for name in (
    'Next.js', 'React Native', 'Node.js', 'TypeScript', 'JavaScript', 'PostHog',
    'RevenueCat', 'Mixpanel', 'Claude Code', 'ChatGPT', 'OpenAI', 'OpenAI API',
    'Stripe', 'Supabase', 'Cursor', 'Codex', 'Resend', 'Framer', 'Notion',
    'Cloudflare Workers', 'Superwall', 'GitHub', 'Firebase', 'Vercel', 'Tailwind CSS',
    'WordPress', 'Vue.js', 'Nuxt.js', 'Framer Motion', 'HubSpot', 'SendGrid',
    'QuickBooks', 'MySQL', 'PostgreSQL', 'MongoDB', 'Jira', 'Netlify')}

def tool_name(name):
    # Normalize spelling style, never guess a different word from noisy captions.
    return CANONICAL.get(re.sub(r'[^a-z0-9]', '', name.lower()), name)

def attach_tech_stack(payload, root):
    video = {}
    written = {}
    for name in ('tech-stack-video-a.json', 'tech-stack-video-b.json', 'tech-stack-written.json'):
        path = root / name
        if not path.exists():
            continue
        for record in json.loads(path.read_text()).get('records', []):
            target, key = (video, record['video_id']) if record.get('video_id') else (written, record['source_url'])
            if key in target:
                raise ValueError('Duplicate technology review: ' + key)
            target[key] = record
    for path in sorted((root/'written-reviews').glob('*.json')):
        record = json.loads(path.read_text()).get('tech_stack_review')
        if record:
            if record['source_url'] in written:raise ValueError('Duplicate written technology review')
            written[record['source_url']] = record
    bound_video = {}
    bound_written = set()
    for business in payload['businesses']:
        business['tech_stack'] = []
        business['stack_notes'] = []
        business['stack_sources_reviewed'] = 0
        for source in business['sources']:
            record = video.get(source.get('video_id')) if source.get('video_id') else written.get(source['url'])
            if not record or (record.get('transcript_sha256') or record.get('content_sha256')) != source.get('content_sha256'):
                continue
            business['stack_sources_reviewed'] += 1
            if (record.get('note') or '').strip():
                business['stack_notes'].append({'text': record['note'], 'source_url': source['url']})
            if source.get('video_id'):
                bound_video[source['video_id']] = record
            else:
                bound_written.add(source['url'])
            for tool in record.get('tools', []):
                if tool.get('status') not in STATUSES or not tool.get('name'):
                    raise ValueError('Invalid technology review')
                # This source explicitly discusses a second product's build.
                other_product = tool.get('scope')=='other_product' or (source['url'].endswith('/stories/craftmypdf') and 'APITemplate.io' in (tool.get('role','') + ' ' + tool.get('context','')))
                business['tech_stack'].append({**tool, 'name': tool_name(tool['name']), 'source_name': tool['name'], 'source_url': source['url'], 'source_published_at': source.get('published_at'), 'other_product': other_product})
        business['stack_names'] = sorted({t['name'] for t in business['tech_stack'] if t['status'] == 'used' and not t['other_product']})
        business['search_text'] += ' ' + ' '.join(t['name'] + ' ' + t.get('role', '') + ' ' + t.get('context', '') for t in business['tech_stack'])
    for entry in payload['videos']:
        record = bound_video.get(entry['id'])
        entry['tech_stack'] = record.get('tools', []) if record and entry['status'] == 'retrieved' else []
    payload['coverage']['stack_video_sources_reviewed'] = len(bound_video)
    payload['coverage']['stack_written_sources_reviewed'] = len(bound_written)
    payload['coverage']['businesses_with_reported_tools'] = sum(bool(b['stack_names']) for b in payload['businesses'])
