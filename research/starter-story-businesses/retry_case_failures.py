#!/usr/bin/env python3
"""One bounded free retry for interrupted public article requests."""
import json
import time
from urllib.parse import urlparse

import requests
import collect_cases as C


def main():
    targets = []
    for path in sorted(C.RECORDS.glob("*.json")):
        old = json.loads(path.read_text())
        retryable = old.get("collection_status") == "fetch_error" or (
            old.get("collection_status") == "access_or_rate_limit" and old.get("http_status") == 429)
        if retryable and not old.get("bounded_retry_attempted"):
            parsed = urlparse(old["source_url"])
            if parsed.scheme == "https" and parsed.hostname == "www.starterstory.com" and parsed.path.startswith("/stories/"):
                targets.append((path, old))
    print(json.dumps({"bounded_retries": len(targets)}), flush=True)
    for path, old in targets:
        time.sleep(3)
        try:
            response = requests.get(old["source_url"], timeout=(12, 35), headers={"User-Agent": "Mozilla/5.0 (compatible; personal case study research)"})
            if response.status_code == 200:
                record = C.extract(response.text, old["source_url"])
            else:
                record = {"id": old["id"], "source_url": old["source_url"], "retrieved_at": C.now(),
                          "collection_status": "access_or_rate_limit" if response.status_code in [401, 403, 429] else "http_error",
                          "http_status": response.status_code, "retry_after": response.headers.get("Retry-After")}
        except Exception as exc:
            record = {"id": old["id"], "source_url": old["source_url"], "retrieved_at": C.now(), "collection_status": "fetch_error", "error": type(exc).__name__}
        record["bounded_retry_attempted"] = True
        record["previous_attempt"] = {k: old.get(k) for k in ["retrieved_at", "collection_status", "http_status", "error"] if k in old}
        C.atomic_json(path, record)
        print(json.dumps({"id": record["id"], "status": record["collection_status"]}), flush=True)
        if record.get("http_status") in [401, 403, 429]:
            print("Stopped at the access/rate boundary.", flush=True)
            break
    urls = json.loads((C.ROOT / "case-study-url-inventory.json").read_text())["story_urls"]
    print(json.dumps(C.export(urls)), flush=True)


if __name__ == "__main__":
    main()
