import json
from pathlib import Path
R=Path(__file__).parent
p=R/'article-case-analysis.json'
d=json.loads(p.read_text())
def channel(name,status,tactic,section,quote=None):
 return {'channel':name,'status':status,'tactic':tactic,'excerpt':quote,'section':section}
rows=[
{
'id':'story-invintory-com','business_name':'InVintory','business_domain':'invintory.com','source_url':'https://www.starterstory.com/stories/invintory-com','source_published_at':'2026-10-20T00:00:00+00:00',
'description':'Wine-collection software that tracks bottles and their cellar locations, with a wine database and an AI sommelier.',
'business_model':'Freemium app with paid subscription','customer':'Wine collectors','pricing_at_source_date':'The article discusses a $149.99 annual price test.',
'acquisition':[
 channel('Paid social','used','Meta accounts for 80% of reported $81K monthly ad spend; the team tests creatives internally.','What was the growth strategy for InVintory and how did you scale?','Our main growth channel is Meta.'),
 channel('Search ads','used','Reported allocation: 17% Apple Search Ads and 3% Google.','What was the growth strategy for InVintory and how did you scale?'),
 channel('Organic social','used','Founder reports organic AI-sommelier demonstrations improving paid conversion.','What was the growth strategy for InVintory and how did you scale?')],
'growth_observation':'Reported blended CAC is about $80 versus predicted two-year subscriber value of $225–270. Raising spend previously pushed CAC to $148–187.',
'evidence_gaps':['Predicted value is not realized gross profit.','Comparable cohort margin, payback and retention data are incomplete.','No independent validation of the reported economics.'],
'replication_notes':'Analyst interpretation: test creative fatigue, checkout conversion and marginal CAC; larger ad budgets did not reliably produce proportionate growth.',
'review_status':'assistant_read_complete_main_article'
},
{
'id':'story-wavefieldresearch-com','business_name':'Wavefield Research','business_domain':'wavefieldresearch.com','source_url':'https://www.starterstory.com/stories/wavefieldresearch-com','source_published_at':'2026-11-12T00:00:00+00:00',
'description':'AI-assisted survey creation, fieldwork controls and statistical reporting for research teams, consultants and campaigns.',
'business_model':'Per-project software, not a recurring subscription','customer':'Small research teams, consultants and political campaigns','pricing_at_source_date':'Reported project pricing: $99–299; respondent costs and invoice composition are not fully explained.',
'acquisition':[
 channel('Search ads','used_unprofitable','Ten weeks of Google Ads reportedly produced no attributable signup or paying customer; the campaign was stopped.','How did you launch Wavefield Research and get initial traction?','could not trace a single signup to them'),
 channel('AI referrals','used','The first paying client reported finding the product through Claude. This is one attribution example.','How did you launch Wavefield Research and get initial traction?'),
 channel('SEO','used','Founder publishes question-led pages and free calculators; revenue attribution is not demonstrated.','What was the growth strategy for Wavefield Research and how did you scale?')],
'growth_observation':'About $5K reported revenue in the first three months came almost entirely from one client’s two-wave study.',
'evidence_gaps':['Customer concentration is high.','Stable recurring revenue is not established.','Ad spend and contribution margins are not disclosed.'],
'replication_notes':'Analyst interpretation: validate a repeatable customer pipeline before treating one AI referral as a dependable acquisition channel.',
'review_status':'assistant_read_complete_main_article'
},
{
'id':'story-nexvolt-us','business_name':'NexVolt','business_domain':'nexvolt.us','source_url':'https://www.starterstory.com/stories/nexvolt-us','source_published_at':'2026-11-15T00:00:00+00:00',
'description':'Quoting, online signatures and card invoicing for low-voltage contractors, using each contractor’s own rates for cameras, doors, wiring and labor.',
'business_model':'Vertical business software; billing terms not stated','customer':'Low-voltage contracting teams of 1–20 people','pricing_at_source_date':'A 14-day trial is described; paid prices are not provided.',
'acquisition':[
 channel('Personal network','used','A contractor contact became the first user and later the first paying customer.','How did you launch NexVolt and get initial traction?','The first account went to someone I knew'),
 channel('Content marketing','used','Weekly job-pricing demonstrations and short clips target contractors.','What was the growth strategy for NexVolt and how did you scale?'),
 channel('SEO','used','Founder publishes trade-specific pricing and estimating guides.','What was the growth strategy for NexVolt and how did you scale?'),
 channel('Cold outreach','used','Founder reports a small number of individually written contractor emails.','What was the growth strategy for NexVolt and how did you scale?')],
'growth_observation':'Reported $1K monthly revenue; first paying customer arrived roughly three months after launch.',
'evidence_gaps':['Channel conversion rates and acquisition costs are absent.','Paid-ad performance is unreported.','Build time and technical stack are unspecified.'],
'replication_notes':'Analyst interpretation: identify one narrow trade workflow and test it with practitioners before generalizing the software or buying traffic.',
'review_status':'assistant_read_complete_main_article'
}
]
for row in rows:
 source=json.loads((R/'case-records'/(row['id'][6:]+'.json')).read_text())
 for c in row['acquisition']:
  section=next(s for s in source['sections'] if s['heading']==c['section'])
  c['source_url']=section['source_url']
  if c['excerpt']:assert c['excerpt'] in section['text']
 assert sum(len(c['excerpt'].split()) for c in row['acquisition'] if c['excerpt'])<=25
 row['quote_word_budget']=25
 row['display_instruction']='Use reviewed excerpts instead of the generic acquisition excerpt.'
 d['records']=[r for r in d['records'] if r['id']!=row['id']]+[row]
p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
print('Saved reviewed cases:',len(d['records']))
