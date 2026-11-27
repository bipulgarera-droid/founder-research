# Founder Research

Founder Atlas dashboard and its saved Starter Story research archive. Runs locally without login, API keys, paid services or a package installation.

## Open the dashboard

With Node.js/npm and Python 3 installed, run from this directory:

```sh
npm run preview
```

Open http://127.0.0.1:4179. Alternatively, use Python alone:

```sh
python3 -m http.server 4179 --bind 127.0.0.1 --directory sites/founder-atlas/dist
```

Shortlists, comparisons and personal notes stay in the browser's local storage. They are not included in this repository or synchronized by GitHub.

## Contents

- `sites/founder-atlas/`: dashboard source, tests and complete static snapshot, including saved transcript files.
- `research/starter-story-businesses/`: source text, structured case records, reviews, dates, evidence and research scripts used to build the dashboard.
- `research/starter-story-businesses/decision-research-20261126/deep-research-decision.json`: latest market-gap research decision, checked 27 November 2026, with supporting evidence alongside it. These research reports are separate files; the dashboard does not yet have a dedicated view for them.

The snapshot contains 2,637 business records and 586 video catalogue entries, with 580 saved transcripts. Collection and indexing are different from full review: 200 regular-video cases, 380 Shorts and 657 written-source reviews support the reviewed views. Founder revenue claims are historical, self-reported figures; the directory does not establish a probability of business success. Read [the dashboard documentation](sites/founder-atlas/README.md) for coverage and date qualifications.

## Rebuild and check

```sh
npm run build
npm test
```

The archive retains the sibling directory layout expected by the builder. Rebuilding is offline and does not call paid APIs. Collection scripts are historical research utilities, not required to run the dashboard; some have their own external dependencies.

This export excludes machine-specific hosting configuration, Git history from the earlier Site project, environment files, caches, raw HTML captures and verification screenshots. Saved source text, structured metadata and research evidence are retained.

## Vercel

Import this repository with the Root Directory set to the repository root (`.`). The tracked `vercel.json` selects the static-site preset, runs `npm run build`, and publishes `sites/founder-atlas/dist`. The build needs the sibling research archive, so do not change the Root Directory to the dashboard subfolder. No environment variables are required.

Sources retain their attribution and original links. This repository does not grant a license to third-party source material.
