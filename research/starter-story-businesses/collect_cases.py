#!/usr/bin/env python3
"""Free public Starter Story research. No credentials, model calls, or paid APIs.

Only publicly returned, unblurred article bodies are archived. Profile/tool
paywalls are not inspected or bypassed. Every source keeps its own date and
reported metadata. Keyword observations are explicitly mentions, not verdicts.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
ARTICLES = ROOT / "articles"
RECORDS = ROOT / "case-records"
LOCK = threading.Lock()
LAST_START = 0.0
MIN_INTERVAL = 1.7
STOP = threading.Event()

CHANNELS = {
    "Search ads": r"\b(?:google (?:search )?ads?|adwords|bing ads|paid search|pay.per.click|ppc)\b",
    "Paid social": r"\b(?:(?:facebook|instagram|meta|tiktok|tik tok|linkedin|twitter|pinterest) (?:ads?|advertising)|paid social|social media ads)\b",
    "SEO": r"\b(?:seo|search engine optimi[sz]ation|organic search|search engine traffic)\b",
    "Content marketing": r"\b(?:content marketing|blog posts?|blogging|youtube channel)\b",
    "Email": r"\b(?:email marketing|email list|newsletter|email campaign)\b",
    "Cold outreach": r"\b(?:cold (?:email|outreach|calling|calls)|outbound (?:sales|email))\b",
    "Organic social": r"\b(?:social media|twitter|instagram|tiktok|linkedin|facebook)\b",
    "Community": r"\b(?:reddit|hacker news|communities|community|forums?)\b",
    "Word of mouth": r"\b(?:word.of.mouth|referrals?|refer.a.friend)\b",
    "Affiliates": r"\b(?:affiliates?|affiliate marketing)\b",
    "Partnerships": r"\b(?:partnerships?|integrations?|resellers?)\b",
    "Marketplaces": r"\b(?:app store|shopify app|amazon|etsy|appsumo|product hunt)\b",
    "Influencers": r"\b(?:influencers?|creators? marketing|brand ambassadors?)\b",
    "Direct sales": r"\b(?:sales calls?|sales team|enterprise sales|direct sales|sales demos?)\b",
    "Press": r"\b(?:press coverage|public relations|media coverage|shark tank)\b",
}

def now():
    return datetime.now(timezone.utc).isoformat()

def atomic_json(path, value):
    tmp = path.with_suffix(path.suffix + "." + str(os.getpid()) + "." + str(threading.get_ident()) + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)

def clean(value):
    return re.sub(r"\s+", " ", value or "").strip()

def text_at(root, selector):
    node = root.select_one(selector)
    return clean(node.get_text(" ", strip=True)) if node else None

def numeric(value):
    if not value:
        return None
    m = re.fullmatch(r"\s*\$?([\d,]+(?:\.\d+)?)\s*([KMB]?)\s*", value, re.I)
    if not m:
        return None
    return float(m[1].replace(",", "")) * {"": 1, "K": 1000, "M": 1000000, "B": 1000000000}[m[2].upper()]

def business_link(raw):
    """Keep malformed source links out of business identity/deduplication."""
    original = raw
    raw = raw.strip() if isinstance(raw, str) else None
    parsed = urlparse(raw if raw and "://" in raw else "https://" + (raw or ""))
    domain = parsed.hostname.strip().lower().removeprefix("www.") if parsed.hostname else None
    valid = bool(domain and "." in domain and not re.search(r"\s", domain) and parsed.scheme in {"http", "https"} and not domain.endswith(("http", "https")))
    return {"business_url_raw": original, "business_url": raw if valid else None,
            "business_domain": domain if valid else None,
            "business_link_status": "unverified_source_link" if valid else "malformed_or_missing_source_link"}

def extract(html, source_url, retrieved_at=None):
    retrieved_at = retrieved_at or now()
    soup = BeautifulSoup(html, "lxml")
    slug = urlparse(source_url).path.rstrip("/").split("/")[-1]
    record = {"id": "story-" + slug, "source_url": source_url,
              "retrieved_at": retrieved_at, "source_type": "unclassified_story",
              "collection_status": "unavailable", "extraction_method": "public HTML; deterministic extraction v1",
              "independent_verification": False}
    article = soup.select_one('article[itemtype="http://schema.org/Article"]')
    if article is None:
        record["title"] = text_at(soup, "h1") or text_at(soup, "title")
        episode = bool(soup.select_one("#transcript-container, iframe#youtube-player, iframe#bunny-player"))
        record["collection_status"] = "episode_or_other_format" if episode else "no_public_article"
        record["source_type"] = "episode" if episode else "other_story"
        return record
    body = article.select_one(".content-for-toc")
    record["title"] = text_at(article, "h1")
    if not body or any(x in " ".join(body.get("class", [])).lower() for x in ["blur", "paywall", "locked"]):
        record["collection_status"] = "body_not_public"
        return record
    for node in body.select("script,style,form,.overlay,.blur,.paywall,.tools-discover-upsell,.books-discover-upsell"):
        node.decompose()
    body_text = body.get_text("\n", strip=True)
    blocks = []
    current = {"heading": "Introduction", "anchor": None, "paragraphs": []}
    for node in body.find_all(["h2", "h3", "h4", "p", "ul", "ol", "blockquote", "pre"]):
        if any(p.name in ["p", "ul", "ol", "blockquote", "pre"] for p in node.parents if p is not body):
            continue
        value = clean(node.get_text(" ", strip=True))
        if not value:
            continue
        if node.name in ["h2", "h3", "h4"]:
            if re.match(r"^(?:Discover Similar Business Ideas|More about .*:|More Case Studies)", value, re.I):
                break
            if current["paragraphs"]:
                blocks.append(current)
            current = {"heading": value, "anchor": node.get("id"), "paragraphs": []}
        else:
            current["paragraphs"].append(value)
    if current["paragraphs"]:
        blocks.append(current)
    full_text = "\n\n".join(b["heading"] + "\n" + "\n\n".join(b["paragraphs"]) for b in blocks)
    # The site publishes genuine short follow-up answers. A full interview word
    # threshold would wrongly discard these, while recommendations alone must
    # still not become a collected article.
    update_blocks = [b for b in blocks if re.match(r"Tell us about what you.ve been up to", b["heading"], re.I)]
    brief_update = (len(full_text.split()) < 160 and len(update_blocks) == 1
                    and len(" ".join(update_blocks[0]["paragraphs"]).split()) >= 15
                    and "This is a follow up story" in full_text)
    if len(full_text.split()) < 100 and not brief_update:
        record["collection_status"] = "insufficient_article_text" if len(body_text.split()) < 100 else "unsupported_body_structure"
        return record
    for b in blocks:
        b["text"] = "\n\n".join(b.pop("paragraphs"))
        b["source_url"] = source_url + ("#" + b["anchor"] if b["anchor"] else "")
    def meta(prop):
        n = soup.select_one('meta[property="' + prop + '"]')
        return n.get("content") if n else None
    name_node = article.select_one(".meta-about-starter-details .title strong a")
    business_url = name_node.get("href", "").strip() if name_node else None
    name = clean(name_node.get_text()) if name_node else text_at(article, ".meta-business-details .name")
    if name and name.endswith("..."):
        name = None
    parsed_domain = urlparse(business_url if business_url and "://" in business_url else "https://" + (business_url or "")).hostname
    domain = parsed_domain.strip().lower().removeprefix("www.") if parsed_domain else None
    money = text_at(article, "#tab-2 .detail.money .data") or text_at(article, ".detail.money .data")
    category_node = article.select_one('input[name="additional[ss_category]"]')
    category = category_node.get("value") if category_node else None
    founder = text_at(article, ".meta-about-starter-details .name") or meta("article:author")
    count_founders = text_at(article, ".detail.founders .data")
    count_employees = text_at(article, ".detail.employees .data")
    amount = numeric(money)
    source_type = "written_case_study" if any(re.search(r"who are you|what.business did you start|backstory|building the product", b["heading"], re.I) for b in blocks) else "founder_update_or_story"
    first_person = bool(blocks and re.search(r"\b(?:I am|I'm|I’m|my name|I started|I built|I run)\b", blocks[0]["text"], re.I))
    record.update({"source_type": source_type, "collection_status": "collected",
        "business_name": name, "business_url": business_url, "business_domain": domain,
        "founder": founder, "published_at": meta("article:published_time"),
        "modified_at": meta("article:modified_time"),
        "displayed_date": text_at(article, ".updated-info"),
        "location": text_at(article, ".meta-business-details .location strong"),
        "started": text_at(article, ".meta-business-details .started strong"),
        "current_profile_revenue_usd_month": amount,
        "current_profile_revenue_raw": money,
        "current_profile_revenue_as_of": None,
        "revenue_disclosure": "Site-displayed dollar monthly revenue; self-reported, researched or estimated, not independently verified. Retrieval date is not the revenue measurement date.",
        "founders": int(count_founders) if count_founders and count_founders.isdigit() else None,
        "employees": int(count_employees) if count_employees and count_employees.isdigit() else None,
        "category": category, "category_evidence": "unreviewed_site_tag", "model": None, "startup_cost": None,
        "description": "Written case study about " + (name or record["title"] or "this business") + "." if source_type == "written_case_study" else "Founder update or written story about " + (name or record["title"] or "this business") + ".",
        "case_study_format": "brief_update" if brief_update else "first_person_qa" if first_person else "narrated_or_mixed",
        "brief_update": brief_update,
        "is_follow_up_update": bool(blocks and "This is a follow up story" in blocks[0]["text"]),
        "original_interview_origin_verified": False,
        "sections": blocks, "word_count": len(full_text.split()),
        "content_sha256": hashlib.sha256(full_text.encode()).hexdigest(),
        "raw_text_path": "articles/" + slug + ".txt",
        "article_revenue_mentions": [], "channel_mentions": [],
        "acquisition_excerpt": None,
        "evidence_note": "Automated metadata extraction and lexical retrieval; no independent verification or causal analysis. Absence of a mention is not evidence of absence.",
    })
    record.update(business_link(business_url))
    idea_links = [a for a in article.select('a[href^="/ideas/"]') if a.get("href", "").count("/") == 2]
    record["business_idea"] = clean(idea_links[0].get_text(" ", strip=True)).removesuffix(" ➜") if idea_links else None
    record["business_idea_url"] = urljoin(source_url, idea_links[0]["href"]) if idea_links else None
    acquired_blocks = [b for b in blocks if re.search(r"attract|retain|grow|growth|launch|market|customer|sales", b["heading"], re.I)]
    record["acquisition_sections"] = [{"heading": b["heading"], "source_url": b["source_url"]} for b in acquired_blocks]
    if acquired_blocks:
        first = acquired_blocks[0]
        record["acquisition_excerpt"] = {"text": " ".join(first["text"].split()[:24]), "source_url": first["source_url"], "section": first["heading"], "is_exact_excerpt": True}
    for label, pattern in CHANNELS.items():
        for b in acquired_blocks or blocks:
            m = re.search(pattern, b["text"], re.I)
            if m:
                start = max(0, b["text"].rfind(". ", 0, m.start()) + 2)
                end = b["text"].find(". ", m.end())
                end = min(len(b["text"]), m.end() + 240) if end == -1 else end + 1
                record["channel_mentions"].append({"channel": label, "classification": "mention_only", "matched_text": m.group(), "excerpt": b["text"][start:end], "section": b["heading"], "source_url": b["source_url"], "match_start": m.start(), "match_end": m.end()})
                break
    for b in blocks:
        for paragraph in b["text"].split("\n\n"):
            if re.search(r"(?:\$[\d,.]+|\b[\d,.]+\s*(?:usd|dollars))", paragraph, re.I) and re.search(r"\brevenue|\bmrr\b|\barr\b|\bprofit|\bsales", paragraph, re.I):
                record["article_revenue_mentions"].append({"text": paragraph[:1600], "section": b["heading"], "source_url": b["source_url"], "classification": "unreviewed_amount_context"})
    record["article_revenue_mentions"] = record["article_revenue_mentions"][:12]
    ARTICLES.mkdir(exist_ok=True)
    (ROOT / record["raw_text_path"]).write_text(full_text, encoding="utf-8")
    return record

def fetch(url):
    global LAST_START
    slug = urlparse(url).path.rstrip("/").split("/")[-1]
    path = RECORDS / (slug + ".json")
    if path.exists():
        return json.loads(path.read_text())
    if STOP.is_set():
        return None
    with LOCK:
        delay = max(0, LAST_START + MIN_INTERVAL - time.monotonic())
        if delay:
            time.sleep(delay)
        LAST_START = time.monotonic()
    try:
        response = requests.get(url, timeout=(12, 35), headers={"User-Agent": "Mozilla/5.0 (compatible; personal case study research)"})
        if response.status_code in [401, 403, 429]:
            STOP.set()
            result = {"id": "story-" + slug, "source_url": url, "collection_status": "access_or_rate_limit", "http_status": response.status_code, "retry_after": response.headers.get("Retry-After"), "retrieved_at": now()}
        elif response.status_code != 200:
            result = {"id": "story-" + slug, "source_url": url, "collection_status": "http_error", "http_status": response.status_code, "retrieved_at": now()}
        else:
            result = extract(response.text, url)
    except Exception as exc:
        result = {"id": "story-" + slug, "source_url": url, "collection_status": "fetch_error", "error": type(exc).__name__, "retrieved_at": now()}
    atomic_json(path, result)
    return result

def compact(record):
    result = {k: v for k, v in record.items() if k not in {"sections", "article_revenue_mentions", "channel_mentions"}}
    for field in ["business_url", "business_domain"]:
        if isinstance(result.get(field), str):
            result[field] = result[field].strip()
    result.update(business_link(record.get("business_url_raw") or record.get("business_url")))
    # The dashboard has one brief quotation per source; detailed source text is
    # retained in the local research archive, not shipped in the website.
    result["channel_mentions"] = [{k: v for k, v in item.items() if k not in {"excerpt", "matched_text"}} for item in record.get("channel_mentions", [])]
    result["article_revenue_mentions_count"] = len(record.get("article_revenue_mentions", []))
    if record.get("sections"):
        section = record["sections"][0]
        paragraphs = section["text"].split("\n\n")
        chosen = None
        name = re.escape(record.get("business_name") or "__missing_business_name__")
        pattern = re.compile(r"\b(?:" + name + r"|we|(?:our|the|this) (?:company|business|platform|app|product|service|software|application|website|tool)|it)\s+(?:is|are|helps?|provides?|offers?|sells?|extracts?|converts?|builds?|creates?|designs?|makes?|produces?|manufactures?|speciali[sz]es?)\b|\bI (?:sell|make|provide)\b|\b(?:we['’]re|it['’]s)\s+(?:a|an|the)\b", re.I)
        for paragraph in paragraphs[:8]:
            match = pattern.search(paragraph)
            if match:
                chosen = paragraph[match.start():]
                break
        if not chosen:
            for paragraph in paragraphs[:8]:
                for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", paragraph):
                    if re.search(r"\b(?:app|software|platform|product|service|sell|offer|tool|customers?|clients?|extracts|converts|used by)\b", sentence, re.I) and not re.match(r"^(?:hi\b|hey\b|hello\b|my name|i['’]m |i am )", sentence, re.I):
                        chosen = sentence
                        break
                if chosen:
                    break
        if chosen:
            words = list(re.finditer(r"\S+", chosen))
            quote = chosen[:words[min(23, len(words) - 1)].end()]
            result["description"] = quote
            result["description_kind"] = "source_excerpt"
            result["description_is_excerpt"] = True
            result["product_description_excerpt"] = quote
            result["description_source_url"] = section["source_url"]
            result["description_truncated"] = len(words) > 24
            result["acquisition_excerpt"] = None
    return result

def export(urls):
    records = []
    for p in sorted(RECORDS.glob("*.json")):
        records.append(json.loads(p.read_text()))
    counts = {}
    for r in records:
        status = r["collection_status"]
        counts[status] = counts.get(status, 0) + 1
    collected = [r for r in records if r["collection_status"] == "collected"]
    inventoried = set(urls)
    attempted = {r["source_url"] for r in records if r.get("source_url") in inventoried}
    coverage = {"story_urls_in_public_sitemap": len(urls), "attempted": len(attempted), "remaining_unattempted": len(inventoried-attempted), "complete_public_story_inventory_attempted": inventoried <= attempted, "statuses": counts,
                "written_qa_case_studies": sum(r.get("source_type") == "written_case_study" for r in collected),
                "first_person_qa_case_studies": sum(r.get("case_study_format") == "first_person_qa" for r in collected),
                "founder_updates_or_stories": sum(r.get("source_type") == "founder_update_or_story" for r in collected),
                "brief_updates": sum(r.get("case_study_format") == "brief_update" for r in collected),
                "explicit_follow_up_updates": sum(bool(r.get("is_follow_up_update")) for r in collected),
                "unique_business_domains": len({r.get("business_domain") for r in collected if r.get("business_domain")}),
                "requested_case_study_count": 2665, "member_home_displayed_case_studies_at_start": 2665,
                "scope": "all written case studies; published stories inventory includes updates and episodes",
                "api_spend_inr": 0,
                "complete_site_coverage_verified": False,
                "note": "Sitemap inventory can differ from the current member directory. Interview/update classifications are based on section headings. Counts describe collected sources, not independently verified businesses."}
    payload = {"schema_version": 1, "collected_at": now(), "coverage": coverage, "records": records}
    atomic_json(ROOT / "case-studies.json", payload)
    payload["records"] = [compact(r) for r in collected]
    atomic_json(ROOT / "dashboard-records.json", payload)
    atomic_json(ROOT / "case-collection-status.json", {"updated_at": now(), **coverage})
    return coverage

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--interval", type=float, default=1.7)
    parser.add_argument("--export-only", action="store_true")
    args = parser.parse_args()
    global MIN_INTERVAL
    MIN_INTERVAL = max(1.0, args.interval)
    RECORDS.mkdir(exist_ok=True)
    urls = list(dict.fromkeys(u for u in json.loads((ROOT / "sitemap-urls.json").read_text()) if urlparse(u).scheme == "https" and urlparse(u).hostname == "www.starterstory.com" and urlparse(u).path.startswith("/stories/")))
    sitemap_path = ROOT / "raw" / "sitemap.xml"
    inventory_retrieved = datetime.fromtimestamp(sitemap_path.stat().st_mtime, timezone.utc).isoformat()
    atomic_json(ROOT / "case-study-url-inventory.json", {"source": "https://www.starterstory.com/sitemap.xml", "retrieved_at": inventory_retrieved, "story_urls": urls})
    if args.export_only:
        print(json.dumps(export(urls)), flush=True)
        return
    todo = [u for u in urls if not (RECORDS / (urlparse(u).path.rstrip("/").split("/")[-1] + ".json")).exists()]
    # Collect recent sources first. This affects queue order only; it makes no
    # claim about quality or commercial prospects and excludes no categories.
    todo.reverse()
    if args.limit:
        todo = todo[:args.limit]
    print(json.dumps({"inventory": len(urls), "queued": len(todo), "workers": args.workers}), flush=True)
    processed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        # Bounded submission avoids continuing beyond access/rate-limit failures.
        pending = {pool.submit(fetch, url): url for url in todo[:args.workers]}
        remaining = iter(todo[args.workers:])
        while pending:
            done, _ = concurrent.futures.wait(pending, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in done:
                pending.pop(future)
                result = future.result()
                if result:
                    processed += 1
                if processed % 50 == 0 or STOP.is_set():
                    print(json.dumps(export(urls)), flush=True)
                if not STOP.is_set():
                    nxt = next(remaining, None)
                    if nxt:
                        pending[pool.submit(fetch, nxt)] = nxt
    print(json.dumps(export(urls)), flush=True)

if __name__ == "__main__":
    main()
