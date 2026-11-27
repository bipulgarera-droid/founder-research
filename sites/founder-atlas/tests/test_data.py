import importlib.util
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
spec=importlib.util.spec_from_file_location('builder',Path(__file__).resolve().parents[1]/'build_data.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

class FinancialEvidenceTests(unittest.TestCase):
    def test_revenue_growth_is_not_a_revenue_amount(self):
        for row in [{'metric':'MRR growth','value':113,'unit':'percent','period':'versus unspecified last period'}, {'metric':'Monthly revenue growth','value':2,'unit':'multiple','period':'Monthly'}]:
            self.assertIsNone(builder.monthly_metric([row]))

    def test_new_mrr_is_not_total_and_peak_does_not_override_current(self):
        self.assertIsNone(builder.monthly_metric([{'metric':'New referral MRR','value':200,'currency':'USD','period':'added per month'}]))
        rows=[{'metric':'Peak monthly revenue','value':96000,'currency':'USD','period':'July peak'}, {'metric':'Monthly revenue','value':85000,'currency':'USD','period':'Current average'}]
        self.assertEqual(builder.monthly_metric(rows)['value'],85000)

    def test_compound_channels_keep_both_without_calling_paid_social_organic(self):
        groups=builder.channel_groups('Google / Facebook advertising')
        self.assertIn('Search ads',groups)
        self.assertIn('Paid social',groups)
        self.assertNotIn('Organic social & founder content',groups)
        self.assertIn('SEO & organic search',builder.channel_groups('SEO / free utility tools'))
        self.assertIn('Product-led & free tools',builder.channel_groups('SEO / free utility tools'))

    def test_named_product_mrr_is_not_lost(self):
        result=builder.monthly_metric([{'metric':'Watermelon MRR','value':5000,'currency':'USD','period':'Monthly at interview'}])
        self.assertEqual(result['value'],5000)
        self.assertEqual(result['kind'],'mrr')

    def test_monthly_amount_without_currency_stays_unknown(self):
        result=builder.monthly_metric([{'metric':'MRR','value':10000,'period':'Monthly','qualifier':'Approximate'}])
        self.assertEqual(result['currency'],'unspecified')
        self.assertEqual(result['qualifier'],'Approximate')

    def test_closure_requires_explicit_publisher_annotation(self):
        self.assertEqual(builder.closure_notice('Introduction\nNote: This business is no longer running. It was started in 2021 and ended in 2025.')['year'],2025)
        self.assertIsNone(builder.closure_notice('Introduction\nWe nearly closed in 2025 but kept going.'))

    def test_acquisition_and_rebrand_are_not_shutdowns(self):
        prefix='Introduction\nNote: This business is no longer running. It was started in 2020 and ended in 2025. Reason for closure: '
        self.assertEqual(builder.closure_notice(prefix+'Acquired: TeacherMade.com is now known as classwork.com.')['status'],'acquired')
        self.assertEqual(builder.closure_notice(prefix+'Now this business known as Curated Runs.')['status'],'renamed')
        self.assertEqual(builder.closure_notice(prefix+'Shut down.')['status'],'closed')
        self.assertEqual(builder.closure_notice(prefix.replace('2020','')+'Shut down.')['status'],'closed')

    def test_current_period_revenue_precedes_earlier_mrr(self):
        rows=[{'metric':'Earlier monthly recurring revenue','value':1000,'currency':'USD','period':'Before launch'}, {'metric':'Monthly turnover','value':12000,'currency':'USD','period':'Monthly at source'}]
        self.assertEqual(builder.monthly_metric(rows)['value'],12000)

    def test_dated_review_uses_latest_disclosed_source_not_unknown_date(self):
        def row(date,value):return {'source_published_at':date,'reported_metrics':[{'metric':'Monthly revenue','value':value,'currency':'USD','period':'Monthly'}]}
        result=builder.dated_review_revenue([row(None,999999),row('2020-01-01',1000),row('2024-01-01',4000)])
        self.assertEqual(result['value'],4000)
        self.assertIn('2024-01-01',result['label'])

    def metric(self,**changes):
        return dict(metric='Revenue',value=1000,currency='USD',period='Monthly',**changes)
    def test_cumulative_and_ambiguous_income_do_not_become_monthly_revenue(self):
        for patch in [{'period':'Cumulative over six years'},{'metric':'Reported business revenue/income'},{'metric':'Revenue projection'},{'period':'Last 28 days'},{'metric':'Monthly revenue','period':'Next month forecast'},{'metric':'Expected monthly recurring revenue'}]:
            m={'metric':'Revenue','value':1000,'currency':'USD','period':'Monthly',**patch}
            self.assertIsNone(builder.monthly_metric([m]))
    def test_ranges_and_original_currency_remain_intact(self):
        m={'metric':'Revenue','value':{'min':30000,'max':35000},'currency':'AUD','period':'Monthly'}
        r=builder.monthly_metric([m]);self.assertEqual(r['value'],m['value']);self.assertEqual(r['currency'],'AUD')
        literal=builder.normalize_metric({'metric':'CAC','value':'20–30','currency':'USD'})
        self.assertEqual(literal['value'],{'min':20,'max':30});self.assertEqual(literal['source_value'],'20–30')
    def test_dated_monthly_ranges_keep_their_historical_period(self):
        m={'metric':'Earlier monthly recurring revenue range','value':[13000,14000],'currency':'USD','period':'January before cofounder buyout'}
        r=builder.monthly_metric([m]);self.assertEqual(r['value'],{'min':13000,'max':14000});self.assertIn('January',r['label'])
        self.assertEqual(builder.normalize_analysis({'reported_metrics':[m]})['reported_metrics'][0]['value'],r['value'])
    def test_mrr_kept_distinct_from_total_sales(self):
        r=builder.monthly_metric([{'metric':'Revenue','value':20000,'currency':'USD','period':'Monthly'},{'metric':'Monthly recurring revenue','value':11000,'currency':'USD','period':'Monthly'}])
        self.assertEqual(r['value'],11000);self.assertEqual(r['kind'],'mrr')
    def test_numeric_filters_exclude_forecasts_and_keep_measures_distinct(self):
        metrics=[{'metric':'Monthly profit forecast','value':10000},{'metric':'Lifetime revenue','value':1000000},{'metric':'Customer lifetime value','value':120},{'metric':'Cost per conversion','value':4},{'metric':'Margin','value':80,'period':'Target for next year'},{'metric':'Reported margin','value':20}]
        self.assertEqual(builder.metric_dimensions(metrics),['acquisition_cost','ltv','profit_margin'])
    def test_url_whitespace_does_not_create_duplicate_business_identity(self):
        self.assertEqual(builder.domain('https://www.example.com '),builder.domain('https://example.com'))
    def test_source_notes_normalized_without_splitting_strings(self):
        self.assertEqual(builder.normalize_analysis({'replication_notes':'One observation'})['replication_notes'],['One observation'])
    def test_shared_hosts_do_not_merge_different_businesses(self):
        self.assertNotEqual(builder.business_key('https://linktr.ee/Vibesbnb','a'),builder.business_key('https://linktr.ee/simplymediadvertising','b'))
        self.assertNotEqual(builder.business_key('https://play.google.com/store/apps/details?id=one.app','a'),builder.business_key('https://play.google.com/store/apps/details?id=two.app','b'))
    def test_malformed_schemes_do_not_become_shared_https_business(self):
        self.assertIsNone(builder.domain('https://https://avium.vip/'))
        self.assertNotEqual(builder.business_key('https://https://avium.vip/','a'),builder.business_key('https://https://www.saveontrading.com','b'))

if __name__=='__main__':unittest.main()
