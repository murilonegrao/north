---
title: "API contract v0 — placement test"
version: 0.1
status: accepted
date: 2026-11-22
---

# API contract v0 — placement test

Record 0011 (S2, S3): a new form per attempt, drawn from the bank in the database, and scored on
the server. No account and no session; nothing about the person is stored (BR-19). Both
endpoints are rate-limited per client address (`429` with `Retry-After`) and answer with
`Cache-Control: no-store`.

## `GET /api/placement/form`

Query parameter (optional): `avoid`, comma-separated item ids the browser has seen lately (it
keeps the last 200). They are drawn again only when a band runs short.

Per skill and band A2–C1: grammar 6 items, vocabulary 6, reading 1 approved passage with up
to 4 of its items. Within a skill and band, an item's chance is weighted by
`1 / (1 + served)`. Each drawn item's `served` counter goes up by one.

```json
{
  "token": "eyJpIjpbWyJnci1hMi0wMSIsMV1dLCJ0IjoxNzY0MDAwMDAwfQ.k3…",
  "expires_in": 10800,
  "bank_version": "1.0",
  "form_id": "3f9a1c0b7e21",
  "count": 64,
  "minutes": 34,
  "sections": [
    { "skill": "grammar", "items": [
      { "id": "gr-a2-01", "passage_id": null, "prompt": "She ___ to work by bus every day.",
        "options": ["go", "goes", "going", "is go"] } ] },
    { "skill": "reading", "items": [
      { "id": "re-a2-01", "passage_id": "re-p01", "prompt": "…", "options": ["…", "…", "…", "…"] } ] }
  ],
  "passages": { "re-p01": { "id": "re-p01", "title": "A note from the landlord", "text": "…" } }
}
```

- Items carry no answer or explanation. The band is not a field, but it is readable in the id.
- Sections come in this order: grammar, vocabulary, reading (listening joins when its audio exists). Items within a section are in band order.
- `token` is a stateless HMAC-signed list of the drawn `(id, version)` pairs and the time it was issued. It is valid for 3 hours and may be scored more than once.
- `503` when the bank has no approved items.

## `POST /api/placement/score`

```json
{ "token": "…", "answers": [1, null, 0, 3] }
```

`answers` has one entry per item, in form order: the option index (0–3), or `null` when the item was skipped.

```json
{
  "bands": { "grammar": "B2", "vocabulary": "B1", "reading": "B2" },
  "overall": "B2",
  "bank_version": "1.0",
  "form_id": "3f9a1c0b7e21",
  "item_ids": ["gr-a2-01", "…"],
  "missed": [
    { "id": "gr-b2-03", "skill": "grammar", "passage_id": null, "prompt": "…",
      "right_option": "had been", "explanation": "…", "skipped": false }
  ]
}
```

- Bands follow FR-29: per skill, the highest band with at least 70% right whose lower bands all pass. Overall is the median of the skills, the lower middle when the count is even. Levels are `below_A2`, `A2`, `B1`, `B2`, `C1`.
- A skipped item counts as wrong in the score. The counters keep it apart, as `skipped`, not as a wrong answer.
- Each item version's counters are updated: answered, correct, skipped, the pick per option, and answered and correct for the overall band of this form. Nothing else is stored, and the request body is never logged.
- Errors: `410` when the token is expired or invalid, or refers to items that no longer exist (the browser offers a new test). `422` when the number of answers is wrong or an answer is out of range.
