# Super Muse on Agensi

This directory is independent of the existing Muse integration recipes. The first marketplace candidate is a free advisory edition of the Token-Aware Check Scheduler, designed for agents with a local Python runtime and user-provided usage data.

## Build, review, and submit

From the repository root, run:

```sh
python3 marketplace/agensi/build.py
```

The builder validates the package, runs offline self-tests and produces a ZIP under `dist/` (or a specified output directory). Only the contents of the skill directory go in the upload; this guide and builder stay in the repository. Check the ZIP and review listing metadata before submitting. No upload or publication is performed by the builder.

Suggested listing:
- Title: Super Muse Token-Aware Scheduler
- Category: Workflow Automation / LLM Ops
- Price: Free
- Short description: Review an existing agent's polling cadence using its current quota, reset time and prior state. Get an explainable, offline interval recommendation.
- Requirements: Local Python 3.9+; current usage, reset and current interval supplied by the owner. No API keys, network, creator-run server or paid tools.
- Limitations: Advisory only; it does not change schedules, query a live provider, guarantee quota protection or replace time-critical monitoring.

Keep the listing free while validating adoption and compatibility. Listing content should not link to the repository. No seller onboarding, publication, pricing changes or payouts are performed by this project. Before a paid listing, confirm payout availability and relevant work authorization. The repository and this adaptation remain MIT licensed; include the license notice in every distribution.

## Next candidates

Convert other recipes individually only after checking that each can be performed in the buyer's agent without creator-operated services, bundled dependencies, private credentials or automatic unapproved side effects. Keep original docs intact. Package a multi-skill collection only after testing the individual skills. Do not claim that Muse-specific connectors are universally available.

Official packaging reference: https://www.agensi.io/docs/packaging
