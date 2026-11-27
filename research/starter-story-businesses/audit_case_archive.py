#!/usr/bin/env python3
"""Offline integrity audit; does not verify founders' commercial claims."""
import collections
import hashlib
import json
from pathlib import Path

import collect_cases as C


def norm(text):
    return " ".join(text.split())


def main():
    records = [json.loads(p.read_text()) for p in sorted(C.RECORDS.glob("*.json"))]
    collected = [r for r in records if r["collection_status"] == "collected"]
    compact = json.loads((C.ROOT / "dashboard-records.json").read_text())["records"]
    inventory = set(json.loads((C.ROOT / "case-study-url-inventory.json").read_text())["story_urls"])
    reviews = json.loads((C.ROOT / "article-case-analysis.json").read_text())["records"]
    failures = []
    check_counts = collections.Counter()
    lookup = {r["source_url"]: r for r in collected}

    def check(test, kind, identifier):
        check_counts[kind] += 1
        if not test:
            failures.append({"check": kind, "source": identifier})

    check(len({r["id"] for r in records}) == len(records), "unique_record_ids", "archive")
    check(len({r["source_url"] for r in records}) == len(records), "unique_source_urls", "archive")
    check({r["source_url"] for r in compact} == set(lookup), "compact_matches_collected", "archive")
    for r in collected:
        url = r["source_url"]
        text_path = C.ROOT / r["raw_text_path"]
        check(text_path.is_file(), "archived_text_exists", url)
        if not text_path.is_file():
            continue
        text = text_path.read_text()
        check(hashlib.sha256(text.encode()).hexdigest() == r["content_sha256"], "content_hash_matches", url)
        check(len(text.split()) == r["word_count"], "word_count_matches", url)
        check(text == "\n\n".join(s["heading"] + "\n" + s["text"] for s in r["sections"]), "sections_match_archive", url)
        sanitized = C.business_link(r.get("business_url_raw") or r.get("business_url"))
        check(r.get("business_domain") == sanitized["business_domain"] and r.get("business_url") == sanitized["business_url"], "business_link_sanitized", url)
        for mention in r.get("channel_mentions", []):
            sections = [s for s in r["sections"] if s["heading"] == mention["section"]]
            check(any(s["text"][mention["match_start"]:mention["match_end"]] == mention["matched_text"] for s in sections), "channel_offset_matches", url)
            check(mention["classification"] == "mention_only", "channel_is_mention_only", url)
    for row in compact:
        url = row["source_url"]
        text = "\n\n".join(s["text"] for s in lookup[url]["sections"])
        quotes = [row.get("product_description_excerpt") or "", (row.get("acquisition_excerpt") or {}).get("text", "")]
        check(sum(len(q.split()) for q in quotes) <= 24, "compact_quote_budget", url)
        check(all(norm(q) in norm(text) for q in quotes if q), "compact_quote_source_bound", url)
        check("sections" not in row and "article_revenue_mentions" not in row and all("excerpt" not in m for m in row.get("channel_mentions", [])), "compact_excludes_full_text", url)
    for review in reviews:
        url = review["source_url"]
        source = lookup.get(url)
        check(source is not None, "review_source_collected", url)
        if source is None:
            continue
        quotes = [m.get("excerpt") or "" for m in review["acquisition"]]
        check(sum(len(q.split()) for q in quotes) <= 25, "review_quote_budget", url)
        for mention in review["acquisition"]:
            if mention.get("excerpt"):
                check(any(norm(mention["excerpt"]) in norm(s["text"]) for s in source["sections"] if s["heading"] == mention["section"]), "review_quote_source_bound", url)

    attempted = {r["source_url"] for r in records}
    result = {"audited_at": C.now(), "method": "Offline file, hash, source-location and export checks; no independent verification of commercial claims or completeness against the member directory.",
              "inventory_urls": len(inventory), "attempted_inventory_urls": len(inventory & attempted),
              "remaining_inventory_urls": sorted(inventory - attempted),
              "complete_public_story_inventory_attempted": inventory <= attempted,
              "statuses": dict(collections.Counter(r["collection_status"] for r in records)),
              "collected_sources": len(collected), "compact_rows": len(compact), "assistant_reviewed_written_sources": len(reviews),
              "checks": dict(check_counts), "failures": failures, "integrity_checks_passed": not failures, "api_spend_inr": 0}
    C.atomic_json(C.ROOT / "audit-written-research.json", result)
    print(json.dumps({**{k: v for k, v in result.items() if k not in ["remaining_inventory_urls", "failures"]},
                      "remaining_inventory_urls_count": len(result["remaining_inventory_urls"]),
                      "failure_count": len(failures), "first_failures": failures[:10]}, ensure_ascii=False))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
