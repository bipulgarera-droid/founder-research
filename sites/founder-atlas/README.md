# Founder Atlas

Bipul's research directory for Starter Story businesses. The static snapshot includes a business directory, source-linked reviews, acquisition filters, comparisons, a local shortlist, investigation notes, a transcript library with separately labeled Short summaries, and an editable ad-economics calculator.

## Run locally

Run `npm run preview` and open `http://127.0.0.1:4179`. No package installation, API key, paid service or backend is required. The `dist` folder is the complete website snapshot.

Personal notes, shortlists and comparisons are stored in this browser's local storage. They do not synchronize between browsers. Backup and restore controls are provided. Browser download verification was blocked in this session, so exported downloads have not been checked end to end.

## Refresh the snapshot

`python3 build_data.py` reads the sibling workspace research directory at `../../research/starter-story-businesses`. That archive is included in this repository at the sibling path above. It contains the collected written sources, transcript receipts, source hashes, reviews and validation reports. Refresh the enrichment there before rebuilding if the corpus has changed. Without that archive, serve the existing `dist` snapshot.

The builder preserves source dates and original currencies, separates site profile revenue from interview claims, excludes forecast/lifetime/profit figures from monthly revenue, and only merges reviewed identities or explicit business domains. Shared social/storefront domains do not merge unrelated accounts. Uncertain identities remain separate. Reviews that find a page/profile identity mismatch withhold conflicting profile figures and preserve the discrepancy in details. Publisher notices distinguish shutdowns, acquisitions and name changes; none is an independent check of current operation.

## Research coverage

The completed software-candidate pass adds 604 full written-source reviews to the original 53. The archive contains 3,166 written case/update bodies and 86 separate blog resources. The other 2,509 written sources remain indexed, not fully reviewed. All 200 available regular-video transcripts have business/technology reviews, and 380 Shorts have summaries; six catalogued videos have no captions. These counts describe the saved public-source snapshot, not verified coverage of every site section or audited business performance.

## Technology evidence

The technology pass reviews saved regular-video stack passages and the detailed written-source subset. Tool entries preserve the source hash, usage relationship, role and evidence link. The tool filter includes reported usage; former tools, plans and mentions stay labeled in details. A separate discussion filter locates candidate technology passages across all indexed cases without treating mentions as proven usage. Blog resources are archived separately in the Blog library; five fully read founder cases have standalone overviews. They are not merged into another business without an explicit identity match. Public story collection does not establish complete coverage of every website section.

## What the labels mean

- **Indexed source:** metadata and topic/channel mentions extracted from a source. Not a full business review.
- **Source reviewed:** the saved source was read and interpreted. Founder claims have not been independently audited.
- **Unknown:** not established by the source or not yet reviewed. Never assumed to be zero.
- **Discussion found:** a source contains a relevant discussion. It does not prove profitable ads, known CAC or measured retention.

Written sources include original interviews and follow-up updates. Video catalogue counts include regular videos and Shorts. The Sources & coverage page distinguishes catalogue, collected and reviewed counts. Videos reported by the chosen transcriber as having no captions are marked unavailable. Shorts are summarized separately and are not counted as complete founder interviews. The calculator uses editable hypothetical inputs, not predicted business performance.

## Verification

`npm test` checks the calculator's conversion, contribution and churn-adjusted payback logic. `python3 -m unittest discover -s tests -p 'test_*.py'` checks financial selection and identity normalization. Browser checks cover filters, evidence drawers, historical claims, comparison, local note persistence, calculator interaction and transcript search. Source integrity checks live with the research archive. Caption accuracy against video audio has not been independently verified.

## Hosting preference

Run locally with no login. This GitHub export does not configure hosting or deployment. No firewall or system security changes are required.

## Business overviews and publication dates — 2026-11-20

Business and video views open with a product explanation, customer and monetization summary, bite-sized journey, practical lesson and scoped evidence gaps. The 732 reviewed business overviews use 657 written reviews and 200 full-video reviews; 380 Shorts retain limited summaries. Fifteen manually curated journeys and five fully read blog cases are bound to their saved sources. Indexed records remain labeled. Product descriptions prefer substantive business identity over later update narration; 55 reviewed headlines were corrected. Build and growth assessments are transparent heuristics, not calibrated success scores. Stack details are grouped into compact expandable roles.

All 3,166 collected written cases, 86 blogs and 586 videos have publication dates. Written evidence: 1,729 matching archived fields and 1,523 publisher-metadata-only dates. All video dates are identity-checked official YouTube publication metadata. The source calendar day is retained; modification, retrieval and revenue measurement periods remain distinct. These are publisher-reported dates, not independently verified first publication. Evidence is saved under the research date audit and video publication-date files.

The snapshot ships as plain JSON plus a lossless gzip copy for faster local loading. Asset hashes refresh browser caches. Final verification: 40 Python and 10 JavaScript checks passed; local UI verified Wolfpack, Storeo, video tabs, build filter and all-date coverage. See `../../research/starter-story-businesses/overview-verification/verification.json`. These were the historical checks for the 20 November snapshot; they do not describe later publication activity.
