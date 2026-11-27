import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location("collect_cases", HERE / "collect_cases.py")
C = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(C)


class ExtractionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.original_root, cls.original_articles = C.ROOT, C.ARTICLES
        C.ROOT = Path(cls.temp.name)
        C.ARTICLES = C.ROOT / "articles"
        cls.record = C.extract((HERE / "raw/article-sample.html").read_text(),
                              "https://www.starterstory.com/stories/bankstatementconverter")

    @classmethod
    def tearDownClass(cls):
        C.ROOT, C.ARTICLES = cls.original_root, cls.original_articles
        cls.temp.cleanup()

    def test_profile_and_article_period_stay_distinct(self):
        self.assertEqual(self.record["current_profile_revenue_usd_month"], 40000)
        self.assertTrue(any("$12,500" in x["text"] for x in self.record["article_revenue_mentions"]))
        self.assertIsNone(self.record["current_profile_revenue_as_of"])

    def test_zero_employees_is_preserved(self):
        self.assertEqual(self.record["employees"], 0)
        self.assertEqual(self.record["founders"], 1)

    def test_gated_tools_do_not_enter_article(self):
        self.assertFalse(any("Discover what tools" in s["text"] for s in self.record["sections"]))

    def test_channel_mentions_have_matching_source_locations(self):
        for finding in self.record["channel_mentions"]:
            section = next(s for s in self.record["sections"] if s["heading"] == finding["section"])
            self.assertEqual(section["text"][finding["match_start"]:finding["match_end"]], finding["matched_text"])
            self.assertEqual(finding["classification"], "mention_only")

    def test_dashboard_does_not_ship_source_body(self):
        compact = C.compact(self.record)
        self.assertNotIn("sections", compact)
        self.assertNotIn("article_revenue_mentions", compact)
        self.assertLessEqual(len(compact["description"].split()), 24)
        self.assertEqual(compact["description_kind"], "source_excerpt")
        self.assertIsNone(compact["acquisition_excerpt"])
        self.assertTrue(any(compact["description"] in s["text"] for s in self.record["sections"]))
        self.assertTrue(all("excerpt" not in item for item in compact["channel_mentions"]))

    def test_non_article_page_is_never_a_case_study(self):
        result = C.extract("<h1>Sign in</h1>", "https://www.starterstory.com/stories/blocked")
        self.assertEqual(result["collection_status"], "no_public_article")

    def test_invalid_hostnames_cannot_merge_unrelated_businesses(self):
        self.assertIsNone(C.business_link("https://https://avium.vip/")["business_domain"])
        self.assertIsNone(C.business_link("https://https://www.saveontrading.com")["business_domain"])
        self.assertIsNone(C.business_link("https://kolbo.aihttps")["business_url"])

    def test_domain_whitespace_is_trimmed(self):
        self.assertEqual(C.business_link(" https://www.zzmedspa.com ")["business_domain"], "zzmedspa.com")

    def test_genuine_short_update_is_not_discarded_or_promoted_to_interview(self):
        record = C.extract((HERE / "raw/brief-update-cartfox-io.html").read_text(),
                           "https://www.starterstory.com/stories/cartfox-io")
        self.assertEqual(record["collection_status"], "collected")
        self.assertEqual(record["case_study_format"], "brief_update")
        self.assertEqual(record["source_type"], "founder_update_or_story")
        self.assertTrue(any("will get 100 000€ profit this year" in s["text"] for s in record["sections"]))
        self.assertLess(record["word_count"], 100)

    def test_recommendation_only_page_is_not_collected(self):
        record = C.extract((HERE / "raw/unsupported-soundboard.html").read_text(),
                           "https://www.starterstory.com/stories/soundboardguys-com")
        self.assertNotEqual(record["collection_status"], "collected")

    def test_episode_without_transcript_is_not_counted_as_missing_interview(self):
        record = C.extract((HERE / "raw/nonarticle-audit-i-built-a-90k-month-saas-in-19-months.html").read_text(),
                           "https://www.starterstory.com/stories/i-built-a-90k-month-saas-in-19-months")
        self.assertEqual(record["collection_status"], "episode_or_other_format")
        self.assertEqual(record["source_type"], "episode")


if __name__ == "__main__":
    unittest.main()
