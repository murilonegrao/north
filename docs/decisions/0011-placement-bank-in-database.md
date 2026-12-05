---
title: "Decision record 0011 — Placement item bank in the database, with rotation and item statistics"
status: accepted
date: 2026-11-22
supersedes: "0008/T21 (item bank as YAML in the repo); BR-19 in part (answers are sent to the server to be scored); NFR-18 in part (validation at approval instead of CI); FR-28 in part (form drawn from the bank)"
---

# 0011 — Placement item bank in the database, with rotation and item statistics

The YAML bank ships whole inside the page, answers included, and changes only with a deploy. The author wants a bank that grows every week and a test that feels different on each attempt. This record moves the bank to Postgres, draws a new form per attempt and keeps simple statistics per item. It stays simple on purpose: no account, no session, nothing stored about the person.

## Decisions

| # | Decision | Exact consequence |
|---|---|---|
| S1 | **Bank in Postgres** | Tables `placement_passages` and `placement_items` (fields as in the YAML schema, plus `status` ∈ `draft`, `approved`, `retired`). Editing an approved item creates a new version; the old one is retired, not deleted. The current YAML files become the seed: they move to `data/placement/seed/`, are read only by an idempotent import job (so a fresh database can be filled) and no longer ship in the page; the database is the source from then on |
| S2 | **A new form per attempt** | `GET /api/placement/form` draws per skill and band: grammar 6, vocabulary 6, reading 1 passage with its 4 items (64 items, about 30 minutes). Within each skill and band, an item's chance is weighted by `1 / (1 + served)`, so new and rarely shown items come up more. The form carries no answers |
| S3 | **Scored on the server, result at once** | `POST /api/placement/score` takes the form and the answers and returns the bands (same rule as FR-29) and the explanations of the missed items. Nothing about the person is stored; the body is never logged; requests are rate-limited per IP. The browser keeps the result as today (FR-35) |
| S4 | **Counters per item version** | `served`, `answered`, `correct`, `skipped`, picks per option, and `correct` per overall band of the form. Aggregated only, never a row per person. Admin page per item; an item is flagged for review after 30 answers when its rate does not fit its band, when higher bands do not do better than lower ones, or when a wrong option is picked more than the right one |
| S5 | **Weekly batches as drafts** | New items are written in working sessions and enter as `draft`; only the author approves them in the admin. Approval runs the checks of the current validator. Items stay original (NFR-18, 0008/T24) |
| S6 | **Not now** | Result by email, history across attempts, the "have you taken an official test?" question, and affiliate links to English courses. Affiliate links, when they come, are labelled as such and kept apart from sourced data |

## Propagation

- SRS 2.3: FR-28, BR-19 and NFR-18 changed; new FR-40 (admin review and statistics).
- Execution plan: E1 gets a placement bank step.
- The reading section written for the YAML bank goes in as part of the seed.
