#!/usr/bin/env python3
"""Check source hashes, exact excerpts, names, scope and available-file coverage."""
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent


def validate():
    path = ROOT / "short-source-analysis-completion.json"
    payload = json.loads(path.read_text()) if path.exists() else {"records": []}
    records = payload["records"]
    allowed = {x["id"] for x in json.loads((ROOT / "raw/youtube-shorts.json").read_text())["entries"][325:385]}
    available = {}
    for f in (ROOT / "transcripts").glob("*.json"):
        source = json.loads(f.read_text())
        if source.get("format") == "short" and source["video_id"] in allowed:
            available[source["video_id"]] = source
    issues = []
    checked_quotes = 0
    checked_words = 0
    reviewed = set()
    for row in records:
        vid = row["video_id"]
        try:
            assert vid in allowed, "outside completion Shorts slice"
            assert vid not in reviewed, "duplicate video"
            reviewed.add(vid)
            source = available[vid]
            text = source["text"]
            assert " ".join(s["text"] for s in source["segments"]) == text, "segments/text mismatch"
            assert hashlib.sha256(text.encode()).hexdigest() == row["transcript_sha256"] == source["sha256"], "hash mismatch"
            assert row["source_type"] == "short", "source type"
            assert row["source_url"] == source["video_url"], "source URL"
            assert row["transcript_word_count"] == len(text.split()), "word count"
            assert row["review_status"] == "assistant_read_complete_short_transcript", "review status"
            assert isinstance(row["takeaway"], str) and row["takeaway"].strip(), "missing takeaway"
            assert isinstance(row["limitations"], list) and row["limitations"] and all(isinstance(x, str) for x in row["limitations"]), "invalid limitations"
            checked_words += len(text.split())
            for field in ["business_name", "founder"]:
                assert row.get(field) is None or isinstance(row[field], str), "invalid name type"
                if row.get(field):
                    loc = row["explicit_name_locations"][field]
                    assert text[loc["char_start"]:loc["char_end"]].casefold() == row[field].casefold(), "name absent from text"
            ev = row.get("evidence")
            if ev:
                checked_quotes += 1
                assert len(ev["excerpt"].split()) <= 20, "quote budget"
                assert text[ev["char_start"]:ev["char_end"]] == ev["excerpt"], "quote differs"
                seg = source["segments"][ev["segment_start"]]
                assert ev["start"] == seg["start"], "timestamp differs"
                assert ev["source_url"] == "https://www.youtube.com/watch?v=" + vid + "&t=" + str(math.floor(ev["start"])) + "s", "timestamp URL differs"
                joined = " ".join(s["text"] for s in source["segments"][ev["segment_start"]:ev["segment_end"] + 1])
                assert ev["excerpt"] in joined, "quote outside timestamped segments"
        except (AssertionError, KeyError, IndexError, TypeError) as exc:
            issues.append({"video_id": vid, "issue": str(exc)})
    result = {"validated_at": datetime.now(timezone.utc).isoformat(),
              "catalogue_slice_start_inclusive": 325, "catalogue_slice_end_exclusive": 385,
              "expected_short_sources": len(allowed), "complete_scoped_coverage": reviewed == allowed,
              "uncaptured_scope_ids": sorted(allowed - set(available)),
              "available_short_transcripts": len(available), "reviewed_short_sources": len(records),
              "all_available_shorts_reviewed": set(available) <= reviewed,
              "pending_available_short_ids": sorted(set(available) - reviewed),
              "full_short_transcript_words_read": checked_words, "exact_excerpts_checked": checked_quotes,
              "hashes_checked": len(records), "issues": issues, "valid": not issues,
              "scope_note": "Only saved Shorts are eligible; no invented coverage of unavailable or uncaptured clips. Integrity checks are not independent verification of founder claims.",
              "paid_api_calls": 0, "external_provider_calls": 0}
    tmp = (ROOT / "short-source-analysis-completion-validation.json.tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    tmp.replace(ROOT / "short-source-analysis-completion-validation.json")
    print(json.dumps({k: v for k, v in result.items() if k != "pending_available_short_ids"} | {
        "pending_available_short_count": len(result["pending_available_short_ids"])}, ensure_ascii=False))
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    validate()
