# Written founder case-study collection

This is a separate, zero-cost personal research collection. It does not import
the YouTube production application, load its secrets, or make paid provider
calls.

Completed public-inventory collection on 2026-11-17: all 3,325 URLs attempted;
3,166 written sources collected, including 1,106 explicitly marked follow-up
updates and five brief updates. The other 159 URLs comprise 125 video episodes,
32 idea/report directories, one title-only source and one non-case page.
All 20 earlier network/rate-limit failures succeeded on their single bounded
retry. No transport failures or unattempted inventory URLs remain.

`written-review-progress.json` contains the current verified review counts.
The completed detailed written pass covers all 604 software-candidate sources
in addition to the original 53 reviews: 657 reviewed, 2,509 indexed only. Candidates include follow-up updates and false
positives such as agencies or stores; the review records classify their actual
business type. Remaining sources stay indexed with topic/source links and are
not labeled as fully read. `written-reviews/` holds individual full-source
reviews, with source hashes, exact evidence locations and paraphrased findings.

All 200 available regular-video transcripts have business and technology
reviews; 380 Shorts have separately labeled summaries. Six of 586 catalogued
videos have no captions according to YouTubeToTranscript.com. No transcript
collection remains pending. Eighty-six blog resources are archived separately;
this is not a claim that all pages or member-only material on the website have
been covered.

The working dashboard is http://127.0.0.1:4179, without authentication or a paid
service. It stays local; do not push or publish without a new request. Tool
filters include reported use, while former/planned/other-product technologies
remain labeled in details. Acquisition reviews preserve failed campaigns,
unknown CAC, trial-versus-paying conversions and founder advantages. Publisher
status banners distinguish shutdowns from acquisitions and name changes.

`sitemap-urls.json` preserves the public URL inventory. It contains 3,325 actual
`/stories/` paths, including interviews, updates and episodes. This is not the
same population as the 2,665 case studies displayed on the signed-in home page.
One malformed sitemap URL whose path does not begin `/stories/` is excluded.

`collect_cases.py` requests only public article URLs. It stops on HTTP 401, 403,
or 429; respects access boundaries; and excludes blurred tools/book panels.
Already saved records are not fetched again. A source without a normal public
article is recorded separately, never counted as a complete interview.

Run from the project workspace:

```sh
python3 research/starter-story-businesses/collect_cases.py --workers 1 --interval 3
python3 research/starter-story-businesses/retry_case_failures.py
python3 research/starter-story-businesses/clean_case_records.py
python3 research/starter-story-businesses/collect_cases.py --export-only
python3 research/starter-story-businesses/test_case_extraction.py
python3 research/starter-story-businesses/audit_case_archive.py
```

The collector updates `case-collection-status.json`, `case-studies.json`, and
`dashboard-records.json` every fifty completed sources and at stop/completion.
The full interview text and detailed extraction records remain in `articles/`
and `case-records/`. `dashboard-records.json` excludes full article sections and
retains at most one 24-word source quotation per record.

The retry script makes at most one later request per network-failed or
rate-limited source and stops at any access/rate boundary. Run it only after
the main collection and a suitable cooldown. No cookie, authenticated API,
paid service or alternate-host workaround is used. The collector resumed at
a three-second minimum interval after a second 429 coincided with separate
authenticated browser page checks; the browser checks then stopped.

`authenticated-body-audit.json` records six visible page checks by the parent
agent. Five are genuine short follow-up updates whose public answers match
the authenticated view; they are included as `brief_update`, with forecast
language retained. SoundboardGuys has title/profile data but no substantive
body in either view and is excluded from collected-source counts. The
non-case page titled "Thanks for letting me know!" is also excluded.

`article-case-analysis.json` contains separately reviewed source findings.
Together with the other review files and `written-reviews/`, these are an
explicitly marked subset of the corpus. Use paraphrases and limited excerpts
in place of generic source quotations.
`audit-written-research.json` checks archive hashes, quotation locations,
offsets, links and export coverage; it does not validate founder claims.

Current profile revenue is kept apart from amounts mentioned in a dated
interview. Neither is independently verified. A page modification timestamp
is not a revenue measurement date. The source itself says revenue may be
self-reported, estimated or researched. Dollar amounts retain the site's
dollar display, without currency conversion.

Channel labels are lexical mentions in acquisition-related sections. They are
not findings that a channel worked, that acquisition was profitable, or that
the tactic is suitable for another founder. Source categories are unreviewed
site tags and can be wrong: the site tags 24/7 Golf as `seo`. Explicit business
idea links are preserved separately. Missing data stays unknown. Counts refer
to sources unless explicitly labelled as deduplicated business domains.
One business may have several interviews or updates, and two businesses may
share a hosting domain such as `linktr.ee` or `youtube.com`. A domain count is
therefore not a verified unique-business count. Malformed source URLs are
retained in `business_url_raw`, with their usable URL/domain left unknown.

This collection has no success-probability score. Founder stories are selected
success examples; their existence does not establish a failure rate or an ad
campaign's likely return.
