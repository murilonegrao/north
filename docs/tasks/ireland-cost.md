# Task: Irish money rules, Irish rent and a title-source fix (E2 leftovers)

Build work in the North repo, no new decisions needed: everything below was decided in record 0008 (C2, T7) and the SRS (FR-33, BR-07, BR-21). Read `CLAUDE.md` first.

## Read first

- `docs/decisions/0008-placement-ireland-all-levels.md`: C2 (Irish money rules as `MigrationRule` rows with check date) and T7 (CSO RIQ02 by location and bedrooms, county fallback).
- `docs/sources/ireland-immigration-rules.md`: the money facts and their official URLs (ISD-FIN, ISD-FIN25, ISD-VISA, ISD-DOCS, ISD-PMI). Use those URLs and figures; re-check each page once (one request per page, user agent `north-research`) and set today's date as the check date. If a page now says something different, use what the page says and note it in your report.
- `docs/sources/rtb-rent-index.md`: the RIQ02 spike (open CSO PxStat API, JSON-stat 2.0, no key; dimensions; latest quarter).
- `docs/requirements.md`: FR-21, FR-33, BR-07, BR-21. `docs/uml-model.md`: `rent_benchmarks`, `localities`, `source_files`.
- Existing code: `backend/north/domain/countries/ie/rules.py` (pattern for `MigrationRule` and `english_course_stay()`), `backend/north/ingest/ie/` (jobs, loader), `web/src/views/EnglishCourseDetailView.vue` (where stay facts are shown).

## Work

1. **Money rules (C2).** Add `MigrationRule` rows to the `ie` module, each with source URL and check date:
   - `ie.funds_living`: €10,000 per year for stays over 8 months; €833 per month (max €6,665) for 8 months or less.
   - `ie.fees_upfront`: fees under €6,000 paid in full; otherwise at least €6,000 before the visa or registration.
   - `ie.medical_insurance`: private medical insurance required (first year: travel insurance accepted if it covers ≥ €25,000 accident and ≥ €25,000 disease).
   Expose them like `english_course_stay()` (e.g. `english_course_money()`), compute the funds amount for a course from its weeks (≤ 8 months → €833 × months, capped at €6,665; one course on the lists gives up to 8 months). Show them on the English course detail page as a "Money you must show" block with source and check date, in all 4 locales (`add-translation` skill). Unknown course length → show the rule, not a computed amount (BR-02).
2. **Irish rent (FR-33, T7).** If `rent_benchmarks` does not exist yet, add the table as in the UML (Alembic migration). **Another agent is adding migration `0006_placement_bank` in parallel**: name yours `0007_rent_benchmarks`, set `down_revision` to the newest migration present in your tree, and say in the report that it must be re-chained onto `0006` before merging if needed. Add a job `ie.rent` that downloads RIQ02 from the CSO API by itself in the production worker and is registered in the module's `SCHEDULES` (weekly check, loads only when the file hash changed; manual run still possible; local downloads only to test), keeps the raw file under `<raw>/ie/riq02/`, and loads the latest quarter: one value per location (`ie_cso_riq02`), quarter and bedrooms (1, 2, 3, 4+; all property types), with the county as fallback (`ie_county`). Idempotent on the file hash (NFR-03). On the English course detail page, show "Average rent in <town or county>" for 1 and 2 bedrooms with the quarter and source; no value → say so, never zero.
3. **Title source fix.** Irish English courses are stored with `title_source = 'cip_title'`, which is a US term. Use a value that says the title comes from the list (e.g. `list_title`), in the loader and for existing rows (migration or a re-run of `ie.load`, your choice; explain it).

## Out of scope

The full family-cost estimate (FR-21), curation slices (FR-34), price and start dates of courses, anything in placement.

## Rules

- English only in the repo; no personal data; never read `.env`; do not edit k3s-gitops (tell the author what to change, if anything).
- Run every check before you finish (`run-checks` skill); DB tests need `NORTH_TEST_DATABASE_URL=postgresql+psycopg://north_test:north-test@127.0.0.1:5436/north_test`.
- Update `docs/uml-model.md` if the physical model changes and the source notes if a figure changed.
- **Do not commit, push or merge.** Leave the changes in your worktree and report: what was built, test counts, the migration chain note, and what the author must do (run `ie.rent` once in production after deploy).
