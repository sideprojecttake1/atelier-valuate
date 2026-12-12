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
        <p><strong>Trademarks &amp; Independence:</strong> All luxury brand names, product names, and marketplace names (including Hermès, Chanel, Cartier, Rolex, Vestiaire Collective, Fashionphile, eBay, and Chrono24) are trademarks of their respective owners. Atelier Valuate is an independent price-benchmarking tool and is not affiliated with, endorsed by, or sponsored by any brand or resale platform.</p>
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
