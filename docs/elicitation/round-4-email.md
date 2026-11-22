---
title: "Elicitation round 4 — Email manager (institutional and commercial email)"
type: elicitation
status: answered (record 0010, SRS 2.2): institutional mailbox built in North now; email marketing later, built in North (Mautic considered and dropped)
level: M
created: 2026-11-22
---

# Elicitation round 4 — Email manager

This file follows the author's requirements-engineering framework (phases 0–7 with exit gates), at rigor level M with the F-level habit of citing every rule, because three legal regimes and the mailbox providers' rules are involved. It covers phases 0–5 and stops at the closed questions. When they are answered, a new decision record (the next free number after 0009) fixes the choices and `requirements.md` gets the new requirements; record 0007 stays valid for admin email.

Source notes written for this round: [`docs/sources/email-sending.md`](../sources/email-sending.md) (infrastructure, deliverability, tools, prices) and [`docs/sources/email-law.md`](../sources/email-law.md) (CAN-SPAM, Irish ePrivacy, GDPR, LGPD). Numbers below come from those files; each line there carries its URL and the date read (2026-11-22).

## 1. Framing (phase 0)

**Request as it came** (translated from Portuguese), sponsor, 2026-11-22, chat:
> "Both [institutional data requests and commercial outreach]. Start with the first and move to the second if there is an opening. But we definitely need something close to a manager like Mautic or ActiveCampaign, to control unsubscribes and everything. Gather the requirements for including an email manager, also for the users, with log, automation, records, unsubscribe and everything, able to send commercial or institutional email."

**Why / what for**

- Why is it needed? → Many fields that decide eligibility exist only in the institution's hands. The I-20 for a specific program (R11, BR-06) is the clearest case: a written reply from the international office is the official source, and today nothing asks for it, follows up or files the answer. Later, North wants to tell its users about changes (new programmes in their field, ILEP ending) and, if there is an opening, offer something commercial to institutions.
- What happens today without it? → The admin would write from a personal mail client: no record of who was asked what, no reminder, the reply lives in an inbox outside North (BR-15 requires it stored privately), no way to honour an "unsubscribe" across messages, and the same contact can be written to twice. Record 0007 sends only admin notices: no unsubscribe, bounce or reply handling.
- Who suffers? → The researcher, who sees `unknown` where one email could give `confirmed_official`; the curator, who does the work by hand; the institution staff, who could get repeated or unwanted mail; and the author, who carries the legal risk (CAN-SPAM up to $53,088 per email; Irish fines up to €250,000; LGPD sanctions) and the reputation risk of the shared `harpia.info` domain.

**Problem** (one sentence, no technology): North cannot ask institutions for the facts only they hold, follow up, keep their answers as dated private sources, or keep its future users informed, while proving that nobody receives mail they refused.

**Measurable objectives** (numbering continues SO1–SO9):

- SO10: for a program with an unknown field that only the institution can confirm (first: `immigration.i20_issued_for_program`), the admin starts a request in at most 2 minutes of work; 100% of replies to North requests are linked to the right institution and request automatically or listed for a manual match within one worker pass; a linked reply can become a `correspondence` source in one action.
- SO11: zero messages to a suppressed address (contract test plus an audit query over the log); an opt-out takes effect before the next send pass and never later than 2 days; per stream over 30 days, hard-bounce rate under 2% and complaint rate under 0.1% (Gmail asks under 0.1%, ceiling 0.3%).
- SO12 (later slice): a site user subscribes to named topics with double opt-in, changes or leaves them in one action without an account, and North holds proof of consent for 100% of active subscriptions (LGPD Art. 8 §2; S.I. 336/2011 Reg. 13(14)).

**Expected benefits:** more `confirmed_official` values at the cost of one email each; a private, searchable record of every exchange with each institution; one suppression list that protects people and the domain; a base for user alerts without adopting a second product.

**Project context:** own product (the team reads the market) **and** normative imposition (anti-spam and data-protection law in three jurisdictions, plus the de-facto rules of Gmail, Yahoo and Microsoft and the acceptable-use policies of every sending service).

**Rigor level:** M, citing the rule for every legal requirement. Signals of a higher level are present (personal data, regulators); the response is the legal checks listed in Q52, not a full F-level document.

**Initial scope** (slices; the sponsor confirms the order in Q40):

| Slice | In | Out (this round) |
|---|---|---|
| M1 Institutional requests | one-to-one data requests to institutions, a short sequence (request → reminder → close), replies filed as private correspondence and usable as sources, suppression and opt-out, bounces, full log, approval, throttling | bulk sends, HTML, tracking |
| M2 Commercial outreach to institutions | only if Q53 allows it: B2B offers to institutions' work addresses with the legal footer | any import into a marketing SaaS (§4.1) |
| M3 User subscriptions and notices | email-only subscriptions by topic with double opt-in, preference page, alerts on followed programmes and list changes | accounts with passwords (unless Q58 says otherwise) |
| M4 User newsletters and automation | digests, product news, journeys | SMS, WhatsApp, push |

**Known constraints**

| ID | Type | Constraint | Origin |
|---|---|---|---|
| C-06 | project | one developer, part time | SRS |
| EM-C-01 | process | the web process only queues; it never talks to a mail server or provider; links use `NORTH_PUBLIC_URL` | record 0007/E1, E6 |
| EM-C-02 | project | cluster changes are made by the author in `k3s-gitops`, never from this repository | memory "one Claude per repo", `docs/deploy.md` |
| EM-C-03 | normative | contacts from official lists are admin-only, audited, replaced on each new list, never in the repo or a public surface | record 0009 |
| EM-C-04 | normative | correspondence used as a source is stored privately; the public side shows only "written reply from the international office, <date>" | BR-15, NFR-10, record 0002/K9 |
| EM-C-05 | normative | CAN-SPAM, S.I. 336/2011 Reg. 13, GDPR, LGPD (see `sources/email-law.md`) | law |
| EM-C-06 | project | Hostinger mailbox: 1,000 (Business Starter) or 3,000 (Standard/Premium) messages a day per mailbox, 100 recipients per message, mass mail only to opted-in lists | Hostinger support pages |
| EM-C-07 | project | AWS account budget alert at $5/month | k3s-gitops `docs/aws.md` |

**Gate 0:** problem written without a solution ✅ · objectives verifiable ✅ (SO10–SO12) · rigor chosen ✅.

## 2. Information sources (phase 1)

### 2.1 Stakeholders and user classes

| Stakeholder (role) | Representative | User class | Involvement | Interest |
|---|---|---|---|---|
| Sponsor | project author | — | controls the result | confirmed data; an opening for revenue; no legal or domain trouble |
| Admin / sender | author | favored | controls | send, follow up, file replies with little effort |
| Curator | author | favored | controls | a reply turns into a source without copying by hand |
| Researcher (site user) | author (persona, SRS §2.4) | favored, indirect beneficiary in M1; direct in M3 | controls (first user) | fewer `unknown`; useful alerts, no spam |
| International office / DSO staff | none (public role) | indirect, **data subject** | informed | answer once, not be chased; be removed when asked |
| School administrators listed by DAPIP, ILEP, TrustEd | none | indirect, data subject | informed | same; often the wrong person for an I-20 question |
| Mailbox providers (Gmail, Yahoo, Outlook) | published sender rules | indirect (gatekeeper) | informed | authenticated, wanted mail |
| Sending services (Hostinger, SES, ESPs) | acceptable-use policies | indirect (system) | informed | opted-in recipients, low complaints |
| Regulators (FTC, Irish DPC, ANPD) | the texts in `email-law.md` | indirect | informed | the rules followed and provable |
| Spammer or attacker | — | not favored | — | must not use North to send, enumerate subscribers or forge unsubscribes |
| Other apps on `harpia.info` | the cluster's other services | indirect | informed | domain reputation kept |

**Who validates the baseline:** the sponsor. **Classes without a real representative:** institution staff and future users other than the author. Risk recorded; the replies and opt-outs of the first 50 requests are the first real evidence.

### 2.2 Documents and systems

- **Project:** records 0006 (roles, audit log, Postgres queue, worker), 0007 (outbox, Hostinger SMTP, plain text, no tracking, admin-only), 0009 (private `institution_contacts`); SRS 2.1 (FR-25, FR-27, NFR-09, NFR-10, BR-06, BR-09, BR-15, R11, R13); `docs/uml-model.md`; `backend/north/mail/`; `deploy/k8s/admin/` (worker egress 443 and 465 only); `docs/deploy.md`.
- **Systems:** the sending domain's public DNS (SPF Hostinger only, DMARC `p=quarantine` with no `sp=` tag, so subdomains inherit it); the cluster's Cloudflare tunnel (the only ingress) and existing AWS account with Crossplane (k3s-gitops `docs/aws.md`, read only).
- **External:** Hostinger limits and mass-mail policy; Gmail, Yahoo and Microsoft sender rules; RFC 8058; Amazon SES pricing, sandbox and AUP; Postmark pricing; listmonk and Mautic docs; Brevo and Mailchimp acceptable-use policies; ActiveCampaign prices (secondary); the FTC CAN-SPAM guide; S.I. 336/2011 (downloaded text); GDPR; LGPD; ANPD resolutions 19/2024 and 32/2026; EU adequacy decision for Brazil.

**Gate 1:** every user class has a representative or persona ✅ (data subjects represented by the law texts; risk recorded) · sources listed ✅ · baseline validator defined ✅.

## 3. Elicitation plan (phase 2)

| # | Technique | Why | Output |
|---|---|---|---|
| S10 | Document analysis: law, provider rules, vendor docs and policies | normative context; numbers before deciding | `sources/email-law.md`, `sources/email-sending.md` |
| S11 | Analysis of the existing system: mail module, decision records, deploy manifests, public DNS | what already exists and what the cluster allows | §4.2, §5 |
| S12 | Closed-question questionnaire, round 4 | only the sponsor decides scope, risk and legal posture; the answers must stay written | §6, then a decision record |
| S13 | Prototype of the admin screens (request composer, conversation view, suppression list), validated by tasks with the sponsor | the sponsor recognizes a usable flow when they see it | after the record |
| — | Interviews with international offices | not run: the first M1 requests are the field evidence | — |

Phase 3 (preparation) was the vocabulary work: the glossary in §5.9.

**Elicitation risks:** "something like Mautic" pulls the scope towards a full marketing suite before one request has been sent → slices M1–M4, Won't list written; the law is read by an engineer, not a lawyer → items marked "to confirm" and Q52; the ESP policies forbid list-sourced contacts → found early, shapes Q41/Q53; shared domain reputation → isolation in Q57.

**Gate 2:** ≥ 2 techniques with a reason ✅ · order defined ✅ · risks listed ✅.

## 4. What the sources say (phase 4)

Session S10–S11, 2026-11-22.

### 4.1 Build vs integrate

| Criterion | Extend North's outbox | listmonk on the cluster | Mautic on the cluster | Marketing SaaS (ActiveCampaign, Brevo, Mailchimp) |
|---|---|---|---|---|
| Segments by institution, country, role, unknown field | native: queries over North's own tables | lists and SQL segments over its own copy of subscribers; no institutions or programmes | segments over its own contacts and companies | segments over its own copy |
| Templates | plain text in locales (0007/E4); needs versioning and preview | yes (HTML and plain), per campaign | yes, builder | yes, builder |
| Sequences / automation | to build: sequences as job kinds in the existing queue | **none documented** (campaigns to lists only) | visual campaign builder | yes (ActiveCampaign Starter caps 5 actions per automation) |
| Suppression and unsubscribe | to build: list + RFC 8058 endpoint | blocklist, one-click header | do-not-contact list, preference centre | yes |
| Preference centre | to build (M3) | basic (subscriber preferences) | yes | yes |
| Bounces and complaints | to build: DSN parsing by IMAP; SES via SQS | SES/Postmark/others webhooks, POP3 | monitored inbox (`mautic:email:fetch`), transport webhooks | yes |
| **Replies as correspondence** | to build, fits BR-15 directly | not handled | not as correspondence | in the vendor's inbox, outside North |
| Audit in `audit_log` | native | separate log | separate log | vendor log |
| Sync with `institution_contacts` | none needed | sync job; second copy of contacts against 0009/P1–P4 | same | **not allowed**: Brevo and Mailchimp forbid "publicly available" or third-party lists; SES and AWS forbid "unsolicited mass email" |
| Database / runtime | Postgres, the existing worker | Postgres (fits), one Go process | MySQL 8.4 / MariaDB 10.11+ (new engine), PHP 8.2+, 5 required cron jobs | none |
| Cost at North's scale | $0 beyond hosting | $0 licence | $0 licence, more RAM and ops | ActiveCampaign Plus ≈ $49/month for 1,000 contacts (yearly); Brevo Starter from $9/month for 5,000 emails; Mailchimp Standard from $20 (*secondary*) |
| Data residency | the cluster | the cluster | the cluster | vendor's (US for most; Brevo EU) |
| Maintenance for one part-time dev | code to own, in the stack already tested | an extra service to upgrade; no automation | heavy: PHP stack, MySQL, crons, upgrades | low ops, but a second contact database and policy risk |

**Reading.** The institutional stream (M1) is one-to-one, low volume, reply-centred and built on contacts that no ESP accepts; none of the managers files replies as sources. That points to extending North. A manager earns its place only for M3/M4 newsletters with rich editing; listmonk is the only one that fits the stack (Postgres) and could be added then. Mautic is a second application with its own database engine for features (journeys, scoring, landing pages) not asked for.

### 4.2 Sending infrastructure and deliverability

- **What exists.** The sending domain has SPF for Hostinger only (`~all`), DKIM selector `hostingermail1`, and DMARC `p=quarantine` with relaxed alignment and no `sp=` tag, so every subdomain inherits `quarantine`. `north.harpia.info` has no mail records. Another app on the cluster sends from the same domain.
- **Hostinger mailbox.** 1,000 messages a day (Business Starter) or 3,000 (Standard/Premium), per mailbox, rolling 24 h, inbound and outbound counted separately; 100 recipients per message; no published hourly limit; mass mail only to opted-in lists; mailboxes that break the policy can be blocked. No bounce webhook: bounces arrive as DSNs; replies arrive by IMAP. Plan of the North mailbox **not verified**.
- **Volume estimate.** M1 contacts only institutions behind programmes a user shortlisted or a slice the author picks (record 0008/Q22): tens to a few hundred messages a month. Universe: DAPIP 10,376 institutions with an administrator column; ILEP 77 providers; TrustEd 6,784 programme rows with a contact. Even all of DAPIP over a month is under 350 a day, well under the mailbox limit; the limit is not the constraint, reputation is.
- **Mailbox-provider rules.** All senders: SPF or DKIM, reverse DNS, TLS, spam rate under 0.3%. Bulk senders (about 5,000 a day to Gmail; **subdomains count with the primary domain**): SPF and DKIM, DMARC, alignment, RFC 8058 one-click and a visible link for marketing mail, honour within 48 h (Gmail) or 2 days (Yahoo). North will not reach the bulk threshold soon; meeting it from the start costs little.
- **RFC 8058.** HTTPS URI with an opaque token, `List-Unsubscribe-Post: List-Unsubscribe=One-Click`, both headers inside a DKIM signature, POST without cookies, no redirect. Whether Hostinger's DKIM signs those headers is **not verified**; SES signs messages it sends with Easy DKIM (header coverage to confirm in a test).
- **Dedicated services.** Amazon SES: $0.10 per 1,000 à la carte (Essentials plan $0.16, default for new accounts since 2026-07-21, switchable); sandbox 200 a day until production access (answer within 96 h), with an acknowledgement that recipients asked for the mail; regions `sa-east-1` and `eu-west-1`; bounces and complaints by SNS to an SQS queue the worker can poll over 443 (no new egress, no public webhook). Postmark: $15/month for 10,000, broadcast streams allowed. At 20,000 user emails a month SES costs about $2–3.20.
- **Streams.** Different purposes deserve different reputations: institutional one-to-one mail from a real mailbox that receives replies; user and commercial mail from a separate sender with its own DKIM and bounce domain, so a complaint spike cannot block the mailbox that other apps and the admin notices use.

### 4.3 Law (summary of `sources/email-law.md`)

- **CAN-SPAM (US):** covers commercial messages, **B2B included**: ad label, postal address, opt-out within 10 business days, opt-out working for 30 days. A data request with no promotion is not commercial; only the routing-information rule applies.
- **S.I. 336/2011 Reg. 13 (Ireland):** direct marketing email to natural persons needs consent (13(1)), except to an address that "reasonably appears" to be used in a commercial or official capacity, for a message about that activity (13(2)); to companies, stop when they object (13(4)); every message names the sender and a valid address to request that it stop (13(10)(c), 13(12)); each email is a separate offence; the sender must prove consent (13(14)).
- **GDPR:** legitimate interest with a written assessment; **Art. 14 notice at the first communication** when data came from a list; objection to direct marketing is absolute (Art. 21(3)); record of processing (Art. 30). Whether GDPR reaches North for Irish school staff (Art. 3(2)) and whether an EU representative is needed (Art. 27(2) "occasional" exemption) is unclear.
- **LGPD:** applies to everything North processes, because processing happens in Brazil (Art. 3 I); legitimate interest needs transparency (Art. 10 §2); objection (Art. 18 §2); consent must be provable by the controller (Art. 8 §2) and revocable at any time (§5); record of processing (Art. 37); transfers abroad need an Art. 33 basis (EU is adequate since January 2026; the US needs the ANPD standard clauses, mandatory since 2025-08-23).
- **Opt-out timing:** strictest common rule is **2 days** (Gmail 48 h, Yahoo 2 days, CAN-SPAM 10 business days).
- **Is a data request commercial?** Under CAN-SPAM, no, if nothing is promoted. Under Irish law, "direct marketing" is not defined in the regulation; a pure request is very likely outside it, but mixing in an offer makes it marketing. Under GDPR and LGPD it is processing of personal data regardless, so the notice and objection duties apply.

### 4.4 Users (future)

- Today there are no public accounts; the profile and placement result live in the browser (Q03, NFR-10). Any subscription puts the first personal data of the public on the server: NFR-10 and record 0007 ("public accounts deliberately left out") must change by a new record.
- Service messages (confirm a subscription, a change to something the user follows) differ from marketing (product news): different legal basis and headers.
- Consent proof needs: the address, topic, wording version, time of the request and of the double opt-in click. An IP address is optional extra proof and extra personal data.
- Privacy-friendly analytics: open pixels are personal-data processing and unreliable; click redirects reveal behaviour. Record 0007/E4 says "no tracking". Aggregate, per-campaign counts without per-person data are possible (e.g. a count of clicks on an un-personalised link).

### 4.5 Records and replies

- 0007 keeps sent rows 90 days and blanks bodies with live links. For institutional mail the message is evidence: the request and the reply must stay as long as a public value cites them (BR-15).
- Replies arrive in the mailbox. Matching by `In-Reply-To`/`References` to North's Message-ID works for real replies; a per-request token in the Reply-To local part would need plus-addressing support (not verified for Hostinger). Auto-replies are marked with `Auto-Submitted` (RFC 3834) and must not end a sequence. Inbound mail is untrusted: no HTML rendering, attachments not opened by the server.
- The right recipient for an I-20 question is the **international office (DSO)** (R11). DAPIP's administrator is usually the chief executive; IPEDS HD has a name and title but no email; ILEP/TrustEd give a programme contact. The international office's role address is on the institution's own site, which is an official source under C-05.

### 4.6 Automation

- Needed in M1: a fixed sequence per request (send → one reminder after N business days → close as "no reply"), stopped by a reply, a bounce, an opt-out, or the value becoming known from another source.
- Triggers: a programme shortlisted (in the browser today, so no server event) or a curation slice picked by the author with an unknown institution-held field. Without accounts, triggers in M1 come from the admin's own actions and curation slices.
- Throttling per stream and per recipient domain, quiet hours in the recipient's time zone (derivable from the campus location: US state/county, Europe/Dublin), and a human approval before anything goes to a new institution or to many people at once.

**Consequences for the model** (to be confirmed by the questionnaire): new private tables beside `email_outbox` — sender streams, templates (versioned), campaigns/sequences and their per-recipient state, message events, suppressions keyed by a hash of the normalised address (independent of `institution_contacts`, so a list reload never revives an opted-out address), inbound messages, and a `correspondence` record that a VerifiedValue can cite; a public unsubscribe endpoint in the web process that only writes a suppression row; transports per stream (Hostinger SMTP + IMAP now; SES later).

## 5. Analysis and organisation (phase 5)

Candidate IDs use the prefix `EM-` so they do not collide with SRS numbers assigned in parallel; the SRS update gives them final numbers.

### 5.1 Triage of what was said or read

| From | What was said / read | Is… | Became |
|---|---|---|---|
| sponsor | "something close to Mautic or ActiveCampaign" | disguised solution → need: lists, sequences, opt-out, log, without manual work | EM-FR-01…22, Q41, Q55 |
| sponsor | "control unsubscribes and everything" | FR + BR | EM-FR-08, EM-FR-09, EM-BR-01, EM-BR-02 |
| sponsor | "log, records" | FR + NFR | EM-FR-15, EM-FR-16, EM-NFR-SEG-04 |
| sponsor | "automation" | FR | EM-FR-04, EM-FR-05, EM-FR-07 |
| sponsor | "also for the users" | FR (later slice), BR | EM-FR-19, EM-FR-20, EM-BR-06 |
| sponsor | "commercial or institutional" | BR (classification) | EM-FR-02, EM-BR-03, EM-BR-04, Q44, Q53 |
| sponsor | "start with the first" | priority | Q40, MoSCoW |
| SRS R11, BR-15 | a reply from the international office is official for the I-20, stored privately | FR | EM-FR-13, EM-FR-14 |
| record 0007 | no tracking, plain text | constraint | EM-NFR-SEG-05, Q50, Q60 |
| record 0009/P4 | contacts replaced on each list | conflict with suppression | CF-02 |
| Brevo, Mailchimp, AWS policies | list-sourced contacts forbidden for bulk/marketing | constraint | EM-BR-09, §4.1 |
| GDPR Art. 14, LGPD Art. 10 §2 | notice at first contact | BR | EM-BR-05 |
| CAN-SPAM | postal address, ad label | BR | EM-BR-04, Q54 |
| sponsor (implied) | "send email like ActiveCampaign" open and click tracking | discarded for now: conflicts with 0007/E4 | Q50 |

### 5.2 Functional requirements (candidates)

Stability A/M/B = high/medium/low; arch. impact and risk A/M/B = high/medium/low.

| ID | The system shall… | Origin | MoSCoW | Stab. | Arch. | Risk | Depends on |
|---|---|---|---|---|---|---|---|
| EM-FR-01 | build a recipient set from North's data: institutions filtered by country, subdivision, source list, contact role, and programmes with a given field `unknown`; later, subscribers by topic | sponsor; 0009 | Must | A | M | B | 0009 |
| EM-FR-02 | classify every message as `service`, `institutional` or `commercial` before it is queued; the class fixes headers, footer, opt-out wording, approval rule and stream | law §4.3 | Must | A | A | M | — |
| EM-FR-03 | keep versioned plain-text templates per language with placeholders limited to institution and programme fields; show the exact rendered message for a real recipient and allow a test send to the admin before approval | 0007/E4; sponsor | Must | M | M | B | Q61 |
| EM-FR-04 | run a sequence per recipient (send → reminder after N business days → close), stopped by a reply, hard bounce, opt-out, or the requested value becoming known; show each recipient's step and next date | sponsor; §4.6 | Must | M | A | M | Q46 |
| EM-FR-05 | propose (never send) a request when a curation slice or an admin action leaves an institution-held field `unknown`, as a draft awaiting approval | sponsor; §4.6 | Should | M | M | B | EM-FR-06, Q47 |
| EM-FR-06 | require admin approval, with recipient count, a rendered sample and the stream, for the first message to an institution not written to before and for every commercial or many-recipient send; reminders inside an approved sequence go without new approval | law; reputation | Must | M | M | B | Q47 |
| EM-FR-07 | throttle per stream (daily cap, per recipient domain rate) and hold messages outside the recipient's quiet hours, using the campus time zone or the subscriber's declared one | §4.2, §4.6 | Must | M | M | B | Q48 |
| EM-FR-08 | keep a suppression list keyed by a hash of the normalised address, scoped `all` or per stream, checked when a message is queued **and** again just before sending; independent of contact reloads | law; CF-02 | Must | A | A | M | Q45 |
| EM-FR-09 | offer an opt-out in every non-service message: RFC 8058 one-click headers, a visible link to a page that confirms in one action without login, and recognise a reply asking to stop | RFC 8058; Gmail; Yahoo; CAN-SPAM; Reg. 13(12) | Must | A | M | M | EM-FR-08 |
| EM-FR-10 | provide a preference page (topics, language, stop all) reached by a signed link | sponsor (users) | Could now, Must in M3 | B | M | B | Q59 |
| EM-FR-11 | process bounces: parse DSNs (RFC 3464) from the mailbox and SES notifications from a queue; a hard bounce suppresses the address and flags the institution's contact as invalid for the curator; soft bounces retry and suppress after a threshold | 0007 gap; Gmail rules | Must | A | M | M | Q49 |
| EM-FR-12 | process complaints (SES feedback) by suppressing the address for every non-service stream | SES; Gmail | Should (with SES) | A | B | B | Q56 |
| EM-FR-13 | read the mailbox by IMAP, match replies to the request by `In-Reply-To`/`References`, store them privately as `correspondence` linked to institution, contact, request and programme; mark auto-replies (RFC 3834) without ending the sequence; list unmatched mail for a manual match | R11, BR-15 | Must | M | A | A | Q49 |
| EM-FR-14 | let the curator use a stored reply as the source of a value (`source_kind = correspondence`, `verified_at` = reply date), shown publicly only as "written reply from the international office, <date>" | BR-15, R13, 0002/K9 | Must | A | M | B | EM-FR-13 |
| EM-FR-15 | log every message and event (drafted, approved, queued, held, sent, deferred, bounced, complained, replied, opted out, skipped as suppressed) and show them per institution, per contact and per campaign | sponsor | Must | A | M | B | — |
| EM-FR-16 | write to `audit_log` every approval, template change, recipient-set creation, suppression change, contact read and export | 0006/X6, 0009/P2 | Must | A | B | B | — |
| EM-FR-17 | let the admin add a suppression by hand (a request received by phone or another address), with the reason | law | Must | A | B | B | EM-FR-08 |
| EM-FR-18 | export or erase everything held about an address on request, keeping only the suppression hash | LGPD Art. 18; GDPR Arts. 15, 17 | Should | A | M | B | — |
| EM-FR-19 | accept email-only subscriptions by topic with double opt-in and keep the consent record (address, topic, wording version, request and confirmation times) | sponsor (users); LGPD Art. 8 | Won't now, Must in M3 | B | A | M | Q58, Q59 |
| EM-FR-20 | notify subscribers of changes to what they follow (new programmes in a field, ILEP/TrustEd list changes and deadlines), as service or marketing per topic | sponsor | Won't now, Should in M3 | B | M | M | EM-FR-19 |
| EM-FR-21 | show per stream for 7 and 30 days: sent, hard bounces, complaints, replies, opt-outs; pause the stream automatically when hard bounces exceed 5% or complaints 0.1% of the last 200 messages | Gmail; SES | Should | M | B | B | — |
| EM-FR-22 | let the admin pause a stream, a campaign or one sequence immediately; paused messages stay queued and expire under the 0007/E3 rules for service mail | reputation | Must | A | B | B | — |
| EM-FR-23 | record an institution's role addresses (e.g. international office) taken from the institution's own site, with the page URL and date, as recipients distinct from the list contacts | R11; §4.5 | Should | M | M | M | Q43 |

### 5.3 Non-functional requirements (ISO/IEC 25010 pass)

| Characteristic | Applies? | ID | Requirement with number and condition | Origin | MoSCoW |
|---|---|---|---|---|---|
| Functional suitability | yes | EM-NFR-ADQ-01 | 100% of non-service messages carry sender identity, a working reply address, the opt-out line and (first contact) the privacy line; commercial ones also the ad label and postal address. Checked by a test over every template and by a pre-send validator that refuses the message | law | Must |
| Performance efficiency | yes | EM-NFR-DES-01 | an opt-out recorded at time T blocks every message whose send pass starts after T (pass every 5 s, 0007/E1); the unsubscribe endpoint answers in under 1 s at p95 with 20 requests/s; the suppression check adds under 10 ms per message | RFC 8058; Gmail 48 h | Must |
| Compatibility | yes | EM-NFR-COM-01 | transports per stream behind one interface (SMTP; SES API) chosen by settings; RFC 5322, RFC 8058, RFC 3834, RFC 3464 parsing; IMAP over TLS (port 993) | §4.2 | Must |
| Usability | yes | EM-NFR-USA-01 | admin screens in English and Brazilian Portuguese (0006/X7); a request to one institution from a programme page takes at most 3 screens; the unsubscribe and preference pages work without login, in the recipient's language when known (otherwise English), on a 360 px screen, and meet WCAG 2.2 AA | 0006/X7; NFR-14 | Must |
| Reliability | yes | EM-NFR-CON-01 | no duplicate message per (recipient, sequence step): an idempotency key enforced by a unique index; sequences resume after a worker restart; a provider outage on one stream never delays service messages (password reset links) on another | 0007/E1 | Must |
| Security | yes | EM-NFR-SEG-01 | contacts, messages, replies and suppression list readable only by `admin` through the admin API, each read audited; nothing in the public API, exports, data dump, logs or error messages | 0009, NFR-10 | Must |
| Security | yes | EM-NFR-SEG-02 | unsubscribe and preference links carry an opaque random token of at least 128 bits (or an HMAC of at least 128 bits); a wrong token gives the same answer as a right one (no enumeration of subscribers) | RFC 8058 §3.1 | Must |
| Security | yes | EM-NFR-SEG-03 | inbound mail is untrusted: stored as text, HTML never rendered in the admin, attachments not opened by the server and capped (e.g. 10 MiB per message), links shown inert | OWASP practice | Must |
| Security | yes | EM-NFR-SEG-04 | message events and approvals are append-only (same trigger as `audit_log`) | 0006/X6 | Must |
| Security (privacy) | yes | EM-NFR-SEG-05 | no open pixels, no per-recipient click redirects, no remote images (pending Q50) | 0007/E4 | Must |
| Security (privacy) | yes | EM-NFR-SEG-06 | retention per Q51, enforced by a scheduled job; suppression kept as a hash for as long as the address may be written to | GDPR Art. 5(1)(e); LGPD Art. 16 | Must |
| Security | yes | EM-NFR-SEG-07 | provider credentials (SMTP, IMAP, SES) only in the worker's sealed Secret; the web process holds none | 0007/E2, NFR-09 | Must |
| Maintainability | yes | EM-NFR-MAN-01 | streams, daily caps, quiet hours and reminder delays configurable by an admin without deploy; country-specific footer text and time-zone rules behind the country module interface (P8) | C-09 | Should |
| Maintainability | yes | EM-NFR-MAN-02 | tests for: class validator, suppression at queue and send time, RFC 8058 POST, DSN and auto-reply parsing on fixture messages with made-up addresses | CLAUDE.md | Must |
| Portability | yes | EM-NFR-POR-01 | changing a stream from Hostinger to SES (or back) is a settings change; North's tables hold no provider-specific identifiers beyond a nullable provider message id | §4.1 | Should |

### 5.4 Business rules (candidates)

| ID | Rule | Source | Stability |
|---|---|---|---|
| EM-BR-01 | An opt-out takes effect before the next send pass and never later than 2 days | Gmail FAQ; Yahoo; CAN-SPAM (10 business days) | A |
| EM-BR-02 | A suppression is never lifted by reloading a contact list; for institutions it is lifted only by a written request from that address; for users only by a new double opt-in | GDPR Art. 21(3); Reg. 13(4); LGPD Art. 18 §2 | A |
| EM-BR-03 | Institutional requests never contain commercial content; a message with any offer is commercial | CAN-SPAM primary-purpose test; Reg. 13 | A |
| EM-BR-04 | Every non-service message identifies North and gives a valid address to ask that mail stop; commercial messages also say they are an advertisement and give a postal address | Reg. 13(10)(c), 13(12); CAN-SPAM | A |
| EM-BR-05 | The first message to a contact taken from a list states who North is, why it writes, where the address came from, and links to the privacy notice | GDPR Art. 14(3)(b); LGPD Art. 10 §2 | A |
| EM-BR-06 | A user receives anything beyond service messages only after a double opt-in for that topic; consent proof is kept while subscribed and for a period after (Q51) | LGPD Art. 8; Reg. 13(1), 13(14) | M |
| EM-BR-07 | Commercial mail goes only to addresses that reasonably appear to be work or role addresses, about the institution's own activity; never to personal addresses without consent | Reg. 13(1)–(2) | A |
| EM-BR-08 | A reply from the international office about whether a programme gets an I-20 counts as `confirmed_official` (existing rule, reused) | R11, BR-06, BR-09 | A |
| EM-BR-09 | Contacts from official lists are never copied into a third-party marketing platform | record 0009/P1; Brevo, Mailchimp and AWS policies | A |
| EM-BR-10 | A hard bounce suppresses the address for all streams; a complaint suppresses it for all non-service streams | Gmail; SES practice | A |
| EM-BR-11 | At most one open request per institution and topic at a time; a new request waits until the previous one closes | sponsor (do not chase); reputation | M |

### 5.5 Constraints (project and process)

| ID | Type | Constraint | Origin | Negotiable? |
|---|---|---|---|---|
| C-06 | project | one developer, part time | SRS | no |
| EM-C-01 | process | the web process only queues; providers are reached only by the worker | 0007/E1 | no |
| EM-C-02 | project | `k3s-gitops` is changed by the author. **What would change there:** M1 — worker egress adds port 993 (IMAP over TLS) to `north-worker-egress`, a sealed Secret for the IMAP login (or the same `north-smtp` Secret extended). M3 with SES — no new egress (SES API and SQS on 443); an SES domain identity, a configuration set, an SQS queue and an IAM user for North declared through Crossplane (as the `Armazenamento` type does for S3), the key in a sealed Secret; DNS records for DKIM and the custom MAIL FROM at Cloudflare | `docs/deploy.md`, k3s-gitops `docs/aws.md` | no |
| EM-C-03 | process | English only in code and docs; message texts in locale files | CLAUDE.md | no |
| EM-C-04 | project | AWS budget alert at $5/month | k3s-gitops `docs/aws.md` | yes |
| EM-C-05 | project | Hostinger per-mailbox daily limit and mass-mail policy; SES sandbox and AUP | vendor pages | no |
| EM-C-06 | process | no personal data in the repo: fixtures use made-up names and `example.com` | CLAUDE.md, 0009/P3 | no |

### 5.6 Conflicts

| # | Between | Position A (origin) | Position B (origin) | How to resolve | Decision |
|---|---|---|---|---|---|
| CF-01 | tracking | marketing tools measure opens and clicks (sponsor's reference products) | "no tracking" (0007/E4) | sponsor | Q50 |
| CF-02 | suppression vs data minimisation | an objection must outlive contact reloads (law) | only the latest list is kept (0009/P4) | keep only a hash of the address plus scope and date, outside `institution_contacts` | Q45, Q51 |
| CF-03 | purpose of the contacts | 0009 allows contact "about its own programmes" | commercial outreach is a new purpose | sponsor; legitimate-interest assessment | Q53 |
| CF-04 | public accounts | 0007 and NFR-10: no personal data of the public on the server | user subscriptions (sponsor) | new decision record; SRS change | Q58 |
| CF-05 | one provider | 0007/E2: no third-party email API | a separate sender for user/commercial mail | sponsor | Q56, Q57 |
| CF-06 | the reference products | "like Mautic or ActiveCampaign" (sponsor) | those products cannot hold list-sourced contacts and do not file replies (§4.1) | sponsor | Q41, Q55 |

> [!danger] High priority + high architecture impact + not yet stable
> - **EM-FR-13 reply intake** (Must, arch. A, risk A): matching quality on real replies is unknown. Proof of concept: run the IMAP reader against the real mailbox (read-only) on the first 20 replies before building the screens.
> - **EM-FR-08 suppression model** (Must, arch. A): decide the hash and scope design (Q45, Q51) before any send; it is costly to change once addresses are stored.
> - **EM-FR-19 subscriptions** (arch. A, stability B): kept out of M1 on purpose.

### 5.7 Prioritisation (MoSCoW)

**Value phrase of the Must** (M1): the admin can send a data request to an institution, have North follow up once and close it, receive the reply linked to that institution and use it as a dated private source — with every opt-out and bounce honoured, end to end.

| Must (M1) | Should | Could | Won't (now) |
|---|---|---|---|
| EM-FR-01, 02, 03, 04, 06, 07, 08, 09, 11, 13, 14, 15, 16, 17, 22; all Must NFRs; EM-BR-01…05, 08…11 | EM-FR-05, 12, 18, 21, 23; EM-NFR-MAN-01, POR-01 | EM-FR-10 | EM-FR-19, 20 (M3); commercial sends until Q53/Q54; HTML email; open/click tracking; visual workflow builder; lead scoring, landing pages, forms; SMS/WhatsApp; any marketing SaaS holding list contacts |

### 5.8 Glossary of this round

| Term | Meaning | Not to be confused with |
|---|---|---|
| Stream | a sending identity with its own address, transport, caps and reputation (e.g. `institutional`, `users`) | a campaign |
| Message class | `service`, `institutional`, `commercial`: decides the legal footer and opt-out | stream (a class can use one stream) |
| Request | an institutional message asking an institution for a fact, with its sequence | a campaign to many |
| Sequence | the planned steps of one request: send, reminder, close | a Mautic "campaign" with branches |
| Suppression | an entry that stops mail to an address, for all streams or one | deleting the contact |
| Opt-out / objection | the person's request to stop; legal names: opt-out (CAN-SPAM), notify that they do not consent (Reg. 13), objection (GDPR Art. 21, LGPD Art. 18 §2) | unsubscribe from one topic only |
| Correspondence | a stored written reply that can be a source (BR-15) | the message log |
| DSN | delivery status notification: the bounce message a mail server returns | a reply |
| One-click unsubscribe | RFC 8058 headers that let the mail client unsubscribe with one POST | the visible link in the body (both are needed) |
| Service message | mail the person needs because of something they did or asked (confirm subscription, password) | transactional/relationship under CAN-SPAM, which is narrower |

**Gate 5:** everything classified ✅ · every requirement has an origin ✅ · conflicts have an owner (the sponsor, through Q40–Q61) ✅ · MoSCoW done and the Won't written ✅.

## 6. Questions for the sponsor (phases 4–5)

Session S12. Closed questions; each can be read alone. The recommendation is marked ★. Numbering continues round 3 (Q13–Q34); Q35–Q39 are left free. **Batch A (Q40–Q52) is needed to start M1. Batch B (Q53–Q61) can wait until M2 or M3 is next.**

### Batch A — needed for institutional requests (M1)

**Q40 — Order of the email slices.** The sponsor asked for institutional and commercial email and for users; one developer cannot build all at once.
- **A ★** M1 institutional requests → M3 user subscriptions → M2 commercial outreach → M4 newsletters. Effect: the first value is confirmed data; legal exposure grows step by step; commercial waits until the domain has a sending history.
- **B** M1 → M2 → M3 → M4. Effect: commercial outreach sooner, before user features; needs Q53/Q54 answered now.
- **C** M1 only for now. Effect: smallest build; everything else is a new round.

**Q41 — Engine for institutional email.** "Something like Mautic or ActiveCampaign" was named, but those tools cannot hold contacts taken from official lists (their policies forbid it) and do not file replies as sources.
- **A ★** Extend North's outbox and worker into a small email manager (streams, sequences, suppression, IMAP replies, log). Effect: one database, the audit log and record 0009 rules apply as they are; more code to own.
- **B** Run listmonk beside North and sync contacts to it. Effect: a ready campaign UI and bounce handling; no sequences, no reply filing; a second copy of the private contacts that 0009 would have to allow.
- **C** Run Mautic. Effect: visual journeys; a PHP application with MySQL/MariaDB (a new engine on the cluster) and five cron jobs; same contact-copy issue.
- **D** A marketing SaaS. Effect: not usable for list-sourced contacts under Brevo's and Mailchimp's policies; data outside the cluster.

**Q42 — Mailbox for institutional requests.** Institutional mail should come from a real mailbox that receives replies.
- **A ★** A dedicated Hostinger mailbox for North on the main domain (a role name, not a person), SMTP for sending and IMAP for replies; daily cap set well under the plan limit (1,000 or 3,000 a day). Effect: replies land where North reads them; uses the existing SPF, DKIM and DMARC; worker egress needs port 993 (k3s-gitops change).
- **B** The same mailbox the admin notices use (record 0007). Effect: no new mailbox; notices and replies mixed; a block on the mailbox stops password resets too.
- **C** Amazon SES for sending, Hostinger only for replies. Effect: better bounce data; one-to-one requests sent through an ESP that asks for opted-in recipients; more setup.

**Q43 — Who receives a data request.** DAPIP lists the chief administrator, IPEDS has no email, ILEP/TrustEd list a programme contact; the I-20 answer belongs to the international office (R11).
- **A ★** The international office's role address taken from the institution's own site (URL and date kept, EM-FR-23); list contacts only when no office address is found. Effect: right person, fewer forwards; a small curation step per institution.
- **B** Always the list contact. Effect: no curation; many requests land with a president or a programme officer.
- **C** Both at once. Effect: faster answers sometimes; looks like bulk mail and doubles the opt-out surface.

**Q44 — Is a data request "commercial"?** Under CAN-SPAM a request with no offer is not commercial; under Irish law it is very likely not direct marketing; GDPR/LGPD still apply.
- **A ★** Treat it as `institutional`, never mix an offer into it, and still include identity, purpose, where the address came from, a privacy link and a one-line "reply 'stop' or use this link and we will not write again". Effect: honest, low-risk messages; no postal address needed.
- **B** Treat every message as commercial (full CAN-SPAM footer with postal address and ad label). Effect: maximum caution; a data request that reads like an advertisement and gets fewer answers.

**Q45 — Scope of an opt-out.** Streams can have separate opt-outs or one.
- **A ★** Two scopes: "stop this kind of mail" (per stream) and "stop everything"; an opt-out from institutional requests also stops commercial mail; a commercial opt-out does not stop data requests, but the link offers "stop everything" in one click. Stored as a hash, outside the contact table. Effect: meets CAN-SPAM, Reg. 13 and GDPR Art. 21; keeps the data channel open where the person allows it.
- **B** Any opt-out stops everything. Effect: simplest and safest; one commercial opt-out ends data requests to that office.
- **C** Per stream only. Effect: most flexible; a person must opt out twice to stop all mail.

**Q46 — Shape of a request sequence.**
- **A ★** Request → one reminder after 7 business days → close as "no reply" after 14 more; a reply, bounce, opt-out or the value becoming known stops it. Effect: polite; at most two messages per question.
- **B** Request → two reminders (7 and 14 business days) → close. Effect: more answers, more annoyance and complaint risk.
- **C** No reminders. Effect: simplest; fewer answers.

**Q47 — Approval and triggers.**
- **A ★** North proposes drafts (from a curation slice or a programme page with an unknown institution-held field); the admin approves each first message to an institution, seeing the rendered text; reminders inside an approved request go alone. Effect: no message leaves without a human; one click per institution.
- **B** Approve once per batch (one approval for all requests of a slice). Effect: faster for large slices; a mistake reaches many institutions.
- **C** Fully automatic for low-risk templates. Effect: no admin time; risky while the domain has no history.

**Q48 — Throttling and quiet hours (institutional).**
- **A ★** Send only Monday–Friday 09:00–16:00 in the campus time zone; at most 50 new requests a day at the start, raised by the admin after 30 days with bounce and complaint rates in range; at most 5 an hour per recipient domain. Effect: looks like a person writing; very low risk to the domain.
- **B** Business hours only, no daily cap beyond the mailbox limit. Effect: faster for big slices; spikes that Hostinger's policy warns against.
- **C** No quiet hours. Effect: simplest; messages arrive at night.

**Q49 — Replies and bounces from the mailbox.**
- **A ★** The worker reads the mailbox by IMAP every few minutes, files replies privately as `correspondence` linked by thread headers, parses bounces (DSNs), marks auto-replies, and lists unmatched mail for a manual match; it never deletes mail from the mailbox. Effect: SO10 met; new egress port 993; the mailbox password is used by the worker.
- **B** The admin forwards or uploads replies by hand. Effect: no IMAP; replies and bounces are missed or late.
- **C** Do not store replies; the curator copies the fact by hand. Effect: breaks BR-15's evidence trail.

**Q50 — Tracking.** Marketing tools count opens (pixels) and clicks (redirects); record 0007 says no tracking.
- **A ★** Keep "no tracking": measure delivered, bounced, complained, replied and opted-out only. Effect: no personal behavioural data; less marketing insight.
- **B** Aggregate click counts per campaign on un-personalised links, no per-person data. Effect: some insight; links go through North.
- **C** Per-person opens and clicks with consent (users only). Effect: full analytics; consent banners, more personal data, unreliable opens.

**Q51 — Retention.**
- **A ★** Institutional request and reply bodies: kept while any value cites them, otherwise 24 months after the request closes; message events: 24 months; service messages: 90 days as in 0007; suppression hash: kept as long as the address could be written to; unconfirmed subscriptions (M3): deleted after 7 days; consent proof: while subscribed plus 5 years. Effect: evidence kept for what is published; little else.
- **B** Everything 90 days, as in 0007. Effect: minimal data; replies used as sources would be lost.
- **C** Keep everything. Effect: simplest; against GDPR Art. 5(1)(e) and LGPD Art. 16.

**Q52 — Legal paperwork before the first request.**
- **A ★** Before M1: a short written legitimate-interest assessment and a record of processing (LGPD Arts. 10, 37; GDPR Arts. 6(1)(f), 30), a privacy page section for institution contacts (source lists, purpose, opt-out), and no EU representative for now on the "occasional processing" reading of GDPR Art. 27(2), revisited before M2 or EU users. Effect: the basics an authority would ask for; a known, recorded risk on GDPR Art. 3(2).
- **B** The same, plus a one-off review by a lawyer (Brazil and Ireland) before M1. Effect: the risk is checked; cost and time.
- **C** No paperwork until commercial mail. Effect: fastest; weak position if an institution complains.

### Batch B — needed before commercial outreach (M2) or users (M3)

**Q53 — Commercial outreach to institutions.** US law allows B2B commercial mail with an opt-out; Irish law allows it to work addresses about the institution's activity; every ESP forbids it for list-sourced contacts; 0009 allows contacting institutions "about their own programmes".
- **A ★** Only to institutions that asked for it or replied positively (e.g. asked to be featured or to correct data), from the institutional mailbox, one-to-one, with the full commercial footer. Effect: low risk; a small audience at first.
- **B** Cold B2B to work and role addresses, low volume from the mailbox, with the full footer and Q45 opt-outs; record 0009's purpose widened by a new record. Effect: a bigger audience; real complaint and domain risk; legal exposure per email.
- **C** Never. Effect: no risk; no commercial opening from email.

**Q54 — Postal address in commercial messages (CAN-SPAM).** A valid postal address is required; publishing a home address is personal data in every message.
- **A ★** Rent a registered PO box or private mailbox before the first commercial send. Effect: a monthly cost; no home address exposed.
- **B** Use a business address the author already has. Effect: no cost if one exists.
- **C** No commercial mail to US recipients. Effect: no address needed; US market out.

**Q55 — Engine for user mail (M3/M4).**
- **A ★** The same North email manager (EM-FR-19/20), plain text, topics and double opt-in in North's database. Effect: one place for consent, suppression and audit; no rich newsletter editor.
- **B** listmonk for user newsletters (Postgres, double opt-in, one-click), North keeps institutional mail. Effect: a ready newsletter tool; two suppression lists to keep in sync.
- **C** A SaaS (Brevo, for EU hosting). Effect: rich editor and automation; user data and consent outside the cluster; another account.

**Q56 — Sending service and region for user mail.**
- **A ★** Amazon SES in `sa-east-1` (São Paulo), à la carte at $0.10 per 1,000 (about $2 a month at 20,000 emails), bounces and complaints to an SQS queue the worker polls. Effect: data stays in Brazil (as the S3 choice in k3s-gitops); production access request needed; resources declared with Crossplane.
- **B** SES in `eu-west-1` (Ireland). Effect: EU hosting (Brazil and the EU recognise each other as adequate); same cost.
- **C** Postmark (broadcast stream), $15/month for 10,000. Effect: excellent deliverability tooling; US vendor, needs ANPD standard clauses.
- **D** The Hostinger mailbox. Effect: no new provider; one-click headers and bounce data weak; the mailbox policy and daily limit apply.

**Q57 — Sending domains.** The main domain's DMARC is `quarantine` and subdomains inherit it; Gmail counts subdomains with the primary domain for the bulk threshold, but reputation is still partly per subdomain.
- **A ★** Institutional mail from a mailbox on the main domain; user and commercial mail from a subdomain of `north.harpia.info` with its own DKIM and a custom MAIL FROM (bounce) subdomain; the parent DMARC stays as it is. Effect: user-mail complaints do not touch the institutional mailbox or other apps; DNS records at Cloudflare.
- **B** Everything on the main domain. Effect: simplest DNS; all apps share one reputation.
- **C** Buy a dedicated domain for North. Effect: full isolation and a clearer brand; cost and a domain with no history.

**Q58 — How users are identified (M3).** Today nothing about users is on the server (NFR-10).
- **A ★** Email-only subscriptions with double opt-in, managed through signed links; no password. Effect: minimal personal data; NFR-10 and record 0007 change by a new record.
- **B** Accounts with password (like the admin). Effect: saved programmes across devices; much more to secure and maintain.
- **C** No email for users; RSS or a public changelog. Effect: no personal data; fewer users reached.

**Q59 — Topics and consent proof (M3).**
- **A ★** Three topics to start — "new programmes in my field", "changes to the Irish lists (ILEP/TrustEd) and deadlines", "news about North" (the last one marketing, separate tick, never pre-ticked); proof = address, topic, wording version, request and confirmation times; no IP address. Effect: provable consent with little data.
- **B** One newsletter. Effect: simplest; people cannot choose and opt out more.
- **C** As A, plus IP address and browser string. Effect: stronger proof; more personal data.

**Q60 — Format of user mail.**
- **A ★** Plain text, as for admin mail. Effect: no tracking surface, accessible; less attractive.
- **B** Minimal HTML with a plain-text part, no remote images, Forja tokens. Effect: nicer digests; more template work and testing across clients.

**Q61 — Where templates live.**
- **A ★** Sequence templates (institutional requests, service messages) as versioned files in the repo, reviewed in pull requests; one-off campaign texts (M2/M4) in the database with versions and audit. Effect: legal footers reviewed like code; quick edits where they matter.
- **B** Everything in the database, edited in the admin. Effect: no deploy to change a word; footers can be broken without review.
- **C** Everything in the repo. Effect: maximum review; a deploy for every campaign.

### Summary

| # | Topic | ★ |
|---|---|---|
| Q40 | slice order | M1 → M3 → M2 → M4 |
| Q41 | engine, institutional | extend North's outbox |
| Q42 | mailbox | dedicated Hostinger mailbox, SMTP + IMAP |
| Q43 | recipient | international office role address from the institution's site |
| Q44 | data request class | institutional, not commercial, with identity/privacy/stop line |
| Q45 | opt-out scope | per stream + "stop everything"; institutional opt-out stops all |
| Q46 | sequence | one reminder after 7 business days, close after 14 more |
| Q47 | approval | drafts proposed, each first message approved |
| Q48 | throttle | weekdays 09–16 local, 50 new/day, 5/h per domain |
| Q49 | replies | IMAP intake, private correspondence, manual match list |
| Q50 | tracking | none |
| Q51 | retention | sources kept while cited, else 24 months; suppression hash kept |
| Q52 | paperwork | LIA + record of processing + privacy section; no EU rep for now |
| Q53 | commercial to institutions | only to those who asked |
| Q54 | postal address | rented PO box / private mailbox |
| Q55 | engine, users | North's own manager |
| Q56 | user sending service | SES `sa-east-1`, à la carte |
| Q57 | domains | institutional on main domain; users on a `north` subdomain |
| Q58 | user identity | email-only, double opt-in, signed links |
| Q59 | topics and proof | three topics, no IP |
| Q60 | user format | plain text |
| Q61 | templates | sequences in repo, campaigns in database |

**Gate 4:** every session has a record (S10–S11 in the source notes and §4, S12 in this section) ✅ · every finding has a source ✅ · gaps became questions ✅.

## 7. Not verified in this round

- The Hostinger plan of the mailbox North will use, and whether Hostinger's DKIM signature covers `List-Unsubscribe` and `List-Unsubscribe-Post`.
- Hostinger plus-addressing (for a per-request Reply-To token).
- ActiveCampaign and Brevo prices on their own pages (only review sites gave numbers); ActiveCampaign data residency.
- GDPR article texts were not re-read on EUR-Lex (it refused scripted access); Art. 3(2) reach over Irish school staff and the Art. 27 representative duty are open legal points.
- Whether "direct marketing" in S.I. 336/2011 could be read to cover a data request (the regulation does not define it; the Irish DPC FAQ page read did not address it).
- Resolution CD/ANPD 2/2022 article numbers for small processing agents.

**Next (phases 5–7):** with the answers, write the next decision record (email manager: streams, suppression, sequences, replies, and the change to 0007's "admin only" and NFR-10 if M3 is accepted), add the EM- requirements to `requirements.md` with final numbers, extend `uml-model.md` (tables and the request/reply sequence), tell the author what to change in `k3s-gitops` (EM-C-02), prototype the admin screens (S13), and validate with the sponsor to close the baseline.
