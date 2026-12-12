import base64
import json
import os
from html import escape as _escape

import requests
from flask import Flask, Response, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

app = Flask(__name__, static_folder="static", static_url_path="/static")

SITE_URL = os.environ.get("SITE_URL", "https://ateliervaluate.com").rstrip("/")
ADSENSE_CLIENT = "ca-pub-4668136611895706"

PROMPT = """You are a senior luxury resale appraiser (watches, handbags, fine jewelry).
Carefully inspect every visual cue in the photo BEFORE naming the model:
- Watches: case shape, bezel (smooth vs fluted vs tachymeter), dial markers (Roman, baton, diamond, Arabic), hands, date cyclops, bracelet links (Jubilee, Oyster, President, Panthère), metal (steel, two-tone, 18k gold), and relative lug/wrist proportions (26mm vs 28mm vs 31mm vs 36mm).
- Handbags: quilting pattern, stitch density, hardware/turnlock/clasp shape, strap drop & chain weave, leather grain (caviar, lambskin, Togo, Epsom, coated canvas), and proportions (Mini vs Small vs Medium vs Jumbo).
- Jewelry: motif count, stone inlay, screw/clasp mechanism, metal tone, and width (Classic vs Small).

Return ONLY valid JSON with these exact keys:
{
  "brand": "Brand name",
  "model": "Most likely exact product name, reference/style, and size/variant",
  "likely_year": "Likely production year or era (e.g. 2019–2022)",
  "confidence": "High / Medium / Low",
  "avg_retail_price": "$X,XXX",
  "avg_resale_price": "$X,XXX",
  "recommended_sell_price": "$X,XXX",
  "resale_notes": "2 concise sentences citing the exact visual cues observed, condition/completeness impact, and pricing strategy.",
  "alternatives": [
    {
      "model": "Alternative size, metal/leather variant, or closely related reference",
      "likely_year": "Year or era",
      "avg_retail_price": "$X,XXX",
      "avg_resale_price": "$X,XXX",
      "recommended_sell_price": "$X,XXX",
      "why_it_differs": "Short 1-line note on visual/size/material/era difference"
    }
  ]
}
Include 2 to 3 realistic alternatives in `alternatives` covering adjacent sizes, eras, or lookalike models. Use realistic current secondary-market USD benchmarks."""


def esc(value):
    return _escape(str(value), quote=True)


@app.get("/")
def home():
    return send_from_directory(".", "index.html")


@app.get("/ads.txt")
def ads_txt():
    pub_id = os.environ.get("ADSENSE_PUBLISHER_ID", ADSENSE_CLIENT.replace("ca-", "")).strip()
    return Response(f"google.com, {pub_id}, DIRECT, f08c47fec0942fa0\n", mimetype="text/plain")


@app.get("/privacy")
def privacy():
    return Response(
        """<!doctype html><html><head><meta charset="utf-8"><title>Privacy Policy — Atelier Valuate</title></head>
        <body style="font-family:sans-serif;max-width:700px;margin:40px auto;padding:0 20px;line-height:1.6;">
        <h1>Privacy Policy</h1>
        <p>Atelier Valuate processes uploaded product photos solely to identify luxury models and estimate market pricing. Photos are not sold to third parties.</p>
        <p><strong>Advertising &amp; Cookies (Google AdSense):</strong> Third-party vendors, including Google, use cookies to serve ads based on prior visits to this or other websites. You may opt out of personalized advertising at <a href="https://adssettings.google.com" target="_blank" rel="noopener">Google Ads Settings</a> or <a href="https://optout.aboutads.info" target="_blank" rel="noopener">aboutads.info</a>. Outbound affiliate links (including eBay Partner Network and Sovrn Commerce) may also set referral cookies when clicked.</p>
        <p><strong>Google Sign-In &amp; Saved History:</strong> If you choose to sign in with Google (powered by Supabase Auth), we store your email/user ID and the valuations you save so you can access your history across devices. You can delete any saved valuation at any time.</p>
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
        <p><strong>FTC Affiliate Disclosure:</strong> As an eBay Partner and affiliate publisher, Atelier Valuate may earn a commission from qualifying purchases made through outbound marketplace links at no extra cost to you. Including a marketplace link does not imply sponsorship, affiliation, or endorsement by that platform.</p>
        <p><a href="/">Back to Atelier Valuate</a></p></body></html>""",
        mimetype="text/html",
    )


@app.get("/contact")
def contact():
    return Response(
        """<!doctype html><html><head><meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Contact — Atelier Valuate</title>
        <meta name="description" content="Contact the Atelier Valuate team — general questions, feedback, press, and creator collaborations.">
        <body style="font-family:sans-serif;max-width:700px;margin:40px auto;padding:0 20px;line-height:1.6;">
        <h1>Contact Atelier Valuate</h1>
        <p>Questions about a valuation, feedback on the tool, press requests, or a partnership idea? Write to us directly — a real person reads every message.</p>
        <p><strong>General questions &amp; support:</strong> <a href="mailto:hello@ateliervaluate.com">hello@ateliervaluate.com</a></p>
        <p><strong>Creator collaborations &amp; press:</strong> <a href="mailto:creators@ateliervaluate.com">creators@ateliervaluate.com</a></p>
        <p style="color:#666;font-size:14px;">We usually reply within 1–2 business days. Atelier Valuate does not provide authentication or appraisal services.</p>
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


# ---------------------------------------------------------------------------
# Guides
# ---------------------------------------------------------------------------

TRADEMARK_NOTE = (
    "Atelier Valuate is an independent price-benchmarking tool. All brand and product names "
    "are trademarks of their respective owners; this guide is not affiliated with, endorsed by, "
    "or sponsored by any brand or resale platform. Benchmarks are editorial estimates, not "
    "appraisals or authentication opinions."
)

GUIDES = {
    "rolex-datejust-26mm-vs-31mm": {
        "brand": "Rolex",
        "title": "Rolex Datejust 26mm vs. 31mm Resale Value Guide",
        "desc": "Compare Rolex Datejust 26mm and 31mm resale prices, dial options, and what each size retains of retail.",
        "kicker": "Watches · Case size",
        "body": "<p>Case diameter is one of the biggest drivers of Rolex Datejust secondary-market pricing. The classic <strong>26mm</strong> (discontinued in favor of 28mm) remains an accessible entry point, while the mid-size <strong>31mm</strong> commands stronger unisex demand and higher resale retention—especially with fluted bezels, Jubilee bracelets, and mother-of-pearl or motif dials.</p><p>Always verify the reference number, serial engraving, and original warranty card before pricing or purchasing.</p>",
        "drivers": [
            ("Size first.", "The 31mm wears like a modern everyday watch and pulls both women and men; the 26mm is now a vintage-adjacent size, so its buyer pool is narrower."),
            ("Bracelet and bezel.", "A fluted bezel on a Jubilee bracelet is the configuration the market prices highest. Smooth bezels and Oyster bracelets typically cost 5–8 points of retention."),
            ("Dial rarity.", "Mother-of-pearl, motif and diamond dials raise the absolute price but usually keep a smaller share of retail."),
        ],
        "table": {
            "columns": ["Reference", "Spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Datejust 26mm (ref. 179174)", "26 mm · steel, white-gold fluted bezel", "$8,300", "$5,700", "69%"],
                ["Datejust 26mm, diamond dial", "26 mm · mother-of-pearl diamond dial", "$10,900", "$7,100", "65%"],
                ["Datejust 28mm (current)", "28 mm · steel, white-gold fluted bezel", "$8,950", "$6,800", "76%"],
                ["Datejust 31mm (ref. 278274)", "31 mm · steel, white-gold fluted bezel", "$9,750", "$7,500", "77%"],
                ["Datejust 31mm, motif dial", "31 mm · 2020+ production, motif dial", "$11,900", "$9,200", "77%"],
            ],
            "note": "Jubilee bracelet, 2026 boutique retail, full set with card and box. Diamond and motif dials price higher in absolute dollars but retain a smaller share of retail.",
        },
    },
    "chanel-classic-flap-sizes": {
        "brand": "Chanel",
        "title": "Chanel Classic Flap Size & Resale Retention (Mini, Small, Medium, Jumbo)",
        "desc": "See how Chanel Classic Flap sizes — Mini, Small, Medium and Jumbo — hold value, and why caviar beats lambskin on retention.",
        "kicker": "Handbags · Size ladder",
        "body": "<p>Chanel Classic Flap resale values vary sharply by size and leather. <strong>Small</strong> and <strong>Medium/Large</strong> caviar leather flaps consistently achieve the highest liquidity, while <strong>Mini Rectangular</strong> bags often trade near or above retail due to boutique scarcity. Larger <strong>Jumbo</strong> flaps tend to sell at a steeper discount relative to current retail.</p><p>Retention tracks scarcity more than price: the harder a size is to buy in boutique, the closer it trades to retail on the secondary market.</p>",
        "drivers": [
            ("Scarcity, not size.", "Mini sizes are rarely stocked, so they clear at or above retail even though they cost less than a Medium."),
            ("Leather.", "Caviar holds roughly 5–12 points more of retail than lambskin, and it resists corner wear that buyers inspect first."),
            ("Colour and hardware.", "Black, beige and navy with gold-tone hardware sit at the top; seasonal colours and edge-stitch variations trade softer."),
        ],
        "table": {
            "columns": ["Size", "Dimensions / spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Mini Rectangular", "20 × 12 × 6 cm · caviar, gold hardware", "$10,200", "$10,600", "104%"],
                ["Mini Square", "17 × 13 × 7 cm · caviar, gold hardware", "$9,900", "$9,700", "98%"],
                ["Small", "23 × 15 × 7 cm · caviar, gold hardware", "$10,300", "$9,300", "90%"],
                ["Medium / Large", "25.5 × 16 × 7.5 cm · caviar, gold hardware", "$10,800", "$8,600", "80%"],
                ["Jumbo", "30 × 20 × 10 cm · caviar, gold hardware", "$11,500", "$7,900", "69%"],
            ],
            "note": "Caviar leather, gold-tone hardware, full set. Lambskin and seasonal colours typically trade 5–12 points lower than the figures above.",
        },
    },
    "cartier-panthere-resale": {
        "brand": "Cartier",
        "title": "Cartier Panthère Small vs. Medium Resale Price Benchmark",
        "desc": "Compare Cartier Panthère Small vs. Medium resale prices, vintage vs. post-2017 solid-link models, and steel vs. two-tone value retention.",
        "kicker": "Watches · Bracelet watch",
        "body": "<p>The <strong>Panthère de Cartier</strong> holds value best in recent post-2017 production (updated solid-link bracelet) compared to 1990s vintage examples that may show bracelet stretch. Two-tone steel/18k yellow gold and full 18k gold models command higher absolute resale prices, while stainless steel offers the fastest turnover.</p><p><a href=\"https://sovrn.co/zcidgw0\" target=\"_blank\" rel=\"sponsored noopener\">Browse authenticated Cartier Panthère comps on The RealReal →</a></p>",
        "drivers": [
            ("Bracelet generation.", "Post-2017 solid-link bracelets are the version the market wants; 1990s examples with stretch trade well below current references."),
            ("Metal mix.", "Steel sells fastest, two-tone is the volume leader, and full 18k gold carries the highest absolute resale value."),
            ("Case size.", "The Small is the most liquid size; the Medium carries a higher sticker but a narrower buyer pool."),
        ],
        "table": {
            "columns": ["Reference", "Spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Panthère Small", "22 × 30 mm · stainless steel", "$4,150", "$3,300", "80%"],
                ["Panthère Small", "22 × 30 mm · steel and 18k yellow gold", "$5,150", "$4,150", "81%"],
                ["Panthère Medium", "27 × 37 mm · stainless steel", "$4,600", "$3,650", "79%"],
                ["Panthère Medium", "27 × 37 mm · steel and 18k yellow gold", "$5,700", "$4,500", "79%"],
                ["Panthère Small, full gold", "22 × 30 mm · 18k yellow gold", "$15,400", "$12,300", "80%"],
                ["Vintage 1990s Small", "22 × 30 mm · steel and gold, old links", "—", "$2,400", "—"],
            ],
            "note": "Current references assume post-2017 production, quartz movement, full set. Vintage examples with bracelet stretch typically trade 15–20% below the equivalent current reference.",
        },
    },
    "hermes-birkin-vs-kelly-resale": {
        "brand": "Hermès",
        "title": "Hermès Birkin vs. Kelly Resale Value & Size Guide (25 vs. 30 vs. 35)",
        "desc": "See how Hermès Birkin and Kelly sizes (25, 28, 30, 35) and leathers (Togo, Epsom, Box) affect secondary-market premiums.",
        "kicker": "Handbags · Premium tiers",
        "body": "<p>Smaller Hermès proportions—especially the <strong>Birkin 25</strong> and <strong>Kelly 25/28</strong>—consistently command the strongest premiums above boutique retail, often trading at 130%–180% of retail in neutral colors (Noir, Gold, Etoupe) with gold hardware. Larger <strong>Birkin 35</strong> and <strong>Kelly 32/35</strong> bags typically trade closer to or slightly below current retail depending on leather and stamp year.</p>",
        "drivers": [
            ("Size.", "Under 30 cm the market pays a premium; from 32–35 cm the bag trades near or below boutique retail."),
            ("Silhouette.", "Sellier Kellys (structured, Epsom) hold a premium over Retourné (softer) in the same size."),
            ("Leather, colour, hardware.", "Togo and Epsom in Noir, Gold or Etoupe with gold hardware is the configuration the market prices highest; Box leather and exotic skins sit outside these benchmarks."),
        ],
        "table": {
            "columns": ["Model", "Size / leather", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Birkin 25", "Togo · gold hardware", "$11,400", "$16,000", "140%"],
                ["Birkin 30", "Togo · gold hardware", "$12,100", "$15,500", "128%"],
                ["Birkin 35", "Togo · gold hardware", "$12,800", "$12,000", "94%"],
                ["Kelly 25 Sellier", "Epsom · gold hardware", "$11,900", "$17,500", "147%"],
                ["Kelly 28 Sellier", "Epsom · gold hardware", "$12,300", "$15,800", "128%"],
                ["Kelly 32", "Togo · gold hardware", "$12,900", "$12,400", "96%"],
            ],
            "note": "Neutral colours (Noir, Gold, Etoupe) with gold hardware, full set, recent stamp year. Special-order leathers, exotic skins and limited stamps run well above these benchmarks.",
        },
    },
    "louis-vuitton-neverfull-resale-value": {
        "brand": "Louis Vuitton",
        "title": "Louis Vuitton Neverfull PM vs. MM vs. GM Resale Price & Date Codes",
        "desc": "Benchmark Louis Vuitton Neverfull PM, MM, and GM resale prices, pouch inclusion value, and pre-2021 date codes vs. microchips.",
        "kicker": "Handbags · Everyday tote",
        "body": "<p>The <strong>Neverfull MM</strong> in Monogram or Damier Ebène is one of the fastest-moving bags on the secondary market, typically retaining 65%–85% of retail when the matching pochette is included. Missing the pochette or heavy vachetta patina reduces resale offers by $250–$450. Pieces made before March 2021 carry stamped date codes, while newer bags use embedded NFC microchips.</p>",
        "drivers": [
            ("Pochette inclusion.", "The matching zip pouch is worth roughly $250–$450 on its own and is the single easiest discount a buyer will argue for when it is missing."),
            ("Vachetta condition.", "Pale honey vachetta is the ideal; dark patina, water marks and ink stains pull offers down quickly on an otherwise simple bag."),
            ("Date code or chip.", "Pre-March 2021 bags carry a stamped date code, later bags an NFC microchip. Either is fine—buyers use it to date the piece and to check the model year."),
        ],
        "table": {
            "columns": ["Size", "Spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Neverfull PM", "Monogram · pochette included", "$1,960", "$1,380", "70%"],
                ["Neverfull MM", "Monogram · pochette included", "$2,030", "$1,520", "75%"],
                ["Neverfull MM", "Damier Ebène · pochette included", "$2,030", "$1,480", "73%"],
                ["Neverfull MM", "pochette missing", "$2,030", "$1,120", "55%"],
                ["Neverfull GM", "Monogram · pochette included", "$2,100", "$1,420", "68%"],
            ],
            "note": "Light, even vachetta and a clean interior. Heavy patina, corner rub or ink marks remove a further $200–$400 from the resale figure.",
        },
    },
    "cartier-love-bracelet-resale": {
        "brand": "Cartier",
        "title": "Cartier Love Bracelet Classic vs. Small Resale Value & Sizing Guide",
        "desc": "Compare Cartier Love Bracelet Classic vs. Small (SM) resale retention, screw system eras, and diamond-set pricing.",
        "kicker": "Jewelry · Icon bangle",
        "body": "<p>The <strong>Classic Cartier Love Bracelet</strong> (6.1mm width) retains roughly 70%–82% of current retail in yellow or rose gold, especially in popular sizes 16–18 with the original screwdriver, box, and certificate. The <strong>Small (SM)</strong> hinged version offers easier daily wear and strong liquidity, while diamond-paved models generally resell at a wider discount to retail.</p>",
        "drivers": [
            ("Classic before Small.", "The 6.1mm Classic is the recognised form of the bracelet and keeps a slightly firmer percentage than the hinged Small."),
            ("Size.", "Sizes 17–19 move fastest; unusual sizes sit longer and usually need a price concession to sell."),
            ("Diamonds widen the discount.", "Diamond-set versions cost far more at retail but resell at a larger percentage discount, because the premium is in the stones rather than the gold weight."),
        ],
        "table": {
            "columns": ["Version", "Spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Love Classic", "6.1 mm · 18k yellow gold, sizes 16–18", "$7,350", "$5,600", "76%"],
                ["Love Classic", "6.1 mm · 18k rose gold, sizes 16–18", "$7,350", "$5,500", "75%"],
                ["Love Classic, 4 diamonds", "6.1 mm · 18k yellow gold", "$11,400", "$7,900", "69%"],
                ["Love Small", "3.65 mm · 18k yellow gold, hinged", "$4,950", "$3,700", "75%"],
                ["Love Small, 6 diamonds", "3.65 mm · 18k rose gold, hinged", "$8,050", "$5,300", "66%"],
            ],
            "note": "With original screwdriver, box and certificate. Sizes 17–19 are the most liquid; sizes 15 and below take longer to place.",
        },
    },
    "omega-speedmaster-resale-guide": {
        "brand": "Omega",
        "title": "Omega Speedmaster Moonwatch Hesalite vs. Sapphire Resale Guide",
        "desc": "Compare Omega Speedmaster Professional Moonwatch Hesalite vs. Sapphire Sandwich resale prices across 1861 and 3861 calibers.",
        "kicker": "Watches · Chronograph",
        "body": "<p>The <strong>Omega Speedmaster Professional Moonwatch</strong> with Caliber 3861 (Co-Axial Master Chronometer) commands higher resale prices than earlier 1861 references. The <strong>Sapphire Sandwich</strong> version trades higher in absolute dollars, while the classic <strong>Hesalite</strong> model often sees brisk collector demand as a percentage of retail—especially as a full set with box and pictograms.</p>",
        "drivers": [
            ("Movement generation.", "The 3861 (2021+) is the current, METAS-certified reference and holds a firmer price than the discontinued 1861."),
            ("Hesalite vs. sapphire.", "Sapphire carries a higher sticker; Hesalite keeps the collector appeal and its price proportionally close."),
            ("Full set and service.", "Box, cards and a recent service matter more on the 1861 generation, where many examples have had work done."),
        ],
        "table": {
            "columns": ["Reference", "Spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Moonwatch Hesalite", "cal. 3861 · 2021+ · steel on steel", "$7,000", "$5,600", "80%"],
                ["Moonwatch Sapphire", "cal. 3861 · 2021+ · sapphire sandwich", "$8,000", "$6,300", "79%"],
                ["Moonwatch Hesalite", "cal. 1861 · 2018–2020", "$6,250", "$4,600", "74%"],
                ["Moonwatch Sapphire", "cal. 1861 · 2018–2020", "$7,150", "$5,200", "73%"],
                ["Full set premium", "box, cards, hang tags · any reference", "—", "+$300 to +$500", "—"],
            ],
            "note": "Steel bracelet, unworn to lightly worn. On-bracelet examples trade above those on a strap; a documented service adds to older references.",
        },
    },
    "van-cleef-alhambra-resale-value": {
        "brand": "Van Cleef & Arpels",
        "title": "Van Cleef & Arpels Alhambra Resale Retention (Mother of Pearl vs. Onyx)",
        "desc": "Learn how Van Cleef & Arpels Vintage Alhambra 5-motif bracelets and pendants hold value across stone types and gold finishes.",
        "kicker": "Jewelry · Motif collection",
        "body": "<p><strong>Van Cleef &amp; Arpels Vintage Alhambra</strong> pieces—particularly the 5-motif bracelet and single-motif pendant in 18k yellow gold with White Mother of Pearl or Black Onyx—routinely retain 75%–90% of retail with box and certificate. Limited Holiday pendants and Guilloché gold editions often trade near or above boutique retail.</p>",
        "drivers": [
            ("Stone type.", "Mother-of-pearl is the most liquid; onyx and guilloché follow, with limited Holiday stones trading far above retail."),
            ("Motif count.", "The 5-motif bracelet is the volume seller and the easiest to price; necklaces hold a slightly lower percentage for the same gold."),
            ("Box and certificate.", "The certificate and box are usually worth 4–6 points of retention on this collection, because buyers wear these daily and want the paper trail."),
        ],
        "table": {
            "columns": ["Piece", "Spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Vintage Alhambra 5-motif", "18k yellow gold · mother-of-pearl", "$5,400", "$4,700", "87%"],
                ["Vintage Alhambra 5-motif", "18k yellow gold · black onyx", "$5,400", "$4,600", "85%"],
                ["Vintage Alhambra 5-motif", "18k yellow gold · guilloché", "$5,900", "$5,300", "90%"],
                ["Vintage Alhambra pendant", "18k yellow gold · mother-of-pearl", "$3,050", "$2,650", "87%"],
                ["Vintage Alhambra 10-motif", "18k yellow gold · mother-of-pearl", "$10,900", "$9,200", "84%"],
                ["Holiday pendant (past edition)", "18k yellow gold · limited annual release", "$3,300", "$5,200", "158%"],
            ],
            "note": "With box and certificate. Natural mother-of-pearl varies piece to piece; evenly matched stones and complete sets sit at the top of each range.",
        },
    },
    "dior-lady-dior-sizes-resale": {
        "brand": "Dior",
        "title": "Lady Dior Mini vs. Small vs. Medium Resale Value Guide",
        "desc": "Compare Lady Dior Mini, Small (My ABCDior), and Medium cannage lambskin resale prices and strap value.",
        "kicker": "Handbags · Size ladder",
        "body": "<p>Among <strong>Lady Dior</strong> sizes, the <strong>Mini</strong> and <strong>Small (My ABCDior)</strong> retain the highest percentage of retail on the secondary market, while the classic <strong>Medium</strong> sees softer demand and steeper resale discounts unless in pristine condition with shoulder strap, dust bag, and authenticity card.</p>",
        "drivers": [
            ("Size.", "The Mini and Small keep the highest share of retail; the Medium is the one most often discounted on the secondary market."),
            ("Strap and charm.", "The detachable shoulder strap and D-I-O-R charm are part of the value—a Medium without its strap loses around 12 points."),
            ("Leather finish.", "Neutral cannage lambskin holds best; patent and heavily textured finishes soften faster, and light colours show wear that buyers price against."),
        ],
        "table": {
            "columns": ["Size", "Dimensions / spec", "Est. Retail", "Est. Resale", "Value vs. Retail"],
            "rows": [
                ["Lady Dior Mini", "17 × 15 × 7 cm · cannage lambskin", "$4,900", "$4,100", "84%"],
                ["Lady Dior Small (My ABCDior)", "20 × 16.5 × 8 cm · cannage lambskin", "$5,500", "$4,500", "82%"],
                ["Lady Dior Medium", "24 × 20 × 11 cm · cannage lambskin", "$6,000", "$4,300", "72%"],
                ["Lady Dior Medium", "shoulder strap missing", "$6,000", "$3,600", "60%"],
                ["Lady Dior Mini, neutral colour", "blush or ivory lambskin", "$4,900", "$4,300", "88%"],
            ],
            "note": "With strap, charm, dust bag and authenticity card. Patent and heavy-textured finishes typically trade two to three points below smooth cannage lambskin.",
        },
    },
}


def guide_image(slug):
    return f"{SITE_URL}/static/guides/{slug}.png"


LAYOUT_CSS = """
  :root {
    --bg: #FAF7F2; --surface: #FFFFFF; --ink: #161412; --muted: #6F685F;
    --border: #E5DDD2; --gold: #A67C52; --gold-soft: #F5EFE6;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--ink);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  img { max-width: 100%; }
  a { color: inherit; }
  .wrap { max-width: 1040px; margin: 0 auto; padding: 28px 20px 56px; }

  .site-header {
    display: flex; justify-content: space-between; align-items: center;
    flex-wrap: wrap; gap: 12px;
    border-bottom: 1px solid var(--border); padding-bottom: 16px; margin-bottom: 34px;
  }
  .brand {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 30px; font-weight: 600; letter-spacing: 0.02em;
    text-decoration: none; color: var(--ink);
  }
  .site-nav { display: flex; gap: 20px; align-items: center; }
  .site-nav a {
    font-size: 11px; letter-spacing: 0.12em; text-transform: uppercase;
    color: var(--muted); text-decoration: none; font-weight: 600;
  }
  .site-nav a:hover { color: var(--ink); }

  .eyebrow {
    font-size: 11px; letter-spacing: 0.16em; text-transform: uppercase;
    color: var(--gold); font-weight: 600; margin: 0 0 10px;
  }
  .page-hero { max-width: 700px; margin-bottom: 34px; }
  .page-hero h1 {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: clamp(32px, 5.2vw, 46px); line-height: 1.06; font-weight: 500;
    margin: 0 0 14px;
  }
  .page-hero p { font-size: 15.5px; line-height: 1.6; color: var(--muted); margin: 0; }
  .meta-line {
    margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border);
    font-size: 12px; color: var(--muted); letter-spacing: 0.02em;
  }

  .guide-grid { display: grid; grid-template-columns: 1fr; gap: 22px; }
  @media (min-width: 620px) { .guide-grid { grid-template-columns: 1fr 1fr; } }
  @media (min-width: 940px) { .guide-grid { grid-template-columns: repeat(3, 1fr); } }
  .card {
    display: flex; flex-direction: column; background: var(--surface);
    border: 1px solid var(--border); border-radius: 16px; overflow: hidden;
    text-decoration: none;
    transition: border-color .18s ease, box-shadow .18s ease, transform .18s ease;
  }
  .card:hover { border-color: var(--gold); box-shadow: 0 12px 28px rgba(22,20,18,0.07); transform: translateY(-2px); }
  .card img {
    width: 100%; height: auto; aspect-ratio: 1 / 1; object-fit: cover; object-position: center 68%;
    display: block; background: var(--gold-soft); border-bottom: 1px solid var(--border);
  }
  .card-body { padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 7px; flex: 1; }
  .card-brand { font-size: 10px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--gold); font-weight: 600; }
  .card h2 {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 21px; line-height: 1.22; font-weight: 600; margin: 0;
  }
  .card p { font-size: 12.8px; line-height: 1.55; color: var(--muted); margin: 0; flex: 1; }
  .card-more {
    margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border);
    font-size: 11.5px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase;
    color: var(--ink);
  }
  .card-more span { color: var(--gold); }

  .article { max-width: 760px; margin: 0 auto; }
  .crumb { font-size: 11.5px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin: 0 0 18px; }
  .crumb a { text-decoration: none; color: var(--muted); }
  .crumb a:hover { color: var(--ink); }
  .article h1 {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: clamp(30px, 4.6vw, 42px); line-height: 1.1; font-weight: 500; margin: 0 0 14px;
  }
  .dek { font-size: 16.5px; line-height: 1.6; color: var(--muted); margin: 0 0 26px; }

  figure.hero { margin: 0 0 30px; }
  figure.hero img {
    width: 100%; height: auto; aspect-ratio: 5 / 4; object-fit: cover; object-position: center 55%;
    border-radius: 18px; border: 1px solid var(--border); display: block; background: var(--gold-soft);
  }
  figure.hero figcaption { font-size: 11.5px; line-height: 1.5; color: var(--muted); margin-top: 10px; }

  .prose p { font-size: 15.5px; line-height: 1.78; margin: 0 0 16px; }
  .prose p:last-child { margin-bottom: 0; }
  .prose strong { font-weight: 600; }

  .table-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    margin: 34px 0; overflow: hidden;
  }
  .table-head { padding: 20px 20px 2px; }
  .table-head h2 {
    font-family: 'Cormorant Garamond', Georgia, serif; font-size: 24px;
    font-weight: 600; margin: 0 0 5px;
  }
  .table-head p { font-size: 12.5px; line-height: 1.5; color: var(--muted); margin: 0; }
  .table-scroll { overflow-x: auto; margin-top: 14px; }
  table { width: 100%; border-collapse: collapse; min-width: 580px; font-size: 13.5px; }
  thead th {
    background: var(--gold-soft); color: var(--ink);
    font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; font-weight: 600;
    text-align: left; padding: 11px 16px; border-top: 1px solid var(--border);
    border-bottom: 1px solid var(--border); white-space: nowrap;
  }
  tbody td { padding: 12px 16px; border-bottom: 1px solid var(--border); vertical-align: top; }
  tbody tr:nth-child(even) td { background: #FDFCFA; }
  tbody tr:last-child td { border-bottom: none; }
  tbody td:first-child { font-weight: 600; }
  tbody td.num { font-variant-numeric: tabular-nums; white-space: nowrap; }
  .ret {
    display: inline-block; padding: 2px 9px; border-radius: 999px;
    background: var(--bg); border: 1px solid var(--border);
    font-size: 12px; font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums;
  }
  .ret.hot { background: var(--ink); border-color: var(--ink); color: #fff; }
  .table-note {
    padding: 13px 20px 16px; border-top: 1px solid var(--border); background: #FDFCFA;
    font-size: 11.5px; line-height: 1.55; color: var(--muted);
  }

  .drivers {
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    padding: 22px 24px; margin: 30px 0;
  }
  .drivers h2 {
    font-family: 'Cormorant Garamond', Georgia, serif; font-size: 23px;
    font-weight: 600; margin: 0 0 14px;
  }
  .drivers ul { margin: 0; padding-left: 18px; }
  .drivers li { font-size: 14px; line-height: 1.68; color: var(--muted); margin-bottom: 10px; }
  .drivers li:last-child { margin-bottom: 0; }
  .drivers li strong { color: var(--ink); font-weight: 600; }

  .cta-row {
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
    margin: 30px 0 6px; padding: 18px 20px;
    background: var(--gold-soft); border: 1px solid var(--border); border-radius: 14px;
  }
  .cta-row p { font-size: 13.5px; line-height: 1.5; margin: 0; flex: 1 1 260px; color: var(--ink); }
  .btn {
    display: inline-block; padding: 12px 18px; border-radius: 10px;
    background: var(--ink); color: #fff; text-decoration: none;
    font-size: 12.5px; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;
  }

  .ad-slot {
    margin: 32px 0; padding: 14px; border-radius: 12px;
    border: 1px solid var(--border); background: var(--surface); text-align: center;
  }
  .ad-label {
    font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase;
    color: var(--muted); margin-bottom: 8px;
  }
  .ad-placeholder {
    min-height: 90px; display: flex; align-items: center; justify-content: center;
    background: var(--bg); border-radius: 8px; color: var(--muted); font-size: 12px;
  }

  .related { margin-top: 40px; padding-top: 26px; border-top: 1px solid var(--border); }
  .related h2 {
    font-family: 'Cormorant Garamond', Georgia, serif; font-size: 23px;
    font-weight: 600; margin: 0 0 16px;
  }
  .related-list { display: grid; grid-template-columns: 1fr; gap: 10px; }
  @media (min-width: 640px) { .related-list { grid-template-columns: 1fr 1fr; } }
  .rel {
    display: flex; gap: 12px; align-items: center; text-decoration: none;
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: 9px 12px; transition: border-color .15s ease;
  }
  .rel:hover { border-color: var(--gold); }
  .rel img { width: 44px; height: 56px; object-fit: cover; border-radius: 6px; flex: none; background: var(--gold-soft); }
  .rel span { font-size: 12.8px; line-height: 1.35; font-weight: 600; }
  .all-guides {
    display: inline-block; margin-top: 16px; font-size: 12px; font-weight: 600;
    letter-spacing: 0.06em; text-transform: uppercase; color: var(--gold); text-decoration: none;
  }

  .disclaimer {
    margin-top: 34px; padding: 18px 20px; border: 1px solid var(--border);
    border-radius: 14px; background: var(--gold-soft);
  }
  .disclaimer h3 {
    font-size: 10.5px; letter-spacing: 0.12em; text-transform: uppercase;
    color: var(--gold); font-weight: 600; margin: 0 0 8px;
  }
  .disclaimer p { font-size: 11.5px; line-height: 1.6; color: var(--muted); margin: 0; }

  .site-footer {
    margin-top: 48px; padding-top: 18px; border-top: 1px solid var(--border);
    display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px;
    font-size: 12px; color: var(--muted);
  }
  .site-footer a { color: var(--muted); text-decoration: none; margin-right: 14px; }
  .site-footer a:hover { color: var(--ink); }
"""


def render_page(title, description, body, *, canonical, og_image=None, og_type="website", extra_head=""):
    og_image_tag = f'<meta property="og:image" content="{esc(og_image)}">\n' if og_image else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:site_name" content="Atelier Valuate">
<meta property="og:type" content="{esc(og_type)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
{og_image_tag}<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>
<style>{LAYOUT_CSS}</style>
{extra_head}</head>
<body>
<div class="wrap">
  <header class="site-header">
    <a class="brand" href="/">Atelier Valuate</a>
    <nav class="site-nav">
      <a href="/">Scan a Piece</a>
      <a href="/guides">All Guides</a>
      <a href="/about">About</a>
    </nav>
  </header>
{body}
  <footer class="site-footer">
    <div>© 2026 Atelier Valuate · Independent tool; all trademarks belong to their respective owners.</div>
    <div>
      <a href="/about">About</a>
      <a href="/contact">Contact</a>
      <a href="/privacy">Privacy Policy</a>
      <a href="/terms">Terms &amp; Disclaimer</a>
    </div>
  </footer>
</div>
</body>
</html>"""


def ad_slot(label="Advertisement"):
    return f"""<aside class="ad-slot" aria-label="{esc(label)}">
    <div class="ad-label">{esc(label)}</div>
    <div class="ad-placeholder">Google AdSense Responsive Display Slot (728×90 / Mobile Banner)</div>
  </aside>"""


@app.get("/guides")
def guides_index():
    cards = []
    for i, (slug, g) in enumerate(GUIDES.items()):
        loading = "" if i == 0 else ' loading="lazy"'
        cards.append(
            f"""<a class="card" href="/guides/{slug}">
        <img src="/static/guides/{slug}.png" alt="{esc(g['title'])} — editorial studio still life illustration" width="1000" height="1250"{loading}>
        <div class="card-body">
          <div class="card-brand">{esc(g['brand'])} · {esc(g['kicker'])}</div>
          <h2>{esc(g['title'])}</h2>
          <p>{esc(g['desc'])}</p>
          <div class="card-more">Read the guide <span>&rarr;</span></div>
        </div>
      </a>"""
        )
    body = f"""  <section class="page-hero">
    <p class="eyebrow">Atelier Valuate · Market Guides</p>
    <h1>Luxury resale price guides</h1>
    <p>Nine editorial benchmarks for the pieces that trade most: how size, leather, reference and completeness change what a watch, handbag or piece of fine jewelry is worth on the secondary market.</p>
    <div class="meta-line">{len(GUIDES)} guides · updated December 2026 · independent price benchmarks, not appraisals</div>
  </section>

  <section class="guide-grid">
{chr(10).join(cards)}
  </section>

{ad_slot()}

  <section class="disclaimer">
    <h3>Trademark &amp; independence</h3>
    <p>{esc(TRADEMARK_NOTE)}</p>
  </section>
"""
    return Response(
        render_page(
            "Luxury Resale Price Guides — Atelier Valuate",
            "Luxury resale price guides for Rolex, Hermès, Chanel, Cartier, Louis Vuitton, Omega, Van Cleef & Arpels, and Dior — size, leather and reference benchmarks.",
            body,
            canonical=f"{SITE_URL}/guides",
            og_image=guide_image("hermes-birkin-vs-kelly-resale"),
        ),
        mimetype="text/html",
    )


def render_table(table):
    head = "".join(f"<th>{esc(col)}</th>" for col in table["columns"])
    rows = []
    for row in table["rows"]:
        cells = []
        for index, value in enumerate(row):
            if index == len(row) - 1:
                pct = str(value).strip()
                hot = ""
                try:
                    if float(pct.rstrip("%")) > 100:
                        hot = " hot"
                except ValueError:
                    hot = ""
                cells.append(f'<td><span class="ret{hot}">{esc(value)}</span></td>')
            elif index >= 2:
                cells.append(f'<td class="num">{esc(value)}</td>')
            else:
                cells.append(f"<td>{esc(value)}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return f"""  <section class="table-card">
    <div class="table-head">
      <h2>Size &amp; Value Comparison</h2>
      <p>Indicative benchmark averages for editorial comparison — not individual appraisals.</p>
    </div>
    <div class="table-scroll">
      <table>
        <thead><tr>{head}</tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>
    <div class="table-note">{esc(table['note'])} Actual offers move with condition, completeness, colour and market timing.</div>
  </section>"""


@app.get("/guides/<slug>")
def guide(slug):
    g = GUIDES.get(slug)
    if not g:
        return Response(
            render_page(
                "Guide not found — Atelier Valuate",
                "This guide could not be found. Browse the full library of luxury resale price guides.",
                """  <section class="page-hero">
    <p class="eyebrow">Atelier Valuate · Market Guides</p>
    <h1>That guide has moved</h1>
    <p>The page you asked for is not here. Browse the full library instead — every guide includes a size and value comparison table.</p>
    <div class="meta-line"><a href="/guides" style="color:#A67C52;font-weight:600;text-decoration:none;">All luxury resale guides &rarr;</a></div>
  </section>""",
                canonical=f"{SITE_URL}/guides",
            ),
            status=404,
            mimetype="text/html",
        )

    drivers = "".join(
        f"<li><strong>{esc(lead)}</strong> {esc(text)}</li>" for lead, text in g["drivers"]
    )
    related = "".join(
        f"""<a class="rel" href="/guides/{s}">
          <img src="/static/guides/{s}.png" alt="{esc(item['title'])}" width="44" height="56" loading="lazy">
          <span>{esc(item['title'])}</span>
        </a>"""
        for s, item in GUIDES.items()
        if s != slug
    )

    body = f"""  <article class="article">
    <p class="crumb"><a href="/guides">Guides</a> &nbsp;/&nbsp; {esc(g['brand'])}</p>
    <p class="eyebrow">Market guide · {esc(g['kicker'])}</p>
    <h1>{esc(g['title'])}</h1>
    <p class="dek">{esc(g['desc'])}</p>

    <figure class="hero">
      <img src="/static/guides/{slug}.png" alt="{esc(g['title'])} — editorial studio still life illustration" width="1000" height="1250" fetchpriority="high">
      <figcaption>Editorial studio still life. Illustrative of the model and size range discussed; not the actual piece and not a brand image.</figcaption>
    </figure>

    <div class="prose">{g['body']}</div>

{render_table(g['table'])}

  <section class="drivers">
    <h2>What moves the price</h2>
    <ul>{drivers}</ul>
  </section>

  <div class="cta-row">
    <p>Scan a photo of your piece to see the model, likely year, average retail and resale, and a recommended selling price.</p>
    <a class="btn" href="/">Scan your piece</a>
  </div>

{ad_slot()}

  <section class="related">
    <h2>More price guides</h2>
    <div class="related-list">{related}</div>
    <a class="all-guides" href="/guides">See all {len(GUIDES)} guides &rarr;</a>
  </section>

  <section class="disclaimer">
    <h3>Trademark &amp; independence</h3>
    <p>{esc(TRADEMARK_NOTE)}</p>
  </section>
  </article>
"""

    json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": g["title"],
            "description": g["desc"],
            "image": guide_image(slug),
            "dateModified": "2026-12-12",
            "author": {"@type": "Organization", "name": "Atelier Valuate"},
            "publisher": {"@type": "Organization", "name": "Atelier Valuate"},
            "mainEntityOfPage": f"{SITE_URL}/guides/{slug}",
        },
        ensure_ascii=False,
    )
    extra_head = f'<script type="application/ld+json">{json_ld}</script>\n'

    return Response(
        render_page(
            f"{g['title']} — Atelier Valuate",
            g["desc"],
            body,
            canonical=f"{SITE_URL}/guides/{slug}",
            og_image=guide_image(slug),
            og_type="article",
            extra_head=extra_head,
        ),
        mimetype="text/html",
    )


@app.get("/robots.txt")
def robots_txt():
    return Response(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", mimetype="text/plain")


@app.get("/sitemap.xml")
def sitemap():
    urls = [f"{SITE_URL}/", f"{SITE_URL}/guides", *[f"{SITE_URL}/guides/{s}" for s in GUIDES], f"{SITE_URL}/contact"]
    items = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    return Response(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>',
        mimetype="application/xml",
    )


@app.get("/api/public-config")
def public_config():
    return jsonify(
        supabaseUrl="".join(os.environ.get("SUPABASE_URL", "").split()),
        supabaseAnonKey="".join(os.environ.get("SUPABASE_ANON_KEY", "").split()),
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
    lang_map = {"en": "English", "es": "Spanish", "zh": "Simplified Chinese", "fr": "French", "ja": "Japanese", "ko": "Korean"}
    lang_name = lang_map.get((request.form.get("lang") or "en").lower(), "English")
    user_hint = (request.form.get("hint") or "").strip()[:160]
    hint_line = f"\nUser-provided context (size/material/inclusions): {user_hint}" if user_hint else ""
    prompt_text = f"{PROMPT}{hint_line}\nWrite `resale_notes`, `why_it_differs`, and `confidence` in {lang_name}."

    def call_vision(model_name, detail_level):
        return requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_name,
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt_text},
                            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}", "detail": detail_level}},
                        ],
                    }
                ],
                "max_tokens": 800,
            },
            timeout=55,
        )

    resp = call_vision("gpt-4o", "high")
    if not resp.ok:
        detail = ""
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except Exception:
            detail = resp.text[:200]
        return jsonify(error=f"Vision API error ({resp.status_code}): {detail}"), 502

    msg = resp.json()["choices"][0]["message"]
    content = msg.get("content")
    if not content:
        resp = call_vision("gpt-4o-mini", "auto")
        if not resp.ok:
            return jsonify(error="Could not appraise this photo. Try a clearer close-up of the item."), 422
        msg = resp.json()["choices"][0]["message"]
        content = msg.get("content")
    if not content:
        refusal = msg.get("refusal") or "Could not identify the item in this photo. Try a clearer photo of the piece alone."
        return jsonify(error=refusal), 422

    data = json.loads(content)
    data["demo"] = False
    return jsonify(data)


@app.errorhandler(Exception)
def handle_error(err):
    if isinstance(err, HTTPException):
        return err
    return jsonify(error=f"Server error: {type(err).__name__}: {err}"), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
