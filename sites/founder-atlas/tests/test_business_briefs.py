import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from business_briefs import (attach_business_briefs as _attach_business_briefs, BUILD_RATINGS,
                             DISTRIBUTION_RATINGS, COVERAGE_RATINGS)


def attach_business_briefs(data, **kwargs):
    # Synthetic fixtures do not depend on the workspace's curated packages.
    return _attach_business_briefs(data, overrides=kwargs.pop('overrides', {'records': []}),
                                   blog_briefs=kwargs.pop('blog_briefs', {'records': []}), **kwargs)


def review(url='https://example.test/story', **changes):
    return dict(source_url=url, content_sha256='source-hash', source_published_at='2021-04-01',
                description='Software schedules lessons for music teachers.',
                customer='Music teachers.', problem='Manual booking takes time.',
                business_model='Subscriptions', pricing={'summary': 'Price not disclosed.'},
                build={'summary': 'Founder built a prototype while employed.'},
                acquisition=[], advantages=['Prior teaching experience.'],
                replication_notes=['Validate the scheduling workflow with teachers.'],
                evidence_gaps=['Profit and retention are not disclosed.'], reported_metrics=[],
                review_status='assistant_read_full_source', **changes)


def business(*analyses):
    return {'id': 'business-one', 'name': 'Music app', 'description': 'Index description',
            'reviewed': bool(analyses), 'sources': [
                {'url': a['source_url'], 'published_at': a['source_published_at'],
                 'content_sha256': a.get('content_sha256') or a.get('transcript_sha256'),
                 **({'video_id': a['video_id']} if a.get('video_id') else {})} for a in analyses],
            'analyses': list(analyses), 'tech_stack': []}


def payload(*businesses, videos=None):
    return {'businesses': list(businesses), 'videos': videos or [], 'coverage': {}}


def section(brief, key):
    return next(s['items'] for s in brief['sections'] if s['key'] == key)


class BusinessBriefTests(unittest.TestCase):
    def test_product_identity_does_not_become_latest_update_narration(self):
        original = review()
        original['description'] = 'Studio designs custom mobile apps for business clients.'
        current = review('https://example.test/update')
        current.update(source_published_at='2025-01-01', business_type='services',
                       description='Brief 2025 agency update describing a year without growth.',
                       business_model='Custom development services; this update does not describe SaaS.',
                       pricing={'summary': 'Not disclosed.'})
        b = business(original, current)
        b['category'] = 'Source tag: communication'
        data = payload(b); attach_business_briefs(data)
        brief = b['brief']
        self.assertEqual(brief['headline'], original['description'])
        self.assertEqual(brief['headline_source']['source_url'], original['source_url'])
        self.assertEqual(brief['display_category'], 'Services agency')
        self.assertEqual(b['overview_description'], original['description'])
        self.assertEqual(section(brief, 'monetization')[0]['text'], 'Custom development services.')
        self.assertEqual(section(brief, 'monetization')[1]['text'], 'Pricing not disclosed.')

    def test_update_verb_is_not_mistaken_for_review_narration(self):
        a = review()
        a['description'] = 'Software helps IT administrators deploy and update third-party applications.'
        data = payload(business(a)); attach_business_briefs(data)
        self.assertEqual(data['businesses'][0]['brief']['headline'], a['description'])

    def test_latest_video_model_precedes_old_article_and_old_plans(self):
        old = review()
        old['business_model'] = 'Free pre-revenue entry product.'
        old['acquisition'] = [{'channel': 'Ads', 'status': 'planned', 'tactic': 'Plans to buy ads.'}]
        new = review('https://www.youtube.com/watch?v=new', video_id='new')
        new.pop('business_model')
        new.update(model='Annual or lifetime licenses.', source_published_at='2026-02-01')
        new['acquisition'] = [{'channel': 'Search', 'status': 'used', 'tactic': 'Publishes search content.'}]
        data = payload(business(old, new)); attach_business_briefs(data)
        brief = data['businesses'][0]['brief']
        self.assertEqual(section(brief, 'monetization')[0]['text'], 'Annual or lifetime licenses.')
        self.assertNotIn('Plans to buy ads', json.dumps(section(brief, 'growth')))

    def test_source_specific_video_does_not_inherit_newer_business_claims(self):
        old = review('https://www.youtube.com/watch?v=episode', video_id='episode')
        old['reported_metrics'] = [dict(metric='Revenue', value=500, currency='USD', unit='money', period='Monthly')]
        new = review('https://example.test/update')
        new.update(source_published_at='2024-01-01', description='New enterprise-only product.')
        new['reported_metrics'] = [dict(metric='Revenue', value=100000, currency='USD', unit='money', period='Monthly')]
        data = payload(business(old, new), videos=[{'id': 'episode', 'url': old['source_url']}])
        original = copy.deepcopy(data['businesses'][0]['analyses'])
        attach_business_briefs(data)
        video = data['videos'][0]
        self.assertEqual(video['business_id'], 'business-one')
        self.assertEqual(video['brief']['scope'], 'video_source')
        self.assertIn('USD 500', section(video['brief'], 'outcomes')[0]['text'])
        self.assertNotIn('100,000', json.dumps(video['brief']))
        self.assertEqual(original, data['businesses'][0]['analyses'])

    def test_no_invented_first_customers_from_generic_growth(self):
        a = review()
        a['acquisition'] = [dict(channel='SEO', status='used', tactic='Publishes helpful guides about music practice.')]
        data = payload(business(a)); attach_business_briefs(data)
        journey = data['businesses'][0]['brief']['journey']
        self.assertNotIn('first_customers', [x['stage'] for x in journey])
        self.assertIn('growth', [x['stage'] for x in journey])

    def test_no_easy_build_rating_from_tools_or_revenue(self):
        a = review(); a['build'] = None
        b = business(a); b['tech_stack'] = [{'name': 'Cursor', 'status': 'used'}]
        b['revenue'] = {'value': 1000000}
        data = payload(b); attach_business_briefs(data)
        self.assertEqual(b['brief']['assessments'][0]['rating'], 'Unknown')

    def test_rewrite_word_alone_does_not_mean_complex_build(self):
        a = review()
        a['build'] = {'summary': 'Rebuilt a no-code prototype in one week.'}
        data = payload(business(a)); attach_business_briefs(data)
        self.assertEqual(data['businesses'][0]['brief']['assessments'][0]['rating'], 'Build described')

    def test_indexed_and_short_cannot_be_promoted_to_full_review(self):
        indexed = business(); indexed.update(model='Subscription', revenue={'value': 1000000})
        short = {'id': 'short', 'url': 'https://www.youtube.com/shorts/short', 'short_review': {
            'source_url': 'https://www.youtube.com/shorts/short', 'transcript_sha256': 'short-hash',
            'takeaway': 'A founder describes several unnamed apps.',
            'limitations': ['No costs or acquisition results provided.']}}
        data = payload(indexed, videos=[short]); attach_business_briefs(data)
        self.assertEqual(indexed['brief']['coverage'], 'indexed')
        self.assertNotIn('1,000,000', json.dumps(indexed['brief']))
        self.assertIsNone(short['business_id'])
        self.assertEqual(short['brief']['assessments'][0]['rating'], 'Unknown')
        self.assertEqual(short['brief']['assessments'][2]['rating'], 'Short only')

    def test_money_periods_qualifiers_and_common_notes_survive(self):
        a = review()
        a['reported_metrics'] = [dict(metric='MRR', value=0, currency='unspecified_dollar', unit='MRR',
            period='At source date', as_of='At interview; exact date not established',
            qualifier='No paying customers yet.', currency_basis='Dollar currency not specified.'),
            dict(metric='Revenue', value=12.50, currency='GBP', unit='money', period='Last 28 days',
                 qualifier='Receipts, not profit.')]
        data = payload(business(a)); attach_business_briefs(data)
        brief = data['businesses'][0]['brief']; values = section(brief, 'outcomes')
        self.assertIn('$0', values[0]['text'])
        self.assertIn('No paying customers yet.', values[0]['text'])
        self.assertIn('Last 28 days', values[1]['text'])
        self.assertIn('Receipts, not profit.', values[1]['text'])
        self.assertNotIn('exact date', values[0]['text'])
        self.assertIn('exact date', values[0]['full_text'])
        self.assertIn('Dollar currency not specified', brief['money_note'])

    def test_conflict_and_failed_channel_not_hidden(self):
        a = review(profile_revenue_warning='Profile says $1,000/month but this interview says $0.')
        a['acquisition'] = [dict(channel='SEO', status='used', tactic='Published articles.'),
                            dict(channel='Meta ads', status='used_unprofitable', tactic='Spent more than the resulting revenue.')]
        data = payload(business(a)); attach_business_briefs(data)
        brief = data['businesses'][0]['brief']
        self.assertIn('$0', brief['conflicts'][0]['text'])
        self.assertEqual(brief['assessments'][1]['rating'], 'Mixed / constrained')
        self.assertIn('reported unprofitable', section(brief, 'growth')[1]['text'])

    def test_stale_hash_and_ambiguous_identity_fail_closed(self):
        a = review(video_id='same'); b = business(a)
        b['sources'][0]['content_sha256'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            attach_business_briefs(payload(b))
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            attach_business_briefs(payload(business(a), business(a)))

    def test_no_excerpt_copy_and_no_automatic_currency_conversion(self):
        a = review()
        a['acquisition'] = [dict(channel='SEO', status='used', tactic='Wrote useful lessons.',
            excerpt='a very long source quote that must not be copied', section='Growth',
            source_url=a['source_url'] + '#growth', evidence_location={'char_start': 10, 'char_end': 20})]
        data = payload(business(a)); attach_business_briefs(data)
        brief = data['businesses'][0]['brief']
        self.assertNotIn('a very long source quote', json.dumps(brief))
        self.assertEqual(section(brief, 'growth')[0]['evidence_ref']['evidence_location']['char_start'], 10)

    def test_archived_corpus_coverage_and_first_app(self):
        path = Path(__file__).resolve().parents[1] / 'dist' / 'data.json'
        if not path.exists():
            self.skipTest('Local archived snapshot absent')
        data = json.loads(path.read_text())
        attach_business_briefs(data)
        reviewed = [b for b in data['businesses'] if b['analyses']]
        self.assertEqual(data['coverage']['business_briefs_reviewed'], len(reviewed))
        for b in reviewed:
            brief = b['brief']
            self.assertTrue(brief['journey'])
            self.assertNotEqual(brief['headline'], b['name'])
            self.assertIn(brief['assessments'][0]['rating'], BUILD_RATINGS)
            self.assertIn(brief['assessments'][1]['rating'], DISTRIBUTION_RATINGS)
            self.assertIn(brief['assessments'][2]['rating'], COVERAGE_RATINGS)
            self.assertLess(sum(len(s['text'].split()) for s in brief['journey']), 301)
        video = next(v for v in data['videos'] if v['id'] == 'B7b_2LaWOzs')
        text = ' '.join(x['text'] for x in video['brief']['journey'])
        for phrase in ('25 years', 'six to seven months', '70%', '$14,000 MRR', '$22,000', '$115,000'):
            self.assertIn(phrase, text)
        self.assertEqual(video['brief']['scope'], 'video_source')
        self.assertTrue(video['business_id'])

    def test_pinned_manual_archive_journeys(self):
        root = Path(__file__).resolve().parents[3]
        package = root / 'research/starter-story-businesses/business-journey-overrides.json'
        snapshot = root / 'sites/founder-atlas/dist/data.json'
        if not package.exists() or not snapshot.exists():
            self.skipTest('Manual archive package absent')
        data = json.loads(snapshot.read_text())
        # The build may format dates as calendar days without modifying the
        # original JSON records used by the analysis hash validator.
        for b in data['businesses']:
            for source in b['sources']:
                if source.get('published_at'):
                    source['published_at'] = source['published_at'][:10]
        _attach_business_briefs(data)
        records = json.loads(package.read_text())['records']
        self.assertEqual(data['coverage']['manual_business_journeys'], len(records))
        for b in data['businesses']:
            if b['brief'].get('journey_basis'):
                self.assertLessEqual(sum(len(s['text'].split()) for s in b['brief']['journey']), 300)
                self.assertTrue(all(s['evidence_ref'].get('analysis_sha256') for s in b['brief']['journey']))

    def test_blog_review_only_attaches_matching_source_and_supported_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            relative = 'research/starter-story-businesses/blog-archive/text/case.txt'
            archive = workspace / relative
            archive.parent.mkdir(parents=True)
            archive.write_text('The complete saved source text.')
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            url = 'https://example.test/blog/case'
            item = dict(text='A founder sold a scheduling subscription.', source_url=url,
                        source_published_at='2021-04-01')
            record = dict(source_url=url, content_sha256=digest, source_locator=relative,
                          published_at='2021-04-01T00:00:00+00:00',
                          review_status='assistant_read_full_source', business_name='Music app',
                          business_id='business-one', identity_basis='The same explicit website and founder.',
                          brief=dict(headline='Scheduling subscriptions for music teachers.',
                                     scope='blog_source', coverage='reviewed',
                                     journey=[dict(stage='offer', label='Offer', **item)],
                                     sections=[], assessments=[], conflicts=[]))
            b = business()
            data = payload(b)
            data['blog_resources'] = {'records': [dict(url=url, published_at='2021-04-01', content_sha256=digest),
                                                 dict(url='https://example.test/blog/unreviewed')], 'coverage': {}}
            package = {'records': [record]}
            attach_business_briefs(data, blog_briefs=package, workspace_root=workspace)
            self.assertEqual(data['coverage']['blog_business_briefs_reviewed'], 1)
            self.assertNotIn('brief', data['blog_resources']['records'][1])
            self.assertEqual(b['supplemental_briefs'][0]['source_urls'], [url])
            # Repeated builds do not duplicate supplemental source records.
            attach_business_briefs(data, blog_briefs=package, workspace_root=workspace)
            self.assertEqual(len(b['supplemental_briefs']), 1)
            record['content_sha256'] = 'stale'
            with self.assertRaisesRegex(ValueError, 'source hash mismatch'):
                attach_business_briefs(data, blog_briefs=package, workspace_root=workspace)
            record['content_sha256'] = digest
            record.pop('identity_basis')
            with self.assertRaisesRegex(ValueError, 'supported business identity'):
                attach_business_briefs(data, blog_briefs=package, workspace_root=workspace)


if __name__ == '__main__':
    unittest.main()
