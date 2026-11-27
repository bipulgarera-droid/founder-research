"""Focused checks for search classification boundaries and source bindings."""
import unittest
from enrich_research import dimensions_in_text, written_record, video_record, validate, customer_type, broad_models, digest


class EnrichmentChecks(unittest.TestCase):
    def test_ad_monetization_is_not_paid_acquisition(self):
        for text in [
            "We run ads on our website to earn revenue.",
            "Our free game earns $1200 a day through programmatic advertising.",
            "YouTube ads revenue pays for the business.",
            "We make money from ads displayed in the free game.",
        ]:
            self.assertNotIn('paid_acquisition', dimensions_in_text(text), text)

    def test_failed_or_rejected_ads_are_still_discussions_not_outcomes(self):
        for text in ["We stopped Google Ads because they lost money.", "We did not use Facebook ads.", "We spent $200 per day on Meta ads."]:
            self.assertIn('paid_acquisition', dimensions_in_text(text))
        self.assertNotIn('successful', dimensions_in_text("Our Facebook ads failed."))

    def test_platform_ad_revenue_can_coexist_with_paid_spend(self):
        text = 'Programmatic ad revenue supports our game, and we spend $100 a day on Facebook ads to acquire users.'
        self.assertIn('paid_acquisition', dimensions_in_text(text))

    def test_question_without_answer_is_not_evidence(self):
        self.assertEqual(dimensions_in_text('What is your pricing, profit margin and CAC?'), {})

    def test_pricing_detection_does_not_extract_numeric_fact(self):
        result = dimensions_in_text('Our subscription costs $30 per month.')
        self.assertIn('pricing', result)
        self.assertNotIn('value', result['pricing'][0])

    def test_customer_type_stays_unknown_from_background_only(self):
        record = {'source_url':'https://example.com/a','sections':[{'heading':'My background','text':'I used to work in B2B sales.'}]}
        self.assertIsNone(customer_type(record)['value'])
        record['sections'] = [{'heading':'Who are you and what business did you start?', 'text':'Our product is not B2B. We build for hobbyists.'}]
        self.assertIsNone(customer_type(record)['value'])

    def test_reviewed_customer_types_have_explicit_basis(self):
        review = {'source_url':'https://example.com/a', 'customer':'Small businesses and research teams'}
        result = customer_type({'source_url':review['source_url']}, review)
        self.assertEqual(result['value'],'B2B')
        self.assertEqual(result['basis'],'interpretation_of_reviewed_customer_description')

    def test_software_as_a_service_is_not_a_service_agency(self):
        models=broad_models('Software-as-a-service subscription','https://example.com/a','model','reviewed')
        self.assertEqual([m['value'] for m in models],['Subscription'])

    def test_written_offsets_reconstruct_saved_paragraph(self):
        text='We introduced pricing at $30 per month.\n\nOur first ten customers came from Reddit.'
        source={'id':'story-test','source_url':'https://example.com/a','sections':[{'heading':'Launch','text':text,'source_url':'https://example.com/a#launch'}], 'content_sha256':digest(text)}
        enriched=written_record(source)
        self.assertTrue(enriched['discussion_flags']['pricing'])
        self.assertTrue(enriched['discussion_flags']['first_customers'])
        checked=validate([enriched],{'story-test':source},{})
        self.assertTrue(checked['passed'])
        self.assertNotIn('excerpt',enriched['discussion_evidence']['pricing'][0])

    def test_video_offsets_and_times_reconstruct_segments(self):
        transcript={'video_id':'abcdefghijk','segments':[{'start':0,'duration':3,'text':'Our monthly churn is five percent.'},{'start':3,'duration':4,'text':'We stopped paying for Google Ads.'}]}
        transcript['text']=' '.join(s['text'] for s in transcript['segments'])
        enriched=video_record(transcript)
        self.assertTrue(enriched['discussion_flags']['retention'])
        self.assertTrue(enriched['discussion_flags']['paid_acquisition'])
        self.assertEqual(enriched['discussion_evidence']['retention'][0]['source_url'],'https://www.youtube.com/watch?v=abcdefghijk&t=0s')
        self.assertTrue(validate([enriched],{}, {'abcdefghijk':transcript})['passed'])


if __name__ == '__main__':
    unittest.main()
