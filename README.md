# Atelier Valuate — Luxury Resale & Price Scanner

Standalone web app for luxury buyers and resellers: upload or take a photo to identify brand, model, likely production year, average retail price, average resale price, and recommended selling price.

## Run locally
```bash
pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."   # optional: runs in demo mode without it
python server.py
```
Open `http://localhost:8080`.

## Deploy (Render / Railway / Fly.io)
1. Push `projects/luxury-resale-scanner/` to a GitHub repo and connect a custom domain.
2. Create a Web Service with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn server:app`
3. Set environment variables:
   - `OPENAI_API_KEY`: your OpenAI API key for live photo identification.
   - `EBAY_CLIENT_ID` / `EBAY_CLIENT_SECRET`: eBay developer app credentials (client credentials grant). With them set, `/api/great-deals` serves live eBay Browse API listings; without them the same endpoint serves curated benchmark cards.
   - `EBAY_CAMPAIGN_ID`: eBay Partner Network campaign id (defaults to `5339279923`).
   - `ADSENSE_PUBLISHER_ID`: e.g. `pub-1234567890123456` (served automatically at `/ads.txt`).

## Great Deals listing health
`/api/great-deals` pools live eBay listings and caches the pool for 10 minutes. eBay's search index can keep returning a listing after it has ended, and it carries its own copy of each seller's feedback that goes stale, so each pool refresh re-reads the cards it is about to publish from the Browse API `getItem` endpoint and drops the ones that no longer hold up:

- `404`/`410`, a 4xx "not found" body, a past `itemEndDate`, or `OUT_OF_STOCK` marks the card dead.
- A seller now below the floor the section advertises (98% positive, 10+ ratings) also drops the card. Item `227580637470` is the reason: search returned `100.0%` for that seller while `getItem` returned `88.9%` on 140 ratings, and the listing page was eBay's "Something went wrong on our end" error page.
- Verdicts are cached in memory for 6 hours (30 minutes when out of stock or below the floor), so a warm refresh makes no extra API calls and user requests never wait on a check.
- The pass is bounded: 36 candidates per refresh, 8 parallel calls, 4s per call, 9s for the whole pass, and it stops at 3,500 Browse calls per UTC day so searches keep their share of the 5,000-call quota.
- Anything it cannot settle (429, 5xx, timeout, no item id) is kept: an unverified card is better than an empty Great Deals.

A page-level check is not an option: eBay answers server-side requests for `/itm/…` from datacenter IPs with a generic 403 Akamai error page for live and dead listings alike, so only the API can tell them apart.

## Great Deals after a scan
A finished valuation (or the demo piece) re-fetches `/api/great-deals?q=<brand + model>&avg_resale=<benchmark>&page=1`, and that request comes back **filtered to the scanned model** — the mixed deck is what no `q` returns, i.e. the section's "Show all deals" pill.

- `build_great_deals(query, …)` runs one tight Browse search: the curated model's own rules when the query really names one, otherwise brand + model token rules (the brand must be named and a size in the query — "Birkin 25" — must appear), then loose token rules if the first pass finds almost nothing. Every pass keeps the scan's own `avg_resale` as the price band.
- Scanned strings are stripped of quotes, brackets and operators, a doubled brand ("Chanel Chanel Classic Flap") is collapsed, and the query is bounded to 12 words before it reaches eBay.
- If eBay returns fewer than `MODEL_SCOPE_MIN_DEALS` cards, that model's curated card is added; for a model with no curated twin, a price-capped eBay search card for the exact model is used instead. The filtered feed never widens back to other models, and an eBay failure falls back to the same model-scoped cards.
- The response carries `scoped`, `scopeModel` and the caller's `avgResale`, which is what the section's chip ("Similar listings for … · benchmarked at $X") renders in all six languages.
- Pro gating is unchanged per pool: page 1 only and nothing deeper than 40% below benchmark on the free tier, every page and The Vault for Atelier Pro.

## Legal Monetization Setup
1. **Google AdSense:** Apply with your custom domain. `/privacy`, `/terms`, `/about`, and `/ads.txt` are already built in for AdSense review. Once approved, uncomment the AdSense script tag in `index.html` and paste your `<ins class="adsbygoogle">` unit inside `.ad-placeholder`.
2. **Luxury Affiliate Links (often higher RPM than display ads):** Join affiliate programs for **Vestiaire Collective**, **Fashionphile**, or **eBay Partner Network** (via Impact / Rakuten / CJ) and append your affiliate tracking parameters to the marketplace links in `index.html`.

## Security and abuse limits
The public endpoints spend money (OpenAI on `/api/scan`, eBay quota on `/api/great-deals`), so they are metered and capped. From the 2026-12-15 audit:

- **Uploads:** `MAX_CONTENT_LENGTH` is 12 MB with a JSON `413`; `/api/scan` base64-encodes the body, so an unbounded upload was a memory/CPU denial of service.
- **Rate limits:** 10/min + 60/hour per client on `/api/scan`, 30/min on `/api/great-deals`, answered with `429` and `Retry-After`. The store is in-process and thread-safe, so each gunicorn worker keeps its own window (`--workers 2` ⇒ the ceiling is per worker); move to Redis or a Cloudflare rate-limit rule when that matters. Clients are keyed on `CF-Connecting-IP` (Cloudflare is in front of Render), falling back to the last `X-Forwarded-For` hop, then `request.remote_addr`; loopback/private addresses are never metered, and a header-supplied key is never treated as local.
- **Benchmark input:** `avg_resale` must be a finite number in 1–10,000,000 or the request is a `400`; the deals cache key collapses case and spacing.
- **Atelier Pro:** only a verified Supabase token grants it — `app_metadata` (server-controlled) or the `profiles` row. `user_metadata` is never read (the signed-in user can write it), and an unauthenticated `?email=` / `X-Atelier-Email` is ignored. `ALLOW_EMAIL_PRO_OVERRIDE=1` restores that lever for a deliberate local test run only; never set it in production.
- **Headers:** every response carries HSTS, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` and a CSP that allows GTM/GA4, AdSense, Google Fonts, the jsDelivr Supabase client, `*.supabase.co` and Stripe Checkout (`frame-ancestors 'none'` blocks clickjacking of the Pro button). Adding a new third-party script or API origin means adding it to `CONTENT_SECURITY_POLICY` too.
- **Errors:** unhandled exceptions are logged with `app.logger.exception` and answered `{"error": "Internal server error"}`; provider error bodies are logged, not relayed. Model output is parsed defensively and `hint` is de-privileged between `<hint>` tags.
- **eBay account deletion:** the committed `EBAY_DELETION_TOKEN_DEFAULT` keeps eBay's live challenge verification working. Generate a random 32-byte `EBAY_DELETION_TOKEN` in Render and set the same value in the eBay Developer Portal when you can, so the default in public source stops being a usable secret.
