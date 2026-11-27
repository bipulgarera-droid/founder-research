import json
from pathlib import Path
R=Path(__file__).parent
p=R/'article-case-analysis.json';d=json.loads(p.read_text())
def ch(channel,status,tactic,section,excerpt=None):
 return dict(channel=channel,status=status,tactic=tactic,section=section,excerpt=excerpt)
rows=[
{
'id':'story-chatslide-ai','business_name':'ChatSlide.ai','business_domain':'chatslide.ai','source_url':'https://www.starterstory.com/stories/chatslide-ai',
'description':'Turns source documents and links into presentation decks and narrated avatar videos, targeting recurring professional presentation workflows.',
'business_model':'Freemium software with paid plans','customer':'Educators, consultants, healthcare professionals and teams','pricing_at_source_date':'Paid prices are not supplied.',
'acquisition':[
 ch('SEO','used','Publishes pages for specific professional tasks, showing decks produced from real source material.','What was the growth strategy for ChatSlide.ai and how did you scale?','SEO and AI search have been the biggest channel.'),
 ch('AI referrals','used','Founder reports daily signups from AI search citations, without channel-level conversion figures.','What was the growth strategy for ChatSlide.ai and how did you scale?'),
 ch('Product Hunt','used','Founder reports an April 2024 launch bringing initial signups and paying teams.','How did you launch ChatSlide.ai and get initial traction?')],
'growth_observation':'Reported $7K monthly revenue and more than 300K signups; signup totals are not paying-customer counts.',
'evidence_gaps':['Paid-ad economics are unreported.','Retention, generation costs and contribution margin are absent.','Channel attribution is descriptive rather than cohort-level.'],
'replication_notes':'Analyst interpretation: test export reliability in one customer workflow, including their actual templates, before broadening the feature list.',
'review_status':'assistant_read_complete_main_article'
},
{
'id':'story-kolbo-aihttps','business_name':'Kolbo.AI','business_domain':'kolbo.ai','source_url':'https://www.starterstory.com/stories/kolbo-aihttps',
'description':'A shared creative workspace for AI image, video, audio and chat generation, aimed at creators, small studios and marketing teams.',
'business_model':'Paid AI creative platform; detailed billing terms unspecified','customer':'Creators, small studios and marketing teams','pricing_at_source_date':'Paid prices are not supplied.',
'acquisition':[
 ch('Paid ads','not_used','Founder explicitly reports organic growth without paid advertising.','What was the growth strategy for Kolbo.AI and how did you scale?','Everything has been organic. No ads, no sales team.'),
 ch('Content marketing','used','Publishes creative results, then tutorials exposing the complete production project.','What was the growth strategy for Kolbo.AI and how did you scale?','the views made almost no money'),
 ch('Affiliates','used','Customers earn a revenue share from audiences they introduce.','What was the growth strategy for Kolbo.AI and how did you scale?')],
'growth_observation':'Reported $60K/month after about ten months. A tutorial coincided with a reported international-signup increase; viral views alone initially produced little revenue.',
'evidence_gaps':['Generation costs, affiliate payouts and profit are not disclosed.','Tutorial signups are not all demonstrated paying customers.','Paid-acquisition viability has not been established.'],
'replication_notes':'Analyst interpretation: demonstrate a useful finished result and teach its workflow; measure paid conversion and generation margin separately.',
'review_status':'assistant_read_complete_main_article'
},
{
'id':'story-konvoinstall-com','business_name':"Konvo: DM's Only",'business_domain':'konvoinstall.com','source_url':'https://www.starterstory.com/stories/konvoinstall-com',
'description':'A messaging-focused app intended to retain Instagram conversations while reducing exposure to scrolling feeds.',
'business_model':'Paid mobile app with trials; exact billing terms unverified','customer':'Instagram users seeking less scrolling','pricing_at_source_date':'A yearly trial is mentioned; the paid price is absent.',
'acquisition':[
 ch('Organic social','used','Founder reports a LinkedIn launch and later Instagram/TikTok content, drawing on a year of content-creation experience.','What was the growth strategy for Konvo: DM\'s Only and how did you scale?'),
 ch('DM automation','used','An Instagram reel directed commenters to request an automatically sent app link.','What was the growth strategy for Konvo: DM\'s Only and how did you scale?','when people comment the word "app"')],
'growth_observation':'Founder reports a first $10K month after a viral reel; repeated monthly revenue is not established.',
'evidence_gaps':['Paid-ad performance is absent.','Trial starts do not establish immediate paid purchases.','The build section speculates about frameworks; the stack is not confirmed.','Dependence on Instagram access is not examined.'],
'replication_notes':'Analyst interpretation: test durable platform access and trial-to-paid retention; a founder-specific viral story is not a repeatable acquisition forecast.',
'review_status':'assistant_read_complete_main_article'
}
]
for row in rows:
 source=json.loads((R/'case-records'/(row['id'][6:]+'.json')).read_text());row['source_published_at']=source.get('published_at')
 for c in row['acquisition']:
  s=next(s for s in source['sections'] if s['heading']==c['section']);c['source_url']=s['source_url']
  if c['excerpt']:assert c['excerpt'] in s['text']
 assert sum(len(c['excerpt'].split()) for c in row['acquisition'] if c['excerpt'])<=25
 row['quote_word_budget']=25;row['display_instruction']='Use reviewed excerpts instead of generic source excerpts.'
 d['records']=[r for r in d['records'] if r['id']!=row['id']]+[row]
p.write_text(json.dumps(d,ensure_ascii=False,indent=2));print('Reviewed cases',len(d['records']))
