# Source: email sending, deliverability and email tools

Desk research for elicitation round 4 (`docs/elicitation/round-4-email.md`), session S10, 2026-11-22. Every number below was read on that date at the URL given. Prices from vendor pages change often; the ones marked *secondary* come from review sites because the vendor page did not render for a script, and must be checked by hand before any decision that depends on them.

## 1. What North sends with today

| Item | Value | Source |
|---|---|---|
| Path | `email_outbox` in Postgres → worker thread → SMTP `smtp.hostinger.com:465` with the domain mailbox | record 0007 E1–E2, `backend/north/mail/sender.py` |
| Format | plain text, `Auto-Submitted: auto-generated`, Message-ID on the sender's domain, no tracking | 0007/E4 |
| Retries | 1 min, 5 min, 30 min, 2 h; 5xx or fifth failure = `failed`; unsent after 24 h = `expired` | 0007/E3 |
| Missing for bulk | no `List-Unsubscribe` headers, no suppression list, no bounce or complaint intake, no reply intake, no per-recipient throttle | code read on 2026-11-22 |

**Public DNS of the sending domain** (`dig`, 2026-11-22; DNS hosted at Cloudflare):

| Record | Value (summary) | Consequence |
|---|---|---|
| SPF `harpia.info` | `v=spf1 include:_spf.mail.hostinger.com ~all` | only Hostinger is authorised; any new sending service must be added or must align by DKIM |
| DKIM | selector `hostingermail1` published | Hostinger signs; other selectors absent |
| DMARC `_dmarc.harpia.info` | `p=quarantine`, relaxed alignment (`adkim=r; aspf=r`), aggregate and failure reports to a role mailbox on the domain, **no `sp=` tag** | subdomains inherit `quarantine`; a new stream on a subdomain must pass aligned DKIM or SPF from day one |
| `north.harpia.info` | no TXT, no DMARC of its own | inherits the parent policy |
| Other | two `brevo-code:` verification TXT records | a Brevo account was verified on the domain in the past |

Another app on the same cluster also sends from a Hostinger mailbox on `harpia.info`: a reputation problem caused by North would hit it too.

## 2. Hostinger mailbox limits

| Plan | Messages per day (inbound and outbound counted separately) | Recipients per message |
|---|---|---|
| Business Starter | 1,000 | 100 |
| Business Standard | 3,000 | 100 |
| Business Premium | 3,000 | 100 |
| Free / trial / legacy free | 100 | 100 |

- Per mailbox, rolling 24 hours, **no hourly limit published**. Page metadata `dateModified` 2026-11-19. https://www.hostinger.com/support/4625828-parameters-and-limits-of-hostinger-email
- Mass mail policy (metadata 2026-10-29): "legal, solicited emails within your plan's sending limits", opt-in newsletters only, "avoid sudden spikes", SPF/DKIM/DMARC; "for large campaigns, use Hostinger Reach"; Hostinger "actively monitors email activity and can block mailboxes that violate these policies". https://www.hostinger.com/support/1583510-can-i-send-mass-mail
- No bounce or complaint webhook: bounces come back as delivery status notifications (DSNs) in the mailbox. Replies arrive in the same mailbox (IMAP).
- **Not verified:** which plan the North mailbox is on (check hPanel); whether Hostinger's DKIM signature covers `List-Unsubscribe` and `List-Unsubscribe-Post` (RFC 8058 needs both in `h=`).

## 3. Mailbox provider rules (Gmail, Yahoo, Outlook)

| Rule | Gmail | Yahoo | Outlook.com |
|---|---|---|---|
| All senders | SPF **or** DKIM; valid forward and reverse DNS; TLS; RFC 5322; spam rate under 0.3% (aim under 0.1%) | SPF or DKIM; forward/reverse DNS; RFC 5321/5322; complaints under 0.3% | SPF, DKIM, DMARC recommended for all |
| Bulk threshold | about 5,000 messages a day to personal Gmail accounts; **subdomains count with the primary domain**; bulk status is permanent | "bulk senders" (no number on the page) | more than 5,000 a day to consumer domains |
| Bulk extra | SPF **and** DKIM; DMARC at least `p=none`; From aligned with SPF or DKIM; one-click unsubscribe **and** a visible unsubscribe link for marketing and subscribed mail (not for transactional); honour within 48 h | SPF and DKIM; DMARC passing; aligned From; one-click (RFC 8058 POST "highly recommended", mailto acceptable); visible link; honour within **2 days** | SPF, DKIM and DMARC passing; non-compliant mail to Junk from 2025-05-05 |
| Source | https://support.google.com/a/answer/81126 and FAQ https://support.google.com/a/answer/14229414 | https://senders.yahooinc.com/best-practices/ | https://techcommunity.microsoft.com/blog/exchange/strengthening-email-ecosystem-outlooks-new-requirements-for-high-volume-senders/4399730 (announcement, April 2025; read through a search summary, enforcement wording differs between Microsoft and third parties) |

North will stay far below 5,000 a day for years, but the bulk rules are cheap to meet and the spam-rate ceiling applies to everyone. Treat them as the target from the first message.

### RFC 8058 one-click unsubscribe (https://www.rfc-editor.org/rfc/rfc8058.html)

- One `List-Unsubscribe` header with an **HTTPS** URI (mailto optional) and one `List-Unsubscribe-Post: List-Unsubscribe=One-Click`.
- The URI carries enough to identify recipient and list; it SHOULD be an opaque, hard-to-forge token verified by the server.
- At least one valid DKIM signature whose `h=` covers both headers.
- The endpoint accepts a POST without cookies or HTTP auth and must **not** answer with a redirect.

For North: the endpoint belongs to the public web process (inbound through the Cloudflare tunnel, no new egress); it only writes a suppression row, so it fits the "web only queues" rule of record 0007.

## 4. Dedicated sending services

| Service | Price read | Bulk/broadcast allowed | Bounces and complaints | Notes | Source |
|---|---|---|---|---|---|
| **Amazon SES** | à la carte **$0.10 per 1,000** outbound; plans Essentials $0.16, Pro $0.22, Enterprise $0.23 per 1,000 (0–10 M/month); new accounts start on Essentials since 2026-07-21 and can switch to à la carte; dedicated IP $24.95/month; inbound $0.10 per 1,000 | marketing and transactional, with opt-in recipients only | SNS notifications (to HTTPS or SQS), account suppression list | sandbox: 200 messages/24 h, 1/s, verified recipients only; production request answered within 96 h, and the form makes you acknowledge you "only send email to individuals who've explicitly requested it"; regions include `sa-east-1` and `eu-west-1` (both also receive mail) | https://aws.amazon.com/ses/pricing/ · https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html · https://docs.aws.amazon.com/general/latest/gr/ses.html |
| **Postmark** | Basic $15/month for 10,000, overage $1.80 per 1,000 (Pro $16.50 / $1.30; Platform $18 / $1.20) | yes, separate "broadcast" message streams | webhooks | data residency not stated | https://postmarkapp.com/pricing |
| Mailgun | not checked | — | webhooks | — | — |

The author already has an AWS account used from `sa-east-1`, a $5/month budget alert, and Crossplane managing AWS resources from Git (k3s-gitops `docs/aws.md`). An SES identity and an IAM user for North would follow that pattern. SES notifications can go to an **SQS queue the worker polls over HTTPS** (port 443 is already open for the worker), so no public webhook is needed.

## 5. Email managers (self-hosted)

| | listmonk | Mautic |
|---|---|---|
| What | newsletter and mailing-list manager, single Go binary | full marketing automation (contacts, companies, segments, campaigns builder, forms, landing pages, scoring) |
| Database | **Postgres only** ("the only dependency is a Postgres database") — North already runs Postgres | **MySQL 8.4 / MariaDB 10.11+** for Mautic 7+; Postgres not listed → a new database engine on the cluster |
| Runtime | one process | PHP 8.2–8.5 (Mautic 7) or 8.4–8.5 (Mautic 8) + web server + required cron jobs: `mautic:segments:update`, `mautic:campaigns:update`, `mautic:campaigns:trigger`, `mautic:messages:send`, `mautic:custom-field:create-column`, optional `messenger:consume email`, `mautic:email:fetch` (monitored inbox for bounces) |
| Lists and consent | single or double opt-in lists; unconfirmed subscribers skipped by campaigns | segments, preference centre, do-not-contact list |
| Unsubscribe | `List-Unsubscribe` header since v0.9; one-click supported | yes |
| Bounces | webhooks for SES, SendGrid, Postmark, Forward Email, Lettermint, Azure; or a dedicated POP3 mailbox; SES advice: hard bounce → blocklist at 1, complaint → blocklist at 1 | monitored inbox (`mautic:email:fetch`); transport webhooks |
| Automation | campaigns to lists; **no sequences / drip workflows documented** | visual campaign builder with conditions and delays |
| Replies | not handled | not handled as correspondence |
| API | REST API incl. transactional endpoint; user roles and permissions | REST API, webhooks |
| Licence | AGPLv3 | GPLv3 |
| Version read | v7.0.0-beta.2 announced 2026-11-10 on listmonk.app | requirements table lists up to 8.0 |
| Sources | https://listmonk.app/docs/ · https://listmonk.app/docs/bounces/ · https://github.com/knadh/listmonk/releases | https://www.mautic.org/download/requirements · https://docs.mautic.org/en/5.x/configuration/cron_jobs.html |

Neither tool knows North's institutions, programmes, unknown fields, audit log or `institution_contacts`; both need a sync job and keep their own copy of the contacts, which record 0009 (admin-only, audited, replaced per list) does not allow without a new decision.

## 6. Marketing SaaS

| Service | Price read (*secondary*) | Automation | Can North import contacts from official lists? |
|---|---|---|---|
| ActiveCampaign | Starter ≈ $15, Plus ≈ $49 a month for 1,000 contacts billed yearly (≈ $19 / $59 monthly); Starter caps automations at 5 actions | all plans | no: SaaS acceptable-use rules require opt-in (see below) |
| Brevo | Free 300 emails/day; Starter from $9/month for 5,000 emails; Standard from $18 | Standard and up | **no**: "Lists of Contacts that have been scraped on the internet, acquired or purchased from a third-party ... strictly prohibited"; copying publicly visible addresses "always forbidden"; proof of opt-in required for each contact — https://www.brevo.com/legal/antispampolicy/ · https://help.brevo.com/hc/en-us/articles/209405205 |
| Mailchimp | Essentials from $13, Standard from $20 a month; free plan cut to 250 contacts / 500 sends in 2026 | Standard (journeys) | **no**: may not send to "purchased, rented, third-party, co-reg, publicly available data, or partner lists" — https://mailchimp.com/legal/acceptable_use/ |
| Amazon SES (for comparison) | — | — | AWS AUP forbids "unsolicited mass email" (https://aws.amazon.com/aup/, last updated 2021-07-01); purchased or rented lists never allowed on SES |

Secondary price sources: emailvendorselection.com, dev.to and sender.net reviews (November 2026). Vendor pages for ActiveCampaign and Brevo returned no prices to a script.

**Consequence.** The contacts North holds come from government lists (DAPIP: 10,376 institutions with an administrator column; ILEP: 77 providers; TrustEd: 6,784 programme rows with a contact). Under every marketing SaaS policy read, these count as "publicly available" or third-party contacts, so they cannot be imported for broadcast. One-to-one data requests sent from North's own mailbox are not covered by these policies; bulk or commercial sends to the same contacts would put any ESP account at risk.

## 7. What could not be verified

- Hostinger plan of the North mailbox, and whether its DKIM signs the RFC 8058 headers.
- ActiveCampaign and Brevo prices on the vendors' own pages, and ActiveCampaign data residency.
- Whether listmonk 7 (beta) adds sequences; whether Mautic's Postgres work (a "wider database support" pull request exists upstream) has shipped.
- SES starting quota after production access (AWS does not publish a fixed number).
