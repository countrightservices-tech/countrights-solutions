# CountRights — countrights-solutions

Public site source for **https://countrights.com** — US bookkeeping, accounting support, payroll, and accounting software migration services. This repository is the optimized production copy of the site: every page carries source-level SEO/GEO/AEO fixes, cleaned markup, and verified structured data.

## Deployment (GitHub Pages)

1. Repository **Settings → Pages**
2. Source: **Deploy from a branch**
3. Branch: **main** / **(root)**
4. Custom domain: `countrights.com` (the `CNAME` file is already in the repo). Configure DNS at your registrar:
   - `A` records for apex → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - `CNAME` record for `www` → `countrightservices-tech.github.io`
   - Enable **Enforce HTTPS** after the certificate issues.
5. The `dc4d7027532e4e11be04d4e65569a430.txt` file is the IndexNow key file — do not delete or edit it.

> Note: only one repository can hold the `countrights.com` Pages domain at a time. If the old `countright` repo still has Pages enabled with the custom domain, remove it there first (Settings → Pages) before enabling it here.

## Automation (GitHub Actions)

- **`.github/workflows/site-fixup.yml`** — on every push (and manual dispatch), re-syncs from the upstream `countrightservices-tech/countright` repo, applies `scripts/workflow/transform_site.py`, and commits the result. One-time overrides live in `scripts/overrides/` (a rebuilt article page and a patched `custom.js`) and always win.
- **`.github/workflows/indexnow.yml`** — submits all sitemap URLs to IndexNow (Bing, Yandex, Seznam, Naver) after each deploy. Fixed upstream typo (`branches: ain]` → `[main]`).

## What this repo fixes vs upstream

| Area | Fix |
| --- | --- |
| Spam | Honeypot (`_honey`) in all 145 Formsubmit forms, at the HTML source |
| Performance | Bootstrap 4.1.3 CSS/JS served from jsDelivr (byte-identical, SRI-pinned); unused 486 KB jQuery UI bundle removed from 50 of 52 pages; FontAwesome fonts served from cdnjs (byte-identical 4.3.0) |
| Broken page | `resources/how-to-organize-receipts-taxes.html` was truncated live (no body, no closing tags) — fully rebuilt |
| Invalid schema | 5 corrupted JSON-LD blocks repaired; `org.schema.org` context fixed; every block now parses |
| Wrong canonical | `why-small-businesses-need-professional-bookkeeping-services.html` canonical pointed at a different article — fixed everywhere programmatically |
| Broken links | Fake phones removed from schema; dead Facebook/X/LinkedIn icons linked to real profiles; dead Behance links removed; `/resources/` pages linking to root pages fixed (`../` prefix) |
| Email hygiene | All email addresses unified to lowercase `contact@countrights.com` |
| SEO/AEO | Enriched `AccountingService` (image, logo, sameAs, hours, offer catalog), `og:image`/`twitter:card` fallbacks on every page, complete regenerated `sitemap.xml`, `llms.txt` for AI engines, AI-crawler-friendly `robots.txt` |
| Analytics | GA4 `generate_lead` conversion event fires on every form submission (`custom.js`) |
| Assets | 118 below-fold images get `loading="lazy"` + `decoding="async"`; alt text audited site-wide |

## Local validation

```bash
python3 scripts/workflow/transform_site.py <source-repo-dir> <output-dir>
python3 scripts/workflow/validate_site.py <output-dir>
```

The validator checks JSON-LD validity, honeypot coverage, canonical correctness, sitemap coverage, image existence, internal links, CDN integrity attributes, and more. `ALL CHECKS PASSED` is the gate for every sync.

## Maintenance notes

- Keep all page URLs stable — they are indexed. Add pages, do not rename.
- The GA4 property is `G-7ZVBSSK8VV`; forms post to Formsubmit (`contact@countrights.com`) — both must keep working.
- No real business phone number exists yet; `telephone` was intentionally omitted from schema rather than publishing a placeholder. Add it to the `AccountingService` blocks (and `tel:` links) once a real number exists.
