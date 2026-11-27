"""Append three manually source-read software cases, without paid calls."""
import json
from pathlib import Path

R = Path(__file__).parent
DATA = [
    {
        "slug": "letterloop",
        "description": "Private group newsletters that collect answers to shared questions and email updates to friends, families or coworkers.",
        "business_model": "Paid software subscription",
        "customer": "Groups seeking recurring personal connection, including distributed teams",
        "pricing_at_source_date": "Subscription price not stated in the collected article.",
        "acquisition": [
            {"channel": "Product-led referrals", "status": "used", "tactic": "Group members and repeat administrators create newsletters for additional social circles.", "excerpt": "Letterloop also has intrinsic viral mechanics.", "section": "Since launch, what has worked to attract and retain customers?"},
            {"channel": "Paid advertising", "status": "not_used", "tactic": "Founder explicitly reports no paid marketing at the interview date.", "excerpt": "We don’t currently do any paid marketing spending.", "section": "Since launch, what has worked to attract and retain customers?"},
            {"channel": "Organic social and Product Hunt", "status": "used", "tactic": "Personal social accounts and Product Hunt each brought hundreds of reported signups, without paid-conversion attribution.", "excerpt": None, "section": "Describe the process of launching the business."}
        ],
        "growth_observation": "Founder reports low-single-digit monthly subscriber churn, 80% gross margin and 60% profit margin; revenue is not disclosed here.",
        "evidence_gaps": ["No ad-test economics or channel-level paid conversion.", "Reported margins are unaudited; founder compensation treatment is unspecified.", "The $500 incorporation fee plus software services excludes the three founders’ own development effort."],
        "replication_notes": "Analyst interpretation: validate sustained group participation and paid conversion before building automation. The reported growth mechanism depends on group use and repeat organizers."
    },
    {
        "slug": "pdfliner",
        "description": "Browser software for filling, signing, storing and sharing PDF documents, including a searchable catalog of tax and professional forms.",
        "business_model": "Subscription software with a five-day trial",
        "customer": "US and Canadian taxpayers and document-heavy professions",
        "pricing_at_source_date": "Reports ARPU of $11.42 without an explicit measurement period; plan prices are not provided.",
        "acquisition": [
            {"channel": "SEO", "status": "used", "tactic": "Targets specific forms and features; builds links through outreach, articles, reviews and directories.", "excerpt": None, "section": "Since launch, what has worked to attract and retain customers?"},
            {"channel": "Paid social and search ads", "status": "used", "tactic": "Uses Facebook, Instagram and Google ads; reports $100 acquisition cost through paid channels.", "excerpt": "CAC through paid channels = $100", "section": "How are you doing today and what does the future look like?"},
            {"channel": "Email marketing", "status": "used", "tactic": "Uses onboarding and promotional emails; reports an 80,000-subscriber list.", "excerpt": None, "section": "Since launch, what has worked to attract and retain customers?"},
            {"channel": "Affiliates", "status": "used", "tactic": "Describes a new affiliate-program test; results are not supplied.", "excerpt": None, "section": "Since launch, what has worked to attract and retain customers?"}
        ],
        "growth_observation": "The dated interview reports over $40K MRR, while several annual targets and user counts elsewhere in the article are inconsistent or describe forecasts.",
        "evidence_gaps": ["No paid-cohort retention, gross margin or payback period.", "ARPU period and acquisition-cost attribution window are unspecified.", "Signups and email subscribers are not paying-customer counts."],
        "replication_notes": "Analyst interpretation: a narrow document workflow and relevant form-search demand are clearer starting tests than a broad PDF clone; the cited ad cost alone cannot establish profitability."
    },
    {
        "slug": "we-built-a-40k-month-ai-face-recognition-software-from-india",
        "description": "Face-recognition attendance software for contractual and distributed workforces, including mobile sites and offline attendance capture.",
        "business_model": "Enterprise software priced per user",
        "customer": "Organizations managing contractual and remotely deployed staff",
        "pricing_at_source_date": "Per-user pricing is stated; exact price is not supplied.",
        "acquisition": [
            {"channel": "Founder network and cold calling", "status": "used", "tactic": "Founder used existing contacts and cold calls to win early customers matching the intended customer profile.", "excerpt": None, "section": "Describe the process of launching the business."},
            {"channel": "Search ads", "status": "used", "tactic": "Broad attendance-system keywords generated inquiries, followed by qualification calls and demonstrations.", "excerpt": "Google Ads worked quite well for us and generated good inquiries.", "section": "Since launch, what has worked to attract and retain customers?"},
            {"channel": "Email nurturing", "status": "used", "tactic": "Educational drip emails nurture ad and LinkedIn leads.", "excerpt": None, "section": "Since launch, what has worked to attract and retain customers?"},
            {"channel": "Reseller partnerships", "status": "unclear", "tactic": "An explored reseller route did not take off; the founder describes a product-education and objection-handling gap.", "excerpt": None, "section": "Since launch, what has worked to attract and retain customers?"}
        ],
        "growth_observation": "The 2021 interview reports $40K MRR, a 20-person team and roughly $2 revenue per $1 ad spend; the revenue period is unspecified.",
        "evidence_gaps": ["Revenue-to-ad-spend is not profit or customer lifetime contribution.", "Sales labor, implementation cost, gross margin and ad-cohort retention are not supplied.", "Biometric-data handling requirements are not assessed in the case."],
        "replication_notes": "Analyst interpretation: investigate operational workflow and sales/support requirements alongside acquisition. The case describes customer-site iteration and qualification, beyond merely buying ads."
    }
]

path = R / "article-case-analysis.json"
payload = json.loads(path.read_text())
by_id = {r["id"]: r for r in payload["records"]}
for data in DATA:
    slug = data.pop("slug")
    source = json.loads((R / "case-records" / (slug + ".json")).read_text())
    row = {k: source.get(k) for k in ["id", "business_name", "business_domain", "source_url"]}
    row.update(data)
    row["source_published_at"] = source.get("published_at")
    row["review_status"] = "assistant_read_complete_main_article"
    row["quote_word_budget"] = 25
    row["display_instruction"] = "Use reviewed excerpts instead of all generic source quotations."
    for item in row["acquisition"]:
        section = next(s for s in source["sections"] if s["heading"] == item["section"])
        item["source_url"] = section["source_url"]
        if item.get("excerpt"):
            assert item["excerpt"] in section["text"]
    assert sum(len((x.get("excerpt") or "").split()) for x in row["acquisition"]) <= 25
    by_id[row["id"]] = row
payload["records"] = list(by_id.values())
temp = path.with_suffix(".json.tmp")
temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
temp.replace(path)
print(json.dumps({"reviewed_written_sources": len(payload["records"]), "new_reviews": 3}))
