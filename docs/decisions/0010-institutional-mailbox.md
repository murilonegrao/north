---
title: "Decision record 0010 — Institutional mailbox now, own email marketing later"
status: accepted
date: 2026-11-22
supersedes: "FR-27 'no email to the public' for institutional requests"
inputs: [docs/elicitation/round-4-email.md, docs/sources/email-sending.md, docs/sources/email-law.md]
---

# 0010 — Institutional mailbox now, own email marketing later

The author answered the round-4 questionnaire (Q40–Q61, 2026-11-22) and then narrowed it in conversation. Three things are kept apart: the **engine** (the tool), the **mailboxes** (sending infrastructure) and the **strategy** (who gets what, when, under which rules). The research found that marketing SaaS forbids list-sourced contacts; that binds only contacts uploaded to those platforms.

What North needs **now** is a mailbox it can use like an API: send to an institution and receive its reply, with the reply tied to the institution and usable as a source. Email marketing (automated funnels) comes **later**, built in North rather than adopting Mautic, because there is time to build it and one stack is easier to keep. Admin notices stay as in record 0007.

## Decisions

| # | Decision | Exact consequence |
|---|---|---|
| M1 | **Institutional mailbox, built in North** | A dedicated Hostinger mailbox with a role name (not a person). The worker sends through it by SMTP and reads it by IMAP. No external email tool |
| M2 | **Admin features** | Write to one institution or a batch from a template; a thread per institution with what was sent and received; link a reply to a program field so it becomes a `correspondence` source (BR-15), stored privately; unmatched mail listed for a manual match; mail is never deleted from the mailbox |
| M3 | **Recipient** (Q43 a) | The international office's role address taken from the institution's own site (URL and date kept); a list contact from `institution_contacts` only when none is found |
| M4 | **What every message carries** (Q44 a) | Who North is, why it writes, where the address came from, a privacy-page link and one line to refuse further messages (GDPR Arts. 14, 21; LGPD Art. 18). No offer is ever mixed in: a data request is institutional, not commercial |
| M5 | **Refusals** (Q45 a) | A refusal is kept as a hash so a list reload never brings the address back; it stops every message North sends to that address. Mail the author writes by hand from a personal mailbox is outside North |
| M6 | **Batches, reminders and pacing** (Q46, Q47 b, Q48) | A batch is approved by an admin before it sends. Reminders and pacing are configurable; defaults: one reminder after 7 business days, close after 14 more, weekdays 09:00–16:00 campus time, 50 new requests a day, 5 an hour per recipient domain, always under the mailbox's daily limit |
| M7 | **Records** (Q49 a, Q51 a) | Every message sent and received is in the audit log. Request and reply bodies are kept while a published value cites them, otherwise 24 months after the thread closes; refusal hashes are kept as long as the address could be written to |
| M8 | **No tracking** | No open or click tracking on institutional mail |
| M9 | **Paperwork before the first request** (Q52 a) | A written legitimate-interest assessment, a record of processing and a privacy-page section on institution contacts (sources, purpose, how to refuse) |
| M10 | **Email marketing later, built in North** (Q41, Q55 a) | When marketing starts, North builds its own manager aimed at automated funnels (segments from North's data, campaigns, sequences, double opt-in, one-click unsubscribe, consent proof). It stays out of the plan until the author starts it. Commercial mail will be a separate stream and mailbox from institutional requests (Q53 note); user subscriptions will be email-only with double opt-in (Q58 a). The other round-4 answers (Q56, Q57, Q59, Q60, Q61) are kept in the elicitation note as inputs for that round |

## Needed from the author before production

- The mailbox on Hostinger and its plan (daily limit 1,000 or 3,000).
- In `k3s-gitops`: worker egress on port 993 (IMAP) and a sealed secret with the mailbox login.

## Open

- Postal address for future commercial mail (Q54).
- The research note recommended extending North for every stream; Mautic was briefly chosen in conversation and then dropped in favour of building in North later.
