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

## Legal Monetization Setup
1. **Google AdSense:** Apply with your custom domain. `/privacy`, `/terms`, `/about`, and `/ads.txt` are already built in for AdSense review. Once approved, uncomment the AdSense script tag in `index.html` and paste your `<ins class="adsbygoogle">` unit inside `.ad-placeholder`.
2. **Luxury Affiliate Links (often higher RPM than display ads):** Join affiliate programs for **Vestiaire Collective**, **Fashionphile**, or **eBay Partner Network** (via Impact / Rakuten / CJ) and append your affiliate tracking parameters to the marketplace links in `index.html`.
