"""Record the limited meaning of five fully read, very short source updates."""
import json
from pathlib import Path

R = Path(__file__).parent
DATA = [
    ("rankings-io-cf249914-2a79-4c7f-b881-6dca0b8f41a9", "SEO agency; this short source reports only a growth update.",
     "Founder forecasts 35–40 million revenue by the end of 2025. This is a forecast, not an achieved annual result.",
     "The short body does not supply a customer problem, acquisition tactics, margins or a measured forecast outcome."),
    ("cartfox-io", "SMS software business; this short update discusses expected profit and planned AI calls.",
     "Founder expects €100,000 profit 'this year' and predicts that adding AI calls will multiply profitability. Neither is a confirmed outcome; the body does not state the calendar year.",
     "The title's dollar phrasing differs from the body's euro forecast. The short text gives no ad economics, retention or cost assumptions."),
    ("conversion-perk-b3ddeff5-5a38-4bc1-9bb7-10262d168de2", "Digital agency reporting team growth and software-vendor partnership credentials.",
     "The founder reports continued growth and new SEMrush/Klaviyo partner status; the body provides no new revenue measurement.",
     "Partner credentials are not proof of customers acquired through partnerships. The $55K title and $70K profile belong to different unspecified measurement contexts."),
    ("joker-mag-8235e7ee-870c-4b9f-9628-b10178e58d74", "Sports publication and newsletter focused on underdog stories.",
     "Founder reports over 55,000 monthly pageviews, over 21,000 newsletter subscribers and a forthcoming book.",
     "Traffic and newsletter signups do not establish paid subscribers or revenue. No acquisition method or book sales outcome is supplied."),
    ("restworld-ea52979b-6130-45ee-8e2e-588236d38bac", "Restaurant software business serving Italy's hospitality sector; this source is only a brief growth update.",
     "Founder reports revenue tripling since the previous update, a community above 150,000 people and work with more than 800 rolling customers.",
     "The short body does not define the revenue comparison period or rolling-customer metric, and provides no acquisition economics.")
]
path = R / "article-case-analysis.json"
payload = json.loads(path.read_text())
by_id = {r["id"]: r for r in payload["records"]}
for slug, description, observation, gap in DATA:
    source = json.loads((R / "case-records" / (slug + ".json")).read_text())
    assert source.get("brief_update") and source["authenticated_body_audit"]["public_answer_matches_visible_authenticated_text"]
    row = {k: source.get(k) for k in ["id", "business_name", "business_domain", "source_url"]}
    row.update({"source_published_at": source.get("published_at"), "description": description,
                "business_model": None, "customer": None, "pricing_at_source_date": None, "acquisition": [],
                "growth_observation": observation, "evidence_gaps": [gap, "A complete source update is not a complete founder interview or business assessment."],
                "replication_notes": "Analyst interpretation: use the original interview and other dated sources to investigate acquisition; this brief update alone is insufficient.",
                "review_status": "assistant_read_complete_brief_update", "quote_word_budget": 25,
                "display_instruction": "Label as a brief update. Preserve forecast and period qualifiers; use this paraphrase instead of generic source quotations."})
    by_id[row["id"]] = row
payload["records"] = list(by_id.values())
temp = path.with_suffix(".json.tmp")
temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
temp.replace(path)
print(json.dumps({"reviewed_written_sources": len(payload["records"]), "reviewed_brief_updates": 5}))
