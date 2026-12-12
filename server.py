import base64
import json
import os
import requests
from flask import Flask, Response, jsonify, request, send_from_directory

app = Flask(__name__, static_folder=".")

PROMPT = """You are a luxury resale appraiser. Identify the luxury product in this image.
Size and variant matter hugely for luxury pricing (e.g. 26mm vs 28mm vs 31mm vs 36mm watches; Mini vs Small vs Medium vs Large bags; steel vs two-tone vs gold).
Return ONLY valid JSON with these exact keys:
{
  "brand": "Brand name",
  "model": "Most likely exact product name, model, and size/variant",
  "likely_year": "Likely production year or era (e.g. 2019–2021)",
  "confidence": "High / Medium / Low",
  "avg_retail_price": "$X,XXX",
  "avg_resale_price": "$X,XXX",
  "recommended_sell_price": "$X,XXX",
  "resale_notes": "2 concise sentences on condition factors, buyer demand, and pricing strategy.",
  "alternatives": [
    {
      "model": "Alternative size, variant, or closely related model",
      "likely_year": "Year or era",
      "avg_retail_price": "$X,XXX",
      "avg_resale_price": "$X,XXX",
      "recommended_sell_price": "$X,XXX",
      "why_it_differs": "Short 1-line note on size/material/era difference"
    }
  ]
}
Include 2 to 3 realistic alternatives in `alternatives` covering adjacent sizes, eras, or lookalike models."""


@app.get("/")
def home():
    return send_from_directory(".", "index.html")


@app.get("/ads.txt")
def ads_txt():
    pub_id = os.environ.get("ADSENSE_PUBLISHER_ID", "pub-4668136611895706").strip()
    return Response(f"google.com, {pub_id}, DIRECT, f08c47fec0942fa0\n", mimetype="text/plain")


@app.get("/privacy")
def privacy():
    return Response(
        """<!doctype html><html><head><meta charset="utf-8"><title>Privacy Policy — Atelier Valuate</title></head>
        <body style="font-family:sans-serif;max-width:700px;margin:40px auto;padding:0 20px;line-height:1.6;">
        <h1>Privacy Policy</h1>
        <p>Atelier Valuate processes uploaded product photos solely to identify luxury models and estimate market pricing. Photos are not sold to third parties.</p>
        <p>This site may display advertisements served by Google AdSense and partner affiliate links. Google and its partners may use cookies to serve ads based on prior visits. You may opt out of personalized advertising in Google Ad Settings.</p>
        <p><a href="/">Back to Atelier Valuate</a></p></body></html>""",
        mimetype="text/html",
    )


@app.get("/terms")
def terms():
    return Response(
        """<!doctype html><html><head><meta charset="utf-8"><title>Terms & Disclaimer — Atelier Valuate</title></head>
        <body style="font-family:sans-serif;max-width:700px;margin:40px auto;padding:0 20px;line-height:1.6;">
        <h1>Terms &amp; Disclaimer</h1>
        <p>Valuations, model identifications, and production year estimates are automated market estimates for informational purposes only. They do not guarantee authenticity or constitute a formal appraisal.</p>
        <p><strong>Trademarks &amp; Independence:</strong> All luxury brand names, product names, and marketplace names (including Hermès, Chanel, Cartier, Rolex, Vestiaire Collective, Fashionphile, The RealReal, eBay, and Chrono24) are trademarks of their respective owners. Atelier Valuate is an independent price-benchmarking tool and is not affiliated with, endorsed by, or sponsored by any brand or resale platform.</p>
        <p>Some outbound marketplace links may be affiliate links from which Atelier Valuate earns a commission at no extra cost to you.</p>
        <p><a href="/">Back to Atelier Valuate</a></p></body></html>""",
        mimetype="text/html",
    )


@app.get("/about")
def about():
    return Response(
        """<!doctype html><html><head><meta charset="utf-8"><title>About — Atelier Valuate</title></head>
        <body style="font-family:sans-serif;max-width:700px;margin:40px auto;padding:0 20px;line-height:1.6;">
        <h1>About Atelier Valuate</h1>
        <p>Atelier Valuate helps luxury buyers and resellers quickly identify designer pieces, estimate production years, and benchmark retail vs. secondary-market pricing.</p>
        <p><a href="/">Back to Atelier Valuate</a></p></body></html>""",
        mimetype="text/html",
    )


GUIDES = {
    "rolex-datejust-26mm-vs-31mm": {
        "title": "Rolex Datejust 26mm vs. 31mm Resale Value Guide",
        "body": "<p>Case diameter is one of the biggest drivers of Rolex Datejust secondary-market pricing. The classic <strong>26mm</strong> (discontinued in favor of 28mm) remains an accessible entry point, while the mid-size <strong>31mm</strong> commands stronger unisex demand and higher resale retention—especially with fluted bezels, Jubilee bracelets, and mother-of-pearl or motif dials.</p><p>Always verify the reference number, serial engraving, and original warranty card before pricing or purchasing.</p>",
    },
    "chanel-classic-flap-sizes": {
        "title": "Chanel Classic Flap Size & Resale Retention (Mini, Small, Medium, Jumbo)",
        "body": "<p>Chanel Classic Flap resale values vary sharply by size and leather. <strong>Small</strong> and <strong>Medium/Large</strong> caviar leather flaps consistently achieve the highest liquidity, while <strong>Mini Rectangular</strong> bags often trade near or above retail due to boutique scarcity. Larger <strong>Jumbo</strong> flaps tend to sell at a steeper discount relative to current retail.</p>",
    },
    "cartier-panthere-resale": {
        "title": "Cartier Panthère Small vs. Medium Resale Price Benchmark",
        "desc": "Compare Cartier Panthère Small vs. Medium resale prices, vintage vs. post-2017 solid-link models, and steel vs. two-tone value retention.",
        "body": "<p>The <strong>Panthère de Cartier</strong> holds value best in recent post-2017 production (updated solid-link bracelet) compared to 1990s vintage examples that may show bracelet stretch. Two-tone steel/18k yellow gold and full 18k gold models command higher absolute resale prices, while stainless steel offers the fastest turnover.</p>",
    },
    "hermes-birkin-vs-kelly-resale": {
        "title": "Hermès Birkin vs. Kelly Resale Value & Size Guide (25 vs. 30 vs. 35)",
        "desc": "See how Hermès Birkin and Kelly sizes (25, 28, 30, 35) and leathers (Togo, Epsom, Box) affect secondary-market premiums.",
        "body": "<p>Smaller Hermès proportions—especially the <strong>Birkin 25</strong> and <strong>Kelly 25/28</strong>—consistently command the strongest premiums above boutique retail, often trading at 130%–180% of retail in neutral colors (Noir, Gold, Etoupe) with gold hardware. Larger <strong>Birkin 35</strong> and <strong>Kelly 32/35</strong> bags typically trade closer to or slightly below current retail depending on leather and stamp year.</p>",
    },
    "louis-vuitton-neverfull-resale-value": {
        "title": "Louis Vuitton Neverfull PM vs. MM vs. GM Resale Price & Date Codes",
        "desc": "Benchmark Louis Vuitton Neverfull PM, MM, and GM resale prices, pouch inclusion value, and pre-2021 date codes vs. microchips.",
        "body": "<p>The <strong>Neverfull MM</strong> in Monogram or Damier Ebène is one of the fastest-moving bags on the secondary market, typically retaining 65%–85% of retail when the matching pochette is included. Missing the pochette or heavy vachetta patina reduces resale offers by $250–$450. Pieces made before March 2021 carry stamped date codes, while newer bags use embedded NFC microchips.</p>",
    },
    "cartier-love-bracelet-resale": {
        "title": "Cartier Love Bracelet Classic vs. Small Resale Value & Sizing Guide",
        "desc": "Compare Cartier Love Bracelet Classic vs. Small (SM) resale retention, screw system eras, and diamond-set pricing.",
        "body": "<p>The <strong>Classic Cartier Love Bracelet</strong> (6.1mm width) retains roughly 70%–82% of current retail in yellow or rose gold, especially in popular sizes 16–18 with the original screwdriver, box, and certificate. The <strong>Small (SM)</strong> hinged version offers easier daily wear and strong liquidity, while diamond-paved models generally resell at a wider discount to retail.</p>",
    },
    "omega-speedmaster-resale-guide": {
        "title": "Omega Speedmaster Moonwatch Hesalite vs. Sapphire Resale Guide",
        "desc": "Compare Omega Speedmaster Professional Moonwatch Hesalite vs. Sapphire Sandwich resale prices across 1861 and 3861 calibers.",
        "body": "<p>The <strong>Omega Speedmaster Professional Moonwatch</strong> with Caliber 3861 (Co-Axial Master Chronometer) commands higher resale prices than earlier 1861 references. The <strong>Sapphire Sandwich</strong> version trades higher in absolute dollars, while the classic <strong>Hesalite</strong> model often sees brisk collector demand as a percentage of retail—especially as a full set with box and pictograms.</p>",
    },
    "van-cleef-alhambra-resale-value": {
        "title": "Van Cleef & Arpels Alhambra Resale Retention (Mother of Pearl vs. Onyx)",
        "desc": "Learn how Van Cleef & Arpels Vintage Alhambra 5-motif bracelets and pendants hold value across stone types and gold finishes.",
        "body": "<p><strong>Van Cleef &amp; Arpels Vintage Alhambra</strong> pieces—particularly the 5-motif bracelet and single-motif pendant in 18k yellow gold with White Mother of Pearl or Black Onyx—routinely retain 75%–90% of retail with box and certificate. Limited Holiday pendants and Guilloché gold editions often trade near or above boutique retail.</p>",
    },
    "dior-lady-dior-sizes-resale": {
        "title": "Lady Dior Mini vs. Small vs. Medium Resale Value Guide",
        "desc": "Compare Lady Dior Mini, Small (My ABCDior), and Medium cannage lambskin resale prices and strap value.",
        "body": "<p>Among <strong>Lady Dior</strong> sizes, the <strong>Mini</strong> and <strong>Small (My ABCDior)</strong> retain the highest percentage of retail on the secondary market, while the classic <strong>Medium</strong> sees softer demand and steeper resale discounts unless in pristine condition with shoulder strap, dust bag, and authenticity card.</p>",
    },
}


@app.get("/guides")
def guides_index():
    links = "".join(
        f'<li style="margin-bottom:10px;"><a href="/guides/{s}" style="color:#161412;font-weight:600;">{g["title"]}</a><br><span style="font-size:13px;color:#6F685F;">{g.get("desc", "")}</span></li>'
        for s, g in GUIDES.items()
    )
    return Response(
        f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
        <meta name="description" content="Luxury resale price guides for Rolex, Hermès, Chanel, Cartier, Louis Vuitton, Omega, Van Cleef & Arpels, and Dior.">
        <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4668136611895706" crossorigin="anonymous"></script>
        <title>Luxury Resale Price Guides — Atelier Valuate</title></head>
        <body style="font-family:Georgia,serif;max-width:760px;margin:40px auto;padding:0 20px;line-height:1.6;background:#FAF7F2;color:#161412;">
        <p style="font-family:sans-serif;font-size:12px;letter-spacing:0.1em;text-transform:uppercase;color:#A67C52;">Atelier Valuate · Market Guides</p>
        <h1>Luxury Resale Price Guides</h1>
        <ul style="font-family:sans-serif;padding-left:18px;">{links}</ul>
        <p style="font-family:sans-serif;margin-top:24px;"><a href="/" style="color:#161412;font-weight:600;">← Scan your piece on Atelier Valuate</a></p>
        </body></html>""",
        mimetype="text/html",
    )


@app.get("/guides/<slug>")
def guide(slug):
    g = GUIDES.get(slug)
    if not g:
        return Response("Guide not found", status=404)
    desc = g.get("desc", g["title"])
    related = "".join(
        f'<li><a href="/guides/{s}" style="color:#161412;">{item["title"]}</a></li>'
        for s, item in GUIDES.items() if s != slug
    )
    return Response(
        f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
        <meta name="description" content="{desc}">
        <meta property="og:title" content="{g['title']} — Atelier Valuate">
        <meta property="og:description" content="{desc}">
        <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4668136611895706" crossorigin="anonymous"></script>
        <title>{g['title']} — Atelier Valuate</title></head>
        <body style="font-family:Georgia,serif;max-width:720px;margin:40px auto;padding:0 20px;line-height:1.7;background:#FAF7F2;color:#161412;">
        <p style="font-family:sans-serif;font-size:12px;letter-spacing:0.1em;text-transform:uppercase;color:#A67C52;">Atelier Valuate · Market Guide</p>
        <h1>{g['title']}</h1>
        <div style="font-family:sans-serif;font-size:15px;color:#444;">{g['body']}</div>
        <p style="font-family:sans-serif;margin-top:24px;"><a href="/" style="color:#161412;font-weight:600;">← Scan your piece on Atelier Valuate</a></p>
        <hr style="border:none;border-top:1px solid #E5DDD2;margin:28px 0;">
        <h3 style="font-family:sans-serif;font-size:14px;">More Price Guides</h3>
        <ul style="font-family:sans-serif;font-size:13px;line-height:1.8;">{related}</ul>
        <p style="font-family:sans-serif;font-size:12px;color:#6F685F;">Independent market guide; all trademarks belong to their respective owners.</p>
        </body></html>""",
        mimetype="text/html",
    )


@app.get("/robots.txt")
def robots_txt():
    return Response("User-agent: *\nAllow: /\nSitemap: https://ateliervaluate.com/sitemap.xml\n", mimetype="text/plain")


@app.get("/sitemap.xml")
def sitemap():
    urls = ["https://ateliervaluate.com/", "https://ateliervaluate.com/guides", *[f"https://ateliervaluate.com/guides/{s}" for s in GUIDES]]
    items = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    return Response(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>',
        mimetype="application/xml",
    )


@app.post("/api/scan")
def scan():
    file = request.files.get("image")
    if not file:
        return jsonify(error="No image uploaded"), 400

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return jsonify(
            demo=True,
            brand="Cartier",
            model="Panthère de Cartier Small (Two-Tone / Gold)",
            likely_year="2018–2022",
            confidence="Demo",
            avg_retail_price="$4,850",
            avg_resale_price="$3,650",
            recommended_sell_price="$3,850",
            resale_notes="Demo valuation shown because OPENAI_API_KEY is not set on the server. Set OPENAI_API_KEY to enable live AI photo identification and pricing.",
            alternatives=[
                {
                    "model": "Panthère de Cartier Medium (27mm × 37mm, Two-Tone)",
                    "likely_year": "2018–2023",
                    "avg_retail_price": "$5,650",
                    "avg_resale_price": "$4,250",
                    "recommended_sell_price": "$4,450",
                    "why_it_differs": "Larger 27mm case; commands ~15% higher resale than the 22mm Small.",
                },
                {
                    "model": "Panthère de Cartier Small (Vintage 1990s Two-Tone)",
                    "likely_year": "1992–1999",
                    "avg_retail_price": "$3,900",
                    "avg_resale_price": "$2,850",
                    "recommended_sell_price": "$3,050",
                    "why_it_differs": "Older vintage clasp/bracelet stretch; lower entry resale tier.",
                },
            ],
        )

    b64 = base64.b64encode(file.read()).decode("utf-8")
    mime = file.mimetype or "image/jpeg"
    lang_map = {"en": "English", "es": "Spanish", "zh": "Simplified Chinese", "fr": "French"}
    lang_name = lang_map.get((request.form.get("lang") or "en").lower(), "English")
    prompt_text = f"{PROMPT}\nWrite `resale_notes`, `why_it_differs`, and `confidence` in {lang_name}."

    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "gpt-4o-mini",
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_text},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                    ],
                }
            ],
            "max_tokens": 700,
        },
        timeout=45,
    )
    if not resp.ok:
        detail = ""
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except Exception:
            detail = resp.text[:200]
        return jsonify(error=f"Vision API error ({resp.status_code}): {detail}"), 502

    content = resp.json()["choices"][0]["message"]["content"]
    data = json.loads(content)
    data["demo"] = False
    return jsonify(data)


@app.errorhandler(Exception)
def handle_error(err):
    return jsonify(error=f"Server error: {type(err).__name__}: {err}"), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
