#!/usr/bin/env python3
"""Save manually read Shorts findings and bind them to the exact local transcript."""
import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent


def timestamped_excerpt(source, excerpt):
    if not excerpt:
        return None
    assert len(excerpt.split()) <= 20
    text = source["text"]
    start = text.find(excerpt)
    assert start >= 0, (source["video_id"], "excerpt not exact")
    end = start + len(excerpt)
    pos = 0
    matched = []
    for index, segment in enumerate(source["segments"]):
        segment_end = pos + len(segment["text"])
        if pos < end and segment_end > start:
            matched.append((index, segment))
        pos = segment_end + 1
    assert matched
    seconds = matched[0][1]["start"]
    return {"excerpt": excerpt, "start": seconds,
            "end": matched[-1][1]["start"] + matched[-1][1]["duration"],
            "segment_start": matched[0][0], "segment_end": matched[-1][0],
            "char_start": start, "char_end": end,
            "source_url": "https://www.youtube.com/watch?v=" + source["video_id"] + "&t=" + str(math.floor(seconds)) + "s"}


def save(drafts):
    path = ROOT / "short-source-analysis-completion.json"
    payload = json.loads(path.read_text()) if path.exists() else {
        "schema_version": 1,
        "scope": "Separate source-bound Shorts takeaways for personal research; short clips are not complete founder interviews.",
        "method": "Assistant reads each complete saved short transcript. No external provider/model calls, audio verification or independent commercial verification.",
        "records": []}
    existing = {r["video_id"]: r for r in payload["records"]}
    allowed = {x["id"] for x in json.loads((ROOT / "raw/youtube-shorts.json").read_text())["entries"][325:385]}
    for draft in drafts:
        assert draft["video_id"] in allowed, "outside completion Shorts slice"
        source = json.loads((ROOT / "transcripts" / (draft["video_id"] + ".json")).read_text())
        assert source["format"] == "short"
        assert " ".join(s["text"] for s in source["segments"]) == source["text"]
        digest = hashlib.sha256(source["text"].encode()).hexdigest()
        assert digest == source["sha256"]
        names = {}
        for field in ["business_name", "founder"]:
            name = draft.get(field)
            if name:
                pos = source["text"].casefold().find(name.casefold())
                assert pos >= 0, (source["video_id"], field, "must be explicitly named in transcript")
                names[field] = {"char_start": pos, "char_end": pos + len(name)}
        row = {"video_id": source["video_id"], "source_url": source["video_url"],
               "source_title": source["title"], "source_type": "short",
               "transcript_provider": source["provider"], "transcript_source_url": source["source_url"],
               "transcript_sha256": digest, "transcript_word_count": len(source["text"].split()),
               "business_name": draft.get("business_name"), "founder": draft.get("founder"),
               "explicit_name_locations": names, "takeaway": draft["takeaway"],
               "limitations": draft["limitations"], "evidence": timestamped_excerpt(source, draft.get("excerpt")),
               "review_status": "assistant_read_complete_short_transcript", "reviewed_at": datetime.now(timezone.utc).isoformat()}
        assert row["limitations"] and len(row["takeaway"].split()) <= 90
        existing[row["video_id"]] = row
    payload["records"] = list(existing.values())
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    tmp.replace(path)
    return len(payload["records"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("draft_file")
    args = parser.parse_args()
    print(json.dumps({"reviewed_short_sources": save(json.loads(Path(args.draft_file).read_text()))}))
