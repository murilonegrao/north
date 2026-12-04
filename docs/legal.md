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

Every statement was checked against the code on 2026-12-04. When the system changes (new personal data, new
supplier, new integration, new browser storage key, new cookie, different retention), change the text in the same
commit: update `PRIVACY_UPDATED`, `TERMS_UPDATED` or `COOKIES_UPDATED` in `web/src/legal.ts` and add a line to the history at the end
of the page.

What the text relies on:

| Statement | Where it comes from |
|---|---|
| Public site: no account, no cookies, no analytics | no forms besides search filters; only cookie is the admin session (`api/admin/deps.py`) |
| Browser storage: locale, theme, placement results (24) | `i18n.ts`, `theme.ts`, `placement/result.ts`; admin locale in `admin/guard.ts` |
| Admin data and retention (30 days, 7 days, 90 days) | `repository/models.py`, `auth/service.py` (`purge_old_attempts`) |
| Sessions 2 h idle, 12 h absolute; TOTP required | `settings.py`, record 0006 |
| Institution contacts private, admin-only, audited, latest list only | record 0009 |
| Correspondence private; public shows only "written reply, date" | record 0002/R13 |
| Suppliers: Cloudflare, Harpia's server, Hostinger SMTP | `docs/uml-model.md` deployment, record 0007 |

## No cookie banner

North has only essential items (the admin session cookie and localStorage for locale, theme and placement
results). Under the LGPD and the ANPD cookie guide (2022) these need to be disclosed, not consented to, so there
is no consent banner; the cookie policy says why. Fonts are self-hosted and the CSP (`api/app.py`) allows only
`'self'`, so no third party loads in the page. Cloudflare sets no cookie today (checked 2026-12-04); the policy
mentions the security cookies it may set during a challenge. Adding analytics, marketing, embedded video or any
other non-essential cookie or script requires, in the same change, a banner with Accept, Reject and Settings
equally easy, nothing loaded before consent, a stored record of the choice, and an update of the cookie policy.
`web/tests/legal-pages.test.ts` lists every storage key the policy must name.

## To confirm with the owner

1. Server location (the text says only "Harpia's server", not the country).
2. Retention of server and Cloudflare access logs (the text cites the Marco Civil without a number of days).
3. Database backups (NFR-16): mention them once pgBackRest is running.
