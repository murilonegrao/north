# Google Products and Technical SEO Setup

North is prepared at runtime for **Google Tag Manager (GTM)**, **Google Analytics 4 (GA4)**, **Google Ads**, **Google Search Console**, and full multilingual technical SEO (`en`, `es`, `pt-BR`, `zh-Hans`).

Because the Docker image is built once in CI (`.github/workflows/imagem.yml`) without secrets or environment-specific IDs, all Google and canonical URL settings are injected at **runtime** by FastAPI (`backend/north/settings.py`, `backend/north/api/seo.py`).

## Environment Variables

All runtime variables follow North's `NORTH_` prefix (unprefixed equivalents such as `GTM_ID` are also accepted as aliases for convenience). Leave any variable empty to disable that feature completely.

| Variable | Alias | Format / Example | Purpose |
|---|---|---|---|
| `NORTH_PUBLIC_URL` | — | `https://north.harpia.info` | Base URL for canonical links, `hreflang`, Open Graph, JSON-LD, `robots.txt`, and the sitemaps (never taken from the request `Host` header). |
| `NORTH_GTM_ID` | `GTM_ID` | `GTM-XXXXXXX` | Google Tag Manager container ID. When set, **only GTM loads** (standalone `gtag.js` is suppressed to prevent duplicate GA4 events). |
| `NORTH_GA4_MEASUREMENT_ID` | `GA4_MEASUREMENT_ID` | `G-XXXXXXXXXX` | GA4 measurement ID for direct `gtag.js` loading when `NORTH_GTM_ID` is unset. |
| `NORTH_GOOGLE_ADS_ID` | `GOOGLE_ADS_ID` | `AW-XXXXXXXXXX` | Google Ads account ID. Loaded via `gtag.js` when `NORTH_GTM_ID` is unset; exposed to conversion helpers. |
| `NORTH_GOOGLE_ADS_CONVERSION_LABEL` | `GOOGLE_ADS_CONVERSION_LABEL` | `AbCdEfGhIjKl` | Optional Google Ads conversion label paired with `NORTH_GOOGLE_ADS_ID`. |
| `NORTH_META_PIXEL_ID` | `META_PIXEL_ID` | `1258581715493166` | Meta Pixel id; see [Meta Pixel](#meta-pixel) for the production default. |
| `NORTH_GOOGLE_SITE_VERIFICATION` | `GOOGLE_SITE_VERIFICATION` | verification token | Emits `<meta name="google-site-verification" content="..." />` on public pages only. Does **not** load scripts, relax CSP, or show a consent banner. |

For standalone frontend Vite development (`cd web && npm run dev`), equivalent `VITE_*` variables (`VITE_GTM_ID`, `VITE_GA4_MEASUREMENT_ID`, `VITE_GOOGLE_ADS_ID`, `VITE_GOOGLE_ADS_CONVERSION_LABEL`) are supported as a fallback when FastAPI is not serving `index.html`.

### Behavior when unset

- When `NORTH_GTM_ID`, `NORTH_GA4_MEASUREMENT_ID`, and `NORTH_GOOGLE_ADS_ID` are all empty (and the Meta Pixel is off):
  - Zero external Google scripts are injected.
  - Zero Google domains are added to `Content-Security-Policy` (the strict `'self'`-only policy remains unchanged).
  - No consent banner or footer cookie-preferences button is rendered.
- On `/admin` and `/api/*` routes, Google scripts and verification tags are **never** injected, even when configured.

### Deploying with `k3s-gitops`

Add the desired variables to the `north` Deployment in `k3s-gitops/manifests/north/` (see `deploy/k8s/admin/web-patch.yaml`):

```yaml
env:
  - name: NORTH_PUBLIC_URL
    value: "https://north.harpia.info"
  - name: NORTH_GOOGLE_SITE_VERIFICATION
    value: "<token-from-search-console>"
  # Choose GTM (recommended when managing GA4 + Ads together):
  - name: NORTH_GTM_ID
    value: "GTM-XXXXXXX"
  # Or omit NORTH_GTM_ID and set direct gtag.js IDs instead:
  # - name: NORTH_GA4_MEASUREMENT_ID
  #   value: "G-XXXXXXXXXX"
  # - name: NORTH_GOOGLE_ADS_ID
  #   value: "AW-XXXXXXXXXX"
  # - name: NORTH_GOOGLE_ADS_CONVERSION_LABEL
  #   value: "<conversion-label>"
```

None of these identifiers are secrets (they appear in public HTML), so they can live in the Deployment manifest or a ConfigMap; no rebuild of the container image is needed when changing them.

## Privacy, LGPD / GDPR, and Google Consent Mode v2

North serves an international audience (US, Europe, Brazil, and beyond):

1. **Denied by default before tag load:** Whenever any tracking ID is active, FastAPI injects a hashed inline bootstrap script **before** `gtm.js` / `gtag/js` that initializes `window.dataLayer`, `window.gtag`, and:
   ```js
   gtag('consent', 'default', {
     ad_storage: 'denied',
     ad_user_data: 'denied',
     ad_personalization: 'denied',
     analytics_storage: 'denied',
     wait_for_update: 500
   });
   ```
2. **Stored preferences:** If the visitor already saved a choice in `localStorage` (`north.consent`), the bootstrap immediately applies `gtag('consent', 'update', ...)` before tags fire.
3. **Accessible consent banner:** Rendered in all four UI languages (`en`, `es`, `pt-BR`, `zh-Hans`) with equally accessible **Accept all**, **Reject all**, and **Preferences** (Analytics vs Advertising categories). Visitors can change or revoke consent at any time via **Cookie preferences** in the footer or on `/<lang>/cookies`.
4. **Zero PII:** `web/src/analytics.ts` strips forbidden keys (`email`, `phone`, `name`, `q`, `query`, `search_term`, `answers`, `placement_result`, `band`). Free-text search queries and local English placement test results (BR-19) are **never** sent to Google.

## Content Security Policy (CSP)

North preserves a strict CSP without `'unsafe-inline'` in `script-src` or `style-src`:

- Inline bootstrap scripts (`index.html` theme script and, when tracking is enabled, the Consent Mode v2 bootstrap script) are authorized strictly by their SHA-256 hashes computed on the rendered HTML.
- Official Google domains (`googletagmanager.com`, `google-analytics.com`, `*.google-analytics.com`, `*.analytics.google.com`, `googleadservices.com`, `googleads.g.doubleclick.net`, `stats.g.doubleclick.net`, `td.doubleclick.net`, `www.google.com`) are added to `script-src`, `connect-src`, `img-src`, and `frame-src` **only** on public HTML responses when tracking is configured.
- `/api/*` and `/admin/*` always keep the strict `'self'`-only CSP.
- **GTM tip:** Because `'unsafe-inline'` is intentionally omitted from `script-src`, use GTM's built-in **Google Tag**, **GA4 Event**, **Conversion Linker**, and **Google Ads Conversion Tracking** templates rather than Custom HTML inline `<script>` tags.

## Meta Pixel

Loaded by the web app (`web/src/metaPixel.ts`), never by GTM. FastAPI puts the pixel id in public pages
(`north-meta-config`) and their CSP allows `www.facebook.com` and, as scripts
only, `connect.facebook.net/en_US/fbevents.js` and `connect.facebook.net/signals/config/` (the rest of that host, such as
`/signals/pdl/query`, which reads personal data, stays blocked); `/admin` and `/api` get
neither.

- **Setting:** `NORTH_META_PIXEL_ID` (alias `META_PIXEL_ID`). Unset, it is `1258581715493166` when `NORTH_PUBLIC_URL`
  is `https://north.harpia.info` and off anywhere else. Set to an empty value, it is off.
- **Consent:** nothing from Meta loads before the visitor allows Advertising. A refusal calls
  `fbq('consent', 'revoke')` and deletes `_fbp` and `_fbc`.
- **Events:** `PageView` on public pages and `Contact` (with `content_name: North`) on `mailto:` and `wa.me` links. There
  is no public sign-up, so there is no `CompleteRegistration`.
- **Addresses:** Meta receives the page address with every event. Only the routes in `PUBLIC_ROUTES` count, and only
  with no query besides campaign parameters (`utm_*`, `fbclid`, `gclid`, `gbraid`, `wbraid`): a catalog with a search
  text or filter sends nothing. Going from a public page to `/admin` reloads the document, so the pixel is not there.
- **New route:** it sends nothing until it is added to `PUBLIC_ROUTES`.

## Public `dataLayer` Events

| Event | When fired | Structured parameters (no PII) |
|---|---|---|
| `page_view` | SPA route change between public pages | `page_path`, `page_title`, `page_language` |
| `cta_click` | Clicking a home path CTA or placement link from courses | `cta_id`, `destination`, `locale` |
| `outbound_click` | Clicking an official source link, institution website, or rule reference | `link_type`, `link_domain` (hostname only), optional `program_id` |
| `filter_apply` | Applying, sorting, or clearing catalog filters | `catalog`, `filter_keys`, `active_count`, `has_query`, `sort`, `order` |
| `program_view` | Loading a US degree program or Ireland English course detail page | `program_id`, `kind`, `country`, `state`, `cip_family`, `degree`, `status` |
| `language_switch` | Switching UI language in the header switcher | `from_locale`, `to_locale` |

## Technical SEO Overview

- **`/robots.txt`**: Dynamic endpoint using `NORTH_PUBLIC_URL`, disallowing `/api/`, `/api`, `/admin/`, and `/admin`, and pointing `Sitemap:` to the sitemap index, `{NORTH_PUBLIC_URL}/sitemap.xml`.
- **`/sitemap.xml`**: Dynamic sitemap index (also served at `/sitemap-index.xml`) listing one sitemap per language: `/sitemap-en.xml`, `/sitemap-es.xml`, `/sitemap-pt-br.xml` and `/sitemap-zh-hans.xml`. Each index entry carries the newest `<lastmod>` of its file. `/sitemap.xml` stays the index so the address already submitted to Search Console keeps working.
- **`/sitemap-{lang}.xml`**: All canonical public static routes of that language (`/{lang}/`, `/programs`, `/english-courses`, `/placement`, `/privacy`, `/terms`, `/cookies`) plus every public degree program (`/programs/{id}`) and English course (`/english-courses/{id}`) from PostgreSQL. Every entry keeps the full `xhtml:link` `hreflang` alternates (`en`, `es`, `pt-BR`, `zh-Hans`, `x-default`); programs carry `<lastmod>`, the UTC date of their last update (static pages carry none). A language past the protocol limits (50,000 URLs or 50 MB uncompressed per file) is split into numbered parts, `/sitemap-{lang}-1.xml`, `/sitemap-{lang}-2.xml` and so on, and the index lists the parts instead. `backend/tests/test_sitemap.py` validates every file against the sitemaps.org schemas.
- **Canonical & anti-bloat rules**:
  - Clean public routes carry absolute `<link rel="canonical">` and full `hreflang` tags (server-rendered in FastAPI and kept synced in Vue Router).
  - Parameterized filter/search/sort/pagination URLs (`/programs?...`, `/english-courses?...`) point `<link rel="canonical">` to the clean listing page and emit `noindex, follow` (both `<meta name="robots">` and `X-Robots-Tag`) to prevent search-index spam.
  - `/admin/*` and `/api/*` always return `X-Robots-Tag: noindex, nofollow`.
- **Open Graph, Twitter Cards, and JSON-LD**:
  - Server-rendered per route and language so social crawlers and bots receive accurate `<title>`, `<meta name="description">`, `og:*`, `twitter:*`, and `/og-north.png` (1200×630) without executing JS.
  - Valid Schema.org JSON-LD (`Organization`, `WebSite`, `WebApplication`, plus `EducationalOccupationalProgram` on degree pages and `Course` on English course pages). Unknown values (such as uncollected tuition) are omitted completely — never emitted as `0` (BR-02).

## Step-by-Step Setup in Google Consoles

### 1. Google Search Console
1. Open [Google Search Console](https://search.google.com/search-console) and add a **URL prefix** property for `https://north.harpia.info` (or a **Domain** property via DNS TXT).
2. For HTML tag verification, copy the `content` token from `<meta name="google-site-verification" content="TOKEN" />` and set `NORTH_GOOGLE_SITE_VERIFICATION=TOKEN` in `k3s-gitops/manifests/north/`.
3. Deploy and verify `curl -s https://north.harpia.info/en/ | grep google-site-verification`.
4. Click **Verify** in Search Console, then open **Sitemaps** and submit `https://north.harpia.info/sitemap.xml`.
5. Use **URL Inspection** on `/en/`, `/pt-br/programs`, and a sample program detail URL to confirm canonical, `hreflang`, and structured data.

### 2. Google Tag Manager (recommended)
1. Create a Web container in [Google Tag Manager](https://tagmanager.google.com/) and note its `GTM-XXXXXXX` ID.
2. Enable **Consent Overview** in Container Settings (*Admin → Container Settings → Enable consent overview*).
3. Add a **Google Tag** with your GA4 Measurement ID (`G-XXXXXXXXXX`), triggered on **Initialization - All Pages** (Consent Mode v2 is already initialized before `gtm.js` loads).
4. Add **GA4 Event** tags triggered by Custom Events matching `cta_click`, `outbound_click`, `filter_apply`, `program_view`, `language_switch`, and `page_view`, mapping the dataLayer variables listed above.
5. Publish the container, set `NORTH_GTM_ID=GTM-XXXXXXX` in `k3s-gitops/manifests/north/`, and leave `NORTH_GA4_MEASUREMENT_ID` unset (or empty) so only GTM loads.
6. Verify with GTM **Tag Assistant** that `Consent Default` fires first with all four signals `denied`, and `Consent Update` transitions to `granted` only after accepting in the banner.

### 3. Google Analytics 4
1. Create a GA4 Web Data Stream for `https://north.harpia.info`.
2. Under **Enhanced measurement**, disable *Site search* query-parameter capture if you want extra assurance that free-text `?q=` parameters are never logged in GA4 reports.
3. Under **Admin → Data display → Custom definitions**, register custom dimensions for `catalog`, `filter_keys`, `cta_id`, `link_type`, `link_domain`, `program_id`, `cip_family`, `from_locale`, and `to_locale` as needed.
4. Confirm in **Admin → Data streams → Consent settings** that Consent Mode v2 signals are detected.

### 4. Google Ads
1. In Google Ads, create your conversion action(s) and note the `AW-XXXXXXXXXX` ID and conversion label.
2. **With GTM (recommended):** Add the **Conversion Linker** tag (All Pages) and **Google Ads Conversion Tracking** tag(s) in GTM using built-in templates, triggered by the desired `dataLayer` event (`cta_click`, `ads_conversion`, etc.).
3. **Without GTM (direct `gtag.js`):** Set `NORTH_GOOGLE_ADS_ID` (and optionally `NORTH_GOOGLE_ADS_CONVERSION_LABEL`) in the deployment environment. Consent Mode v2 automatically gates `ad_storage`, `ad_user_data`, and `ad_personalization` until the visitor enables Advertising in the consent banner.
