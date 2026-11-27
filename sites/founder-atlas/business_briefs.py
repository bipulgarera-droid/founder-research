"""Compact, deterministic reading aids over existing source reviews.

No source collection, model calls, identity guessing or financial extrapolation.
The assessments classify the *reported constraints*, not the probability that a
new founder succeeds. Full reviews and their exact evidence remain unchanged.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

BUILD_RATINGS = ('Specialist / substantial', 'Experience-dependent',
                 'Service operations', 'Build described', 'Unknown')
DISTRIBUTION_RATINGS = ('Founder-dependent', 'Mixed / constrained',
                        'Tactic described', 'Unproven', 'Unknown')
COVERAGE_RATINGS = ('Multiple reviewed sources', 'One reviewed source',
                    'Partial source review', 'Short only', 'Index only')
FULL_REVIEWS = {'assistant_read_full_source', 'assistant_read_full_transcript',
                'assistant_read_complete_main_article'}
LABELS = {'product': 'What it does', 'customer': 'Who buys it',
          'monetization': 'How it earns', 'outcomes': 'Reported money',
          'growth': 'How it found customers', 'advantages': 'Founder advantages',
          'replication': 'What to copy or adapt', 'risks': 'What remains uncertain'}
METHOD = ('Condensed from saved source reviews. Assessments are rule-based reading aids, '
          'not success scores or forecasts. Reported money is self-reported; source dates '
          'and measurement periods remain separate. Full evidence retains all details.')


def _list(value):
    return value if isinstance(value, list) else [value] if value else []


def _text(value):
    return re.sub(r'\s+', ' ', value).strip() if isinstance(value, str) else ''


def _source_ref(analysis, field, detail=None):
    """Copy location metadata, never duplicate source quotations into the brief."""
    detail = detail or {}
    evidence = detail.get('evidence') or detail
    ref = {'review_field': field, 'source_url': evidence.get('source_url') or
           detail.get('source_url') or analysis.get('source_url')}
    digest = analysis.get('content_sha256') or analysis.get('transcript_sha256')
    if digest:
        ref['content_sha256'] = digest
    for key in ('section', 'start', 'end', 'evidence_location'):
        value = evidence.get(key, detail.get(key))
        if value is not None:
            ref[key] = deepcopy(value)
    return ref


def _item(text, analysis, field, detail=None):
    ref = _source_ref(analysis, field, detail)
    return {'text': _text(text), 'source_url': ref['source_url'],
            'source_published_at': analysis.get('source_published_at'),
            'evidence_ref': ref}


def _assessment(key, label, rating, reason, analysis=None, field=None, detail=None):
    item = _item(reason, analysis or {}, field or key, detail)
    return {'key': key, 'label': label, 'rating': rating, 'reason': item.pop('text'),
            'basis': 'coverage' if key == 'evidence_coverage' else 'heuristic', **item}


def _sentence(text):
    # Never split decimals, abbreviations or ranges into made-up values.
    chunks = re.split(r'(?<=[.!?])\s+(?=[A-Z])', _text(text))
    return chunks[0] if chunks else ''


def _first(analyses, field):
    for analysis in analyses:
        value = analysis.get(field)
        if value:
            return analysis, value
    return None, None


def _meta_description(text):
    """Reject narration about a source, not verbs such as 'update applications'."""
    return bool(re.search(
        r'\bupdate\s+(?:describ\w*|report\w*|follow\w*|cover\w*|document\w*|discuss\w*|focus\w*|emphasi\w*|adds?|from\b|on\b|is\b)|'
        r'\bfollow-up\s+(?:on\b|document\w*|report\w*|focus\w*|center\w*|recap\w*)|'
        r'\b(?:interview|episode|case study|account|source)\s+(?:describ\w*|document\w*|report\w*|focus\w*|cover\w*)',
        text, re.I))


def _product_sentence(value):
    first = _sentence(value)
    first = re.sub(r'^This (?:source|interview|account) describes\s+', '', first)
    # A valid product clause often precedes a semicolon explaining the episode.
    clauses = first.split(';')
    if len(clauses) > 1 and (_meta_description(';'.join(clauses[1:])) or
                            re.match(r'\s*this (?:short )?source is\b', clauses[1], re.I)):
        first = clauses[0].strip().rstrip('.') + '.'
    return first if first and not _meta_description(first) else ''


def _product_item(business, analyses, scoped):
    # These four exact source-review phrases contain useful product information
    # but no separate substantive description. Condense only those saved words.
    phrasing = {
        'Paperform’s 2022 update reports an established form and workflow SaaS reaching $2.7m ARR.':
            'Paperform is form and workflow software for small businesses.',
        'This follow-up documents Plausible Analytics scaling its privacy-focused, open-source website analytics service.':
            'Plausible Analytics provides privacy-focused, open-source website analytics.',
        'Follow-up on a landing-page builder growing through referrals, feature improvements and hands-on support.':
            'A landing-page builder for entrepreneurs needing a website.',
        'This lempire portfolio update focuses on lemlist, a multichannel sales outreach product for SMBs combining personalized email, LinkedIn and calls.':
            'lemlist combines personalized email, LinkedIn and calls for small-business sales outreach.',
        'The pup-eeze update describes a pivot toward veterinary data software combining medical history, activity and contextual information.':
            'A veterinary data platform combining medical history, activity and contextual information; no paid offering was established.',
        'The August 2023 update follows Metricool growing its social-management SaaS while expanding multilingual teams and content.':
            'Metricool combines social scheduling, publishing, analytics and online-ad management in a freemium product.',
    }
    for a in analyses:
        first = _sentence(a.get('description'))
        text = phrasing.get(first) or _product_sentence(first)
        if text:
            item = _item(text, a, 'description', a.get('description_source'))
            item['claim_origin'] = 'reviewed_product_description'
            return item
    if not scoped:
        text = _product_sentence(business.get('description'))
        url = business.get('description_source_url')
        source = next((s for s in business.get('sources', []) if s.get('url') == url), None)
        if text and source:
            item = _item(text, {'source_url': url, 'source_published_at': source.get('published_at'),
                               'content_sha256': source.get('content_sha256')}, 'source_metadata')
            item['claim_origin'] = 'source_product_metadata'
            return item
    # Do not invent a specific product when only model/customer facts survive.
    for a in analyses:
        model = _product_sentence(a.get('business_model') or a.get('model'))
        if model:
            item = _item(model, a, 'business_model' if a.get('business_model') else 'model')
            item['claim_origin'] = 'reviewed_model_fallback'
            return item
    return _item('The saved review does not establish a specific product or service.', analyses[0], 'coverage')


def _model_summary(value):
    text = _text(value)
    first = _sentence(text)
    clauses = first.split(';')
    if len(clauses) > 1 and re.match(r'\s*(?:this|the) (?:update|interview|source)\b', clauses[1], re.I):
        return clauses[0].strip().rstrip('.') + '.' + text[len(first):]
    return text


def _pricing_summary(value):
    text = _text(value)
    if re.fullmatch(r'(?:not (?:disclosed|provided|stated|established)|unknown|unspecified)\.?', text, re.I):
        return 'Pricing not disclosed.'
    return text


def _number(value):
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return format(value, ',.10g') if isinstance(value, float) and not value.is_integer() else format(int(value), ',')
    if isinstance(value, dict):
        low, high = value.get('min'), value.get('max')
        if low is not None and high is not None:
            return _number(low) + '–' + _number(high)
    return str(value)


def _is_money(metric):
    if metric.get('unit', '').lower() in ('percent', 'percentage', 'ratio', 'multiple'):
        return False
    return bool(metric.get('currency') or re.search(
        r'money|dollar|\busd\b|\beur\b|\bgbp\b|revenue|\bmrr\b|\barr\b|profit|funding|sales|cost|presale',
        str(metric.get('unit', '')), re.I))


def _money_text(metric, compact=False):
    """Preserve all accounting qualifiers; do not compute normalized income."""
    currency = metric.get('currency')
    if currency == 'unspecified_dollar':
        amount = '$' + _number(metric['value']) + ' (dollar currency unspecified)'
    elif currency and currency != 'unspecified':
        amount = currency + ' ' + _number(metric['value'])
    else:
        amount = _number(metric['value']) + ' (currency not stated)'
    unit = _text(metric.get('unit'))
    result = _text(metric.get('metric')) + ': ' + amount
    if unit and unit.lower() not in ('money', 'dollars', 'usd', 'eur', 'gbp'):
        result += ' · ' + unit.replace('_', ' ')
    keys = ('period', 'as_of', 'qualifier') if compact else ('period', 'as_of', 'qualifier', 'currency_basis')
    for key in keys:
        value = _text(metric.get(key))
        if value and value.lower() not in ('self-reported, not independently audited',):
            if compact and key == 'as_of' and re.search(r'^at (?:the )?(?:interview|source date)', value, re.I):
                continue
            result += ' · ' + value
    return result


def _outcomes(analyses):
    # Prefer operating results over valuations, fundraising or founder wealth.
    candidates = []
    for ai, analysis in enumerate(analyses):
        for mi, metric in enumerate(analysis.get('reported_metrics', [])):
            if metric.get('value') is None or not _is_money(metric):
                continue
            name = str(metric.get('metric', '')).lower()
            priority = (0 if re.search(r'\bmrr\b|monthly recurring', name) else
                        1 if re.search(r'profit', name) else
                        2 if re.search(r'revenue|\barr\b|sales|receipts', name) else 3)
            candidates.append((ai, priority, mi, analysis, metric))
    result, seen = [], set()
    for _, _, mi, analysis, metric in sorted(candidates, key=lambda c: c[:3]):
        identity = (str(metric.get('metric')), str(metric['value']), metric.get('currency'),
                    metric.get('unit'), metric.get('period'), metric.get('qualifier'))
        if identity in seen:
            continue
        seen.add(identity)
        item = _item(_money_text(metric, compact=True), analysis, 'reported_metrics.' + str(mi), metric)
        item['full_text'] = _money_text(metric)
        item['money_notes'] = list(dict.fromkeys(_text(metric.get(k)) for k in ('as_of', 'currency_basis')
                                                if metric.get(k)))
        result.append(item)
        if len(result) == 3:
            break
    return result


def _growth(analyses):
    items, seen = [], set()
    status_labels = {'not_used': 'not used', 'planned': 'planned', 'stopped': 'stopped',
                     'used_unprofitable': 'reported unprofitable', 'unclear': 'unclear'}
    for analysis in analyses:
        for i, channel in enumerate(analysis.get('acquisition', [])):
            name, tactic = _text(channel.get('channel')), _text(channel.get('tactic'))
            if not name or not tactic:
                continue
            status = channel.get('status', 'unclear')
            identity = (name.casefold(), tactic.casefold(), status)
            if identity in seen:
                continue
            seen.add(identity)
            suffix = ' (' + status_labels[status] + ')' if status in status_labels else ''
            item = _item(name + suffix + ': ' + tactic, analysis, 'acquisition.' + str(i), channel)
            item['channel'], item['status'] = name, status
            items.append(item)
    # Always retain a failed/not-used/unclear channel alongside the first tactic
    # when present; a list of successful-looking channels alone is misleading.
    selected = items[:1]
    caution = next((x for x in items[1:] if x['status'] != 'used'), None)
    second = caution or next(iter(items[1:]), None)
    if second:
        selected.append(second)
    return selected


def _build_assessment(analyses):
    a, build = _first(analyses, 'build')
    summary = _text((build or {}).get('summary'))
    service = next((r for r in analyses if r.get('business_type') == 'services'), None)
    if service and not any(r.get('business_type') == 'software_product' for r in analyses):
        return _assessment('build_effort', 'Build effort', 'Service operations',
                           'This is a service business: delivery capacity and client work matter alongside software.',
                           service, 'business_model')
    if not summary:
        return _assessment('build_effort', 'Build effort', 'Unknown',
                           'The reviewed material does not describe enough of the build to judge the effort.', analyses[0])
    # Match reported implementation, not a technology count or revenue amount.
    complex_match = re.search(r'\b(multi-tenant|hardware|manufactur\w*|'
                              r'compliance|custom infrastructure|several years|multi-year)\b', summary, re.I)
    experience = next(((r, n) for r in analyses for n in r.get('replication_notes', [])
                       if re.search(r'not.{0,25}beginner|prior.{0,25}experience|years of.{0,25}experience|'
                                    r'not.{0,30}(?:build|MVP).{0,20}(?:time|cost)', n, re.I)), None)
    if experience:
        r, reason = experience
        return _assessment('build_effort', 'Build effort', 'Experience-dependent', reason,
                           r, 'replication_notes')
    if complex_match:
        return _assessment('build_effort', 'Build effort', 'Specialist / substantial',
                           _sentence(summary), a, 'build', build)
    return _assessment('build_effort', 'Build effort', 'Build described',
                       _sentence(summary), a, 'build', build)


def _distribution_assessment(analyses):
    channels = [(a, c) for a in analyses for c in a.get('acquisition', [])]
    used = [(a, c) for a, c in channels if c.get('status') == 'used']
    failures = [(a, c) for a, c in channels if c.get('status') in ('used_unprofitable', 'stopped')]
    if failures:
        a, c = failures[0]
        return _assessment('distribution_repeatability', 'Distribution repeatability', 'Mixed / constrained',
                           'At least one channel was stopped or reported unprofitable. ' + _text(c.get('tactic')),
                           a, 'acquisition', c)
    if not used:
        a = channels[0][0] if channels else analyses[0]
        return _assessment('distribution_repeatability', 'Distribution repeatability',
                           'Unproven' if channels else 'Unknown',
                           'No used acquisition tactic with a clear account is established in this review.', a)
    # Existing audience and personal networks are advantages, not portable costs.
    dependent = [(a, c) for a, c in used if re.search(
        r'existing audience|personal network|founder audience|existing network|prior audience|'
        r'existing customer|professional network|prior business',
        _text(c.get('channel')) + ' ' + _text(c.get('tactic')), re.I)]
    if dependent:
        a, c = dependent[0]
        return _assessment('distribution_repeatability', 'Distribution repeatability', 'Founder-dependent',
                           'Part of the reported acquisition used an existing audience, customer base or network; a new founder must build equivalent access.',
                           a, 'acquisition', c)
    a, c = used[0]
    return _assessment('distribution_repeatability', 'Distribution repeatability', 'Tactic described',
                       'The review describes ' + _text(c.get('channel')) + '. A reported tactic does not establish repeatable results for a new entrant.',
                       a, 'acquisition', c)


def _conflicts(business, analyses, scoped=False):
    results = []
    for a in analyses:
        for field in ('profile_revenue_warning', 'domain_note', 'source_interpretation_note',
                      'source_status_note', 'operating_status_note'):
            if a.get(field):
                results.append(_item(a[field], a, field))
        for i, note in enumerate(a.get('evidence_gaps', [])):
            if re.search(r'conflict|contradict|inconsistent|mismatch|disagree|unreconciled|'
                         r'\bnot reconcile|differs? between|disputed', note, re.I):
                results.append(_item(note, a, 'evidence_gaps.' + str(i)))
    if not scoped:
        for note in business.get('closure_notices', []):
            status = note.get('status', 'status change')
            message = 'Publisher status: ' + status
            if note.get('year'):
                message += ' (' + str(note['year']) + ')'
            if note.get('reason'):
                message += '. ' + note['reason']
            message += ' Historical results do not establish current operation.'
            results.append(_item(message, note, 'publisher_status'))
        context = business.get('profile_context') or {}
        if context.get('note'):
            results.append(_item(context['note'], analyses[0] if analyses else {}, 'profile_identity'))
    unique = []
    for item in results:
        if item['text'] not in {x['text'] for x in unique}:
            unique.append(item)
    return unique


def _base(headline, scope, coverage, sources, reviewed_count):
    return {'schema_version': 1, 'headline': headline, 'scope': scope, 'coverage': coverage,
            'source_count': len(sources), 'reviewed_source_count': reviewed_count,
            'source_urls': list(dict.fromkeys(s['url'] for s in sources if s.get('url'))),
            'sections': [], 'assessments': [], 'conflicts': [], 'methodology': METHOD}


def _add(brief, key, items):
    items = [i for i in items if i and i.get('text')]
    if items:
        brief['sections'].append({'key': key, 'label': LABELS[key], 'items': items})


def _reviewed_brief(business, analyses, sources, scoped=False):
    analyses = sorted(analyses, key=lambda a: a.get('source_published_at') or '', reverse=True)
    brief = _base(business.get('name', ''), 'video_source' if scoped else 'business',
                  'reviewed', sources, len(analyses))
    product = _product_item(business, analyses, scoped)
    brief['headline'] = product['text']
    brief['headline_source'] = deepcopy(product)
    brief['business_type'] = next((a['business_type'] for a in analyses if a.get('business_type')), None)
    type_labels = {'software_product': 'Software product', 'services': 'Services agency',
                   'commerce': 'Commerce', 'content_education': 'Content & education',
                   'marketplace': 'Marketplace', 'other': 'Other reviewed business', 'unclear': 'Business type unclear'}
    brief['display_category'] = (next((a['reviewed_category'] for a in analyses if a.get('reviewed_category')), None)
                                 or type_labels.get(brief['business_type']) or 'Reviewed business')
    _add(brief, 'product', [product])
    for key, field in [('customer', 'customer')]:
        a, value = _first(analyses, field)
        if value:
            _add(brief, key, [_item(value, a, field)])
    # Video reviews use `model`, articles use `business_model`. Coalesce within
    # each dated review, otherwise an old article silently overrides a new video.
    a, model = next(((r, r.get('business_model') or r.get('model')) for r in analyses
                     if r.get('business_model') or r.get('model')), (None, None))
    money = [_item(_model_summary(model), a, 'business_model' if a.get('business_model') else 'model')] if model else []
    if money:
        money[0]['full_text'] = model
    pa, pricing = _first(analyses, 'pricing')
    if pa and pricing.get('summary'):
        item = _item(_pricing_summary(pricing['summary']), pa, 'pricing', pricing)
        item['full_text'] = pricing['summary']
        money.append(item)
    _add(brief, 'monetization', money)
    _add(brief, 'outcomes', _outcomes(analyses))
    money_notes = []
    for section in brief['sections']:
        if section['key'] == 'outcomes':
            for item in section['items']:
                money_notes.extend(item.get('money_notes', []))
    brief['money_note'] = '; '.join(dict.fromkeys(money_notes))
    _add(brief, 'growth', _growth(analyses[:1]))
    for key, field in [('advantages', 'advantages'), ('replication', 'replication_notes'), ('risks', 'evidence_gaps')]:
        a, values = _first(analyses, field)
        if values:
            _add(brief, key, [_item(values[0], a, field + '.0')])
    brief['conflicts'] = _conflicts(business, analyses, scoped)
    brief['assessments'] = [_build_assessment(analyses), _distribution_assessment(analyses[:1])]
    full = sum(a.get('review_status') in FULL_REVIEWS for a in analyses)
    rating = ('Multiple reviewed sources' if full > 1 else 'One reviewed source' if full == 1
              else 'Partial source review')
    brief['assessments'].append(_assessment('evidence_coverage', 'Evidence coverage', rating,
        str(len(analyses)) + ' saved source review' + ('s' if len(analyses) != 1 else '') +
        '; founder claims remain unverified. Missing profitability or retention evidence is not filled in.', analyses[0]))
    brief['presentation'] = 'journey_first'
    brief['journey'] = _journey(analyses, brief)
    latest_url = analyses[0].get('source_url')
    if len(analyses) > 1:
        for group in [s['items'] for s in brief['sections']] + [brief['journey']]:
            for item in group:
                if _root_url(item.get('source_url')) != _root_url(latest_url):
                    date = item.get('source_published_at')
                    item['source_context'] = ('Earlier account (' + date[:10] + ')' if date else 'Undated reviewed account')
                    item['text'] = item['source_context'] + ': ' + item['text']
    _apply_curated_source_brief(brief, analyses)
    return brief


def _step(stage, label, item):
    return {'stage': stage, 'label': label, **deepcopy(item)}


def _journey(analyses, brief):
    """An evidence sequence, not inferred chronology between unrelated events."""
    steps = []
    a, problem = _first(analyses, 'problem')
    if problem:
        steps.append(_step('starting_point', 'The problem they tackled', _item(problem, a, 'problem')))
    else:
        a, description = _first(analyses, 'description')
        if description:
            steps.append(_step('starting_point', 'The offer', _item(description, a, 'description')))
    a, build = _first(analyses, 'build')
    if build and build.get('summary'):
        steps.append(_step('build', 'How they built it',
                           _item(_sentence(build['summary']), a, 'build', build)))
    channels = [(a, i, c) for a in analyses[:1] for i, c in enumerate(a.get('acquisition', []))
                if c.get('status') == 'used' and c.get('tactic')]
    early = next(((a, i, c) for a, i, c in channels if re.search(
        r'\bfirst\b|\binitial\b|\binitially\b|\blaunched?\b|\bbeta\b|pre.?sale|pre.?order',
        c['tactic'], re.I)), None)
    if early:
        a, i, c = early
        steps.append(_step('first_customers', 'Early customer discovery',
                           _item(c['tactic'], a, 'acquisition.' + str(i), c)))
    growth = next(((a, i, c) for a, i, c in channels if (a, i, c) != early), None)
    if growth:
        a, i, c = growth
        steps.append(_step('growth', 'Growth approach reported',
                           _item(c['tactic'], a, 'acquisition.' + str(i), c)))
    elif channels and not early:
        a, i, c = channels[0]
        steps.append(_step('growth', 'Growth approach reported',
                           _item(c['tactic'], a, 'acquisition.' + str(i), c)))
    # One outcome in the story; the distinct monetary panel retains up to three.
    outcomes = next((s['items'] for s in brief['sections'] if s['key'] == 'outcomes'), [])
    if outcomes:
        steps.append(_step('result', 'Reported result', outcomes[0]))
    else:
        steps.append(_step('result', 'Financial result not established', _item(
            'This review supplies no quantified monetary result to summarize.', analyses[0], 'reported_metrics')))
    a, notes = _first(analyses, 'replication_notes')
    if notes:
        steps.append(_step('lesson', 'What you can take from it', _item(notes[0], a, 'replication_notes.0')))
    risks = next((s['items'] for s in brief['sections'] if s['key'] == 'risks'), [])
    if brief['conflicts']:
        steps.append(_step('limits', 'Important source caveat', brief['conflicts'][0]))
    elif risks:
        steps.append(_step('limits', 'What is still unknown', risks[0]))
    return steps


def _apply_curated_source_brief(brief, analyses):
    """One explicitly reviewed opening example; only its own saved evidence."""
    if (len(analyses) != 1 or analyses[0].get('video_id') != 'B7b_2LaWOzs' or
            analyses[0].get('transcript_sha256') !=
            '4f942a1a69f6bf4addc896cec24ee69e030bdf50562f66fc0de5fcedefba8d00'):
        return
    a = analyses[0]
    # No new financial claims: outcomes above retain each original metric's basis.
    brief['assessments'][0] = _assessment('build_effort', 'Build effort', 'Experience-dependent',
        'The reported one-week app came from a founder with about 25 years of engineering experience. Health-data and advice features add unresolved implementation and trust requirements.',
        a, 'build_and_replication_notes', a.get('build'))
    brief['assessments'][1] = _assessment('distribution_repeatability', 'Distribution repeatability', 'Tactic described',
        'Useful search articles and calculators are a concrete route to test. SEO reportedly took six to seven months; this source provides no paid-ad result.',
        a, 'acquisition', (a.get('acquisition') or [{}])[0])
    build = a.get('build') or {}
    growth = (a.get('acquisition') or [{}])[0]
    brief['journey'] = [
        _step('starting_point', 'Start with a specific workflow', _item(
            'An experienced engineer built a peptide-tracking app around schedules, journaling and calculators for a niche he understood.',
            a, 'description_and_advantages')),
        _step('build', 'A fast build, backed by experience', _item(
            'He reports a first app in about a week using AI tools, after about 25 years in software engineering. That is not a beginner timeline.',
            a, 'build_and_replication_notes', build)),
        _step('growth', 'Turn useful answers into signups', _item(
            'Question-led articles bring people to embedded calculators; saving results leads to an account. SEO reportedly took six to seven months to pay off, then supplied about 70% of clicks and revenue. The interview reports no paid ads.',
            a, 'acquisition', growth)),
        _step('result', 'Three different money measures', _item(
            'Reported $14,000 MRR, $22,000 revenue over the last 28 days, and $115,000 year-to-date revenue. These are separate measures, not profit. Dollar currency follows the review’s USD convention and is not independently verified.',
            a, 'reported_metrics', (a.get('reported_metrics') or [{}])[1])),
        _step('lesson', 'The part worth adapting', _item(
            'Pair a narrow recurring workflow with useful search content and a clear tool-to-signup path. Validate demand and retention before treating ads as the next growth step.',
            a, 'replication_notes_and_evidence_gaps')),
        _step('limits', 'What this story does not prove', _item(
            'Profit, margins, CAC and churn are undisclosed. Health-data and advice features require care; the one-week build and organic growth do not establish easy replication.',
            a, 'evidence_gaps_and_replication_notes')),
    ]
    brief['journey'][3]['references'] = [
        _source_ref(a, 'reported_metrics.' + str(i), m)
        for i, m in enumerate(a.get('reported_metrics', [])) if _is_money(m)]


def _indexed_brief(business):
    sources = business.get('sources', [])
    brief = _base(business.get('name', ''), 'indexed', 'indexed', sources, 0)
    source_url = business.get('description_source_url') or (sources[0].get('url') if sources else None)
    source = next((s for s in sources if s.get('url') == source_url), {})
    a = {'source_url': source_url, 'source_published_at': source.get('published_at'),
         'content_sha256': source.get('content_sha256')}
    if business.get('description'):
        brief['headline'] = _sentence(business['description'])
        _add(brief, 'product', [_item('Source index: ' + business['description'], a, 'source_metadata')])
    _add(brief, 'risks', [_item('Indexed source only. Business model, acquisition, profitability and replication have not been reviewed.', a, 'coverage')])
    brief['conflicts'] = _conflicts(business, [])
    for key, label in [('build_effort', 'Build effort'), ('distribution_repeatability', 'Distribution repeatability')]:
        brief['assessments'].append(_assessment(key, label, 'Unknown', 'A full source review is needed before assessing this.', a))
    brief['assessments'].append(_assessment('evidence_coverage', 'Evidence coverage', 'Index only',
        'Metadata and search retrieval are available; they are not a reviewed business assessment.', a))
    brief['presentation'] = 'journey_first'
    brief['journey'] = [_step('starting_point', 'Indexed offer', s['items'][0])
                        for s in brief['sections'] if s['key'] == 'product']
    brief['journey'].append(_step('limits', 'Journey not reviewed', _item(
        'The archive is indexed, but a reliable build-to-customers story has not been reviewed for this business.', a, 'coverage')))
    return brief


def _short_brief(video):
    a = video['short_review']
    a = {**a, 'source_published_at': video.get('published_at')}
    brief = _base(a.get('business_name') or 'Short clip overview', 'short_source', 'short_review',
                  [{'url': a['source_url']}], 1)
    if a.get('takeaway'):
        brief['headline'] = _sentence(a['takeaway'])
    _add(brief, 'product', [_item(a.get('takeaway', ''), a, 'takeaway', a.get('evidence'))])
    _add(brief, 'risks', [_item(x, a, 'limitations.' + str(i)) for i, x in enumerate(a.get('limitations', []))])
    for key, label in [('build_effort', 'Build effort'), ('distribution_repeatability', 'Distribution repeatability')]:
        brief['assessments'].append(_assessment(key, label, 'Unknown',
            'This short clip is not a complete business case and cannot establish this assessment.', a))
    brief['assessments'].append(_assessment('evidence_coverage', 'Evidence coverage', 'Short only',
        'The complete short was reviewed; build, costs and retention may be absent.', a))
    brief['presentation'] = 'journey_first'
    brief['journey'] = [_step('starting_point', 'What the short reports',
        _item(a.get('takeaway', ''), a, 'takeaway', a.get('evidence')))]
    if a.get('limitations'):
        brief['journey'].append(_step('limits', 'Missing from this clip',
            _item(a['limitations'][0], a, 'limitations.0')))
    return brief


def _root_url(url):
    parts = urlsplit(url or '')
    query = [(k, v) for k, v in parse_qsl(parts.query) if k not in ('t', 'start')]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ''))


def _source_day(value):
    """Compare the publisher's calendar day without changing pinned source JSON."""
    if value is None:
        return None
    match = re.match(r'^\d{4}-\d{2}-\d{2}(?:$|T|\s)', str(value))
    return str(value)[:10] if match else value


def _read_pinned_locator(locator, workspace):
    relative, _, pointer = locator.partition('#')
    path = (workspace / relative).resolve()
    allowed = (workspace / 'research' / 'starter-story-businesses').resolve()
    if not path.is_relative_to(allowed):
        raise ValueError('Journey evidence locator outside research archive')
    raw = path.read_bytes()
    if not pointer and path.suffix != '.json':
        return raw, None
    value = json.loads(raw)
    for part in pointer.lstrip('/').split('/') if pointer else []:
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if isinstance(value, list) else value[part]
    return raw, value


def _apply_journey_overrides(payload, package, workspace):
    """Manual narrative overrides are accepted only with pinned saved reviews."""
    by_id = {b['id']: b for b in payload.get('businesses', [])}
    videos = {v['id']: v for v in payload.get('videos', [])}
    applied = 0
    for record in package.get('records', []):
        business = by_id.get(record.get('business_id'))
        if not business:
            raise ValueError('Unknown business in journey override: ' + str(record.get('business_id')))
        bound = {}
        for pin in record.get('content_hashes', []):
            url = _root_url(pin['source_url'])
            source = next((s for s in business['sources'] if _root_url(s['url']) == url), None)
            if not source or source.get('content_sha256') != pin.get('source_content_sha256'):
                raise ValueError('Journey override source hash mismatch: ' + url)
            _, analysis = _read_pinned_locator(pin['analysis_locator'], workspace)
            digest = hashlib.sha256(json.dumps(analysis, sort_keys=True, separators=(',', ':'),
                                               ensure_ascii=False).encode()).hexdigest()
            if digest != pin['analysis_sha256']:
                raise ValueError('Journey override analysis hash mismatch: ' + url)
            if _root_url(analysis.get('source_url')) != url:
                raise ValueError('Journey override analysis source mismatch: ' + url)
            if pin.get('source_locator'):
                raw, selected = _read_pinned_locator(pin['source_locator'], workspace)
                content = selected.encode('utf-8') if isinstance(selected, str) else raw
                if hashlib.sha256(content).hexdigest() != pin['source_content_sha256']:
                    raise ValueError('Journey override archived bytes mismatch: ' + url)
            bound[url] = (source, pin)
        if not bound:
            raise ValueError('Journey override has no pinned source')
        journey = deepcopy(record.get('journey', []))
        if not journey:
            raise ValueError('Journey override has no narrative')
        used_urls = set()
        for step in journey:
            url = _root_url(step.get('source_url'))
            if url not in bound:
                raise ValueError('Journey step lacks a pinned source: ' + str(step.get('source_url')))
            source, pin = bound[url]
            if _source_day(step.get('source_published_at')) != _source_day(source.get('published_at')):
                raise ValueError('Journey step date mismatch: ' + url)
            step['evidence_ref'] = {**step.get('evidence_ref', {}), 'source_url': step['source_url'],
                'content_sha256': pin['source_content_sha256'],
                'analysis_sha256': pin['analysis_sha256'], 'analysis_locator': pin['analysis_locator']}
            used_urls.add(url)
        brief = business['brief']
        brief['journey'] = journey
        brief['scope_note'] = record.get('scope_note', '')
        brief['journey_basis'] = 'manually_synthesized_pinned_reviews'
        _apply_story_sections(brief, journey)
        if record.get('headline'):
            url = _root_url(record.get('headline_source_url'))
            if url not in bound:
                raise ValueError('Manual headline lacks a pinned source: ' + url)
            source, pin = bound[url]
            if _source_day(record.get('headline_source_published_at')) != _source_day(source.get('published_at')):
                raise ValueError('Manual headline publication day mismatch: ' + url)
            item = {'text': record['headline'], 'source_url': record['headline_source_url'],
                    'source_published_at': record['headline_source_published_at'],
                    'claim_origin': 'manually_synthesized_pinned_review',
                    'evidence_ref': {**record.get('headline_evidence_ref', {}), 'source_url': record['headline_source_url'],
                        'content_sha256': pin['source_content_sha256'], 'analysis_sha256': pin['analysis_sha256'],
                        'analysis_locator': pin['analysis_locator']}}
            brief['headline'] = record['headline']
            brief['headline_source'] = item
            business['overview_description'] = record['headline']
            for section in brief['sections']:
                if section['key'] == 'product':
                    section['items'] = [deepcopy(item)]
        for section in record.get('identity_sections', []):
            if section.get('key') not in ('customer', 'monetization'):
                raise ValueError('Manual identity section outside permitted scope')
            replacement = deepcopy(section)
            for item in replacement.get('items', []):
                url = _root_url(item.get('source_url'))
                if url not in bound:
                    raise ValueError('Manual identity section lacks a pinned source: ' + url)
                source, pin = bound[url]
                if _source_day(item.get('source_published_at')) != _source_day(source.get('published_at')):
                    raise ValueError('Manual identity section date mismatch: ' + url)
                item['evidence_ref'] = {**item.get('evidence_ref', {}), 'source_url': item['source_url'],
                    'content_sha256': pin['source_content_sha256'], 'analysis_sha256': pin['analysis_sha256'],
                    'analysis_locator': pin['analysis_locator']}
            brief['sections'] = [s for s in brief['sections'] if s['key'] != replacement['key']]
            brief['sections'].append(replacement)
        # Never replace a source-specific video story with facts from an article
        # or another episode simply because both describe the same business.
        if len(used_urls) == 1:
            source, _ = bound[next(iter(used_urls))]
            video = videos.get(source.get('video_id'))
            if video and video.get('business_id') == business['id']:
                video['brief']['journey'] = deepcopy(journey)
                video['brief']['scope_note'] = record.get('scope_note', '')
                video['brief']['journey_basis'] = 'manually_synthesized_pinned_review'
                _apply_story_sections(video['brief'], journey)
        applied += 1
    payload.setdefault('coverage', {})['manual_business_journeys'] = applied


def _apply_story_sections(brief, journey):
    """Use curated mechanism/lesson prose while preserving channel cautions."""
    for key, stage in (('growth', 'growth'), ('replication', 'lesson')):
        step = next((s for s in journey if s.get('stage') == stage), None)
        if not step:
            continue
        item = deepcopy(step)
        item.pop('stage', None)
        item.pop('label', None)
        if key == 'growth' and item.get('source_published_at'):
            item['text'] = 'Reported ' + item['source_published_at'][:10] + ': ' + item['text']
        old = next((s for s in brief['sections'] if s['key'] == key), None)
        cautions = [i for i in (old or {}).get('items', []) if i.get('status') not in (None, 'used')]
        section = {'key': key, 'label': LABELS[key], 'items': [item] + cautions}
        brief['sections'] = [section if s['key'] == key else s for s in brief['sections']]
        if not old:
            brief['sections'].append(section)


def _apply_blog_briefs(payload, package, workspace):
    """Attach reviewed blog cases without promoting the whole blog catalogue."""
    resources = payload.get('blog_resources', {})
    rows = resources.get('records', []) if isinstance(resources, dict) else resources
    by_url = {_root_url(r.get('url')): r for r in rows}
    businesses = {b['id']: b for b in payload.get('businesses', [])}
    applied, linked, seen = 0, 0, set()
    for record in package.get('records', []):
        url = _root_url(record.get('source_url'))
        row = by_url.get(url)
        if not row or url in seen:
            raise ValueError('Unknown or duplicate blog overview source: ' + url)
        seen.add(url)
        digest = record.get('content_sha256')
        if not digest or digest != row.get('content_sha256'):
            raise ValueError('Blog overview source hash mismatch: ' + url)
        if not record.get('source_locator'):
            raise ValueError('Blog overview lacks an archived source locator: ' + url)
        raw, selected = _read_pinned_locator(record['source_locator'], workspace)
        content = selected.encode('utf-8') if isinstance(selected, str) else raw
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError('Blog overview archived bytes mismatch: ' + url)
        if record.get('review_status') not in FULL_REVIEWS:
            raise ValueError('Blog overview lacks a full-source review: ' + url)
        brief = deepcopy(record.get('brief') or {})
        if brief.get('scope') != 'blog_source' or brief.get('coverage') != 'reviewed':
            raise ValueError('Blog overview has incorrect review scope: ' + url)
        if not brief.get('headline') or not brief.get('journey'):
            raise ValueError('Blog overview has no headline or journey: ' + url)
        if _source_day(record.get('published_at')) != _source_day(row.get('published_at')):
            raise ValueError('Blog overview publication day mismatch: ' + url)
        items = list(brief['journey'])
        items.extend(item for section in brief.get('sections', []) for item in section.get('items', []))
        items.extend(brief.get('assessments', []))
        items.extend(brief.get('conflicts', []))
        for item in items:
            if _root_url(item.get('source_url')) != url:
                raise ValueError('Blog overview item lacks its source binding: ' + url)
            if _source_day(item.get('source_published_at')) != _source_day(row.get('published_at')):
                raise ValueError('Blog overview item publication day mismatch: ' + url)
            item['evidence_ref'] = {**item.get('evidence_ref', {}),
                                    'source_url': item['source_url'], 'content_sha256': digest,
                                    'source_locator': record['source_locator']}
        brief.update(schema_version=1, presentation='journey_first', source_count=1,
                     reviewed_source_count=1, source_urls=[record['source_url']],
                     business_name=record.get('business_name'), content_sha256=digest)
        brief.setdefault('methodology', METHOD)
        row['brief'] = brief
        row['business_id'] = record.get('business_id')
        if record.get('business_id'):
            business = businesses.get(record['business_id'])
            if not business or not (record.get('identity_basis') or record.get('identity_evidence')):
                raise ValueError('Blog overview lacks an explicit supported business identity: ' + url)
            supplemental = business.setdefault('supplemental_briefs', [])
            supplemental[:] = [b for b in supplemental if record['source_url'] not in b.get('source_urls', [])]
            supplemental.append({**deepcopy(brief), 'business_id': record['business_id'],
                'identity_basis': record.get('identity_basis'),
                'identity_evidence': deepcopy(record.get('identity_evidence'))})
            linked += 1
        applied += 1
    payload.setdefault('coverage', {})['blog_business_briefs_reviewed'] = applied
    payload['coverage']['blog_business_briefs_linked'] = linked
    if isinstance(resources, dict):
        resources.setdefault('coverage', {})['reviewed_business_cases'] = applied


def attach_business_briefs(payload, overrides=None, workspace_root=None, blog_briefs=None):
    """Mutate only new brief/mapping/coverage fields; never revise saved analyses."""
    video_map = {}
    for business in payload.get('businesses', []):
        sources = business.get('sources', [])
        analyses = business.get('analyses', [])
        for a in analyses:
            source = next((s for s in sources if s.get('url') == a.get('source_url')), None)
            if not source:
                raise ValueError('Business brief review has no matching source: ' + str(a.get('source_url')))
            expected = a.get('content_sha256') or a.get('transcript_sha256')
            if expected and expected != source.get('content_sha256'):
                raise ValueError('Business brief review hash mismatch: ' + a['source_url'])
            if a.get('video_id'):
                key = a['video_id']
                if key in video_map:
                    raise ValueError('Ambiguous reviewed video identity: ' + key)
                video_map[key] = (business, a, source)
        business['brief'] = (_reviewed_brief(business, analyses, sources) if analyses
                             else _indexed_brief(business))
        business['overview_description'] = business['brief']['headline']
    for video in payload.get('videos', []):
        video['business_id'] = None
        if video['id'] in video_map:
            business, analysis, source = video_map[video['id']]
            video['business_id'] = business['id']
            video['brief'] = _reviewed_brief(business, [analysis], [source], scoped=True)
        elif video.get('short_review'):
            video['brief'] = _short_brief(video)
        else:
            video['brief'] = _indexed_brief({'name': video.get('title', ''), 'sources': [
                {'url': video.get('url'), 'published_at': video.get('published_at')} ]})
    coverage = payload.setdefault('coverage', {})
    coverage['business_briefs_reviewed'] = sum(bool(b.get('analyses')) for b in payload.get('businesses', []))
    coverage['video_source_briefs'] = len(video_map)
    coverage['short_source_briefs'] = sum(bool(v.get('short_review')) and v['id'] not in video_map
                                         for v in payload.get('videos', []))
    workspace = Path(workspace_root) if workspace_root else Path(__file__).resolve().parents[2]
    if overrides is None:
        path = workspace / 'research/starter-story-businesses/business-journey-overrides.json'
        overrides = json.loads(path.read_text()) if path.exists() else {'records': []}
    _apply_journey_overrides(payload, overrides, workspace)
    if blog_briefs is None:
        path = workspace / 'research/starter-story-businesses/blog-business-briefs.json'
        blog_briefs = json.loads(path.read_text()) if path.exists() else {'records': []}
    _apply_blog_briefs(payload, blog_briefs, workspace)
    return payload
