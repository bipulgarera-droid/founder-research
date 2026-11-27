"""Offline integrity check for the manually read additional article overlay.

This validates provenance and representation, not truth of founder claims or
semantic quality. No network, APIs, or source-file mutations.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def validate():
    source_records = json.loads((ROOT / "case-studies.json").read_text())["records"]
    sources = {record["id"]: record for record in source_records}
    records = json.loads((ROOT / "additional-article-case-analysis.json").read_text())["records"]
    original = json.loads((ROOT / "article-case-analysis.json").read_text())["records"]
    assert len(records) == 20
    assert len({record["id"] for record in records}) == len(records)
    assert not {record["source_url"] for record in records}.intersection(
        record["source_url"] for record in original
    ), "Additional reviews overlap the existing overlay"

    statuses = Counter()
    metrics = 0
    sections_read = 0
    source_words = 0
    for record in records:
        source = sources[record["id"]]
        assert record["source_url"] == source["source_url"]
        assert record["source_published_at"] == source["published_at"]
        assert record["content_sha256"] == source["content_sha256"]
        raw_hash = hashlib.sha256((ROOT / source["raw_text_path"]).read_bytes()).hexdigest()
        assert raw_hash == record["content_sha256"]
        assert record["review_status"] == "assistant_read_full_source"
        for key in ("advantages", "replication_notes", "evidence_gaps"):
            assert isinstance(record[key], list) and record[key]
        for channel in record["acquisition"]:
            assert channel["status"] in {"used", "used_unprofitable", "stopped", "not_used", "unclear"}
            assert channel["excerpt"] is None
            assert any(
                section["heading"] == channel["section"]
                and section["source_url"] == channel["source_url"]
                for section in source["sections"]
            )
            statuses[channel["status"]] += 1
        for metric in record["reported_metrics"]:
            location = metric["evidence_location"]
            section = source["sections"][location["section_index"]]
            start, end = location["char_start"], location["char_end"]
            assert 0 <= start < end <= len(section["text"])
            support = section["text"][start:end]
            assert hashlib.sha256(support.encode()).hexdigest() == location["support_sha256"]
            assert metric["section"] == section["heading"]
            assert metric["source_url"] == section["source_url"]
            assert metric["source_published_at"] == source["published_at"]
            assert metric["excerpt"] is None
            assert all(metric[key] for key in ("unit", "period", "as_of", "qualifier"))
            if metric["unit"].startswith("money"):
                assert metric["currency"] and metric["currency_basis"]
            metrics += 1
        sections_read += len(source["sections"])
        source_words += source["word_count"]
    return {
        "reviews": len(records), "saved_sections_read": sections_read,
        "saved_source_words": source_words, "acquisition_entries": sum(statuses.values()),
        "acquisition_statuses": dict(statuses), "offset_bound_numeric_claims": metrics,
        "checks": "Source hashes, no overlap, section links, numeric offsets/hashes, required fields",
        "limit": "Integrity validation only; founder claims remain unaudited",
    }


if __name__ == "__main__":
    print(json.dumps(validate(), indent=2))
