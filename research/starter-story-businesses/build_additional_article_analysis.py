"""Source-read article overlays. No network or model calls; no quoted source prose."""
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SOURCES={r['id']:r for r in json.loads((ROOT/'case-studies.json').read_text())['records']}
REVIEWED_SOURCE_HASHES = {
    "story-clearsync-ai": "665ab3c824c48ca3f4c38a424929022839d4beae6310911bdca64c23f420f00b",
    "story-dashp": "37f548c8f640abec588d6585916385a9dd0163350257dad736a25c8a69d75405",
    "story-pgmustard": "4755d0c7b52a61f9c5b3b49e5ad4359a1e78ceda53c868ed1e11dcd144738771",
    "story-pdfshift": "1ccc71ec0e0fc19a1ab2c5cc9993b21aa9dd9e00cb197d92eb9e5d6527285976",
    "story-templated": "0cbf92721c80f1cd6ae909d6621488052b9cbc08b39d1207fd33ec76ebb6d6f5",
    "story-receipt-ai": "328a470ea4b74587fd9f8ce3cb1f347806fd50d59a4a25f09af2dc24c1ec0b91",
    "story-data-fetcher": "4c764475ee6ed694b527d1757c799bcc910a38352819961508b1bbe24fc926c4",
    "story-sync2sheets-give-notion-the-superpowers-of-google-sheets": "9e4e37ecbbec8082f4d0a8b4c4e1b53643e3de8662fab18973c752a9f7cdb1d0",
    "story-calday": "41851c67b4eea5678e41ea7ed8283da9f4ecf154f6019afd85c44eca41de2540",
    "story-ban-unwanted-content-from-your-technology-tech-lockdown": "2542113bb23a509d8d1e66dfaa4c89fb055a102bf934a107c4858c1274cd8165",
    "story-aicarousels": "ef0321208e91c10a840694db751bc0df3fb9dfa3534c4997ee6f4a5709e43b52",
    "story-betterpic": "cbb8356c4f6082e1be15f73ff521ae9450a0b46255ab4ff405d41a5c664850b8",
    "story-appstorespy": "9ea12149320bc00b3572661c8fb16f33de5403ca161f0811afc9f1dd5ce48f65",
    "story-isms-policy-generator": "8ab1a65f73897b51fe108c01229350619fcbaf728296b384464e943df5f5318b",
    "story-live-tourney": "0d99d6613880bed75718312c0d5861645d7afeda4d45a9190ad141739214e2c1",
    "story-filedrop": "902c0cf1b4ad9e8f9cc7df89d462548ee3bb1cce32d12bedcdefd0fa93653876",
    "story-my-askai-your-ai-chatbot-for-customer-support": "a67863b423450cde6e61bf8f84964bb62755f6e9a05bc9533b8d22f09c799a90",
    "story-liinks-supercharge-your-link-in-bio": "a0eff497626cb85a8b9b50d34117c342f37c9c93bd2e41e855e7a62cf29fdc07",
    "story-tailscan": "bdef671f4b3b27578f97dbb1659f62c4c3c68c24578a2b645b30787cdd0dbafb",
    "story-waypoint-budget": "20e69f70faa9ba87234f148f29a69aef657aac2fabb0d36b17669cd520d46c0c"
}
RECORDS=[]

def add(slug, description, customer, problem, model, pricing, acquisition, advantages, replication, gaps, metrics=(), build=None):
    source=SOURCES['story-'+slug]
    assert source['content_sha256'] == REVIEWED_SOURCE_HASHES[source['id']], 'Source changed; reread before reusing this review: '+source['id']
    assert hashlib.sha256((ROOT/source['raw_text_path']).read_bytes()).hexdigest() == source['content_sha256']
    record={'id':source['id'],'business_name':source.get('business_name') or slug,'business_domain':source.get('business_domain'),'source_url':source['source_url'],'source_published_at':source.get('published_at'),'content_sha256':source['content_sha256'],'description':description,'customer':customer,'problem':problem,'business_model':model,'pricing_at_source_date':pricing,'acquisition':[],'advantages':advantages,'replication_notes':replication,'evidence_gaps':gaps,'reported_metrics':[],'review_status':'assistant_read_full_source','review_method':'Assistant read every saved section; no independent audit. Paraphrases link to source sections.','build':build}
    for channel,status,tactic,index in acquisition:
        section=source['sections'][index]
        record['acquisition'].append({'channel':channel,'status':status,'tactic':tactic,'section':section['heading'],'source_url':section['source_url'],'excerpt':None})
    for metric,value,currency,unit,period,index,support,qualifier in metrics:
        section=source['sections'][index]
        assert support in section['text'],(slug,metric,support)
        start=section['text'].index(support)
        record['reported_metrics'].append({'metric':metric,'value':value,'currency':currency,'unit':unit,'period':period,'as_of':'At source publication; exact measurement date not independently established','qualifier':qualifier,'source_url':section['source_url'],'section':section['heading'],'evidence_location':{'section_index':index,'char_start':start,'char_end':start+len(support),'support_sha256':hashlib.sha256(support.encode()).hexdigest()},'excerpt':None,'currency_basis':None if currency is None else 'Explicit euro amounts' if currency=='EUR' else 'Dollar-denominated/source dollar convention; currency not independently verified'})
    RECORDS.append(record)

add('clearsync-ai',
 'Reconstructs Stripe subscription-revenue history inside HubSpot so go-to-market teams can report on upgrades, downgrades and cancellations and act on customer revenue changes.',
 'B2B SaaS companies billing through Stripe and managing sales, customer success and revenue operations in HubSpot.',
 'Simple integrations copy snapshots into the wrong CRM objects; teams need complete subscription history and handling of billing edge cases.',
 'B2B integration software; billing terms not disclosed', None,
 [('AI referrals','used','The first reported paying customer arrived through ChatGPT about three months after a question-specific article was published. Founders say comparison content and buyer questions remain important; attribution also relies on asking customers.',3),
  ('SEO','used','About half of customers reportedly came from the combined organic-search, LLM and YouTube group over the prior year; no separate channel conversion or cost figures are supplied.',4),
  ('YouTube','used','Educational videos about Stripe–HubSpot integration options, including the free competing app, reportedly generated leads by demonstrating expertise.',4),
  ('Marketplaces','used','HubSpot and Stripe listings supplied credibility and installs, but produced fewer good-fit conversions than expected. A listing alone did not become a sufficient distribution strategy.',5),
  ('Partnerships','used','The remaining customer sources include the founders’ HubSpot network, partner referrals, the marketplace and LinkedIn; their individual contributions are not quantified.',4)],
 ['Both founders previously worked at HubSpot and had long-standing relationships in its ecosystem.','One founder had lived the revenue-operations problem for roughly 15 years; the other brought product and UX research experience.'],
 ['A narrow integration can be valuable when it solves difficult data-model and billing edge cases, not merely moves fields.','Useful comparison content can sell an integration while explaining when a free alternative is sufficient.','Validate access to the ecosystem and customer expertise before treating this as a beginner-friendly AI-built tool.'],
 ['Revenue, pricing, customer count, acquisition cost and retention are not disclosed.','The profitability statement has no amount or accounting definition.','Some build discussion is editorial reconstruction; exact stack and development duration are explicitly unavailable.','The first AI-referred sale and channel mix are self-reported attribution, not a controlled comparison.'],
 [('Customers from organic search, LLMs and YouTube combined',50,None,'percent','Prior year',4,'about half of our customers','Approximately')],
 {'summary':'An AI-coded prototype was used in feedback and sales discussions before production readiness. The founder says the final engineering work was difficult and an engineer should have been hired earlier; exact build duration is not supplied.'})

add('dashp',
 'Commission tracking, performance reporting and communication software for door-to-door pest-control sales teams.',
 'Pest-control business owners purchasing software for seasonal sales managers and representatives.',
 'Commission-only salespeople could not reliably see their expected pay when commissions were managed through spreadsheets and email.',
 'Seat-based B2B software subscription with annual standard seats and flexible seasonal seats',
 'Recent contracts used standard seats at $10–$30 per month with at least a 12-month commitment. Flexible monthly seats cost twice the standard rate and could not exceed 30% of seats.',
 [('Direct sales','used','The founder reports that visiting physical business offices and selling to owners became the strongest acquisition approach; managers and representatives were not the final buyers for a tool needing CRM access.',4),
  ('Customer referrals','used','Referrals are named alongside office visits as the most successful source of customers, without measured channel economics.',4),
  ('Paid ads','not_used','The founder treats a market of only hundreds of suitable accounts as a dedicated relationship-sales problem and rejects broad performance marketing as unsuitable; this is a strategy judgment, not a measured failed ad experiment.',5),
  ('Account expansion','used','A meaningful but unquantified share of growth comes from larger contracts with existing clients after close support uncovers more problems worth solving.',5)],
 ['A friend inside the industry supplied the initial problem and access to prospective customers.','The founder could design, build and sell the product alone and kept infrastructure costs low.'],
 ['A narrow B2B pain can support relationship-based sales even when the audience is too small for broad advertising.','Identify the budget holder and data-access decision maker early.','Seasonal customer usage may require pricing that balances predictable revenue with flexible capacity.'],
 ['ARR is self-reported and does not establish cash collections, profit or owner income.','No CAC, conversion rate, customer count or retention figure is supplied.','The first contract took months after positive verbal interest; the no-code prototype did not remove the sales cycle.','Personal around-the-clock support may be difficult to reproduce or scale.'],
 [('Annual recurring revenue',100000,'USD','money','Annual run rate',0,'just over 100k ARR','More than'),
  ('Time from expressed purchase interest to first signed contract',5,None,'months','First customer sales cycle',4,'It took me five months','Approximately')],
 {'summary':'A free-credit Retool prototype was built in October 2022, followed by a native app. The first contract arrived in April after the founder quit the prior job at zero revenue. Reported tool costs were a $12 domain, $6/month workspace and $25/month database, excluding founder labor.'})

add('pgmustard',
 'Developer tool for explaining PostgreSQL query execution plans and troubleshooting slow database queries.',
 'Developers and teams responsible for PostgreSQL performance.',
 'Existing execution-plan visualizers still left developers needing help to diagnose query performance.',
 'Annual per-user software subscription',
 'Launch pricing was €50/month or €500/year for up to 10 users. A later per-user approach lowered the entry price; the article describes under $10 per user per month and says only annual subscriptions are now offered.',
 [('Community','used','Educational posts were shared through Planet PostgreSQL and a launch announcement used official community news resources; community credibility and early feedback mattered.',3),
  ('SEO','used','A specialized EXPLAIN glossary and educational material began ranking for relevant searches. The founder describes the glossary as effective but costly to maintain.',4),
  ('Word of mouth','used','Word of mouth began improving after the lower-entry per-user pricing change. Optional source-of-discovery responses suggest referrals and Google are important, but the founder explicitly calls the sample biased.',4),
  ('Podcast','used','A weekly PostgreSQL podcast and monthly newsletter build a specialist audience; podcast listeners are not equated with paying customers.',4),
  ('Search ads','unclear','Small Google Ads experiments and a community newsletter sponsorship looked promising, but the founders could not see clear profitability and were cautious while living on savings.',3)],
 ['Both founders had database-tool experience and an existing PostgreSQL network.','Specialist expertise allowed technical educational content that matched the product’s customer problem.'],
 ['Low-frequency developer tools may still retain annual buyers when a single use saves enough work.','Test a low-friction entry price instead of assuming higher value-based launch pricing will convert.','Content-led niche distribution can take years; a small ARR business may still require contracting income.'],
 ['Gross margins and retention are qualitative; no actual percentages or CAC are provided.','The business did not yet support the desired salaries despite reported gross margins.','Only about 22% of trial users answered the source-of-discovery question, so channel attribution is incomplete.','Euro launch prices and later dollar-equivalent commentary should not be silently combined or currency-converted.'],
 [('Annual recurring revenue',30000,'USD','money','Annual run rate',0,'recently passing $30k ARR','More than'),
  ('Trial users answering optional acquisition-source question',22,None,'percent','At interview',4,'about 22% of folks share','Approximately')],
 {'summary':'Two experienced software practitioners initially worked one day per week plus spare time. Progress was slow, and both later left jobs; subsequent contracting continued to fund living costs. The stack used Clojure/ClojureScript, PostgreSQL, Kubernetes and Google Cloud.'})

add('pdfshift',
 'Developer API that renders HTML into PDFs and image formats.',
 'Developers and builders who need document rendering when implementing a product workflow.',
 'Reliable document conversion is a recurring implementation task, and buyers often search for a solution when that task becomes urgent.',
 'Recurring developer API software; current plan prices not supplied in this update', None,
 [('Search ads','used','The founder stopped an agency-managed Google Ads program after direct tracked conversions looked uneconomic. After revisiting attribution and restarting in February 2024, he reports customer growth of roughly 8–9% per month. This is his retrospective interpretation, not a controlled causal test or disclosed profitable CAC.',2),
  ('SEO','used','A website redesign and more search-oriented pages were also underway. The founder warns that delayed or cross-device ad conversions can appear organic, making channel attribution difficult.',3),
  ('Paid social','unclear','Reddit and Twitter ads were among several simultaneous experiments. The update does not establish their individual contribution or economics.',2),
  ('Newsletter sponsorships','unclear','Newsletter partnerships were tested alongside other channels, without isolated outcomes.',2),
  ('Account expansion','used','Existing-customer upgrades provided some MRR growth even while the customer count remained near its plateau.',2)],
 ['More than six years of product operation and bug fixing created a mature, relatively low-support service.','The founder is a developer with other software businesses and access to a specialist advertising agency.'],
 ['Search-intent advertising may fit a developer tool needed at the exact moment of a technical task.','Track delayed conversion and avoid changing many channels, pricing and product elements simultaneously.','A mature product’s reported two-hour weekly workload should not be treated as a startup workload estimate.'],
 ['The source supplies no ad spend, contribution margin, CAC or cohort payback for the resumed campaign.','Growth after restarting ads could be affected by concurrent changes and delayed demand.','The $500K acquisition offer was not a completed exit; the founder rejected revised terms.','The $12K and $15K MRR figures are future goals, not achieved results.','Some dashboard images are in euros while surrounding amounts use dollars; no currency conversion is justified.'],
 [('Customer-base growth after ads restart',{'min':8,'max':9},None,'percent','Per month after February 2024 restart',2,'about 8-9% per month','Approximately'),
  ('Historical monthly recurring revenue',7500,'USD','money','Monthly during the prior-year acquisition discussion',3,'MRR at around $7,5K','Approximately'),
  ('Reported ongoing founder workload',2,None,'hours','Per week at interview',5,'around 2 hours per week','Approximately')])

add('templated',
 'Template editor and API for generating images and PDFs automatically, including no-code integrations.',
 'Developers and teams automating repeated image or document generation.',
 'Customers need a reusable visual editor plus an API to render repeated variations without manual design work.',
 'Subscription with monthly API-credit allowance and a free trial',
 'The two paying customers described in the article were on a $29/month plan. The free trial included 50 API credits. The introduction separately says revenue was just below $100 MRR.',
 [('Product Hunt','used','The launch produced the first reported paid customers and finished in the daily top ten. Launch rank is not treated as a durable acquisition result.',3),
  ('Reddit','unclear','A post generated thousands of visits but few conversions, showing that traffic alone did not establish product demand.',0),
  ('Personal network','used','Friends and outreach on X helped supply early feedback before launch; this is not quantified as paying-customer acquisition.',3),
  ('SEO','unclear','The founder was beginning developer-focused articles about automated PDF generation; the article does not establish completed SEO results.',5),
  ('Cold outreach','unclear','Apollo outreach was a new experiment whose outcome was still pending.',5)],
 ['Roughly 14 years of development experience, including in-browser editors and rendering engines.','A part-time job continued to provide income while the founder built the product; AWS credits subsidized infrastructure.'],
 ['Use this as an early-stage validation example rather than a proven scalable business.','A trial-to-paid funnel can be measured before concluding that launch traffic is valuable.','A familiar technical stack may be faster than a purchased boilerplate requiring a new framework.'],
 ['Only two paying customers are explicitly described; retention and repeat acquisition are untested in this snapshot.','Infrastructure credits and no founder withdrawals limit what the profitability statement establishes.','The introductory MRR wording and the two $29 plans are not a single synchronized ledger.','No paid-ad test, CAC or sustainable monthly profit is disclosed.'],
 [('Registered users',150,None,'count','At interview',4,'around 150 registered users','Approximately'),
  ('Paying customers',2,None,'count','At interview',4,'2 paid customers','Reported'),
  ('MVP build duration',3,None,'months','Initial development',3,'around 3 months','Approximately')],
 {'summary':'The experienced founder built the MVP in about three months using Spring, Kotlin, React and AWS. A $399 Next.js boilerplate was abandoned because learning it was slower than using the familiar stack.'})

add('receipt-ai',
 'Receipt management through SMS: users text receipt photos for extraction, categorization, storage and reconciliation in Xero or QuickBooks Online.',
 'Busy traveling teams and businesses that need employees to submit receipts without installing another app.',
 'Expense receipts are easily lost or left unreported during travel; bookkeeping requires capture and reconciliation across accounting systems.',
 'Software subscription; launch offered an annual payment option only',
 'Annual payment was required on the initial landing page, but no actual plan amount is supplied in the saved article.',
 [('LinkedIn','used','A prelaunch landing page with an annual payment option was announced on LinkedIn; a customer reportedly paid immediately before the product was ready.',1),
  ('Waitlist','used','The founders describe their first sale as coming from the waitlist and used willingness to commit annually as an early validation signal.',3),
  ('Organic social','used','Repeated launches and useful posts across LinkedIn, X, Reddit and Product Hunt produced feedback and awareness; the article does not quantify later channel conversions.',3)],
 ['Both cofounders were skilled developers and could build without outside engineering hires.','Their prior business exposed bookkeeping problems and gave them direct experience with the workflow.'],
 ['Simplifying an existing workflow through SMS can be more valuable than adding another standalone application.','A paid prelaunch commitment is stronger evidence than positive comments, but a single buyer is not a repeatable channel.','Account for SMS, AI-processing and accounting integration costs before assuming low operating costs.'],
 ['The article title mentions $1.5K/month, but the saved body provides no financial ledger or corresponding recurring-revenue statement.','Pricing amounts, retention, gross margin and CAC are not disclosed.','Positive launch feedback is not equivalent to a measured conversion funnel.'],
 [('MVP build duration',3,None,'months','Initial development',2,'about 3 months','Approximately')],
 {'summary':'The two developers report a roughly three-month first build with Ruby on Rails, cloud storage, SMS, AI extraction and Xero/QuickBooks integrations. Actual build expenditure is not quantified.'})
RECORDS[-1]['business_name']='Receipt-AI'
RECORDS[-1]['business_domain']='receipt-ai.com'
RECORDS[-1]['identity_basis']='The product and Receipt-AI.com domain are explicitly named in source section 0; profile metadata is missing.'

add('data-fetcher',
 'Airtable extension that imports data from external applications through ready-made integrations and custom API requests.',
 'Airtable users and business teams combining external data with spreadsheet-style automation.',
 'Users need reliable external data inside Airtable without repeatedly exporting files or building every integration themselves.',
 'Freemium software subscription with usage limits and annual plans',
 'The update does not give current plan prices. A 50% annual-plan discount and annual billing selected by default were introduced in December 2023.',
 [('YouTube','used','A freelance creator produces integration tutorials; the founder says these topics are less competitive on YouTube than in search and that the videos convert well, but supplies no channel conversion rate.',2),
  ('SEO','used','New integrations and improvements are promoted through educational blog posts as well as videos; attribution and costs are not separated.',2),
  ('Freemium','used','Users can test most functionality free and may upgrade weeks or months later when they have a business need. The founder considers this split a major growth driver in a price-sensitive market.',2),
  ('Customer support','used','Free support calls with free and paid users generate product feedback. Documentation and product fixes reduced repeat support questions as the customer count grew.',2),
  ('Word of mouth','used','The founder reports recommendations within the Airtable community and highlights accumulated reviews, fixed edge cases and customer relationships as difficult to copy.',7)],
 ['An established extension with many resolved edge cases and reviews in the Airtable ecosystem.','One full-time founder plus specialist part-time contractors keeps the team lean without requiring every task to be done alone.'],
 ['Useful integration tutorials can serve both discovery and onboarding.','Freemium worked here, while other integration businesses improved after removing it; evaluate the actual upgrade path rather than copying a universal pricing rule.','Budget for ongoing platform changes and maintenance before expanding the integration catalogue.'],
 ['Churn percentages lack an explicit measurement period and cohort definition in the text.','The article reports improvement after an annual-plan discount but does not isolate its causal effect.','Facebook Ads and Google Analytics named in the introduction are data integrations, not evidence that Data Fetcher acquired customers through ads.','The $300-MRR Charts & Reports extension is a separate, underperforming product; it should not be conflated with Data Fetcher’s core MRR.','The 1,000-customer and $500K-ARR figures are future goals.'],
 [('Monthly recurring revenue',23000,'USD','money','Monthly',1,'$23,000 MRR','Reported'),
  ('Reported churn before annual-plan change',{'min':10,'max':11},None,'percent','Measurement period not stated',3,'churn was stubbornly high (10-11%)','Reported'),
  ('Reported churn after annual-plan change',7,None,'percent','Measurement period not stated',3,'churn is down to 7%','Reported')])

add('sync2sheets-give-notion-the-superpowers-of-google-sheets',
 'Google Workspace add-on that keeps Notion databases synchronized with editable Google Sheets while preserving database properties and formatting.',
 'Small businesses and larger companies using Notion together with Google Sheets.',
 'Teams need Notion data in Sheets without breaking synchronization when they reorder or add columns.',
 'Paid software subscription with a trial; former free plan removed',
 'The article explains the move to paid-only access but does not supply the current plan prices.',
 [('Reddit','used','Product demonstrations and relevant replies in the Notion subreddit helped generate early installs. The founder monitors relevant terms and replies when the tool fits the question.',3),
  ('Organic social','used','Twitter and Notion-related Facebook groups were part of the launch mix. Early activity produced roughly 15 installs per day, not 15 paying customers.',3),
  ('YouTube','used','A video targeting the Notion–Google Sheets query was chosen after inspecting search results that favored video; results are described positively without a separate revenue attribution.',4),
  ('SEO','used','The founder is expanding non-branded educational content because most Google traffic was branded searches, which do not by themselves prove that SEO content generated demand.',4),
  ('Paid ads','not_used','No ads were running at the time of the interview; advertising was only planned after landing-page changes.',5),
  ('LinkedIn','unclear','A copywriter-led LinkedIn outbound/content effort was starting and had not yet produced reported results.',5)],
 ['The experienced freelance developer reused code from an earlier integration and had savings covering several years.','Shipping soon after Notion opened its API provided early ecosystem exposure.'],
 ['Removing a permanent free tier may change conversion incentives for a business workflow tool, but this source is one case.','Inspect search-result formats before choosing between written content and demonstration videos.','A short MVP schedule can depend on reused code and prior platform experience.'],
 ['No current subscription price, acquisition cost or paid-ad result is disclosed.','The stated 7% churn has no explicit period; the roughly $300 LTV has no stated calculation method.','Reported $500 service/tool spending has no explicit time basis and excludes a full accounting of founder labor.','The jump from roughly 15 to over 40 new paying customers per month is an observational before/after claim, not a controlled pricing test.'],
 [('Monthly recurring revenue',9000,'USD','money','Monthly',0,'$9k MRR','Reported'),
  ('Paying customers',400,None,'count','At interview',0,'more than 400 paying customers','More than'),
  ('Reported customer lifetime value',300,'USD','money','Lifetime; calculation method not stated',5,'around $300','Approximately'),
  ('Reported churn',7,None,'percent','Measurement period not stated',5,'churn rate is around 7%','Approximately')],
 {'summary':'The founder reports two weeks to the marketplace submission, using code adapted from a prior Mercado Libre–Sheets integration. The launch required OAuth and marketplace review, and the first version had a serious synchronization bug that needed fixing.'})

add('calday',
 'Appointment scheduling software with a unified calendar and booking pages for solopreneurs and small businesses.',
 'Solopreneurs and small service businesses, including advisers, coaches, trainers and other appointment-based professionals.',
 'Users want a consolidated view of multiple work calendars and a simple customer booking workflow.',
 'Freemium appointment software with a premium subscription',
 'The first paying customer paid $10/month. The saved article does not establish the current price schedule.',
 [('Product-led discovery','used','A window-cleaning business used the founder’s booking page, liked the experience and requested the same scheduling on its website, becoming the first reported $10/month customer.',4),
  ('Search ads','stopped','PPC reportedly brought more than 190 new users per month and initial revenue, but was stopped to reduce dependence on paid traffic and keep marketing spending low. Paying conversion and CAC are not supplied.',5),
  ('Paid social','stopped','Facebook and Instagram campaigns were paused after a month because results disappointed. The article does not quantify loss or prove profitability either way.',5),
  ('SEO','used','Industry landing pages, page optimization and blog posts reportedly led to organic rankings and about five to nine new users daily; users are not necessarily subscribers.',5),
  ('Organic social','used','Reddit and LinkedIn helped obtain early users and feedback; about seven premium subscribers were reported within two early months.',4)],
 ['A full-stack founder and an existing professional network supplied development capability and early testers.','The team included design, engineering and marketing skills; the stated low cash investment does not price all their work.'],
 ['A product customers encounter while booking can expose the tool in its natural buying context.','A successful traffic campaign can still be stopped for cash-flow or dependence reasons.','Test search and social separately; disappointing social ads do not establish that all paid acquisition fails.'],
 ['The profile’s $5.7K monthly figure differs from the dated body’s $5K MRR.','Ad spend, paid conversion, CAC, retention and profit are missing.','Development is described as an eight-month initial effort and a later ten-month process; these should not be collapsed into a precise total without clearer chronology.','Traffic and user figures come from different snapshots; no signup conversion rate should be calculated from them.'],
 [('Monthly recurring revenue',5000,'USD','money','Monthly at interview',0,'$5k monthly recurring revenue','Reported'),
  ('New users from PPC',190,None,'count','Per month in initial PPC period',5,'over 190 new users monthly','More than'),
  ('Early premium subscribers',7,None,'count','Within two early months',4,'around 7 premium subscribers','Approximately')],
 {'summary':'The first build involved a UX designer, two engineers and a marketer. The founder describes an eight-month initial development effort and an April 2023 MVP, followed by a substantial redesign. Roughly $500 paid to an SEO marketer is not the full economic build cost.'})

add('ban-unwanted-content-from-your-technology-tech-lockdown',
 'Content-filtering software and device-management guidance that help adults limit access to unwanted websites and make self-imposed restrictions harder to bypass.',
 'Adults seeking to control their own internet use; the interview distinguishes them from parents buying controls for children.',
 'Users could bypass ordinary blocking tools and needed restrictions across devices and networks, with schedules and accountability.',
 'Consumer software membership with monthly and annual options',
 'Monthly and annual memberships are described, but current subscription prices are not given in the saved prose. Annual plans introduced in March 2023 increased upfront cash collections.',
 [('SEO','used','Detailed guides, original screenshots and supporting videos are the main distribution approach. The founder says organic search, word of mouth and referral links supply most customers.',4),
  ('YouTube','used','A November 2020 video attracted an audience before the paid SaaS existed. Useful videos continued bringing traffic, supported by Reddit posts and an email list.',1),
  ('Community','used','Helpful Reddit participation and relationships with complementary sites produced referrals and backlinks; no separate acquisition economics are supplied.',4),
  ('Email','used','An email list built around the educational content promoted videos and helped turn the original audience into buyers.',5),
  ('Paid ads','unclear','Brief online ad experiments raised concerns about maintaining a competitive budget. The interview discusses Google PPC as a possible future expansion, not a demonstrated profitable channel.',4),
  ('Instagram','unclear','The founder found Instagram difficult to sustain and reported weak returns from some outsourcing. The source does not isolate an Instagram paid-ad test or quantified loss.',4)],
 ['Self-taught programmer with a stable job and prior web-agency experience.','An educational audience and email list preceded software monetization.','Enterprise DNS integrations supplied core infrastructure, reducing the amount the founder had to build.'],
 ['Validate demand through specific educational content before building a large application.','A mature integration can produce good gross margins, but supplier pricing and platform dependencies matter.','Annual prepayments improve cash availability; they are not automatically an increase in recurring revenue.'],
 ['The profile’s $15K monthly value differs from the dated body’s $7.5K MRR.','The near-zero CAC claim excludes any stated allocation of founder content-production time; it is not a full economic acquisition-cost calculation.','The LTV formula and retention cohort are not disclosed.','Initial infrastructure cost below $50/month excludes labor and later SaaS costs.','A search-algorithm change could affect the content-led acquisition engine.'],
 [('Historical gross margin',70,None,'percent','Earlier per-seat integration',5,'Historic gross margins on my SaaS product have been 70%','Reported'),
  ('Gross margin after integration change',95,None,'percent','New platform version at interview',5,'my margins are closer to 95%','Approximately'),
  ('Customer lifetime value',94,'USD','money per customer','Method and cohort unspecified',5,'customer lifetime value is $94','Founder estimate; method undisclosed')],
 {'summary':'The founder first built content, courses and an email audience while employed, then integrated an enterprise DNS product into a SaaS. Initial Nuxt/content tooling cost less than $50/month, which is not the full development cost. A later platform rewrite changed unit economics.'})

add('aicarousels',
 'AI-assisted social-media carousel generator with constrained layouts, automatic text sizing and content generation.',
 'Non-designers, creators and social-media managers making LinkedIn, Instagram or TikTok carousel posts.',
 'Customizing general-purpose design templates takes too long; customers value publishing usable content quickly.',
 'Freemium subscription software',
 'Five launch-day paying users together represented $50 MRR. Later plan-level pricing is not disclosed; do not assume that launch average remained the ongoing price.',
 [('Product Hunt','used','The launch produced five paid users and $50 MRR. The ninth-place daily rank, votes and reviews establish launch attention, not sustained acquisition.',3),
  ('SEO','used','Search was the largest traffic source at interview. The founder credits earned launch links, a relevant domain and early AI attention; these are his explanations rather than isolated tests.',4),
  ('LinkedIn','used','The founder shared building updates with roughly 3,000 followers and developed relationships with users on LinkedIn. The source gives no paid-conversion rate.',4),
  ('Build in public','used','Daily X and YouTube documentation, a widely read Medium post and community coverage spread the launch beyond the founder’s own audience.',4),
  ('Affiliates','unclear','An affiliate program, additional blog content and free related tools were new experiments with promising early signs but no large demonstrated contribution yet.',4),
  ('Customer email','used','Fast founder support and first-person weekly improvement updates were used to collect feedback and encourage continued use; no retention uplift is measured.',4)],
 ['Product-design experience and practical coding ability preceded the ten-day project.','An existing LinkedIn audience and another software product provided distribution and operating experience.','The founder claims early positioning in an emerging AI-carousel category; that timing advantage is not available to a later copy.'],
 ['A narrow tool can differentiate by removing choices and saving production time.','Reuse authentication and billing services to keep an MVP small.','Treat a fast build as the start of support and iteration, not proof that a new entrant can reproduce six-month growth.'],
 ['The reported 95% profit share has no disclosed treatment of owner labor, taxes or other costs.','Paid-ad spend, CAC, churn and customer counts at the later revenue snapshot are absent.','Search traffic and social impressions are not equivalent to paying conversions.','The founder’s first-mover claim and forward-looking optimism are not independent competitive evidence.'],
 [('Monthly recurring revenue',5000,'USD','money','Monthly about six months after launch',5,'reached $5,000 MRR','Reported'),
  ('Reported profit share',95,None,'percent','At six-month revenue snapshot',5,'with 95% of it as profits','Accounting basis undisclosed'),
  ('Launch-day paying users',5,None,'count','Launch day',3,'getting 5 paid users','Reported'),
  ('Initial build and launch duration',10,None,'days','Initial MVP',2,'built and launched it in 10 days','Reported')],
 {'summary':'An experienced designer built the initial product during a ten-day public challenge, using Outseta for billing/authentication and an AI API for content. Significant bug fixing and direct support followed launch.'})

add('betterpic',
 'AI service that turns uploaded selfies into professional headshots and sells additional image-editing credits.',
 'Busy professionals and job seekers who want profile pictures without a traditional photo session.',
 'Customers need affordable professional imagery quickly, but generated outputs must resemble them closely enough to be useful.',
 'One-time AI image packages with credit upsells; recurring subscription revenue is not established',
 'Packages started at $29 in the introduction. The article describes raising an entry package from $25 to $29 while retaining a $35 middle package; the resulting package-mix claim is observational.',
 [('SEO','used','Blog content, location-oriented pages and a free LinkedIn photo analyzer attracted search demand. Rankings fluctuated sharply in April and May before recovery in June 2024.',4),
  ('Search ads','used','Google PPC was one part of the acquisition mix. The founders emphasize product quality, pricing and funnel changes as well as campaign settings; no channel-level spend or profit is given.',4),
  ('Reddit ads','used','Reddit PPC is named among channels in use, but attributed customers and unit economics are not disclosed.',4),
  ('Influencers','used','Influencer marketing was used alongside PPC and SEO without isolated results.',4),
  ('Pinterest','unclear','Automated image posts reportedly generated large impression counts; the source does not show that those impressions produced profitable paying customers.',4),
  ('Conversion optimization','used','A rebrand, package-price changes and product improvements accompanied higher conversion. Multiple changes and differing country cohorts prevent attributing the increase to one intervention.',3)],
 ['The technical founder had years of software, infrastructure and digital-marketing experience.','The later co-founder brought agency marketing experience and joined an already-revenue-generating product.','A product pipeline and an existing buyer base preceded the partnership’s growth phase.'],
 ['An AI wrapper still needs reliable output quality, refunds, support and a purchase funnel.','Separate one-time package sales from MRR before comparing this with subscription SaaS.','Measure contribution after refunds, model usage and salaries before copying ad bids or pricing.'],
 ['The title calls the business $20K MRR, but the body explicitly reports July gross revenue from packages; recurring revenue is not established.','The July profit figure excludes salaries and is not net owner income.','No CAC, channel-level payback or ad-spend figure is disclosed.','Different conversion figures refer to different dates and geography; they are not one consistent experimental series.','The source’s NPS value uses an unclear scale and should not be treated as a conventional NPS result.','The $50K monthly target and $10K organic-revenue target are future goals.'],
 [('Gross revenue',20016,'USD','money','July 2024',5,'Gross revenue: 20,016$','Reported; not established as recurring revenue'),
  ('Profit excluding salaries',3680,'USD','money','July 2024',5,'Profitability: +3680$ --> We pushed our first month into profitability (excluding salaries)','Excludes salaries'),
  ('Refund rate',6.78,None,'percent','July 2024',5,'Refund rate: 6,78%','Reported')],
 {'summary':'The technical founder spent about three months learning and improving the image pipeline before building an MVP with Vue/Nuxt, Supabase, Vercel and Node.js. The August 2023 launch required rushed work to fulfill early orders. The marketing co-founder joined in December 2023.'})

add('appstorespy',
 'Mobile-app market intelligence, competitor tracking and niche research software, initially distributed as a Chrome extension.',
 'Independent app developers, small development studios, product managers, marketers, agencies and publishers.',
 'Collecting competitor-app data manually is slow, while established analytics suites can be too expensive or difficult for smaller developers.',
 'Freemium B2B software subscription',
 'At interview: Premium $19/month, Pro $99/month and Business $199/month. The original extension first sold for $9 and the first web-service subscription cost $49/month; these are historical offers.',
 [('Browser extension','used','A useful Chrome extension supplied the first audience and directed users into the web product. The founder says 30% of extension users moved to the web product, without a clear time window or paid-only definition.',3),
  ('Word of mouth','used','Developers and app-marketing specialists shared the initial extension in their communities; referrals also came from former users.',1),
  ('Product Hunt','used','A first-place daily launch brought 1,400 visitors and ten subscription purchases, plus blogger attention and partnership conversations.',3),
  ('Email','used','Onboarding emails, newsletters and cold outreach supported the second version. The stated opening and click rates measure email engagement, not paid conversion.',4),
  ('Partnerships','used','Industry publications, developer communities and an app-development school received discounts or temporary premium access for their audiences.',4),
  ('Paid ads','not_used','The founder explicitly says the business does not spend on paid advertising, favoring partnerships, promotion codes, influencers and articles.',5)],
 ['The founder had about 20 years of startup experience, especially advertising and marketing technology.','Deep backend skills enabled the initial extension and service; existing app-marketing relationships helped distribution.'],
 ['An extension that solves one immediate research task can expose a larger paid analytics product.','Separate user counts, site visitors, subscriptions and newsletter clicks when judging a launch.','A major version can require new positioning because existing users may prefer the old workflow.'],
 ['The source simultaneously describes paid subscriptions and a breakeven business while saying it is not generating revenue; this wording is internally inconsistent and cannot establish current revenue or profit.','The current profile’s $8K monthly figure does not resolve that dated body inconsistency.','Monthly users and monthly website visitors are different quantities.','No paid-ad test, CAC, churn or reliable profit margin is given.','Planned AI capabilities are not established as shipped features.'],
 [('Product Hunt visitors',1400,None,'count','Second-version launch',3,'bringing in 1,400 new people to our site','Reported'),
  ('Product Hunt subscription purchases',10,None,'count','Same launch cohort',3,'10 of them bought a subscription','Reported'),
  ('Email subscriber list',13000,None,'count','At interview',5,'13,000 users on our email subscriber list','Reported')],
 {'summary':'The experienced founder wrote the original extension and backend in Python, then hired a front-end developer in 2021. The second version used React and Next.js with design and additional front-end help. Total build cost and duration are not supplied.'})

add('isms-policy-generator',
 'AI-assisted generator that turns company-specific answers into editable information-security policy documents.',
 'Startup CTOs, security officers and compliance staff preparing information-security documentation.',
 'Generic templates do not reflect company practices, while generating documents manually requires specialized knowledge and substantial repetitive work.',
 'B2B software subscription with generation credits; historically task-limited use and low retention',
 'Exact current plan prices are not disclosed. Prices had risen by as much as four times, and a seven-day trial and credit limits were used. Do not treat the intended recurring policy-management feature as already delivered.',
 [('SEO','used','The product targets policy-generator searches; search traffic and repeated free-tool launches are the core acquisition approach.',3),
  ('LinkedIn','used','Educational policy examples, relevant discussions and selective group participation built domain credibility. The founder reduced repeated carousel posting after high views failed to provide durable attention and risked reputational damage.',4),
  ('Product Hunt','used','Standalone free generators were launched to gain traffic and links. The article gives no separate customer or revenue result for those launches.',3),
  ('Twitter','stopped','The founder stopped using X/Twitter as a sales channel and retained it for relationships with other builders.',4),
  ('Paid ads','not_used','The founder judged current prices too low for profitable ads and did not run them. This is an untested economic expectation, not a demonstrated campaign failure.',4),
  ('Trial','used','The free trial was the strongest reported conversion mechanism. Around half of trial users stayed, but some earlier users left after generating all required documents.',5)],
 ['More than five years of professional information-security documentation experience.','An ongoing job funded development and kept the founder close to real company requirements.','Experience preparing employer audit documentation informed product inputs and quality checks.'],
 ['A specialized generator benefits from domain judgment, realistic samples and visible credibility.','A finite document task may sell without supporting durable subscription retention.','Recurring value should come from an ongoing workflow; restricting consumption alone does not prove customers will stay.'],
 ['The business reported profitability in December 2023 but not January; sustained profitability is unproven.','The $4,000 LTV figure is a target, not a realized result.','The stated $800 current LTV lacks a cohort, time horizon and calculation method.','The separately described training students and Udemy royalties are not policy-generator customers or revenue.','Roughly $100/month core operating cost excludes security, administration, marketing and labor.','The product assists documentation; the article does not establish that buying it guarantees certification or compliance.'],
 [('Current customer lifetime value',800,'USD','money per customer','At interview; method unspecified',5,'current customer LTV from $800','Founder estimate; method undisclosed'),
  ('Trial users remaining customers',50,None,'percent','Trial cohorts unspecified',5,'When someone trials, half of them remain a customer','Approximately; retention duration unspecified'),
  ('Core SaaS running cost',100,'USD','money','Per month',2,'around $100/mo for what’s purely needed to make it work','Approximately; excludes several other business costs')],
 {'summary':'Built in Bubble while employed. Early templates and a basic prototype were followed by several months of testing document generation and exports. Customer sales began in late 2023 after better demos, documentation and product quality.'})

add('live-tourney',
 'Golf-tournament management and live-scoring software accessed through a mobile-friendly website.',
 'Golf courses and tournament operators buying software for their players and event staff.',
 'Courses found an incumbent expensive or difficult, while players wanted live results without downloading another app.',
 'Annual B2B SaaS subscription',
 'Customers described in the interview paid $2,000 per year. The January revenue spike includes annual payments and must not be treated as an $18K MRR level.',
 [('Cold outreach','used','Direct calls and emails generated nearly all customer acquisition. The founders attribute about half to LinkedIn/Apollo outreach and about half to cold calling.',4),
  ('Live pilot','used','The founder’s home course tested the tool in real tournaments. Additional courses were recruited by email for feedback before the first paying customer.',3),
  ('Commissioned sales','used','A student intern was paid for booked demos and closed deals and brought in several customers.',4),
  ('Search ads','unclear','Google ads were a new experiment with too little spend and data for a verdict.',4),
  ('LinkedIn ads','unclear','LinkedIn targeting appeared relevant, but the founders had not yet established that paid campaigns worked or were profitable.',4)],
 ['A software engineer who played golf could observe the problem and secure an initial course pilot.','A co-founder brought sales ability and later left a job to sell full time.','Direct experience with live events helped prioritize a web-based product without an app-download barrier.'],
 ['A narrow vertical can support annual contracts but require manual demos and switching assistance.','Study incumbent renewal dates when customers are most able to change systems.','Model the costs of responsive support and sales labor alongside low hosting expenses.'],
 ['The current profile’s $30K monthly figure differs from the dated body’s roughly $3K MRR.','January revenue just above $18K is not the same measure as MRR.','The profitability statement does not price both founders’ labor; recurring cash expenses around $100/month are incomplete economic costs.','Paid acquisition is explicitly unproven and CAC, retention and gross margin are not disclosed.','The $100K ARR figure is a goal, not an achieved result.'],
 [('Monthly recurring revenue',3000,'USD','money','Monthly at interview',0,'around $3k in MRR','Approximately'),
  ('Revenue',18000,'USD','money','January 2024',0,'just over $18k in revenue in January 2024','More than; includes annual customer payments'),
  ('Customers',20,None,'count','At interview',5,'around 20 customers','Approximately')],
 {'summary':'The founder began an MVP after April 2022 with a June tournament deadline, hired a designer for the leaderboard and logo, then added tournament-specific logic through course feedback. The first paying customer arrived in January 2023.'})

add('filedrop',
 'Google Workspace add-on for moving and managing files, images and links inside Sheets, Docs and Slides.',
 'Teams using Google Workspace for operational workflows, including education, accounting, legal, manufacturing and e-commerce.',
 'Inserting and sharing files inside spreadsheets and documents is cumbersome and repeatedly interrupts collaborative work.',
 'Freemium workspace add-on with per-user paid subscriptions',
 'Early Pro subscriptions cost $3 per user per month, and some remained on that legacy price. The founder regarded it as too low; current full pricing is not supplied.',
 [('Marketplace','used','The Google Workspace Marketplace produced recurring installs. About 12,000 early installs yielded only a few paying customers, so distribution did not automatically solve conversion.',1),
  ('SEO','used','Problem-specific tutorials and outreach to an outdated high-ranking article brought relevant traffic. One updated third-party article supplied around 20–30 daily visitors.',4),
  ('YouTube','used','Demo and tutorial videos reached users searching for specific file-management problems and were also reused for video campaigns.',4),
  ('Search ads','used','The founder ran Google Ads around adding files to Sheets, but search volume was limited and no spend, conversion or profitability figures are supplied.',3),
  ('Video ads','used','Tutorials supported video advertising; campaign costs and paying-customer outcomes are not disclosed.',4)],
 ['Prior business exits funded development and marketing across several software products.','The founder experienced the spreadsheet workflow problem directly and hired development help.','Marketplace placement exposes the product at a natural point of demand.'],
 ['A common workflow add-on can reach large install counts while struggling to convert enough paid users.','Document concrete use cases and ask users which workflows matter before adding broad features.','Consider team buying and value-based pricing, while testing actual willingness to pay.'],
 ['The source says it has had more than 1,000 paying customers, which is not an active subscriber count.','No reliable MRR, profit, retention or CAC is provided in the prose.','Install counts are cumulative platform metrics, not monthly active users.','Hiring and previous-exit funding mean the one-month prototype is not evidence of a zero-cost solo build.','Paid advertising activity is documented but its effectiveness remains unquantified.'],
 [('Cumulative installs',128000,None,'count','At interview',5,'around 128k installs','Approximately'),
  ('Paying customers ever reported',1000,None,'count','Cumulative or unspecified; not active subscribers',5,'a bit over 1000 paying customers','More than'),
  ('Visitors from updated third-party article',{'min':20,'max':30},None,'count','Per day early in growth',4,'bringing 20-30 visitors per day','Approximately; visitors not customers')],
 {'summary':'A hired developer helped build the first version in about one month using Google Apps Script. Customer requests then broadened the original drag-and-drop file manager, funded alongside other projects by an earlier business sale.'})

add('my-askai-your-ai-chatbot-for-customer-support',
 'AI customer-support agents trained on company documentation, with handoff to human agents and integrations into existing support systems.',
 'B2B SaaS companies seeking to reduce repetitive customer-support tickets.',
 'Teams want automated answers from their own help content without losing human escalation or adopting a costly incumbent AI package.',
 'B2B SaaS subscription and enterprise contracts',
 'The source compares its price with incumbent offerings but does not give current plan prices. Fifty prelaunch payments of $99 were one-time validation sales, not recurring subscriptions.',
 [('Existing audience','used','A fork in an earlier product directed qualified users to the new prelaunch offer, producing about $5K of one-time sales before launch.',1),
  ('Launch communities','used','Product Hunt, X, LinkedIn and AI directories helped the February 2023 launch during strong interest in AI. The founders explicitly say that distribution conditions subsequently changed.',3),
  ('LinkedIn','used','The founders say their best clients tend to come through LinkedIn and were concentrating their social-selling efforts there.',4),
  ('SEO','used','An agency produced blog content while the team built related tools and directories. A repeatable acquisition channel had still not been established after 15 months.',4),
  ('Search ads','unclear','Repeated Google Ads experiments had not worked out; competition from large support vendors raised prices. Long-tail terms remained a hypothesis, with no disclosed profitable CAC.',4),
  ('Influencers','unclear','Numerous influencer tests yielded attention that often failed to translate into suitable B2B demand. The source does not quantify losses or isolate every campaign.',4),
  ('Newsletter sponsorships','unclear','Sponsorships created brief bumps that faded; the founders viewed them as possibly better for awareness than conversion.',4),
  ('Reddit','used','Topic alerts enabled helpful replies to relevant discussions. This is distinct from Reddit ads, which the founders found difficult to execute authentically.',4)],
 ['Two product-management backgrounds, previous AI products and an existing user base.','Savings and a combined $25K sale of earlier products funded the transition; that sale is not My AskAI recurring revenue.','A no-code stack supported rapid iteration and substantial founder-led customer service.'],
 ['Validate a narrower customer-support workflow instead of a general chat-with-data novelty.','Measure acquisition again after launch hype fades; initial attention may not repeat.','Qualifying users and serving longer-term enterprise needs can address churn better than chasing more experimental signups.'],
 ['The current profile’s $20K monthly value differs from the dated introduction’s $25K/month.','The article does not disclose exact company churn; remarks about churn in the teens describe the wider AI category.','The 3% conversion rate has no precise funnel definition.','Gross and net margins are founder-reported with no complete cost or salary accounting supplied.','The approximately $100K inbound project was separate project revenue, not established recurring SaaS revenue.','The $1M ARR figure is a future ambition.'],
 [('Monthly revenue',25000,'USD','money','Monthly at interview',0,'making $25k/mo','Reported; introduction does not explicitly label this MRR'),
  ('Gross margin',{'min':85,'max':90},None,'percent','At interview',5,'85-90% gross','Founder-reported; unaudited'),
  ('Net margin',{'min':50,'max':55},None,'percent','At interview',5,'50-55% net margins','Founder-reported; cost treatment unspecified'),
  ('Initial build duration',2,None,'weeks','MVP',2,'2 weeks in build time','Approximately')],
 {'summary':'A Bubble MVP took about two weeks and roughly $50 in software, excluding labor. It reused learning and distribution from earlier AI products. Both founders later worked roughly full workdays, so no-code does not imply minimal ongoing labor.'})

add('liinks-supercharge-your-link-in-bio',
 'Mobile-first mini-site builder for collecting social, media and business links in one customizable bio page.',
 'Creators and individuals, plus small businesses, agencies and people managing multiple brands or social accounts.',
 'Users want a simple attractive landing page, while advanced users need domains, analytics and multiple profiles at an affordable price.',
 'Tiered software subscriptions; formerly freemium',
 'At interview: Premium $4/month and Pro $10+/month; the launch Premium price was $3/month. The free tier had been removed.',
 [('Direct outreach','used','The founder recreated prospects’ existing pages with better styling or prepared a new custom page, then invited them to switch or try the product.',3),
  ('Product Hunt','used','The launch brought users and feedback after early outreach. Upvotes and daily rank are not treated as evidence of recurring paid acquisition.',3),
  ('Instagram ads','stopped','Initially effective Instagram campaigns became less cost-effective after iOS 14 changes, so the founder moved spending to Google Ads.',5),
  ('Search ads','used','Google Ads replaced Instagram as the paid channel. Monthly advertising spend affects reported margins, but campaign-level CAC and payback are not provided.',5),
  ('Product referrals','used','The Made with Liinks badge on customer pages attracted visitors naturally through public social profiles.',5),
  ('Pricing and packaging','used','A Pro tier and removal of the free tier accompanied more paid users and improved profitability while reducing abuse; effects are founder observations, not controlled results.',5)],
 ['Design and engineering experience plus reusable infrastructure from a prior marketplace project.','Savings covered initial infrastructure and company setup.','Public customer pages provide an embedded way for prospective users to encounter the product.'],
 ['A crowded category can support a focused differentiated product, but distribution and switching experience still matter.','Test paid channels against actual contribution margins as platform economics change.','Model abuse and support costs when considering a free tier for publicly hosted pages.'],
 ['The current profile’s roughly $31K monthly figure differs from the dated body’s roughly $25K.','The 80–90% margin is not accompanied by full salary, tax or cost definitions.','Current ad spend, CAC, retention and channel-attributed sales are absent.','The revenue and approximate plan counts do not form an exact synchronized ledger.','The $30K MRR and $1M ARR figures are future targets.'],
 [('Monthly revenue',25000,'USD','money','Monthly at interview',6,'around $25K/month in revenue','Approximately'),
  ('Paying customers',5300,None,'count','At interview',6,'about 5,300 paying customers','Approximately'),
  ('Reported margin',{'min':80,'max':90},None,'percent','Varies by monthly ad spend',6,'margins ranging between 80-90%','Accounting basis unspecified'),
  ('Trailing revenue',250000,'USD','money','Prior twelve months',6,'roughly 250K in revenue over the last 12 months','Approximately')],
 {'summary':'An MVP took roughly two weeks by reusing knowledge, code and UX from a previous six-month project. React, Node and MongoDB ran on a VPS with S3. The $50/month infrastructure and $500 setup costs exclude the reused work and founder labor.'})

add('tailscan',
 'Browser extension for visually inspecting and changing Tailwind CSS styling directly on a live webpage.',
 'Front-end developers, with later usability work extending the audience to designers and product managers.',
 'Changing and evaluating page styles through ordinary coding workflows can be slower than direct visual editing in the browser.',
 'Developer-tool subscriptions plus one-time licenses',
 'At interview: $15/month, $79/year or $249 one-time. The original $39 annual plan was raised. The founder was still questioning whether subscriptions best fit the product.',
 [('Build in public','used','A demonstration video on X generated interest; an email signup captured about 150 interested people before launch. Posts and weekly emails maintained attention.',1),
  ('Product Hunt','used','The Product Hunt and X launch sold 40 annual subscriptions in the first week; an extended Black Friday offer sold another 44.',3),
  ('SEO','used','Tailwind how-to guides and free educational content reportedly ranked well and brought sustained search traffic.',4),
  ('Community','used','Participation in developer communities on Reddit and X helped reach a specialist audience.',4),
  ('Newsletter sponsorships','used','Paid newsletter sponsorships aimed at technical audiences produced encouraging but varying results. The founder recommends testing a few issues; no cost or payback figure is supplied.',4)],
 ['Computer-science background and about eight years of consulting and development experience.','A personally built internal tool supplied the starting point.','A preceding ten-month project failed to gain traction and informed the shorter validation cycle.'],
 ['A short demo can test a clear developer workflow before months of building.','Separate one-time license proceeds from subscription run rate.','Low-frequency tools may need pricing experiments even after attracting customers.'],
 ['The $23K one-time amount is cumulative proceeds, not recurring annual revenue.','The stated 95% profit margin has no labor or accounting definition.','Newsletter profitability, CAC, renewal rate and churn are not disclosed.','The short initial build reused prior skills and a personal tool; commercial launch and bug fixing continued afterward.'],
 [('Annual subscription revenue run rate',30000,'USD','money','Annual at first-year snapshot',4,'$30k annually from subscriptions','Approximately'),
  ('One-time license revenue',23000,'USD','money','Cumulative first-year snapshot',4,'$23k in one-off revenue','Approximately; not recurring'),
  ('Subscribed customers',360,None,'count','Within first year after launch',4,'360 subscribed customers','Reported'),
  ('One-time licenses sold',100,None,'count','Within first year after launch',4,'100 one-time licenses sold','Reported')],
 {'summary':'An experienced developer rebuilt a personal tool as a minimal Vue browser extension, then added Stripe payment and license handling. A one-week prototype challenge preceded a further launch period and subsequent fixes.'})

add('waypoint-budget',
 'Simple personal-budgeting app for tracking spending, savings and financial goals.',
 'Canadian and American consumers who find other budgeting tools complicated, costly or poorly suited to their banks.',
 'People need an approachable overview of their finances without the work and complexity that can discourage regular budgeting.',
 'Consumer budgeting-software subscription',
 'The article reports paid users and free trials but does not give current plan prices.',
 [('SEO','used','Long-tail Canadian finance content grew from an initial month with no conversions into regular trial signups. The founder later reports more than 60 articles; writing effort is not cost-free acquisition.',3),
  ('Reddit','used','Helpful participation in Canadian personal-finance communities, including r/fican, brought signups and product feedback. Contribution from one supporter is not recurring subscription revenue.',4),
  ('Word of mouth','used','Fast personal support and responsiveness reportedly drove referrals, especially locally; satisfied customers were also asked for reviews.',5),
  ('Search ads','used_unprofitable','The founder says early Google Ads burned cash with little to show for it and recommends delaying ads. Amounts, conversion counts and loss are not quantified.',3),
  ('Instagram ads','used_unprofitable','Early Instagram advertising is likewise described as wasted cash; no isolated campaign results or current status are supplied.',4),
  ('AI referrals','used','The founder says search-oriented content was also recommended by AI assistants, but the article gives no independently measured referral or paid-customer count.',3)],
 ['A full-stack developer built for a personally experienced budgeting problem.','The co-builder supplied design and marketing judgment, and the founder had exposure to SEO/content teams in a day job.','Starting with a specific Canadian audience helped frame product and distribution decisions.'],
 ['Use this low-revenue case to study early paid demand rather than assume that a popular finance niche guarantees scale.','Record paid acquisition losses and customer feedback before increasing ad spend.','Separate paying users from the broader user base, and price customer service and content time.'],
 ['The build section is explicitly editorial conjecture using likely languages and duration; the exact stack, build time and cash cost are not established.','No profit margin, CAC, churn, ad spend or cohort data are given.','The claimed SEO effect of reviews and limitations of Canadian banking integrations are founder explanations, not independently verified technical facts.','The supporter’s thousand-dollar contribution is not established recurring app revenue.','The $700/month amount is self-reported revenue; a complete recurring-revenue ledger is absent.'],
 [('Monthly revenue',700,'USD','money','Monthly at interview',0,'bringing in $700/month','Dollar currency unspecified; founder based in Canada'),
  ('Total customers or registered users',900,None,'count','At interview',5,'around 900 customers','Approximately; includes unpaid users'),
  ('Paid users',105,None,'count','At interview',5,'a 105 paid','Reported')],
 {'summary':'The founder built a simple personal-finance interface, shared it with friends and iterated through public feedback. The saved editorial section speculates about languages and development duration; those details are deliberately not treated as facts.'})
# Canadian founder uses an unspecified dollar sign: do not silently normalize to USD.
RECORDS[-1]['reported_metrics'][0]['currency']='unspecified_dollar'
RECORDS[-1]['reported_metrics'][0]['currency_basis']='Source uses $, but does not establish USD versus CAD.'

# Preserve source currency ambiguity rather than silently normalize dollar signs.
for record in RECORDS:
    for metric in record['reported_metrics']:
        if metric['currency']=='USD':
            metric['currency']='unspecified_dollar'
            metric['currency_basis']='Source reports a dollar amount; USD versus another dollar currency was not explicitly established.'
        metric['source_published_at']=record['source_published_at']
for record in RECORDS:
    if record['id']=='story-dashp':
        record['reported_metrics'][0]['currency']='unspecified'
        record['reported_metrics'][0]['currency_basis']='The source says 100k ARR without a currency symbol in this statement.'

def write():
    output={'schema_version':1,'reviewed_at':datetime.now(timezone.utc).isoformat(),'review_method':'Full saved-source reading; source claims remain unaudited. Distinct overlay file, no changes to collectors or existing reviews.','records':RECORDS}
    target=ROOT/'additional-article-case-analysis.json'
    temporary=target.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(output,ensure_ascii=False,indent=2))
    temporary.replace(target)
    print(json.dumps({'reviews':len(RECORDS),'file':str(target)}))

if __name__=='__main__':write()
