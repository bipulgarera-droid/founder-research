import unittest
from source_dates import calendar_day, publication_fields, latest_source_publication


class PublicationDateTests(unittest.TestCase):
    def test_source_day_is_not_converted_across_timezones(self):
        self.assertEqual(calendar_day('2026-11-15T23:45:00-08:00'), '2026-11-15')
        self.assertEqual(calendar_day('2026-11-15T00:15:00+14:00'), '2026-11-15')

    def test_rejects_invalid_or_relative_dates(self):
        for value in ('2026-02-30', '3 days ago', '2026-11-15nonsense', None):
            self.assertIsNone(calendar_day(value))

    def test_never_substitutes_modified_or_capture_date(self):
        result = publication_fields({'modified_at':'2026-11-20', 'retrieved_at':'2026-11-20'})
        self.assertIsNone(result['published_at'])

    def test_newest_video_can_be_newer_than_written_source(self):
        result = latest_source_publication([
            {'url':'article', 'published_at':'2020-01-01'},
            {'url':'video', 'published_at':'2026-11-15'}])
        self.assertEqual(result['source_url'], 'video')

    def test_conflicts_remain_visible(self):
        result = publication_fields({'published_at':'2020-01-01'},
            {'status':'conflicting_source_dates', 'conflicts':['Visible date differs']})
        self.assertEqual(result['publication_date_status'], 'conflicting_source_dates')
        self.assertTrue(result['publication_date_conflicts'])
