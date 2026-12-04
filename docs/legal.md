# Privacy policy and terms of use

Public pages, no login: `/<lang>/privacy` (`web/src/views/PrivacyView.vue`) and `/<lang>/terms`
(`web/src/views/TermsView.vue`), sharing the shell `web/src/components/LegalPage.vue`. Both are linked from the footer
of every public page (`web/src/App.vue`) and from each other. The admin area has its own layout and no footer.

The body is written in Brazilian Portuguese, the binding version under the LGPD, with `lang="pt-BR"`; in other UI
languages the page title, table-of-contents heading and a notice saying so come from i18n (`legal.*`, `footer.*`).

The operator (company name, CNPJ, city, contact) lives in one place, `web/src/legal.ts`, the same Harpia entity
used by the other Harpia products. No person is named as the data protection officer, only the contact channel.

## Keep the text true

Every statement was checked against the code on 2026-12-04. When the system changes (new personal data, new
supplier, new integration, new browser storage key, new cookie, different retention), change the text in the same
commit: update `PRIVACY_UPDATED` or `TERMS_UPDATED` in `web/src/legal.ts` and add a line to the history at the end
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

## To confirm with the owner

1. Server location (the text says only "Harpia's server", not the country).
2. Retention of server and Cloudflare access logs (the text cites the Marco Civil without a number of days).
3. Database backups (NFR-16): mention them once pgBackRest is running.
