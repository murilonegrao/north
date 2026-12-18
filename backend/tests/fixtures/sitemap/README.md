# Sitemap schemas

`sitemap.xsd` and `siteindex.xsd` are the official schemas from
https://www.sitemaps.org/schemas/sitemap/0.9/, copied unchanged on 2026-12-17.
`xhtml-link.xsd` declares the `xhtml:link` hreflang element and `urlset-with-xhtml.xsd`
combines both, because `sitemap.xsd` validates foreign elements strictly.
Used by `backend/tests/test_sitemap.py`.
