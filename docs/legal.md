# Privacy policy, terms of use and cookie policy

Public pages, no login: `/<lang>/privacy` (`web/src/views/PrivacyView.vue`), `/<lang>/terms`
(`web/src/views/TermsView.vue`) and `/<lang>/cookies` (`web/src/views/CookiesView.vue`), sharing the shell
`web/src/components/LegalPage.vue`. All three are linked from the footer
of every public page (`web/src/App.vue`) and cross-linked. The admin area has its own layout and no footer.

The body is written in Brazilian Portuguese, the binding version under the LGPD, with `lang="pt-BR"`; in other UI
languages the page title, table-of-contents heading and a notice saying so come from i18n (`legal.*`, `footer.*`).

The operator (company name, CNPJ, city, contact) lives in one place, `web/src/legal.ts`, the same Harpia entity
used by the other Harpia products. No person is named as the data protection officer, only the contact channel.

## Keep the text true

Every statement was checked against the code on 2026-12-09. When the system changes (new personal data, new
supplier, new integration, new browser storage key, new cookie, different retention), change the text in the same
commit: update `PRIVACY_UPDATED`, `TERMS_UPDATED` or `COOKIES_UPDATED` in `web/src/legal.ts` and add a line to the history at the end
of the page.

What the text relies on:

| Statement | Where it comes from |
|---|---|
| Public site: no account; optional Google measurement only when configured and consented | no forms besides search filters; only essential cookie is the admin session (`api/admin/deps.py`); optional Google tags gated by env vars + Consent Mode v2 (`api/seo.py`, `analytics.ts`); Meta Pixel gated by the advertising consent (`metaPixel.ts`) |
| Browser storage: locale, theme, placement results (24), consent choice | `i18n.ts`, `theme.ts`, `placement/result.ts`, `analytics.ts`; admin locale in `admin/guard.ts` |
| Admin data and retention (30 days, 7 days, 90 days) | `repository/models.py`, `auth/service.py` (`purge_old_attempts`) |
| Sessions 2 h idle, 12 h absolute; TOTP required | `settings.py`, record 0006 |
| Institution contacts private, admin-only, audited, latest list only | record 0009 |
| Correspondence private; public shows only "written reply, date" | record 0002/R13 |
| Suppliers: Cloudflare, Harpia's server, Hostinger SMTP, optional Google LLC and Meta Platforms | `docs/uml-model.md` deployment, record 0007, `docs/google-seo-setup.md` |

## Consent banner and Consent Mode v2

When neither the Meta Pixel nor any Google tracking environment variable (`NORTH_GTM_ID`,
`NORTH_GA4_MEASUREMENT_ID`, `NORTH_GOOGLE_ADS_ID`) is configured, North loads only essential browser storage (`north.locale`, `north.theme`,
`north.placement.results`, plus admin-only items), keeps the strict `'self'`-only CSP, and displays no consent
banner.

When any Google tracking variable is configured on public pages (never on `/admin`), North initializes Google
Consent Mode v2 with all storage signals denied by default (`ad_storage`, `ad_user_data`,
`ad_personalization`, `analytics_storage` = `'denied'`, `wait_for_update: 500`) before loading the tag,
shows a discreet banner (`web/src/components/ConsentBanner.vue`) with Accept all, Reject all, and Preferences
equally accessible, stores the user's decision in `north.consent`, and provides a footer button to reopen
preferences at any time. `web/tests/legal-pages.test.ts` lists every storage key the policy must name.

The Meta Pixel (on by default in production) uses the same banner and loads only after the visitor allows the
advertising category. The stored choice has `version: 2`; a version 1 choice that allowed advertising predates the
pixel and is asked again, a version 1 refusal of advertising still stands. See `docs/google-seo-setup.md`.

## To confirm with the owner

1. Server location (the text says only "Harpia's server", not the country).
2. Retention of server and Cloudflare access logs (the text cites the Marco Civil without a number of days).
3. Database backups (NFR-16): mention them once pgBackRest is running.
