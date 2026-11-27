#!/usr/bin/env python3
"""Recheck the five genuine short updates identified by the browser audit."""
import json
import time
from urllib.parse import urlparse

import requests
import collect_cases as C


def main():
    audits = json.loads((C.ROOT / "authenticated-body-audit.json").read_text())
    for audit in audits:
        if len(audit.get("headings", [])) != 1:
            continue
        url = audit["source_url"]
        parsed = urlparse(url)
        assert parsed.scheme == "https" and parsed.hostname == "www.starterstory.com" and parsed.path.startswith("/stories/")
        time.sleep(3)
        response = requests.get(url, timeout=(12, 35), headers={"User-Agent": "Mozilla/5.0 (compatible; personal case study research)"})
        if response.status_code != 200:
            print(json.dumps({"source_url": url, "http_status": response.status_code}), flush=True)
            if response.status_code in [401, 403, 429]:
                return
            continue
        record = C.extract(response.text, url)
        # Preserve the precise public HTML used to verify this parser exception.
        slug = parsed.path.rstrip("/").split("/")[-1]
        (C.ROOT / "raw" / ("brief-update-" + slug + ".html")).write_text(response.text)
        def norm(s):
            return " ".join(s.split())
        substantive = [s for s in record.get("sections", []) if s["heading"] == audit["headings"][0]]
        matches = bool(substantive and all(norm(s["text"]) in norm(audit["text"]) for s in substantive))
        record["authenticated_body_audit"] = {"checked_at": audit["checked_at"], "public_answer_matches_visible_authenticated_text": matches,
                                               "audit_file": "authenticated-body-audit.json"}
        if not matches or not record.get("brief_update"):
            raise ValueError("Public short update did not match audited source: " + url)
        C.atomic_json(C.RECORDS / (slug + ".json"), record)
        print(json.dumps({"id": record["id"], "status": record["collection_status"], "format": record["case_study_format"], "words": record["word_count"], "public_answer_matches_audit": matches}), flush=True)
    urls = json.loads((C.ROOT / "case-study-url-inventory.json").read_text())["story_urls"]
    print(json.dumps(C.export(urls)), flush=True)


if __name__ == "__main__":
    main()
