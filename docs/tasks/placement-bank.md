# Task: placement item bank in the database (record 0011, phases 1–3)

You are implementing decision record 0011 in the North repo. Planning is done; this is build work. Read this whole brief before starting.

## Read first

1. `CLAUDE.md` (ground rules, layout, checks).
2. `docs/decisions/0011-placement-bank-in-database.md`: the decision. It wins over anything older.
3. `docs/decisions/0008-placement-ireland-all-levels.md`, T17–T24 (placement context; T21 is superseded by 0011).
4. `docs/requirements.md` v2.3: FR-28, FR-29, FR-35, FR-40, BR-19, BR-20, NFR-17–19.
5. A visual of the target (screens, admin table, flow): https://claude.ai/artifact/7jC9dPr5hpz9tchwygs2UJ (if you cannot open it, the record is enough).

## Where things stand

- Placement v0 is live: the bank is YAML in `data/placement/items/`, bundled into the page by the `north-yaml` Vite plugin (`web/vite.config.ts`); scoring runs in the browser (`web/src/placement/score.ts`); the bank is loaded in `web/src/placement/bank.ts`; the screen is `web/src/views/PlacementView.vue`; results in localStorage (`web/src/placement/result.ts`).
- **Uncommitted in the working tree, keep it:** a reading section (`data/placement/items/reading.yaml`, 4 passages × 4 items, A2–C1), bank_version bumped to 0.2, passage display in `PlacementView.vue`, new i18n keys (`resultLabelNoListening`, `aboutText`, updated `factSkills`) in the 4 locales, updated tests. All checks pass with it. It becomes part of the seed (52 items: grammar, vocabulary, reading).
- Latest migration: `backend/north/repository/migrations/versions/0005_institution_contacts.py`. Yours is `0006_placement_bank`.

## Scope

### Phase 1: bank, seed, admin review

- Tables (SQLAlchemy models + Alembic `0006`):
  - `placement_passages`: id (`re-p01`…), skill, band, title, text, audio_file, voice, speed, status, version, created_at.
  - `placement_items`: id (`gr-b1-03`…), version, skill, band, passage_id, prompt, options (4), answer (0–3), explanation, author, status ∈ `draft|approved|retired`, created_at, approved_at. Key on (id, version). Editing an approved item creates version n+1 and retires version n; nothing is deleted.
  - `placement_item_stats`: per (item id, version): served, answered, correct, skipped, picks per option (4 ints), correct and answered per overall band of the form (A2, B1, B2, C1, below_A2). Aggregates only; never a row per person.
- Move the YAML files to `data/placement/seed/` and add an idempotent job `placement.seed` (job kinds pattern: see `backend/north/ingest/ie/jobs.py` and `north/jobs/registry`) that inserts items and passages not yet present as `approved`. Keep `schema/placement-item.schema.json`; adapt `schema/validate_placement.py` to the new folder.
- Approval checks (NFR-18) in Python, same rules as `schema/validate_placement.py`: 4 unique options, answer in range, id prefix matches skill and band, reading items have an existing passage. Put the pure rules in `backend/north/domain/placement/` (no I/O; `test_architecture.py` enforces it).
- Admin API under `backend/north/api/admin/placement.py` (role `admin`; `curator` may create drafts and edit drafts, only `admin` approves or retires; check how roles work in `api/admin/deps.py`): list by skill/band/status, get, create draft, edit (draft in place; approved → new version), approve, retire, stats. Audit approve/retire in `audit_log`.
- Admin screens in `web/src/admin/views/` (lazy chunk, en + pt-BR only): list with filters and the stats columns, item editor that previews the item as the student sees it.

### Phase 2: drawn form and server scoring

- `GET /api/placement/form`: per skill and band A2–C1: grammar 6, vocabulary 6, reading 1 approved passage with its 4 items. Draw without replacement, weight `1 / (1 + served)` (weighted random, not "least served first"). Accept an optional list of item ids to avoid (sent by the browser from localStorage, last ~200 seen); fall back to seen items when a band runs short. Increment `served` for the drawn items (one UPDATE, atomic). Response: items without `answer` and `explanation`, passages, and a form token.
- Form token: stateless, HMAC-signed list of (item id, version) + issue time, valid ~3 hours. If `backend/north/settings.py` has no suitable secret, add `NORTH_PLACEMENT_SECRET` to `.env.example` and settings, and tell the author to add it in k3s-gitops (do not edit that repo; never read `.env`).
- `POST /api/placement/score`: token + answers (index or null for skipped). Verify the token, score with the FR-29 rule (port `skillBand`, `tally`, `overallLevel` from `web/src/placement/score.ts` to `domain/placement/`, with tests mirroring `web/tests/placement-score.test.ts`), update the stats counters (answered/correct/skipped, picks, per overall band), return bands per skill, overall band, bank snapshot info, and for missed items: prompt, right option, explanation. Store nothing about the person; never log the request body. Rate-limit both endpoints per IP (look at the login throttling in `north/auth/` for the existing pattern; keep it simple). A token may be scored more than once; no need to track used tokens.
- Web: `PlacementView.vue` fetches the form, shows it as today (sections, passage above reading items), posts answers, shows the result. The result keeps going to localStorage in the same shape plus the item ids seen (FR-35 and the English-course filter keep working). Intro text: question count and minutes from the form; add "the questions change on each attempt" in all 4 locales (`add-translation` skill). Remove the YAML imports and the `north-yaml` plugin and the `yaml` dev dependency if nothing else uses them; the CEFR mappings CSV stays bundled. Update the Dockerfile (`COPY data/placement`) accordingly. Handle API failure with a clear message and a retry.

### Phase 3: statistics and flags

- Admin stats per item version: served, answered, correct %, skipped, picks per option, correct % per overall band.
- Flag for review once `answered ≥ 30` when: the correct rate does not fit the band (thresholds as constants in `domain/placement/`, start with A2 < 60%, C1 > 90%, and so on, documented in code), the correct rate does not rise with the overall band (C1 ≤ A2 + 10 points), or a wrong option is picked more often than the right one. Flags are computed on read, not stored.

## Out of scope

Result by email, history across attempts, the "official test taken" question, affiliate links, listening audio, weighting items in the score, writing new item batches (the author will do that via the admin).

## Rules

- English only in code, comments, docs, commits. UI strings through i18n.
- Unknown is never negative; skipped is not wrong (count it separately).
- Update `docs/uml-model.md` (physical model: the three tables), `docs/api/` if public endpoints are documented there, and the `CLAUDE.md` checks line if `validate_placement.py` changes.
- Run every check before you finish (`run-checks` skill):
  ```sh
  cd backend && uv run ruff check . && NORTH_TEST_DATABASE_URL=postgresql+psycopg://north_test:north-test@127.0.0.1:5436/north_test uv run pytest
  cd web && npm run test -- --run && npm run build
  uv run --with jsonschema python -I schema/validate.py
  uv run --with jsonschema --with pyyaml python -I schema/validate_placement.py
  ```
  DB tests are skipped without `NORTH_TEST_DATABASE_URL`; make sure they actually run.
- **Do not commit or push** unless the author asks. Pushing to main deploys to production.
- Report at the end: what was built per phase, test counts, anything the author must do (secret in k3s-gitops, running `placement.seed` once in production), and any deviation from record 0011 with the reason.
