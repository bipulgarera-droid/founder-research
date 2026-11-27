#!/usr/bin/env python3
"""Bind manually read software-case findings to the saved dated article."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent


def reference(source, section_index, support=None):
    section = source["sections"][section_index]
    text = section["text"]
    start = text.find(support) if support else 0
    assert start >= 0, (source["id"], section_index, support)
    end = start + len(support) if support else len(text)
    return {"section": section["heading"], "source_url": section["source_url"],
            "evidence_location": {"section_index": section_index, "char_start": start, "char_end": end,
                                  "support_sha256": hashlib.sha256(text[start:end].encode()).hexdigest()}}


def save(drafts):
    path = ROOT / "software-article-analysis.json"
    payload = json.loads(path.read_text()) if path.exists() else {
        "schema_version": 1, "scope": "Fifteen additional full software/SaaS articles, selected for acquisition, pricing, retention and build evidence; not a representative success sample.",
        "review_method": "Assistant read every saved main-article section. Source claims are historical and not independently audited. No network or paid model calls.", "records": []}
    excluded = set()
    for name in ["article-case-analysis.json", "additional-article-case-analysis.json"]:
        excluded.update(r["source_url"] for r in json.loads((ROOT / name).read_text())["records"])
    existing = {r["id"]: r for r in payload["records"]}
    for draft in drafts:
        data = dict(draft)
        slug = data.pop("slug")
        source = json.loads((ROOT / "case-records" / (slug + ".json")).read_text())
        assert source["collection_status"] == "collected" and source["source_url"] not in excluded
        assert hashlib.sha256((ROOT / source["raw_text_path"]).read_bytes()).hexdigest() == source["content_sha256"]
        row = {k: source.get(k) for k in ["id", "business_name", "business_domain", "source_url", "content_sha256"]}
        row.update({"source_published_at": source.get("published_at"), "source_word_count": source["word_count"],
                    "review_status": "assistant_read_full_source", "reviewed_at": datetime.now(timezone.utc).isoformat()})
        intro_index = data.pop("description_section", 0)
        row["description_source"] = reference(source, intro_index)
        for item in data.get("acquisition", []):
            idx = item.pop("section_index")
            support = item.pop("support", None)
            item.update(reference(source, idx, support))
            extra = item.pop("additional_section_indices", [])
            if extra:
                item["additional_sources"] = [reference(source, x) for x in extra]
            if item.get("excerpt"):
                assert item["excerpt"] in source["sections"][idx]["text"]
            else:
                item["excerpt"] = None
        for item in data.get("reported_metrics", []):
            idx = item.pop("section_index")
            support = item.pop("support")
            item.update(reference(source, idx, support))
            item.setdefault("as_of", "At dated source; exact measurement date not independently established")
            item.setdefault("qualifier", "Self-reported, not independently verified")
            item.setdefault("excerpt", None)
            item.setdefault("currency_basis", "Source displays dollars; USD convention, not independently currency-verified" if item.get("currency") == "USD" else None)
            item["source_published_at"] = source.get("published_at")
        if data.get("build"):
            idx = data["build"].pop("section_index")
            data["build"].update(reference(source, idx))
            extra = data["build"].pop("additional_section_indices", [])
            if extra:
                data["build"]["additional_sources"] = [reference(source, x) for x in extra]
        row.update(data)
        quotes = [x.get("excerpt") or "" for x in row["acquisition"] + row["reported_metrics"]]
        assert sum(len(x.split()) for x in quotes) <= 25
        row["quote_word_budget"] = 25
        row["display_instruction"] = "Use reviewed paraphrases and excerpts instead of generic quotations; preserve this source date and qualifications."
        existing[row["id"]] = row
    payload["records"] = list(existing.values())
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    tmp.replace(path)
    print(json.dumps({"reviewed_software_sources": len(payload["records"])}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("draft_file")
    save(json.loads(Path(parser.parse_args().draft_file).read_text()))
