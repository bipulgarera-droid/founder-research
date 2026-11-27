"""Preserve three separately reviewed acquisition snapshots for one business."""
import json
from pathlib import Path

R = Path(__file__).parent
DATA = [
    {
        "slug": "we-created-a-420k-year-seo-tool-with-fun-game-mechanics",
        "acquisition": [
            {"channel": "Outreach and sponsored newsletters", "status": "used", "tactic": "A free beta recruited 4,000 users and converted 30 initial customers; founder highlights network outreach and a small sponsored newsletter.", "excerpt": "In other words, more or less a CAC of $1300.", "section": "Since launch, what has worked to attract and retain customers?"},
            {"channel": "Paid advertising", "status": "used", "tactic": "Early marketing included under $1,000 monthly ad spend; the stated beta acquisition-cost calculation also includes labor, not only ads.", "excerpt": None, "section": "Since launch, what has worked to attract and retain customers?"}
        ],
        "growth_observation": "The 2021 source reports $40K MRR and later aggregate CAC around $500 versus stated $2,000 LTV; cash-flow-positive targets were missed.",
        "evidence_gaps": ["No channel-specific profitable ad cohort is established.", "LTV method and gross-margin treatment are unspecified.", "No VC funding does not mean self-funded: the account includes angel/founder capital and a roughly $500K public-fund loan."],
        "replication_notes": "Analyst interpretation: distinguish free beta signup cost from paying-customer CAC and include labor and capital requirements. Read the later updates before using this historical acquisition snapshot."
    },
    {
        "slug": "morningscore",
        "acquisition": [
            {"channel": "Paid social and search ads", "status": "stopped", "tactic": "In the 2022 period, Facebook/Google spending increased with little added customer output. Founder stopped the ad program after CAC approached LTV.", "excerpt": "We solved this challenge by simply stopping everything", "section": "We realized that ads were never our passion or best strategy."},
            {"channel": "SEO", "status": "used", "tactic": "Returned focus to organic search after cutting the ad program and reducing the team.", "excerpt": None, "section": "We realized that ads were never our passion or best strategy."}
        ],
        "growth_observation": "Reports 34% ARR growth to $575K for 2022, below the roughly 100% target, and team reduction from 13 to 9.",
        "evidence_gaps": ["Reported $10K monthly ad budget required nearly another $10K for setup, optimization and content.", "Cash-flow-positive status was a future goal at this source date, not an achieved outcome.", "These historical failed scaling economics do not establish current ad performance."],
        "replication_notes": "Analyst interpretation: include ad production and management costs, and measure marginal acquisition as spending rises. Revenue growth can coexist with failed ads and external cash needs."
    },
    {
        "slug": "morningscore-8f71c8db-15c7-41da-8cf2-2126b446dd8a",
        "acquisition": [
            {"channel": "SEO", "status": "used", "tactic": "Updated aging pages and built partnership links. Reported SEO share of new customers fell from about 40% to 25%, recovering to roughly 30% by year end.", "excerpt": "Our CAC (customer acquisition cost) halved.", "section": "Tell us about what you’ve been up to. Has the business been growing?"},
            {"channel": "Partnerships", "status": "used", "tactic": "Launched a Fiverr-linked service using an existing executive relationship; reported ten orders at the early update, not established scaled revenue.", "excerpt": None, "section": "Tell us about what you’ve been up to. Has the business been growing?"},
            {"channel": "Paid social", "status": "stopped", "tactic": "The update describes moving away from the previous Facebook ad push toward organic activity; it does not establish that every possible paid channel was unused.", "excerpt": None, "section": "What have been your biggest challenges in the last year?"}
        ],
        "growth_observation": "For 2023, reports $720K ARR, roughly 950 subscribers, cash-positive year end, LTV:CAC 5.3 and 5.6-month CAC payback with a sub-$2K monthly marketing budget.",
        "evidence_gaps": ["CAC/payback accounting and margin treatment are not independently verified.", "Lower marketing budget does not quantify all internal labor costs.", "The partnership relied on an existing relationship and had only early order evidence."],
        "replication_notes": "Analyst interpretation: maintain existing search assets and separate acquisition efficiency from headline growth. This later update materially changes the interpretation of the 2021 snapshot."
    }
]

path = R / "article-case-analysis.json"
payload = json.loads(path.read_text())
by_id = {r["id"]: r for r in payload["records"]}
related = ["https://www.starterstory.com/stories/" + x["slug"] for x in DATA]
for data in DATA:
    slug = data.pop("slug")
    source = json.loads((R / "case-records" / (slug + ".json")).read_text())
    row = {k: source.get(k) for k in ["id", "business_name", "business_domain", "source_url"]}
    row.update({"description": "Subscription SEO software that turns website improvement tasks into game-like missions.",
                "business_model": "Subscription SaaS", "customer": "Businesses improving their search visibility", "pricing_at_source_date": "Exact subscription prices are not stated in this source.",
                "source_published_at": source.get("published_at"), "related_reviewed_sources": [u for u in related if u != source["source_url"]]})
    row.update(data)
    row["review_status"] = "assistant_read_complete_main_article"
    row["quote_word_budget"] = 25
    row["display_instruction"] = "Preserve this source date; use reviewed excerpts instead of generic quotations. Do not merge historical channel statuses into a current claim."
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
