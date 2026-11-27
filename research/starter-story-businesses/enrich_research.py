#!/usr/bin/env python3
"""Offline, source-bound research filters. No models, networking or provider imports.

Positive flags mean candidate discussion, never a verified metric or outcome.
Evidence is represented by offsets rather than duplicating source quotations.
"""
import argparse
import collections
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "candidate-discussion-v2"

DEFINITIONS = {
    "technology": "Tech stack or business software is discussed; usage is not yet established by this match.",
    "pricing": "Pricing, plans or amounts charged are discussed.",
    "startup_cost": "Startup investment or build/launch expenditure is discussed.",
    "profit_margin": "Profit, margins or break-even are discussed.",
    "unit_economics": "CAC, LTV, ROAS, payback or acquisition cost are discussed.",
    "retention": "Churn, retention, renewal or returning customers are discussed.",
    "build_timeline": "A build/prototype/launch timeline is discussed.",
    "first_customers": "First or early customers, clients, users or sales are discussed.",
    "paid_acquisition": "Paid customer acquisition is discussed, including rejected or failed tactics.",
    "founder_background": "A founder's previous work, experience or skills are discussed.",
}

PATTERNS = {
    "technology": [
        r"\b(?:tech(?:nology)? stack|frontend|front[ -]end|backend|back[ -]end|database|web hosting|programming language)\b",
        r"\b(?:React Native|Next\.?js|Node\.?js|Supabase|Firebase|RevenueCat|PostHog|Vercel|TypeScript|Ruby on Rails|Django|Laravel|Shopify|WordPress|Webflow|Bubble\.io|Zapier|Mailchimp|Klaviyo|Intercom|Stripe)\b",
        r"\b(?:we|I) (?:use|used|built|build)\b.{0,100}\b(?:software|platform|tools|framework)\b",
    ],
    "pricing": [
        r"\bpric(?:ing|e points?|ed at)\b", r"\b(?:monthly|annual|yearly|subscription) (?:plans?|fees?|prices?)\b",
        r"\b(?:we|I) (?:charge|charged)\b", r"\b(?:plans?|packages?) (?:start|starting) at\b",
        r"(?<!\w)(?:\$|USD |AUD |£|€)\s?[\d,.]+\s?(?:per |a |/)(?:month|year|seat|user|project)\b",
    ],
    "startup_cost": [
        r"\bstart[ -]?up (?:costs?|capital|budget|investment|funding)\b",
        r"\binitial (?:investment|capital|funding|budget|costs?)\b",
        r"\b(?:cost|costs|spent|invested|budget|investment)\b.{0,100}\b(?:build|building|launch|launching|start|starting|MVP|prototype)\b",
        r"\b(?:build|building|launch|launching|MVP|prototype)\b.{0,100}\b(?:cost|costs|spent|investment|budget)\b",
    ],
    "profit_margin": [
        r"\b(?:profit(?:able|ability|s)?|net margin|gross margin|operating margin|profit margins?)\b",
        r"\bbreak[ -]?even\b", r"\b(?:net|gross|operating) income\b",
    ],
    "unit_economics": [
        r"\b(?:CAC|LTV|CLV|ROAS|payback)\b", r"\bcustomer acquisition cost\b",
        r"\b(?:customer |client )?lifetime value\b", r"\breturn on ad (?:spend|spending)\b",
        r"\bcost (?:per|to acquire a|of acquiring a) (?:paying )?(?:customer|client|acquisition)\b",
        r"\bunit economics\b",
    ],
    "retention": [
        r"\b(?:churn|retention|renewals?|retaining customers)\b", r"\brepeat (?:customers?|purchases?|buyers?)\b",
        r"\breturning (?:customers?|users?|buyers?)\b", r"\b(?:cancelled|canceled|cancelling|canceling) (?:their )?subscription\b",
    ],
    "build_timeline": [
        r"\b(?:build|built|building|develop|developed|development|launch|launched|MVP|prototype|ship|shipped)\b.{0,130}\b(?:hours?|days?|weeks?|months?|years?)\b",
        r"\b(?:hours?|days?|weeks?|months?)\b.{0,130}\b(?:build|built|building|develop|developed|launch|launched|MVP|prototype|ship|shipped)\b",
        r"\b(?:build|development|launch) timeline\b",
    ],
    "first_customers": [
        r"\b(?:first|initial|early)\s+(?:(?:\d[\d,.]*|hundred|thousand|few|ten|dozen|paying|paid|beta|handful of)\s+){0,3}(?:customers?|clients?|users?|sales?|buyers?|subscribers?)\b",
        r"\b(?:customer|client|user|sale|buyer|subscriber)\s+(?:number )?one\b",
    ],
    "paid_acquisition": [
        r"\b(?:Google|Facebook|Meta|Instagram|TikTok|Tik Tok|Apple|LinkedIn|YouTube|Bing|Reddit|Pinterest|Twitter)\s+(?:search |shopping |display |video )?(?:ads|advertising|ad campaigns?)\b",
        r"\b(?:AdWords|Adwords|PPC|pay[ -]per[ -]click|paid acquisition|paid advertising|paid traffic|paid social|paid search|ad spend|advertising spend|advertising budget)\b",
        r"\b(?:buy|buying|bought|run|running|ran|spend|spending|spent|invest|investing|invested|test|testing|tested|pay|paying|paid)\b.{0,65}\b(?:ads|ad campaigns|advertisements)\b",
    ],
    "founder_background": [
        r"\b(?:my|our) (?:background|previous (?:job|career|business)|experience|career)\b",
        r"\b(?:I|we) (?:previously |formerly |had )?(?:worked|studied|graduated|learned|learnt)\b",
        r"\b(?:years?|decades?) (?:of )?(?:experience|programming|coding|engineering|marketing|sales)\b",
        r"\b(?:former|previously a|previously an) (?:engineer|developer|teacher|designer|marketer|founder|consultant|accountant)\b",
    ],
}
COMPILED = {key: [re.compile(pattern, re.I | re.S) for pattern in patterns] for key, patterns in PATTERNS.items()}
NEGATION = re.compile(r"\b(?:not|never|no longer|isn't|aren't|wasn't|weren't|don't|doesn't|didn't)\s+(?:a |an |primarily |mainly )?$", re.I)
MODEL_PATTERNS = {
    "Subscription": r"\bsubscriptions?\b|\brecurring (?:revenue|billing|payments?)\b",
    "Freemium": r"\bfreemium\b|\bfree[ -]to[ -]play\b",
    "Membership": r"\bmemberships?\b",
    "One-time purchase": r"\bone[ -]time\b|\blifetime (?:purchase|deal|license)\b|\bper[ -]project\b",
    "Usage-based": r"\busage (?:tiers|credits|based)\b|\busage[ -]based\b|\bpay[ -]as[ -]you[ -]go\b",
    "Advertising monetization": r"\b(?:programmatic|display) advertising\b|\bad (?:revenue|monetization)\b|\bAdSense\b|\badvertising-supported\b",
    "Services": r"\b(?:consulting|agency|services?|retainers?)\b",
    "Commerce": r"\b(?:e[ -]?commerce|physical products?|retail|wholesale|direct-to-consumer)\b",
    "Digital products": r"\b(?:digital products?|courses?|ebooks?|templates?)\b",
    "Marketplace": r"\bmarketplaces?\b|\btransaction fees?\b",
}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(path, default):
    """Collectors may atomically replace files while this independent reader runs."""
    for attempt in range(4):
        try:
            return json.loads(path.read_text()) if path.exists() else default
        except (json.JSONDecodeError, FileNotFoundError):
            if attempt == 3:
                raise
            time.sleep(0.05)


def paragraphs(text):
    """Yield exact, non-empty paragraphs and source character positions."""
    for index, match in enumerate(re.finditer(r"\S(?:[^\n]|\n(?!\n))*", text)):
        value = match.group().rstrip()
        if value:
            yield index, match.start(), match.start() + len(value), value


def is_question_only(text):
    value = text.strip()
    return value.endswith("?") and len(value.split()) < 45 and not re.search(r"[.!]\s+\S", value)


def dimensions_in_text(text):
    if is_question_only(text):
        return {}
    found = {}
    for key, patterns in COMPILED.items():
        hits = []
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                hits.append({"start": match.start(), "end": match.end(), "term": match.group()})
        if hits:
            found[key] = hits
    # An ad-funded publisher may talk about running ads on its own pages. That is
    # not customer acquisition without an explicit paid-platform/spend signal.
    if "paid_acquisition" in found:
        monetization = re.search(r"\b(?:ad revenue|ads revenue|AdSense|programmatic|monetiz\w*|advertising revenue|(?:run|running|display|serve|serving|show|showing) (?:banner |display |programmatic )?ads? (?:on|in) (?:our|my|the) (?:site|website|blog|app|game)|(?:earn|make|making|earning) (?:money|revenue) (?:from|through|with) ads)\b", text, re.I)
        explicit_purchase = re.search(r"\b(?:ad spend|advertising spend|advertising budget|paid acquisition|paid traffic|paid social|paid search|PPC|AdWords|pay[ -]per[ -]click)\b|\b(?:bought|buy|buying|spend|spending|spent|invest|investing|invested|pay|paying|paid)\b.{0,65}\b(?:ads|ad campaigns|advertisements)\b", text, re.I)
        if monetization and not explicit_purchase:
            del found["paid_acquisition"]
    return found


def metadata_ref(field, value, source_url, basis):
    return {"field": field, "value": value, "source_url": source_url, "basis": basis}


def broad_models(model_text, source_url, field, basis):
    if not isinstance(model_text, str) or not model_text:
        return []
    matches = []
    for model, pattern in MODEL_PATTERNS.items():
        if not re.search(pattern, model_text, re.I):
            continue
        if model == "Services" and re.search(r"\bsoftware[ -]as[ -]a[ -]service\b", model_text, re.I) and not re.search(r"\b(?:agency|consulting|retainer|productized service)\b", model_text, re.I):
            continue
        matches.append({"value": model, "basis": basis, "evidence": metadata_ref(field, model_text, source_url, basis)})
    return matches


def customer_type(record, review=None):
    """No B2B/B2C inference from category, price, team size, or revenue."""
    if review and isinstance(review.get("customer"), str):
        text = review["customer"]
        explicit_b2b = re.search(r"\bB2B\b|\bbusiness[ -]to[ -]business\b", text, re.I)
        explicit_b2c = re.search(r"\bB2C\b|\bbusiness[ -]to[ -]consumer\b", text, re.I)
        if explicit_b2b or explicit_b2c:
            value = "Mixed" if explicit_b2b and explicit_b2c else "B2B" if explicit_b2b else "B2C"
            return {"value": value, "basis": "reviewed_customer_description_explicit_term", "evidence": [metadata_ref("customer", text, review["source_url"], "reviewed_description")]}
        # Reviewed customers may establish a named organizational buyer without
        # using B2B shorthand. Do not treat professions or creators alone as B2B.
        b2b = re.search(r"\b(?:businesses|companies|organizations|organisations|enterprises|corporations|business owners|research teams|contractors|agencies|employers)\b", text, re.I)
        b2c = re.search(r"\b(?:consumers|individuals|travelers|travellers|gamers|students|parents|wine collectors|fitness enthusiasts)\b", text, re.I)
        if b2b or b2c:
            value = "Mixed" if b2b and b2c else "B2B" if b2b else "B2C"
            return {"value": value, "basis": "interpretation_of_reviewed_customer_description", "evidence": [metadata_ref("customer", text, review["source_url"], "reviewed_description")]}
    evidence = []
    values = set()
    for section_index, section in enumerate(record.get("sections", [])):
        # Restrict unreviewed labels to the introduction/product identity section.
        if section_index > 1 or not re.search(r"who.*(?:you|business)|what.*(?:business|product)|hello|intro", section.get("heading", ""), re.I):
            continue
        text = section.get("text", "")
        for match in re.finditer(r"\bB2[BC]\b|\bbusiness[ -]to[ -](?:business|consumer)\b", text, re.I):
            prefix = text[max(0, match.start()-35):match.start()]
            if NEGATION.search(prefix):
                continue
            label = "B2B" if re.search(r"B2B|business[ -]to[ -]business", match.group(), re.I) else "B2C"
            values.add(label)
            evidence.append({"section_index": section_index, "section": section.get("heading"), "char_start": match.start(), "char_end": match.end(), "source_url": section.get("source_url") or record["source_url"], "basis": "explicit_term_in_intro_not_independently_validated"})
    return {"value": "Mixed" if len(values)>1 else next(iter(values), None), "basis": "explicit_term_in_intro" if values else "not_established", "evidence": evidence[:3]}


def written_record(record, review=None):
    evidence = collections.defaultdict(list)
    for section_index, section in enumerate(record.get("sections", [])):
        for paragraph_index, start, end, text in paragraphs(section.get("text", "")):
            for dimension, hits in dimensions_in_text(text).items():
                if len(evidence[dimension]) >= 2:
                    continue
                first = min(hits, key=lambda hit: hit["start"])
                evidence[dimension].append({
                    "section_index": section_index, "section": section.get("heading"), "paragraph_index": paragraph_index,
                    "paragraph_char_start": start, "paragraph_char_end": end,
                    "match_char_start": start+first["start"], "match_char_end": start+first["end"],
                    "paragraph_sha256": digest(text), "source_url": section.get("source_url") or record["source_url"],
                    "basis": "lexical_candidate", "numeric_values_extracted": False,
                })
    model_text = (review or {}).get("business_model") or record.get("model")
    model_basis = "reviewed_model_description" if (review or {}).get("business_model") else "explicit_source_metadata"
    return {
        "source_id": record["id"], "source_url": record["source_url"], "source_kind": "written_case_study",
        "content_sha256": record.get("content_sha256"), "business_domain": record.get("business_domain"),
        "discussion_flags": {key: bool(evidence.get(key)) for key in DEFINITIONS},
        "discussion_evidence": dict(evidence), "customer_type": customer_type(record, review),
        "broad_models": broad_models(model_text, record["source_url"], "business_model" if review else "model", model_basis),
        "review_status": (review or {}).get("review_status", "not_semantically_reviewed"),
    }


def transcript_blocks(transcript):
    segments = transcript.get("segments", [])
    offsets = []
    cursor = 0
    for segment in segments:
        text = segment.get("text", "")
        offsets.append(cursor)
        cursor += len(text)+1
    for index in range(0, len(segments), 12):
        group = segments[index:index+12]
        text = " ".join(segment.get("text", "") for segment in group)
        yield index//12, index, index+len(group)-1, offsets[index], offsets[index]+len(text), text, group[0].get("start"), group[-1].get("start", 0)+group[-1].get("duration", 0)


def video_record(transcript, review=None):
    evidence = collections.defaultdict(list)
    video_id = transcript["video_id"]
    source_url = "https://www.youtube.com/watch?v="+video_id
    for paragraph, first, last, start, end, text, start_seconds, end_seconds in transcript_blocks(transcript):
        for dimension, hits in dimensions_in_text(text).items():
            if len(evidence[dimension]) >= 2:
                continue
            match = min(hits, key=lambda hit: hit["start"])
            evidence[dimension].append({
                "paragraph_index": paragraph, "segment_start_index": first, "segment_end_index": last,
                "text_char_start": start, "text_char_end": end, "match_char_start": start+match["start"], "match_char_end": start+match["end"],
                "paragraph_sha256": digest(text), "start_seconds": start_seconds, "end_seconds": end_seconds,
                "source_url": source_url+"&t="+str(int(start_seconds or 0))+"s", "basis": "lexical_candidate", "numeric_values_extracted": False,
            })
    return {
        "source_id": "video-"+video_id, "video_id": video_id, "source_url": source_url, "source_kind": "video_transcript",
        "content_sha256": transcript.get("sha256") or digest(transcript.get("text", "")),
        "discussion_flags": {key: bool(evidence.get(key)) for key in DEFINITIONS}, "discussion_evidence": dict(evidence),
        "customer_type": customer_type({"source_url": source_url}, review),
        "broad_models": broad_models((review or {}).get("model"), source_url, "model", "reviewed_model_description"),
        "review_status": (review or {}).get("review_status", "not_semantically_reviewed"),
    }


def validate(records, written_by_id, transcripts_by_id):
    errors = []
    evidence_count = 0
    for record in records:
        for dimension, evidence in record["discussion_evidence"].items():
            for item in evidence:
                evidence_count += 1
                if record["source_kind"] == "written_case_study":
                    source = written_by_id[record["source_id"]]
                    section = source["sections"][item["section_index"]]["text"]
                    paragraph = section[item["paragraph_char_start"]:item["paragraph_char_end"]]
                    match = section[item["match_char_start"]:item["match_char_end"]]
                else:
                    source = transcripts_by_id[record["video_id"]]
                    text = " ".join(segment.get("text", "") for segment in source["segments"])
                    paragraph = text[item["text_char_start"]:item["text_char_end"]]
                    match = text[item["match_char_start"]:item["match_char_end"]]
                if digest(paragraph) != item["paragraph_sha256"] or not match or dimension not in dimensions_in_text(paragraph):
                    errors.append({"source_id": record["source_id"], "dimension": dimension, "error": "offset_or_candidate_mismatch"})
    return {"evidence_references_checked": evidence_count, "errors": errors, "passed": not errors}


def main(root=ROOT):
    root = Path(root)
    cases = read_json(root/"case-studies.json", {"records": []})
    written = [record for record in cases["records"] if record.get("collection_status") == "collected" and record.get("sections")]
    article_reviews = read_json(root/"article-case-analysis.json", {"records": []})["records"] + read_json(root/"additional-article-case-analysis.json", {"records": []})["records"] + read_json(root/"software-article-analysis.json", {"records": []})["records"]
    article_reviews += [read_json(path,{}) for path in sorted((root/'written-reviews').glob('*.json'))]
    video_reviews = read_json(root/"video-case-analysis.json", {"records": []})["records"]
    article_map = {record["source_url"]: record for record in article_reviews}
    video_map = {record["video_id"]: record for record in video_reviews}
    records = [written_record(record, article_map.get(record["source_url"])) for record in written]
    transcripts = {}
    for path in sorted((root/"transcripts").glob("*.json")):
        transcript = read_json(path, {})
        if not transcript.get("segments") or not transcript.get("video_id"):
            continue
        transcripts[transcript["video_id"]] = transcript
        records.append(video_record(transcript, video_map.get(transcript["video_id"])))
    validation = validate(records, {record["id"]: record for record in written}, transcripts)
    if not validation["passed"]:
        raise ValueError("Source reference validation failed: "+json.dumps(validation["errors"][:5]))
    coverage = {
        "written_sources_enriched": len(written), "video_transcripts_enriched": len(transcripts),
        "sources_with_existing_assistant_review": sum(record["review_status"] != "not_semantically_reviewed" for record in records),
        "discussion_counts": {key: sum(record["discussion_flags"][key] for record in records) for key in DEFINITIONS},
        "customer_type_counts": dict(collections.Counter(record["customer_type"]["value"] or "Unknown" for record in records)),
        "broad_model_counts": dict(collections.Counter(model["value"] for record in records for model in record["broad_models"])),
        "api_spend_inr": 0,
    }
    output = {
        "schema_version": 1, "extractor_version": VERSION, "generated_at": datetime.now(timezone.utc).isoformat(),
        "coverage": coverage, "dimension_definitions": DEFINITIONS, "records": records,
        "interpretation_notes": [
            "Positive discussion flags are lexical research leads, not verified facts or proof of successful tactics.",
            "A false flag means not detected in this snapshot, not that the business lacks the characteristic.",
            "Negative statements, failed experiments, advice, editorial reconstruction and other businesses may appear in candidate discussions.",
            "No currency values, profitability estimates, success scores or numeric metrics are inferred by this enrichment.",
            "Paid acquisition discussion is separated from advertising monetization; reviewed outcomes remain authoritative when available.",
            "Customer type is unknown unless an introduction uses an explicit B2B/B2C term or an existing reviewed customer description supports a labeled interpretation.",
            "Broad business models come only from explicit model metadata or existing reviewed descriptions; unknown models remain empty.",
            "Evidence offsets bind to saved section text or transcript segments, with hashes. This file adds no long verbatim source quotations.",
            "Counts describe the files available when this script runs. They are not complete-site coverage or counts of independently verified businesses.",
        ],
        "validation": validation,
    }
    temporary = root/"research-enrichment.json.tmp"
    temporary.write_text(json.dumps(output, ensure_ascii=False, separators=(",", ":")))
    temporary.replace(root/"research-enrichment.json")
    print(json.dumps({"coverage": coverage, "validation": validation, "bytes": (root/"research-enrichment.json").stat().st_size}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    arguments = parser.parse_args()
    main(arguments.root)
