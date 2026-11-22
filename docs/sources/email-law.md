# Source: law for North's email (US, Ireland/EU, Brazil)

Desk research for elicitation round 4 (`docs/elicitation/round-4-email.md`), session S10, 2026-11-22. This is an engineer's reading of primary texts to frame requirements and questions, **not legal advice**; items marked "to confirm" need a by-hand check or a lawyer before commercial or user mail starts.

## 1. Which laws touch which message

| Audience → | Institution staff, US (DAPIP, IPEDS HD) | Institution staff, Ireland (ILEP, TrustEd) | Site users (mostly Brazilian, some in the EU) |
|---|---|---|---|
| Data-verification request (one-to-one, "does this program issue an I-20?") | CAN-SPAM: not commercial (primary purpose is not advertising); only the ban on false header/routing information applies. LGPD applies (processing done in Brazil, Art. 3 I) | ePrivacy Reg. 13 covers **direct marketing** only; a data request with no promotion is outside it (to confirm: "direct marketing" is not defined in S.I. 336/2011). GDPR applies to the processing of a named contact's work address if Art. 3(2) reaches North (to confirm). LGPD applies | — |
| Commercial outreach (promoting a North service, a partnership, paid listing) | CAN-SPAM in full; **no B2B exception** | Reg. 13(2) work-address carve-out + Reg. 13(4) objection for companies; identity and a valid address in each message (13(10)(c), 13(12)); GDPR Art. 21(2)–(3) objection is absolute | — |
| Product email to users (alerts, digests, news) | CAN-SPAM if commercial | ePrivacy: **prior consent** for natural persons (13(1)); GDPR | LGPD: consent (Art. 7 I) or legitimate interest (Art. 7 IX); EU users: ePrivacy + GDPR |
| Service email to users (confirm subscription, password, a change to something they asked to follow) | transactional/relationship: exempt from most of CAN-SPAM | not direct marketing | LGPD: execution of a contract / request of the data subject (Art. 7 V) |

## 2. United States — CAN-SPAM Act (15 U.S.C. 7701–7713, 16 CFR Part 316)

Source: FTC, *CAN-SPAM Act: A Compliance Guide for Business*, https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business (read 2026-11-22).

- Requirements for commercial messages: accurate From/To/Reply-To and routing; honest subject; **identify the message as an advertisement**; a **valid physical postal address** (street, registered PO box or registered private mailbox); a clear opt-out (reply address or web form) able to stop all marketing; honour opt-outs within **10 business days**; the mechanism must work for **30 days** after sending; no fee and no data beyond an email address to opt out; opted-out addresses may not be sold or transferred; using a contractor does not move the liability.
- **Primary purpose test**: commercial vs transactional/relationship vs other. Mixed messages are commercial if the subject line or the first part makes a reasonable recipient read them as promotional.
- Transactional/relationship (narrow): confirming an agreed transaction, safety/security information, changes to an account or subscription, employment, delivery of goods or services already agreed. Only the routing-information rule applies to them.
- **B2B is covered** — "the law makes no exception".
- Penalty: up to **$53,088 per email**.
- Consequence for North: a data request with no promotion is "other" content; a message offering anything (a featured listing, a partnership, a paid product) is commercial and needs the ad label, the postal address and the opt-out.

## 3. Ireland — S.I. No. 336/2011, Regulation 13 (ePrivacy)

Source: Irish Statute Book, https://www.irishstatutebook.ie/eli/2011/si/336/made/en/print (text downloaded 2026-11-22). Quotes are verbatim.

- 13(1): no unsolicited **direct marketing** email to a natural person "unless the person has been notified by that subscriber or user that he or she consents".
- 13(2): this "does not include an electronic mail to an email address that reasonably appears to the sender to be an email address used mainly by the subscriber or user in the context of their commercial or official activity and the unsolicited communication relates solely to that commercial or official activity."
- 13(4): to a subscriber "other than a natural person", no direct marketing email "where the subscriber or user has notified the person that the subscriber or user does not consent".
- 13(10)(c): each direct marketing email must "include a valid address at which that person may be contacted".
- 13(11): soft opt-in for **customers** only (own similar products, objection offered at collection and in every message, sale within the last 12 months).
- 13(12): no direct marketing email that "disguises or conceals the identity of the sender" or "does not have a valid address to which the recipient may send a request that such communication shall cease".
- 13(13)–(15): each email is a separate offence; fines up to €250,000 for a body corporate on indictment; 13(14): the sender carries the burden of proving consent.
- 13(18): an email address is personal data for this regulation.

Consequence for North: commercial email to a school's **work** address about the school's own activity (international recruitment, its listing) is allowed without prior consent, with identity, a valid contact address and a working objection in every message. Personal addresses (free webmail used by a named person) would need consent; ILEP/TrustEd contact addresses are mostly institutional, but the "reasonably appears" test is applied per address.

## 4. European Union — GDPR (Regulation (EU) 2016/679)

Official text: https://eur-lex.europa.eu/eli/reg/2016/679/oj. EUR-Lex refused scripted access on 2026-11-22; the points below come from the official text as known, **to confirm by hand** before quoting.

- Art. 6(1)(f) legitimate interests; Recital 47: direct marketing "may be regarded as carried out for a legitimate interest". A written legitimate-interest assessment (purpose, necessity, balancing) is the usual proof.
- **Art. 14**: when data were not obtained from the person (here: government lists), the controller gives the information (identity, purposes, basis, source, rights) and, if the data are used to communicate with the person, **at the latest at the first communication** (Art. 14(3)(b)).
- **Art. 21(2)–(3)**: the person may object to direct marketing at any time, and then the data "shall no longer be processed for such purposes" — absolute, no balancing. Art. 21(1): objection to other legitimate-interest processing (e.g. data requests) is weighed against compelling grounds.
- Art. 30: record of processing activities; Art. 5(1)(e): storage limitation.
- **Art. 3(2) and Art. 27**: a controller not established in the EU is caught when it offers goods or services to people in the EU or monitors their behaviour; then it needs an EU representative unless the processing is "occasional", not large-scale special-category data, and unlikely to risk rights (Art. 27(2)(a)). Whether emailing Irish school staff about their programmes falls under Art. 3(2) is **unclear** (to confirm); the Irish ePrivacy rules apply to the sending regardless.
- Transfers: the EU adopted an **adequacy decision for Brazil** (Implementing Decision (EU) 2026/179, January 2026) and Brazil recognised the EU in return (Resolution CD/ANPD 32/2026) — https://commission.europa.eu/news-and-media/news/joint-press-statement-michael-mcgrath-and-waldemar-goncalves-ortunho-junior-director-president-2026-01-28_pt (read through search summaries).

## 5. Brazil — LGPD (Lei 13.709/2018)

Source: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm (read 2026-11-22). Quotes in Portuguese, verbatim.

- Art. 3 I: the law applies to processing carried out in Brazil — North is operated from Brazil, so **all** of North's contact processing (US and Irish staff included) is under the LGPD.
- Art. 7 I (consent) and IX ("interesses legítimos do controlador ou de terceiro"); Art. 7 V (contract / preliminary procedures at the data subject's request).
- Art. 8: consent "por escrito ou por outro meio que demonstre a manifestação de vontade do titular"; §2 "Cabe ao controlador o ônus da prova de que o consentimento foi obtido em conformidade"; §5 revocable "a qualquer momento mediante manifestação expressa do titular".
- Art. 10: legitimate interest only "para finalidades legítimas", limited to the data strictly needed; §2 "O controlador deverá adotar medidas para garantir a transparência do tratamento".
- Art. 18 §2: "O titular pode opor-se a tratamento realizado com fundamento em uma das hipóteses de dispensa de consentimento".
- Art. 37: "O controlador e o operador devem manter registro das operações de tratamento de dados pessoais".
- Art. 33: international transfer only under listed hypotheses (adequacy, standard contractual clauses, specific consent, …). Resolution CD/ANPD 19/2024 approved the Brazilian standard contractual clauses; the 12-month adoption period ended on **2025-08-23** (https://www.mayerbrown.com/pt/insights/publications/2025/08/end-of-grace-period-implementation-of-brazils-standard-contractual-clauses-in-international-transfers-of-personal-data, secondary). A US-hosted email service for Brazilian users needs those clauses (or another Art. 33 basis); an EU host is covered by the EU adequacy recognition; `sa-east-1` keeps the data in Brazil.
- Small processing agents: Resolution CD/ANPD 2/2022 relaxes some duties (e.g. naming an *encarregado*) but keeps a channel for data subjects (to confirm the exact articles).
- Brazil has no anti-spam statute; consent or legitimate interest under the LGPD governs marketing email.

## 6. What the law means for the design (summary)

1. Classify every message as `service`, `institutional` (data request) or `commercial` before it is queued; the class decides headers, footer and opt-out.
2. Keep a **suppression list that outlives the contact lists** (record 0009 replaces contacts on each new file): an objection under GDPR Art. 21(3), LGPD Art. 18 §2, Reg. 13(4) or CAN-SPAM must still hold when DAPIP or ILEP is reloaded.
3. Every non-service message: sender identity, a reply address that works, a one-line privacy notice with a link (GDPR Art. 14 at the first communication; LGPD Art. 10 §2), and an opt-out honoured within 2 days (the strictest of 10 business days, Gmail 48 h, Yahoo 2 days).
4. Commercial messages: also "advertisement" label and a postal address (CAN-SPAM).
5. Users: double opt-in per topic, with the consent wording version and time kept as proof (LGPD Art. 8 §2, Reg. 13(14)).
6. A written legitimate-interest assessment and a record of processing (LGPD Art. 37, GDPR Art. 30) before the first institutional send.
