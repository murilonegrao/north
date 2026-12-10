# North content plan (pauta de conteúdo)

**Version:** v2.0 · **Status:** approved plan, editorial only · **Updated:** 2026-12-10 (supersedes v1.0, 2026-12-08) · **Numbers:** public production API (`https://north.harpia.info/api`, read on 2026-12-08; check them again on the day each piece is published) and real Ubersuggest search data (US/EN and Brazil/PT, pulled on 2026-12-10).

This document is the editorial plan for North: positioning, real search-demand evidence, the four content pillars, the twelve prioritized pieces, the rich material layer and the four quick wins. It changes no code. The content architecture it recommends (§4) becomes a code task only when approved, and it would then need its own decision record.

Two rules apply to every piece and every downloadable asset, with no exception:

- **"Not immigration advice; check the official source."** (PT-BR: *"Não é assessoria de imigração; confira na fonte oficial."*) Never promise a visa, OPT, the STEM extension, H-1B or Stamp 2 approval, and never say a program or school "guarantees" anything.
- **Unknown is never "no"** (BR-02). What nobody has checked shows as "to be confirmed", never as "no". Only `confirmed_negative` counts as a negative.

## Summary

1. **North is past the 132 Texas programs.** Production serves **1,930 in-person master's programs in the US** (all 50 states, DC and Puerto Rico) and **1,119 English courses in Ireland** (Stamp 2). Technical SEO is done (sitemap with `hreflang` in 4 languages, JSON-LD, canonical). What does not exist yet is an editorial layer: no `/guides/`, no blog.
2. **The differentiator in every piece:** each value carries its official source, date and status, and unknown never becomes "no". No rankings, no aggregators.
3. **Real Ubersuggest data (2026-12-10) separates Search Capture from Social/PR Distribution:**
   - **EN (SEO):** anchor on real high-volume clusters — `stem opt` (**8,100/mo**), `stem opt extension` (**2,900/mo**), `sevp certified schools` (**480/mo**) and `cip code stem` (**390/mo**) via **#1**, **#5** and **#3**. Treat the Texas IPEDS studies (**#2**, **#4**) as the **Reddit / backlinks / PR engine**, not primary Google volume drivers.
   - **PT-BR (Ireland pivot):** `intercambio irlanda` (**3,600/mo, SD 32**; **4,910/mo** across 7 core terms and >5,000/mo across the cluster) has **>20×** the search volume of `mestrado nos eua` (**170/mo, SD 18**). Pull **#12 (Ireland — Stamp 2, costs, study & work, end of ILEP / TrustEd)** forward from last place to **Week 2**, leveraging the **1,119 Irish English courses** already live on North.
4. **Languages:** US pieces are produced in **EN first** and adapted to **PT-BR** in the same week; **#12 (Ireland)** goes **PT-BR first**. `es` and `zh-Hans` only adapt the 2 or 3 guides that perform, with human review.
5. **The advantage nobody else has is data studies built from North's own database.** Examples: 131 MIS master's programs (CIP 52.12) **do not get the STEM OPT extension**; **63%** of graduates of these programs are international (**77%** in Texas); the median nonresident graduate tuition is **US$ 20.6k**.
6. **Rich material layer (decided 2026-12-10):** pair key guides with practical assets students save, bookmark, return for and share — CC BY 4.0 CSV datasets, the printable 4-source US verification checklist, an English email template for the International Office / DSO, and the Ireland Stamp 2 / ILEP → TrustEd & real-cost checklist.

## 1. Value proposition and promotion

### Unique value proposition (decided 2026-12-08)

- **EN:** *Real paths to study, work, and move abroad safely — verified against official government sources, with zero agency hype.*
- **PT-BR:** *Caminhos reais para estudar, trabalhar e morar fora com segurança — conferidos nas fontes oficiais, sem promessa de agência.*
- **Supporting line:** starting with master's programs in the US (STEM OPT, I-20 and accreditation; **1,930 programs today**) and English courses in Ireland (Stamp 2; **1,119 courses today**), every value carries its source and date, and what nobody has checked shows as "to be confirmed", never as "no". Not immigration advice.

The proposition is deliberately broad (study, work, move abroad) so later countries and paths fit under it. Every piece must still say what the database covers **today**: US master's programs and Irish English courses. Do not imply coverage of work visas, other countries or other levels before they exist.

### Promotion is open (decided 2026-12-08)

There is no secrecy lock on North. The product can be announced and promoted normally, from the angle of the product and the official data. The owner's personal plans are simply not part of the content: normal discretion, not secrecy. No personal story is needed in any piece.

### Product positioning

> **North: the map of US master's programs and Irish Stamp 2 English courses for international students, checked against official government sources. Every value shows its source and date, and what nobody has checked shows as "to be confirmed", never as "no".**

- US sources: **IPEDS** (what exists, how many graduate, tuition), the **DHS STEM list** (STEM OPT), **SEVP** (can enroll F-1 students and issue an I-20) and **DAPIP** (accreditation).
- Ireland sources: official **ILEP** and **TrustEd Ireland** lists (with explicit notice that ILEP is ending and transitioning to TrustEd).
- Positioned against rankings (U.S. News and similar), which are only **leads** (C-05), and against agencies that charge around R$ 9k to organize an application or sell opaque exchange packages. Never name or attack a specific agency or competitor.

### Who it is for, and who it is not for

- **For:** technology professionals (often with a bachelor's in another field) planning an in-person STEM master's in the US (computing, data science, analytics, information systems) on an F-1, often bringing their family, who want to see the source of every number before paying application fees; and Brazilians planning a Stamp 2 English exchange in Ireland who want to verify schools on the official ILEP / TrustEd lists before paying an agency.
- **Not for:** visa consulting or someone to "handle everything"; "best universities" rankings; online programs or fields outside the covered ones; guarantees of admission, funding, OPT, H-1B or Stamp 2; anyone who needs per-program English minimums, funding or deadlines today (still "not yet collected").

### What we can and can never promise

| Can promise | Never promise |
|---|---|
| STEM OPT check against the DHS list, SEVP and DAPIP accreditation, with source and date | That a program "guarantees" a visa, OPT, H-1B, funding or admission |
| Official **nonresident graduate tuition, institution-wide average** (IPEDS) | "Program price" or "total cost": the number is an institutional average |
| Master's graduates and how many are international (IPEDS 2023-24) | Per-program English minimums, funding, deadlines and tuition (not collected yet) |
| English courses in Ireland from the official Stamp 2 lists (ILEP + TrustEd) | Guaranteed Stamp 2 approval, job placement or unverified school prices |
| Open search, no sign-up, in EN, ES, PT-BR and 中文 | English placement test (`/placement`), 0–100 score, comparator, family cost: "coming soon" |
| Verifiable citations and open datasets (CC BY 4.0) | Translation quality in ES/PT-BR/中文 UI (machine translation, not reviewed yet) |

## 2. Diagnosis (evidence from the production API)

### What exists and works today

| Area | Real state | Evidence |
|---|---|---|
| US master's map | **Live**, 1,930 programs: CIP 11 (1,497), 30.71 (181), 52.12 (131), 30.70 (121) | `GET /api/facets`, 2026-12-08 |
| Official checks | STEM OPT decided by the DHS list (2024-07-22 version) for 100% of programs (1,783 eligible, 147 not); SEVP confirmed for 1,506 (424 "not confirmed", which does **not** mean "not certified"); DAPIP accreditation for 1,883 (47 unknown) | facets + `/api/sources` (DAPIP synced weekly, last on 2026-12-07) |
| Tuition | 1,916 with a value. **Caution:** it is the institution's average nonresident graduate tuition (IPEDS, `note_code: institution_wide_average`), **not** the program's price | `graduate_tuition_nonresident.note_code` |
| Graduates | Master's graduates per program and how many are international (IPEDS C2024_A, 2023-24). 383 programs have no graduates (probably new or small) | `completions` |
| Ireland | 1,119 English courses (ILEP + TrustEd), with a notice that ILEP is ending | `/api/programs?kind=language_course&country=IE` |
| Multilingual UI | `en` is the original; `es`, `pt-BR` and `zh-Hans` are **machine translation, not reviewed yet** | README, Translations |
| Technical SEO | robots, dynamic sitemap (12,224 `<loc>` including language variants), canonical, `hreflang` + `x-default`, OG, JSON-LD (`EducationalOccupationalProgram`, `Course`), filtered URLs `noindex,follow`, GTM/GA4/Ads with Consent Mode v2 | [google-seo-setup.md](google-seo-setup.md); live `robots.txt` and `sitemap.xml` |

### Still in progress (do not promise in content)

- **Fields that only exist on each program's site:** English minimums (TOEFL/IELTS/Duolingo), funding/assistantships, deadlines and program tuition. They show as *"not yet collected"* until the manual pilot and LLM-assisted extraction.
- **Not built yet:** 0–100 score, profile filter (`/evaluate`), 2–5 program comparator, family cost of living (HUD FMR), per-state coverage pages.
- **English placement test:** the `/placement` route exists in the front end and the question bank is in progress (record 0008), but `/api/placement/form` returned 404 in production on 2026-12-08. Treat it as "coming soon" and **never** use `/placement` as a CTA target or promote it in guides or checklists.

## 3. Search demand diagnosis (Ubersuggest, 2026-12-10)

Real Ubersuggest queries pulled on **2026-12-10** (`locId: 2840` United States / EN and `locId: 2076` Brazil / PT) split North's backlog into two distinct content roles that should no longer compete in the same queue:

1. **Search Capture (Google / SEO):** pieces anchored in queries people actually type every month with achievable SEO Difficulty (SD 10–35).
2. **Distribution, Reddit & Backlinks (PR / Thesis):** original IPEDS data studies whose direct Google search volume is small, but that earn high engagement, citations and backlinks on Reddit, LinkedIn, communities and international-education newsletters.

### EN search demand (United States, `locId: 2840`)

| Keyword | Monthly volume | SEO Difficulty (SD) | Editorial role on North |
|---|---:|---:|---|
| `stem opt` | 8,100 | 35 | Flagship SEO cluster (#5, #1) |
| `opt and stem opt` | 8,100 | 24 | Core explainer subtopic (#5) |
| `stem opt visa rejections` | 5,400 | 22 | Risk/verification angle (#5, #1 — strictly factual, official sources only, no immigration advice) |
| `stem opt extension` | 2,900 | 24 | Core SEO anchor (#1, #5) |
| `stem opt timeline` | 1,000 | 29 | Reference section in #5 (cite official USCIS/DHS sources) |
| `sevp certified schools` | 480 | 32 | Primary SEO anchor for #3 |
| `stem opt processing time 2026` | 390 | 10 | Low-SD timely angle (only cite live official USCIS processing-time source) |
| `cip code stem` | 390 | 32 | High-intent product-fit anchor (#1, #5) |
| `cheapest masters in usa` | 90 | 26 | Niche SEO; treat cost studies (#4, #6) mainly as Reddit/PR/backlinks |
| `masters in usa international students` | No volume returned | — | Do not use as primary SEO target |
| `f1 visa masters` | No volume returned | — | Do not use as primary SEO target |

### PT-BR search demand (Brazil, `locId: 2076`)

**Major discovery:** Irish English exchange demand in Brazil is **more than 20× larger** than US master's demand (`intercambio irlanda` 3,600/mo vs. `mestrado nos eua` 170/mo), with achievable SEO difficulty (SD 12–32) and **1,119 Irish courses already live in production on North**.

| Cluster | Keyword | Monthly volume | SEO Difficulty (SD) | Editorial role on North |
|---|---|---:|---:|---|
| **Ireland (Stamp 2)** | `intercambio irlanda` | 3,600 | 32 | **PT-BR SEO flagship (#12 — Week 2)** |
| Ireland (cost) | `intercambio irlanda preço` | 320 | 32 | Primary cost subtopic (#12) |
| Ireland (cost) | `intercambio irlanda valor` | 260 | 27 | Cost subtopic (#12) |
| Ireland (cost) | `intercambio irlanda valores` | 210 | 13 | Low-SD cost variant (#12) |
| Ireland (cost) | `quanto custa intercambio irlanda` | 210 | 19 | High-intent cost question (#12) |
| Ireland (work & study) | `intercambio irlanda estudar e trabalhar` | 170 | 12 | Low-SD Stamp 2 anchor (#12) |
| Ireland (6 months) | `preço intercambio irlanda 6 meses` | 140 | 14 | Low-SD Stamp 2 duration variant (#12) |
| **US master's** | `mestrado nos eua` | 170 | 18 | Niche PT-BR SEO + communities (#1, #3, #6) |
| US master's | `mestrado nos eua para brasileiros` | 50 | 30 | Supporting PT-BR long tail (#3, #8) |
| US master's | `quanto custa um mestrado nos eua` | 10 | 12 | Very low search volume; distribute #6/#8 via communities & LinkedIn |

*The 7 Ireland terms above total **4,910 searches/month** (>5,000/month across the full cluster), versus 230/month across the 3 US master's terms.*

### Prioritization decisions from this data (approved 2026-12-10)

1. **EN (SEO first):** open with the clusters that have verified search volume — **#1 (131 MIS master's without STEM OPT)** and **#5 (STEM OPT & CIP code)** anchored on `stem opt`, `stem opt extension` and `cip code stem`, followed immediately by **#3 (4 official sources)** anchored on `sevp certified schools`.
2. **EN (Reddit / backlinks / PR):** keep the Texas IPEDS data studies (**#2**, **#4**), but manage them explicitly as the **Reddit, backlink and PR engine** rather than expecting Google search volume on low-volume queries.
3. **PT-BR (Ireland pulled forward):** move **#12 (Ireland — Stamp 2, real costs, study and work, end of ILEP / TrustEd)** from last place up to **Week 2** (PT-BR first), capitalizing on the >5,000/mo Brazilian search cluster and North's 1,119 live Irish courses.

## 4. Content architecture (recommendation)

North has no blog or guides today, and no indexable per-state or per-field pages: filtered lists (`/programs?state=TX`) are `noindex` on purpose. Lean recommendation:

1. **`/:lang/guides/:slug`**, the editorial section ("guides" fits a data product better than "blog").
   - Content as versioned Markdown in the repo (`content/guides/<slug>/<lang>.md`, front matter with title, description, date, sources and `last_verified`).
   - `seo.py` already renders the `<head>` on the server. It must be extended so guides render **the body** on the server or at build time, without depending on JS. Add guides to `sitemap.xml`, with `hreflang` only for languages that really have a translation.
   - JSON-LD `Article` with `citation` pointing to the official sources.
2. **Curated collection pages** (programmatic, but controlled): clean, indexable URLs such as `/:lang/programs/collections/texas-stem-computing` (and an Ireland Stamp 2 curated collection for PT-BR). Each has 150–300 words of editorial text, the table from the API, *"data as of"* and the methodology. Start with **5 to 10 collections**, not 50 states × 4 fields: thin pages generated in bulk are a low-quality-content risk.
3. **`/:lang/methodology`**, a fixed page on the sources and on "unknown ≠ no". The natural backlink target and the page every guide links to.
4. **Rich material delivery (§8):** serve printable checklists, templates and CC BY 4.0 CSV downloads directly alongside their parent guide (clean print CSS or static downloads, no forced signup gate while email marketing is not approved).
5. Internal links: guide → collection / rich asset → program page (already indexable), and back.
6. **CC BY 4.0 dump** (already planned for v0.1): publish each data study's CSV with it. Journalists and researchers link datasets.

## 5. Audience and languages

| Audience | Core pain | Language |
|---|---|---|
| International (India, Nigeria, Brazil, Latin America, China) looking for an MS in CS/Data/Analytics in the US | "Does this master's get STEM OPT? Which CIP code is on the I-20? Is the school SEVP certified? What does it really cost?" | **EN**: high search volume (`stem opt`, `sevp certified schools`) and Reddit |
| Brazilians planning a Stamp 2 English exchange in Ireland | "How much does 6–8 months in Ireland really cost? Can I study and work on Stamp 2? Which schools survive the end of ILEP / move to TrustEd?" | **PT-BR first**: >5,000/mo search cluster (SD 12–32), 1,119 courses already live on North |
| Brazilians (tech, career changers, with family) planning an F-1 US master's | STEM OPT, SEVP, plus F-2 (spouse cannot work), family cost and a bachelor's in another field | **PT-BR**: niche Google SERP + high engagement in Brazilian communities & LinkedIn |
| Spanish and Chinese speakers | Same as EN/US audience | `es` / `zh-Hans` **later**, adapting the 2 or 3 guides that perform, with human review |

**Production rule:**
- **US pieces:** write **EN first** and adapt to **PT-BR in the same week**. Localize rather than translate (F-2 examples, WES credential evaluation).
- **Ireland (#12):** write **PT-BR first** (where >20× search demand sits), with an EN version later only if demand justifies it.
- Each guide starts with at most 2 languages, and `hreflang` lists only the ones that actually exist.

## 6. Editorial pillars

1. **Safe choice (STEM OPT, SEVP, accreditation, Stamp 2 / TrustEd).** How not to end up in a US master's without the STEM extension, a school that cannot issue an I-20, an unaccredited program, or an Irish English school at risk during the ILEP → TrustEd transition. Funnel: top and middle. The pillar closest to the product and highest in SEO demand.
2. **Real cost and transparency.** Official US tuition vs. the "sticker price", the four US numbers (tuition, I-20 proof of funds, cost of living, family total), and transparent planning categories for an Irish Stamp 2 exchange without agency hype. Always state that North's US tuition figure is an **institutional average** (`institution_wide_average`).
3. **Data studies from North's database.** Analyses that exist only because North joins IPEDS, DHS, SEVP and DAPIP: where international students graduate, which "MIS" programs are not STEM, tuition by state. **The Reddit, PR and backlink pillar.** Start with Texas (the most mature slice and the pilot), then go national.
4. **Methodology and trust.** How to read IPEDS, what a CIP code is, why "not confirmed" ≠ "no", and how official school lists work in the US and Ireland. Funnel: middle and bottom. Builds authority and answers objections.

## 7. Prioritized plan (12 pieces)

Funnel: T = top, M = middle, B = bottom · **★ = study with North's own data** · numbers from the API on 2026-12-08 (re-check on publication); search volumes from Ubersuggest on 2026-12-10.

| # | Title EN / PT-BR | Pain | Format + rich asset | Focus keyword EN / PT-BR (Ubersuggest) | Primary channel | Funnel | CTA | Language |
|---|---|---|---|---|---|---|---|---|
| 1 ★ | **"131 US master's in MIS don't qualify for STEM OPT: check yours"** / "131 mestrados de MIS nos EUA não dão STEM OPT: confira o seu" | Choosing an MS in Management Information Systems expecting 36 months of OPT | Myth vs. fact + data + **CSV (CC BY 4.0) + DSO email template** | `stem opt extension` (2,900), `cip code stem` (390), `is MIS STEM OPT eligible` / `MIS é STEM OPT` | **SEO (EN) + Reddit/PR** | T | Filter STEM-eligible programs on North | EN + PT |
| 5 | **"STEM OPT explained: what the CIP code on your I-20 decides"** / "STEM OPT sem mistério: o que o CIP code do seu I-20 decide" | Not understanding why the CIP code—not the degree title—decides STEM OPT eligibility | Explainer + **DSO email template** | `stem opt` (8,100), `opt and stem opt` (8,100), `cip code stem` (390), `stem opt timeline` (1,000) / `CIP code STEM OPT` | **SEO flagship (EN)** | T/M | Search by CIP on North | EN + PT |
| 3 | **"How to verify a US master's program in 4 official sources before you apply"** / "Como conferir um mestrado nos EUA em 4 fontes oficiais antes de se inscrever" | Fear of scams, schools without SEVP, unaccredited degrees | Practical guide + **printable 4-source checklist** | `sevp certified schools` (480), `how to check if university is SEVP certified` / `como saber se universidade é certificada SEVP` | **SEO (EN + PT)** | M | Every program on North already shows the 4 checks | EN + PT |
| 12 | **"Ireland Stamp 2 English courses: real costs, study & work, and the end of ILEP"** / **"Intercâmbio na Irlanda (Stamp 2): custos reais, estudar e trabalhar e o fim do ILEP / TrustEd"** | Paying an agency blindly or picking an Irish school at risk of losing Stamp 2 eligibility | Guide + live data (1,119 courses) + **Ireland Stamp 2 / ILEP → TrustEd checklist** | `ILEP TrustEd Ireland` / `intercambio irlanda` (3,600), `intercambio irlanda preço` (320), `quanto custa intercambio irlanda` (210), `intercambio irlanda estudar e trabalhar` (170), `preço intercambio irlanda 6 meses` (140) | **SEO flagship (PT-BR — Week 2)** | T | Ireland course list on North | **PT-BR first** |
| 2 ★ | **"Where international students actually graduate in CS & Data in Texas (IPEDS 2023-24)"** / "Onde os estrangeiros de fato se formam em CS e Data no Texas" | "Will I be the only international student? Which schools really graduate them?" | Data study + table + **CSV (CC BY 4.0)** | `best universities in Texas for international students masters computer science` / `mestrado computação Texas estrangeiros` | **Reddit / Backlinks / PR** | T | Texas collection on North | EN + PT |
| 4 ★ | **"The cheapest STEM master's in Texas by official tuition data"** / "Os mestrados STEM mais baratos do Texas, pelos dados oficiais" | Tight budget (especially families) | Ordered by official data, with caveats + **CSV (CC BY 4.0)** | `cheapest masters in usa` (90), `cheapest masters in Texas for international students` / `mestrado barato EUA` | **Reddit / Backlinks / PR** | T | Sort by tuition on North | EN + PT |
| 7 | **"'Not confirmed' is not 'no': how to read official data on a master's program"** / "'A confirmar' não é 'não': como ler dado oficial de um mestrado" | Distrust of data, not knowing what each verification status means | Manifesto + methodology | `IPEDS data explained` / `dados oficiais universidades EUA` | Authority / internal hub | M | Methodology page | EN + PT |
| 6 ★ | **"US master's tuition for international students: what IPEDS says, state by state"** / "Quanto custa um mestrado nos EUA para estrangeiro, estado por estado" | Inflated or inconsistent agency numbers | Data study (median by state, public vs. private) + **CSV (CC BY 4.0)** | `cheapest masters in usa` (90) / `mestrado nos eua` (170), `quanto custa um mestrado nos eua` (10) | **Reddit / Backlinks + PT communities** | T | See your state's range | EN + PT |
| 9 ★ | **"Data Science vs Business Analytics vs CS master's: what official data shows"** / "Data Science, Business Analytics ou Computação: o que os dados oficiais mostram" | Choosing the field (North's 4 CIP families) | Data comparison + **CSV (CC BY 4.0)** | `data science vs business analytics masters` / `mestrado data science ou business analytics` | SEO + Data study | M | Filter by family | EN + PT |
| 8 | **"F-1 with family: what F-2 means for your budget (and why funding is filter #2)"** / "F-1 com família: o que o F-2 muda no orçamento" | Planning a household budget when the spouse cannot work | Guide + simple calculation (text) | `F-2 visa spouse work` / `visto F-2 cônjuge pode trabalhar`, `mestrado nos eua para brasileiros` (50) | PT communities + SEO | T | Browse US programs on North (waiting list for family cost only if approved) | **PT first**, then EN |
| 10 | **"US master's with a non-CS bachelor's: what to check on each program"** / "Mestrado em TI nos EUA vindo de outra área: o que conferir" | A bachelor's in another field | Guide + checklist | `masters in computer science without cs background USA` / `mestrado computação sem graduação em TI` | Niche SEO + communities | M | Program page → official site | EN + PT |
| 11 ★ | **"New master's programs with zero graduates yet: opportunity or risk?"** / "Mestrados sem nenhum formando ainda: oportunidade ou risco?" | Shiny new programs with no track record | Data study (383 programs without graduates in IPEDS 2023-24) + **CSV (CC BY 4.0)** | `new masters programs USA` / `mestrado novo EUA vale a pena` | Reddit / Backlinks | M | Graduate history on North | EN |

### Revised publishing schedule (6 weeks, 2 pieces a week — updated 2026-12-10)

- **Week 1 (EN SEO launch + PT adaptation):** **#1** (131 MIS without STEM OPT) and **#5** (STEM OPT & CIP code — capturing the 8,100/mo `stem opt` cluster right away).
- **Week 2 (EN verification SEO + PT-BR Ireland flagship):** **#3** (4 official sources — anchored on `sevp certified schools`) and **#12** (Ireland Stamp 2, costs, study & work, end of ILEP / TrustEd — **pulled forward to Week 2 in PT-BR**).
- **Weeks 3–4 (Reddit / PR / backlinks engine + trust hub):** **#2** (Texas international graduates), **#4** (Cheapest STEM master's in Texas) and **#7** ("Not confirmed" is not "no" — methodology).
- **Weeks 5–6 (National data studies + family guide):** **#6** (US tuition state by state), **#9** (Data Science vs Business Analytics vs CS) and **#8** (F-1 with family / F-2).
- **Backlog (as time allows):** **#10** (non-CS bachelor's) and **#11** (new programs with zero graduates).

### Real data for the studies (API, 2026-12-08)

- **US National:** 1,930 programs · 1,783 STEM-eligible / 147 not (131 are CIP 52.12, flag `no_stem_opt_extension`) · SEVP confirmed for 1,506 (424 to be confirmed) · 106,326 graduates, 67,363 international (**63.4%**) · median tuition US$ 20,592 (US$ 1,260 to US$ 66,716) · 491 programs under US$ 15k.
- **Largest producers of international graduates nationally:** Trine (IN) Information Science, 1,372 · Georgia Tech CS, 1,212 · Central Missouri CS, 1,145 · UT Arlington CS, 997 · USC CS, 905.
- **Texas:** 132 programs · 121 STEM / 11 not (10 MIS 52.12) · SEVP confirmed for 106, 26 to be confirmed · 11,082 graduates, 8,511 international (**76.8%**) · median tuition US$ 17,532 (public: US$ 15,338).
- **Top Texas by international graduates:** UT Arlington CS (997 of 1,007) · UT Dallas Business Analytics (898) · UNT CS (833) · UT Dallas Information Science (709) · UNT IT (450).
- **Cheapest Texas programs with graduates:** Midwestern State, US$ 5,416 (CS and Business Analytics) · West Texas A&M, US$ 6,378 · Texas A&M-Kingsville, US$ 10,968 (100 international graduates) · East Texas A&M, US$ 11,196.
- **Ireland:** 1,119 English courses (ILEP + TrustEd), with an explicit notice that ILEP is ending and transitioning to TrustEd Ireland.

## 8. Rich material layer (reusable assets, decided 2026-12-10)

Approved on **2026-12-10**: pair key guides with practical, reusable assets designed for the student to **save, bookmark, return to North for and share**. Every asset is openly accessible (no mandatory email wall while email marketing is not planned) and carries the same strict grounding rules as the guides.

| Asset | Paired pieces | Languages | Format & purpose |
|---|---|---|---|
| **Open IPEDS CSV datasets (CC BY 4.0)** | #1, #2, #4, #6, #9, #11 | EN (column headers + README) | Downloadable CSV alongside each data study with source version dates, methodology link and BR-02 status intact (`unknown ≠ no`). Built to be cited by Redditors, researchers and journalists. |
| **Printable checklist: "4 official sources to verify a US master's program before you apply"** (*"4 fontes oficiais para conferir um mestrado nos EUA antes de aplicar"*) | #3 | EN + PT-BR | One-page printable checklist covering **IPEDS**, **DHS STEM list**, **SEVP** and **DAPIP**, plus the items only the program's official site can confirm (English minimums, funding, deadlines, program tuition). |
| **Ready-to-send English email template for the International Office / DSO** | #1, #5 | EN (with PT-BR usage note) | Copy-and-paste email asking the International Office / DSO to confirm the exact 6-digit CIP code printed on the I-20 and its match against the current DHS STEM list before enrolling. |
| **Checklist: "Intercâmbio na Irlanda (Stamp 2): como conferir a escola no ILEP/TrustEd e planejar custos reais"** | #12 | PT-BR first (EN later) | Step-by-step printable checklist to verify a school's status on ILEP/TrustEd during the transition, check official Irish government Stamp 2 study-and-work rules, and break down real cost items (course, proof of funds, accommodation, insurance) without agency hype. |

**Mandatory rules for every rich asset:**
- Include *"Not immigration advice; check the official source."* / *"Não é assessoria de imigração; confira na fonte oficial."* on the asset itself.
- Preserve BR-02 ("unknown is never 'no'") and label IPEDS tuition as **institution-wide average nonresident graduate tuition**.
- Link only to official government pages (`.gov`, `gov.ie`), official institution sites and live North routes (`/en/programs`, `/pt-br/programs`, `/methodology` once live). **Never** link to `/placement` or promise unbuilt features.
- Keep zero personal data in templates, CSVs and examples.

## 9. Top 4 quick wins: mini-briefs

### QW1: "131 US master's in MIS don't qualify for STEM OPT" (EN + PT-BR · Week 1)

- **Pain:** many people pick MIS as "tech and more accessible" and learn too late that CIP 52.12 is **not** on the DHS STEM list, which removes the 24-month STEM extension.
- **SEO & distribution role:** high-intent EN SEO anchor (`stem opt extension`, 2,900/mo, SD 24; `cip code stem`, 390/mo, SD 32; supporting `stem opt`, 8,100/mo) **and** strong Reddit/LinkedIn data hook.
- **Angle:** counterintuitive and verifiable: "It says 'Information Systems', but the government does not count it as STEM." Fast to produce, because the flag `no_stem_opt_extension` already holds the data.
- **H2s:**
  1. What STEM OPT is (and why the CIP code, not the name, decides)
  2. The data: 131 MIS programs (CIP 52.12) without the STEM extension, by state
  3. The look-alikes that *are* STEM: 11.0401 Information Science, 11.0103 IT, 30.71 Business Analytics
  4. How to check your program's CIP before you apply (I-20, the program site, the DHS list)
  5. What to ask the International Office / DSO (copy-and-paste email template)
- **Rich assets:** CC BY 4.0 CSV of the 131 CIP 52.12 programs + **ready-to-send EN email template for the International Office / DSO**.
- **North data:** count by state of the 131 programs in 52.12 (10 in Texas: SMU, Dallas Baptist, LeTourneau, UTSA *Knowledge Management*, University of Dallas…); the DHS list version used (2024-07-22); links to each program page.
- **Mandatory care:** *"Not immigration advice; check the official source."* A program can change its CIP, so tell readers to check the I-20 and ask the DSO. Cite the DHS list with its date. Never say "you will not get OPT": the 12-month OPT still exists; only the STEM **extension** does not.
- **CTA:** "See only STEM-eligible programs on North →" (filtered list, `noindex` but useful) + the methodology page.

### QW2: "How to verify a US master's in 4 official sources" (EN + PT-BR · Week 2)

- **Pain:** fear of ghost schools, programs that cannot issue an I-20, unaccredited degrees, agency sales talk.
- **SEO & distribution role:** evergreen EN + PT-BR SEO piece anchored on `sevp certified schools` (**480/mo, SD 32**), plus strong shareability in Brazilian F-1 communities.
- **Angle:** step-by-step guide that **teaches readers to do themselves** what North automates. Builds trust; conversion is natural ("or see it all done here").
- **H2s:**
  1. Step 1: Does the program exist and graduate people? (IPEDS / College Navigator)
  2. Step 2: Is it STEM OPT-eligible? (DHS STEM list + CIP code)
  3. Step 3: Can the school issue your I-20? (SEVP certified school list)
  4. Step 4: Is it accredited? (DAPIP)
  5. Printable checklist: what to check in the 4 official sources and what only the program's site can tell you (English minimums, funding, deadlines)
- **Rich asset:** **printable 4-source verification checklist** (EN + PT-BR: IPEDS, DHS STEM, SEVP, DAPIP).
- **North data:** one real end-to-end example (such as `164988-110102`, BU Artificial Intelligence: STEM confirmed, 34 of 38 graduates international, with source and date); coverage counts (SEVP 1,506 of 1,930, accreditation 1,883 of 1,930).
- **Mandatory care:** links only to `.gov` sites and the program's official page; *"Not immigration advice; check the official source."* notice; source version dates; state that immigration rules change, without asserting any new rule that lacks an official source.
- **CTA:** "North does these 4 checks for every program, with source and date →" + the methodology page.

### QW3: "Intercâmbio na Irlanda (Stamp 2): custos reais, estudar e trabalhar e o fim do ILEP / TrustEd" (PT-BR first · Week 2, pulled forward from #12)

- **Pain:** Brazilians comparing Ireland exchange quotes see conflicting agency prices, worry about whether they can legally study and work on Stamp 2, and do not know which schools remain eligible as ILEP ends and transitions to TrustEd Ireland.
- **SEO & distribution role:** **PT-BR SEO flagship** capturing a **4,910/mo** core cluster (>5,000/mo total, SD 12–32) — `intercambio irlanda` (3,600), `intercambio irlanda preço` (320), `intercambio irlanda valor` (260), `intercambio irlanda valores` (210), `quanto custa intercambio irlanda` (210), `intercambio irlanda estudar e trabalhar` (170), `preço intercambio irlanda 6 meses` (140). Over **20×** the search volume of `mestrado nos eua`.
- **Angle:** transparent, source-first guide built directly on North's **1,119 live Irish English courses** (ILEP + TrustEd), helping students check official school eligibility and break down real costs before talking to any agency.
- **H2s:**
  1. Como funciona estudar e trabalhar na Irlanda com Stamp 2 (o que diz a fonte oficial)
  2. O fim do ILEP e a transição para o TrustEd Ireland: o que muda na escolha da escola
  3. Quanto custa um intercâmbio na Irlanda (6 a 8 meses): as categorias reais de custo sem preço de vitrine
  4. Como conferir sua escola nas listas oficiais (e nos 1.119 cursos mapeados no North)
  5. Checklist imprimível: conferência ILEP/TrustEd e planejamento de custos reais
- **Rich asset:** **checklist "Intercâmbio na Irlanda (Stamp 2): como conferir a escola no ILEP/TrustEd e planejar custos reais"**.
- **North data:** 1,119 English courses in Ireland already live in production (`/api/programs?kind=language_course&country=IE`), official ILEP + TrustEd source status, and the explicit notice that ILEP is ending.
- **Mandatory care:** *"Não é assessoria de imigração; confira na fonte oficial."* Link directly to official Irish government sources (`gov.ie` / Irish Immigration Service) for Stamp 2 work-hour limits, financial proof requirements and TrustEd rules. Never promise visa approval, job placement or unverified school prices; never attack a specific agency; preserve BR-02 ("unknown is never 'no'").
- **CTA:** "Explore all 1,119 Ireland English courses on North →" (`https://north.harpia.info/pt-br/programs` filtered to Ireland) + methodology page. Never `/placement`.

### QW4: "Where international students actually graduate in CS & Data in Texas" (EN + PT-BR · Week 3 — Reddit / Backlinks / PR study)

- **Pain:** rankings show prestige, not **where international students actually study and graduate**, which is the best signal of F-1 support and community.
- **SEO & distribution role:** **Reddit, PR and backlink engine** (`r/gradadmissions`, `r/f1visa`, `r/MSCS`, international-education newsletters), rather than a high-volume Google SEO play.
- **Angle:** original data study (IPEDS 2023-24, nonresident master's graduates) with a bar chart and a table. Made to be cited.
- **H2s:**
  1. Why "who graduates there" beats rankings for an F-1 student
  2. Top 10 Texas programs by international master's graduates (IPEDS 2023-24)
  3. Public vs. private: the official tuition next to each one
  4. Where SEVP isn't confirmed yet, and what that means (and doesn't)
  5. Methodology and download (CSV, CC BY 4.0)
- **Rich asset:** **CC BY 4.0 CSV dataset** of all 132 Texas programs with completions, international share, institutional tuition average and SEVP status.
- **North data:** total and international graduates per program; 76.8% international in Texas; institutional average tuition; SEVP status; UT Arlington, UT Dallas and UNT at the top.
- **Mandatory care:** "graduates" ≠ quality or employability. Tuition is the institutional graduate average, not the program price. "SEVP not confirmed" means there was no automatic match with the SEVP list, **not** that the school is not certified. No "best universities": use "where most graduate".
- **CTA:** "Explore all 132 Texas programs with sources →" + methodology page (optional email notification for funding & English minimums only if approved).

## 10. Distribution (lean, high return)

| Channel | How | Cadence | Care |
|---|---|---|---|
| **Organic SEO, EN** | Guides under `/guides/` targeting verified Ubersuggest clusters (#1, #5 on `stem opt` / `cip code stem`; #3 on `sevp certified schools`), sitemap in Search Console ([google-seo-setup.md](google-seo-setup.md)), internal links to program pages | Continuous | Index only guides whose body renders on the server; review `hreflang` |
| **Organic SEO, PT-BR** | **Lead with #12 (Ireland Stamp 2)** on the >5,000/mo `intercambio irlanda` cluster, followed by US F-1 guides (#1, #3, #5, #6, #8) | Continuous | Localize cleanly; link directly to live Ireland and US program pages |
| **Reddit** (`r/gradadmissions`, `r/f1visa`, `r/MSCS`, `r/OPT`, `r/IWantOut`) | **Answer real questions** with the data and the official source link; mention North only when it really helps. Post data studies (#1, #2, #4) as "I analyzed IPEDS data…" with open CSV and methodology | 3–5 useful answers a week, 1 study a month | Read each sub's rules (many forbid self-promotion); never give immigration advice; cite the source (DHS/IPEDS) before the link |
| **Brazilian communities** (Ireland exchange groups, US master's / F-1 groups, BRASA, career threads) | Share #12 + Ireland Stamp 2 checklist, PT-BR US guides and the #3 printable checklist (planned in the execution plan, phase 7) | With each PT guide | Product and official-data angle |
| **LinkedIn** (owner's profile) | Carousel with one number per slide (63% international; 131 MIS without STEM OPT; 1,119 Ireland courses verified) + link. Builder angle: "I built a map from government data" | Weekly | Product and official-data angle |
| **YouTube** (phase 2) | Screen recording: "How to verify a master's in 4 official sources" (video of QW2), EN and PT | After the 4 quick wins | Low priority while time is part-time |
| **Data backlinks** | CC BY 4.0 datasets + methodology sent to international-education newsletters and journalists covering F-1/OPT | Per study | Only checked, dated numbers |

**CTA target today:** "See programs" → `https://north.harpia.info/en/programs` (PT-BR: `https://north.harpia.info/pt-br/programs`, plus Ireland course filter for #12). **Never `/placement`.**

**Measure (GTM/GA4 already set up):** `cta_click`, `program_view`, `outbound_click` (clicks to official sources) and rich-asset downloads/prints per guide. Goals for the first 6 weeks: guides indexed, first Search Console impressions for EN keywords of #1, #3 and #5 (`stem opt`, `cip code stem`, `sevp certified schools`) and PT-BR keywords of #12 (`intercambio irlanda` cluster), first rich-asset downloads, and at least one link or citation for a data study.

## 11. Decisions log & open decisions (owner)

### Open decisions

1. Approve the **`/guides/`** section, the **curated collections** (US + Ireland) and **`/methodology`** (becomes a code task with its own decision record).
2. Email capture ("notify me when funding and English minimums are added"): the email infrastructure exists (record 0007), but marketing email is not planned yet.

### Already decided

- **2026-12-08:** Broad value proposition (§1) and open promotion with no secrecy lock (§1).
- **2026-12-10:** Real Ubersuggest data incorporated (§3); EN SEO anchored on `stem opt` / `cip code stem` / `sevp certified schools` (#1, #5, #3) with Texas studies (#2, #4) positioned as the Reddit / backlinks / PR engine (§3, §7); **Ireland (#12) pulled forward to Week 2 in PT-BR** (§3, §7, §9); and **rich material layer** added across data studies and checklists (§8).
