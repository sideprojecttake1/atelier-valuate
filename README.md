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

## Legal Monetization Setup
1. **Google AdSense:** Apply with your custom domain. `/privacy`, `/terms`, `/about`, and `/ads.txt` are already built in for AdSense review. Once approved, uncomment the AdSense script tag in `index.html` and paste your `<ins class="adsbygoogle">` unit inside `.ad-placeholder`.
2. **Luxury Affiliate Links (often higher RPM than display ads):** Join affiliate programs for **Vestiaire Collective**, **Fashionphile**, or **eBay Partner Network** (via Impact / Rakuten / CJ) and append your affiliate tracking parameters to the marketplace links in `index.html`.
