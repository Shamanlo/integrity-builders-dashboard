# Integrity Builders & Supply: search and AI visibility dashboard

Client dashboard for integritybuildersandsupplyinc.com (New London, IA), built from the DataForSEO API.
Sections: Google Maps grid scans around the shop, build-out searches, parts and product searches,
AI assistant answers (ChatGPT, Gemini, Claude, Perplexity), website rankings and traffic, backlinks, and website fixes.

## Files
- `config.py` keywords, grid, AI questions, rivals. Edit this to change what is tracked.
- `pull.py` pulls from DataForSEO into `raw/` (about $3-5 a full run).
- `transform.py` turns `raw/` into `snapshot-YYYY-MM-DD.json`.
- `build.py` inlines the newest snapshot into `template.html` and writes `site/index.html`.
- `audit.json` the manual website review shown at the bottom.
- `.github/workflows/refresh.yml` runs all of the above monthly (and on demand) and commits the result.

## Secrets (never commit these)
- `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD` repo secrets, from app.dataforseo.com > API Access (or `DATAFORSEO_AUTH`, base64 of `login:password`).
- Optional `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`: lets the workflow deploy `site/` to Cloudflare Pages itself.
  Cloudflare: this repo is connected to a Worker (integrity-builders-dashboard); `wrangler.jsonc` serves `site/` as static files and redeploys on every push.

## Refresh by hand
Actions > Refresh dashboard data > Run workflow. Or locally:
```
export DATAFORSEO_AUTH=...   # never commit this
python3 pull.py all && python3 transform.py && python3 build.py
```

Prepared by SBD Marketing. Not an official Integrity Builders & Supply page.
