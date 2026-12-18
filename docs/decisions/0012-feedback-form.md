---
title: "Decision record 0012 — Report a problem or suggestion"
status: accepted
date: 2026-12-18
supersedes: none
---

# 0012 — Report a problem or suggestion

The author asked for a link on the site, easy to find and to tap, that sends an email straight to the team to report errors and suggest improvements. Every public page and every admin page gets a **"Report a problem or suggestion"** link to a short form; the server queues one plain-text email to the team through the outbox of record 0007, and the worker sends it with the SMTP account it already uses. The team's address is a server setting and never reaches the browser.

(Number 0011 is taken by the placement bank record on its own branch.)

## Decisions

| # | Decision | Exact consequence |
|---|---|---|
| F1 | **Where the link is** | Public footer (`App.vue`, `.footer-report`) and a footer in the admin layout (`AdminShell.vue`), both with a 44 px touch target. Both open `/<lang>/feedback?from=<current path>`; from the admin, `<lang>` is the admin's language. The page is public, lazy-loaded, `noindex, follow`, and not in the sitemap |
| F2 | **Form** | Type (`problem` or `suggestion`), what happened (required, up to 5,000 characters), email for a reply (optional), screenshot (optional, PNG, JPEG, GIF or WebP, up to 5 MiB, sent as base64 in the JSON body, so no multipart dependency). After sending: "Received, thank you" and a link back to `from` |
| F3 | **Context added by the server** | Page (`NORTH_PUBLIC_URL` + `from`, paths on this site only), page language, version (`NORTH_GIT_SHA`, set from the `GIT_SHA` build argument the image workflow passes as `github.sha`; the package version otherwise), the browser's User-Agent, and, with a live admin session at stage `ok`, the account as `#<id> <username>`. No password, token, cookie or client data. The reporter's address becomes the Reply-To |
| F4 | **Destination** | `NORTH_FEEDBACK_TO`, default `contato@harpia.info`; server only. The legal pages still show that address as the data protection channel (LGPD art. 41), which is separate from the form |
| F5 | **CSRF** | `GET /api/feedback/token` returns a token signed with HMAC-SHA256 (key derived from `NORTH_DATABASE_URL`, random per process when unset) carrying its issue time; `POST /api/feedback` needs it in `X-CSRF-Token`. Another site can neither read the token nor send the header, and the middleware refuses cross-site POSTs to `/api/feedback` as it does for `/api/admin`. No cookie: the public site still sets none (cookie policy) |
| F6 | **Spam** | A hidden field (`website`, off screen, `aria-hidden`, out of the tab order) and a minimum of 3 seconds between the token and the POST. Either one answers as if sent and queues nothing |
| F7 | **Limits** | At most 5 reports per hour per client address (`NORTH_CLIENT_IP_HEADER`) and per signed-in account; the sixth gets 429 with `Retry-After`. Table `feedback_submissions` (`at`, `ip`, `user_id`), purged after 30 days with the login attempts |
| F8 | **Schema** | Migration `0007`: `email_outbox.reply_to`, `attachment` (bytea), `attachment_name`, `attachment_type`; table `feedback_submissions`. The screenshot is removed from the row as soon as the email is sent |
| F9 | **Privacy** | The privacy policy (section 3, retention, processors, history) describes the form; `PRIVACY_UPDATED` 2026-12-18. Nothing from the form reaches telemetry (record 0010/O7) |

## Considered options

- **A `mailto:` link**: no server work, but it publishes the address, needs a mail app on the phone and gives no page, version or account.
- **Multipart upload**: needs `python-multipart`; base64 in JSON costs a third more bytes on a 5 MiB cap and no new dependency.
- **CSRF cookie (double submit)**: would add the first cookie of the public site for no extra protection over the custom header.

## Open after this record

- The production worker already has SMTP (`smtp.hostinger.com`, secret `north-smtp`); nothing to change in k3s-gitops. If `NORTH_SMTP_HOST` is ever unset, reports wait in the outbox and the admin overview says why.
