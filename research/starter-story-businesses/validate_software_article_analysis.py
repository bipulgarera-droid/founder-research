#!/usr/bin/env python3
"""Offline source integrity and coverage checks for the bounded software review."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent


def walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def main():
    path = ROOT / "software-article-analysis.json"
    payload = json.loads(path.read_text())
    selected = json.loads((ROOT / "software-article-selection.json").read_text())["slugs"]
    excluded = set()
    for name in ["article-case-analysis.json", "additional-article-case-analysis.json"]:
        excluded.update(r["source_url"] for r in json.loads((ROOT / name).read_text())["records"])
    records = payload["records"]
    issues = []
    source_words = 0
    locations = 0
    quotations = 0
    required = {"source_published_at", "content_sha256", "description", "customer", "problem", "business_model",
                "pricing_at_source_date", "reported_metrics", "acquisition", "build", "advantages", "replication_notes", "evidence_gaps"}
    for row in records:
        try:
            assert required <= set(row), "missing schema fields"
            slug = row["id"].removeprefix("story-")
            source = json.loads((ROOT / "case-records" / (slug + ".json")).read_text())
            assert row["source_url"] == source["source_url"] and row["source_url"] not in excluded, "source URL or exclusion mismatch"
            assert row["content_sha256"] == source["content_sha256"] == hashlib.sha256((ROOT / source["raw_text_path"]).read_bytes()).hexdigest(), "source hash mismatch"
            assert row["source_published_at"] == source["published_at"], "date mismatch"
            assert row["source_word_count"] == source["word_count"], "word count mismatch"
            assert row["review_status"] == "assistant_read_full_source", "review status mismatch"
            source_words += source["word_count"]
            quoted_words = 0
            for obj in walk(row):
                if "evidence_location" in obj:
                    locations += 1
                    loc = obj["evidence_location"]
                    section = source["sections"][loc["section_index"]]
                    assert obj["section"] == section["heading"] and obj["source_url"] == section["source_url"], "section URL mismatch"
                    assert 0 <= loc["char_start"] < loc["char_end"] <= len(section["text"]), "invalid source span"
                    support = section["text"][loc["char_start"]:loc["char_end"]]
                    assert hashlib.sha256(support.encode()).hexdigest() == loc["support_sha256"], "support hash mismatch"
                if obj.get("excerpt"):
                    quotations += 1
                    quote = obj["excerpt"]
                    quoted_words += len(quote.split())
                    matching = [s for s in source["sections"] if s["source_url"] == obj["source_url"] and s["heading"] == obj["section"]]
                    assert any(quote in s["text"] for s in matching), "excerpt not exact"
            assert quoted_words <= 25, "source quote budget exceeded"
        except (AssertionError, KeyError, IndexError, TypeError) as exc:
            issues.append({"id": row.get("id"), "issue": str(exc)})
    actual = [r["id"].removeprefix("story-") for r in records]
    if len(set(actual)) != len(actual) or set(actual) != set(selected):
        issues.append({"issue": "selection coverage or uniqueness mismatch"})
    result = {"validated_at": datetime.now(timezone.utc).isoformat(), "selected_sources": len(selected),
              "reviewed_sources": len(records), "all_selected_sources_reviewed": set(actual) == set(selected),
              "full_source_words_read": source_words, "source_hashes_checked": len(records),
              "exact_source_locations_checked": locations, "exact_quotations_checked": quotations,
              "excludes_previously_reviewed_urls": not any(r["source_url"] in excluded for r in records),
              "issues": issues, "valid": not issues,
              "analysis_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "verification": "Offline archive, source-location, schema and quotation checks. The assistant interpreted the complete sources; commercial claims are not independently audited.",
              "network_calls": 0, "paid_api_calls": 0}
    temp = ROOT / "software-article-analysis-validation.json.tmp"
    temp.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    temp.replace(ROOT / "software-article-analysis-validation.json")
    print(json.dumps(result, ensure_ascii=False))
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
