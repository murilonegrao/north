# North content plan (pauta de conteúdo)

**Status:** approved plan, editorial only · **Updated:** 2026-12-08 · **Numbers:** public production API (`https://north.harpia.info/api`), read on 2026-12-08; check them again on the day each piece is published.

This document is the editorial plan for North: positioning, the four content pillars, the twelve prioritized pieces and the three quick wins. It changes no code. The content architecture it recommends (§3) becomes a code task only when approved, and it would then need its own decision record.

Two rules apply to every piece, with no exception:

- **"Not immigration advice; check the official source."** (PT-BR: *"Não é assessoria de imigração; confira na fonte oficial."*) Never promise a visa, OPT, the STEM extension or H-1B, and never say a program "guarantees" anything.
- **Unknown is never "no"** (BR-02). What nobody has checked shows as "to be confirmed", never as "no". Only `confirmed_negative` counts as a negative.

## Summary

1. **North is past the 132 Texas programs.** Production serves **1,930 in-person master's programs in the US** (all 50 states, DC and Puerto Rico) and **1,119 English courses in Ireland** (Stamp 2). Technical SEO is done (sitemap with `hreflang` in 4 languages, JSON-LD, canonical). What does not exist yet is an editorial layer: no `/guides/`, no blog.
2. **The differentiator in every piece:** each value carries its official source, date and status, and unknown never becomes "no". No rankings, no aggregators.
3. **Languages:** write in **EN** (the search language for the US) and **PT-BR** in the same week. `es` and `zh-Hans` only adapt the 2 or 3 guides that perform.
4. **The advantage nobody else has is data studies built from North's own database.** Examples: 131 MIS master's programs (CIP 52.12) **do not get the STEM OPT extension**; **63%** of graduates of these programs are international (**77%** in Texas); the median nonresident graduate tuition is **US$ 20.6k**.
5. **Quick wins:** (a) the "MIS is STEM" myth; (b) where international students actually graduate in CS/Data in Texas; (c) how to verify a master's program in official sources before applying.

## 1. Value proposition and promotion

### Unique value proposition (decided 2026-12-08)

- **EN:** *Real paths to study, work, and move abroad safely — verified against official government sources, with zero agency hype.*
- **PT-BR:** *Caminhos reais para estudar, trabalhar e morar fora com segurança — conferidos nas fontes oficiais, sem promessa de agência.*
- **Supporting line:** starting with master's programs in the US (STEM OPT, I-20 and accreditation; **1,930 programs today**) and English courses in Ireland (Stamp 2; **1,119 courses today**), every value carries its source and date, and what nobody has checked shows as "to be confirmed", never as "no". Not immigration advice.

The proposition is deliberately broad (study, work, move abroad) so later countries and paths fit under it. Every piece must still say what the database covers **today**: US master's programs and Irish English courses. Do not imply coverage of work visas, other countries or other levels before they exist.

### Promotion is open (decided 2026-12-08)

There is no secrecy lock on North. The product can be announced and promoted normally, from the angle of the product and the official data. The owner's personal plans are simply not part of the content: normal discretion, not secrecy. No personal story is needed in any piece.

### Product positioning

> **North: the map of US master's programs for international students, checked against official government sources. Every value shows its source and date, and what nobody has checked shows as "to be confirmed", never as "no".**

- Sources: **IPEDS** (what exists, how many graduate, tuition), the **DHS STEM list** (STEM OPT), **SEVP** (can enroll F-1 students and issue an I-20) and **DAPIP** (accreditation).
- Positioned against rankings (U.S. News and similar), which are only **leads** (C-05), and against agencies that charge around R$ 9k to organize an application. Never name or attack a specific agency or competitor.

### Who it is for, and who it is not for

- **For:** technology professionals (often with a bachelor's in another field) planning an in-person STEM master's in the US (computing, data science, analytics, information systems) on an F-1, often bringing their family, who want to see the source of every number before paying application fees. Secondary: people choosing an English course in Ireland (Stamp 2).
- **Not for:** visa consulting or someone to "handle everything"; "best universities" rankings; online programs or fields outside the covered ones; guarantees of admission, funding, OPT or H-1B; anyone who needs per-program English minimums, funding or deadlines today (still "not yet collected").

### What we can and can never promise

| Can promise | Never promise |
|---|---|
| STEM OPT check against the DHS list, SEVP and DAPIP accreditation, with source and date | That a program "guarantees" a visa, OPT, H-1B, funding or admission |
| Official **nonresident graduate tuition, institution-wide average** (IPEDS) | "Program price" or "total cost": the number is an institutional average |
| Master's graduates and how many are international (IPEDS 2023-24) | Per-program English minimums, funding, deadlines and tuition (not collected yet) |
| English courses in Ireland from the official Stamp 2 lists | English placement test, 0–100 score, comparator, family cost: "coming soon" |
| Open search, no sign-up, in EN, ES, PT-BR and 中文 | Translation quality in ES/PT-BR/中文 (machine translation, not reviewed yet) |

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
- **English placement test:** the `/placement` route exists in the front end and the question bank is in progress (record 0008), but `/api/placement/form` returned 404 in production on 2026-12-08. Treat it as "coming soon" and never use `/placement` as a CTA target.

## 3. Content architecture (recommendation)

North has no blog or guides today, and no indexable per-state or per-field pages: filtered lists (`/programs?state=TX`) are `noindex` on purpose. Lean recommendation:

1. **`/:lang/guides/:slug`**, the editorial section ("guides" fits a data product better than "blog").
   - Content as versioned Markdown in the repo (`content/guides/<slug>/<lang>.md`, front matter with title, description, date, sources and `last_verified`).
   - `seo.py` already renders the `<head>` on the server. It must be extended so guides render **the body** on the server or at build time, without depending on JS. Add guides to `sitemap.xml`, with `hreflang` only for languages that really have a translation.
   - JSON-LD `Article` with `citation` pointing to the official sources.
2. **Curated collection pages** (programmatic, but controlled): clean, indexable URLs such as `/:lang/programs/collections/texas-stem-computing`. Each has 150–300 words of editorial text, the table from the API, *"data as of"* and the methodology. Start with **5 to 10 collections**, not 50 states × 4 fields: thin pages generated in bulk are a low-quality-content risk.
3. **`/:lang/methodology`**, a fixed page on the sources and on "unknown ≠ no". The natural backlink target and the page every guide links to.
4. Internal links: guide → collection → program page (already indexable), and back.
5. **CC BY 4.0 dump** (already planned for v0.1): publish each data study's CSV with it. Journalists and researchers link datasets.

## 4. Audience and languages

| Audience | Core pain | Language |
|---|---|---|
| International (India, Nigeria, Brazil, Latin America, China) looking for an MS in CS/Data/Analytics in the US | "Does this master's get STEM OPT? Can the school issue an I-20? What does it really cost?" | **EN**: search volume and Reddit |
| Brazilians (tech, career changers, with family) planning an F-1 | Same, plus F-2 (the spouse cannot work), family cost and a bachelor's in another field | **PT-BR**: SERPs with little good competition |
| Spanish and Chinese speakers | Same | `es` / `zh-Hans` **later**, adapting the guides that perform, with human review |

**Production rule:** write **EN first** and adapt to **PT-BR in the same week**. Localize rather than translate (F-2 examples, WES credential evaluation). Each guide starts with at most 2 languages, and `hreflang` lists only the ones that exist.

## 5. Editorial pillars

1. **Safe choice (STEM OPT, SEVP, accreditation).** How not to end up in a master's without the STEM extension, a school that cannot issue an I-20 or an unaccredited program. Funnel: top and middle. The pillar closest to the product.
2. **Real cost and transparency.** Official tuition vs. the "sticker price", the four numbers (tuition, I-20 proof of funds, cost of living, family total), what rankings do not show. Always say North's number is an **institutional average**.
3. **Data studies from North's database.** Analyses that exist only because North joins IPEDS, DHS, SEVP and DAPIP: where international students graduate, which "MIS" programs are not STEM, tuition by state. **The backlink pillar.** Start with Texas (the most mature slice and the pilot), then go national.
4. **Methodology and trust.** How to read IPEDS, what a CIP code is, why "not confirmed" ≠ "no". Funnel: middle and bottom. Builds authority and answers objections.

## 6. Prioritized plan (12 pieces)

Funnel: T = top, M = middle, B = bottom · **★ = study with North's own data** · numbers from the API on 2026-12-08, to be re-checked on publication.

| # | Title EN / PT-BR | Pain | Format | Focus keyword EN / PT-BR | Funnel | CTA | Language |
|---|---|---|---|---|---|---|---|
| 1 ★ | **"131 US master's in MIS don't qualify for STEM OPT: check yours"** / "131 mestrados de MIS nos EUA não dão STEM OPT: confira o seu" | Choosing an MS in Management Information Systems expecting 36 months of OPT | Myth vs. fact + data | `is MIS STEM OPT eligible` / `MIS é STEM OPT` | T | Filter STEM-eligible programs on North | EN + PT |
| 2 ★ | **"Where international students actually graduate in CS & Data in Texas (IPEDS 2023-24)"** / "Onde os estrangeiros de fato se formam em CS e Data no Texas" | "Will I be the only international student? Which schools really graduate them?" | Data study + table | `best universities in Texas for international students masters computer science` / `mestrado computação Texas estrangeiros` | T | Texas collection on North | EN + PT |
| 3 | **"How to verify a US master's program in 4 official sources before you apply"** / "Como conferir um mestrado nos EUA em 4 fontes oficiais antes de se inscrever" | Fear of scams, schools without SEVP, unaccredited degrees | Practical guide + checklist | `how to check if university is SEVP certified` / `como saber se universidade é certificada SEVP` | M | Every program on North already shows the 4 checks | EN + PT |
| 4 ★ | **"The cheapest STEM master's in Texas by official tuition data"** / "Os mestrados STEM mais baratos do Texas, pelos dados oficiais" | Tight budget (especially families) | Ordered by official data, with caveats | `cheapest masters in Texas for international students` / `mestrado barato EUA` | T | Sort by tuition on North | EN + PT |
| 5 | **"STEM OPT explained: what the CIP code on your I-20 decides"** / "STEM OPT sem mistério: o que o CIP code do seu I-20 decide" | Not understanding why the CIP, not the program name, matters | Explainer | `STEM OPT CIP code` / `CIP code STEM OPT` | T/M | Search by CIP on North | EN + PT |
| 6 ★ | **"US master's tuition for international students: what IPEDS says, state by state"** / "Quanto custa um mestrado nos EUA para estrangeiro, estado por estado" | Inflated or inconsistent agency numbers | Data study (median by state, public vs. private) | `masters tuition USA international students` / `quanto custa mestrado nos EUA` | T | See your state's range | EN + PT (strong in PT) |
| 7 | **"'Not confirmed' is not 'no': how to read official data on a master's program"** / "'A confirmar' não é 'não': como ler dado oficial de um mestrado" | Distrust of data, not knowing what each status means | Manifesto + methodology | `IPEDS data explained` / `dados oficiais universidades EUA` | M | Methodology page | EN + PT |
| 8 | **"F-1 with family: what F-2 means for your budget (and why funding is filter #2)"** / "F-1 com família: o que o F-2 muda no orçamento" | Planning a household budget when the spouse cannot work | Guide + simple calculation (text) | `F-2 visa spouse work` / `visto F-2 cônjuge pode trabalhar` | T | Waiting list for family cost on North | **PT first**, then EN |
| 9 ★ | **"Data Science vs Business Analytics vs CS master's: what official data shows"** / "Data Science, Business Analytics ou Computação: o que os dados oficiais mostram" | Choosing the field (North's 4 CIP families) | Data comparison (programs, graduates, % international, tuition) | `data science vs business analytics masters` / `mestrado data science ou business analytics` | M | Filter by family | EN + PT |
| 10 | **"US master's with a non-CS bachelor's: what to check on each program"** / "Mestrado em TI nos EUA vindo de outra área: o que conferir" | A bachelor's in another field | Guide + checklist | `masters in computer science without cs background USA` / `mestrado computação sem graduação em TI` | M | Program page → official site | EN + PT |
| 11 ★ | **"New master's programs with zero graduates yet: opportunity or risk?"** / "Mestrados sem nenhum formando ainda: oportunidade ou risco?" | Shiny new programs with no track record | Data study (383 programs without graduates in IPEDS 2023-24) | `new masters programs USA` / `mestrado novo EUA vale a pena` | M | Graduate history on North | EN |
| 12 | **"Ireland Stamp 2 English courses after ILEP ends: what changes"** / "Cursos de inglês com Stamp 2 na Irlanda: o que muda com o fim do ILEP" | Choosing a school that may lose eligibility | Guide + data (1,119 courses) | `ILEP TrustEd Ireland` / `Stamp 2 escola de inglês Dublin` | T | Ireland course list on North | **PT first** |

**Suggested order (6 weeks, 2 pieces a week):** weeks 1–2: #1, #3, #2; weeks 3–4: #5, #4, #7; weeks 5–6: #6, #9, #8. #10–#12 as time allows; #12 only if Ireland is pushed now (recommendation: US only for the first 6 weeks).

**Real data for the studies (API, 2026-12-08):**

- National: 1,930 programs · 1,783 STEM-eligible / 147 not (131 are CIP 52.12, flag `no_stem_opt_extension`) · SEVP confirmed for 1,506 · 106,326 graduates, 67,363 international (**63.4%**) · median tuition US$ 20,592 (US$ 1,260 to US$ 66,716) · 491 programs under US$ 15k.
- Largest producers of international graduates nationally: Trine (IN) Information Science, 1,372 · Georgia Tech CS, 1,212 · Central Missouri CS, 1,145 · UT Arlington CS, 997 · USC CS, 905.
- Texas: 132 programs · 121 STEM / 11 not (10 MIS 52.12) · SEVP confirmed for 106, 26 to be confirmed · 11,082 graduates, 8,511 international (**76.8%**) · median tuition US$ 17,532 (public: US$ 15,338).
- Top Texas by international graduates: UT Arlington CS (997 of 1,007) · UT Dallas Business Analytics (898) · UNT CS (833) · UT Dallas Information Science (709) · UNT IT (450).
- Cheapest Texas programs with graduates: Midwestern State, US$ 5,416 (CS and Business Analytics) · West Texas A&M, US$ 6,378 · Texas A&M-Kingsville, US$ 10,968 (100 international graduates) · East Texas A&M, US$ 11,196.

## 7. Top 3 quick wins: mini-briefs

### QW1: "131 US master's in MIS don't qualify for STEM OPT" (EN + PT-BR)

- **Pain:** many people pick MIS as "tech and more accessible" and learn too late that CIP 52.12 is **not** on the DHS STEM list, which removes the 24-month STEM extension.
- **Angle:** counterintuitive and verifiable: "It says 'Information Systems', but the government does not count it as STEM." Fast to produce, because the flag `no_stem_opt_extension` already holds the data.
- **H2s:**
  1. What STEM OPT is (and why the CIP code, not the name, decides)
  2. The data: 131 MIS programs (CIP 52.12) without the STEM extension, by state
  3. The look-alikes that *are* STEM: 11.0401 Information Science, 11.0103 IT, 30.71 Business Analytics
  4. How to check your program's CIP before you apply (I-20, the program site, the DHS list)
  5. What to ask the international office (template email)
- **North data:** count by state of the 131 programs in 52.12 (10 in Texas: SMU, Dallas Baptist, LeTourneau, UTSA *Knowledge Management*, University of Dallas…); the DHS list version used (2024-07-22); links to each program page.
- **Mandatory care:** *"Not immigration advice."* A program can change its CIP, so tell readers to check the I-20 and ask the DSO. Cite the DHS list with its date. Never say "you will not get OPT": the 12-month OPT still exists; only the STEM **extension** does not.
- **CTA:** "See only STEM-eligible programs on North →" (filtered list, `noindex` but useful) + the methodology page.

### QW2: "Where international students actually graduate in CS & Data in Texas" (EN + PT-BR)

- **Pain:** rankings show prestige, not **where international students actually study and graduate**, which is the best signal of F-1 support and community.
- **Angle:** original data study (IPEDS 2023-24, nonresident master's graduates) with a bar chart and a table. Made to be cited.
- **H2s:**
  1. Why "who graduates there" beats rankings for an F-1 student
  2. Top 10 Texas programs by international master's graduates (IPEDS 2023-24)
  3. Public vs. private: the official tuition next to each one
  4. Where SEVP isn't confirmed yet, and what that means (and doesn't)
  5. Methodology and download (CSV, CC BY 4.0)
- **North data:** total and international graduates per program; 76.8% international in Texas; institutional average tuition; SEVP status; UT Arlington, UT Dallas and UNT at the top.
- **Mandatory care:** "graduates" ≠ quality or employability. Tuition is the institutional graduate average, not the program price. "SEVP not confirmed" means there was no automatic match with the SEVP list, **not** that the school is not certified. No "best universities": use "where most graduate".
- **CTA:** "Explore all 132 Texas programs with sources →" + "Get notified when funding & English minimums are added" (email capture, only if approved).

### QW3: "How to verify a US master's in 4 official sources" (EN + PT-BR)

- **Pain:** fear of ghost schools, programs that cannot issue an I-20, unaccredited degrees, agency sales talk.
- **Angle:** evergreen step-by-step guide that **teaches readers to do themselves** what North automates. Builds trust; conversion is natural ("or see it all done here").
- **H2s:**
  1. Step 1: Does the program exist and graduate people? (IPEDS / College Navigator)
  2. Step 2: Is it STEM OPT-eligible? (DHS STEM list + CIP code)
  3. Step 3: Can the school issue your I-20? (SEVP certified school list)
  4. Step 4: Is it accredited? (DAPIP)
  5. Checklist: what only the program's site or international office can tell you (English minimums, funding, deadlines)
- **North data:** one real end-to-end example (such as `164988-110102`, BU Artificial Intelligence: STEM confirmed, 34 of 38 graduates international, with source and date); coverage counts (SEVP 1,506 of 1,930, accreditation 1,883 of 1,930).
- **Mandatory care:** links only to `.gov` sites and the program's official page; the not-immigration-advice notice; source version dates; say immigration rules change, without stating any new rule that lacks an official source.
- **CTA:** "North does these 4 checks for every program, with source and date →" + the methodology page.

## 8. Distribution (lean, high return)

| Channel | How | Cadence | Care |
|---|---|---|---|
| **Organic SEO, EN + PT-BR** | Guides under `/guides/`, sitemap submitted in Search Console ([google-seo-setup.md](google-seo-setup.md)), internal links to program pages | Continuous | Index only guides whose body renders on the server; review `hreflang` |
| **Reddit** (`r/gradadmissions`, `r/f1visa`, `r/MSCS`, `r/OPT`, `r/IWantOut`) | **Answer real questions** with the data and the official source link; mention North only when it really helps. Post data studies (#1, #2) as "I analyzed IPEDS data…" with open methodology | 3–5 useful answers a week, 1 study a month | Read each sub's rules (many forbid self-promotion); never give immigration advice; cite the source (DHS list) before the link |
| **Brazilian communities** (US master's / F-1 groups, BRASA, career threads) | Share PT-BR guides and the #3 checklist (planned in the execution plan, phase 7) | With each PT guide | Product and official-data angle |
| **LinkedIn** (owner's profile) | Carousel with one number per slide (63% international; 131 MIS without STEM OPT) + link. Builder angle: "I built a map from government data" | Weekly | Product and official-data angle |
| **YouTube** (phase 2) | Screen recording: "How to verify a master's in 4 official sources" (video of QW3), EN and PT | After the 3 quick wins | Low priority while time is part-time |
| **Data backlinks** | CC BY 4.0 dataset + methodology sent to international-education newsletters and journalists covering F-1/OPT | Per study | Only checked, dated numbers |

**CTA target today:** "See programs" → `https://north.harpia.info/en/programs` (PT-BR: `https://north.harpia.info/pt-br/programs`). Never `/placement`.

**Measure (GTM/GA4 already set up):** `cta_click`, `program_view` and `outbound_click` (clicks to official sources) per guide. Goals for the first 6 weeks: guides indexed, first Search Console impressions for the keywords of #1, #3 and #5, and at least one link or citation for a data study.

## 9. Open decisions (owner)

1. Approve the **`/guides/`** section, the **curated collections** and **`/methodology`** (becomes a code task with its own decision record).
2. Email capture ("notify me when funding and English minimums are added"): the email infrastructure exists (record 0007), but marketing email is not planned yet.
3. Ireland (#12) now, or 100% US for the first 6 weeks (recommended: US first).

Already decided on 2026-12-08: the broad value proposition (§1) and open promotion with no secrecy lock (§1).
