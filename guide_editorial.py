"""Editorial depth pass for the 20 resale guides (2026-12-22).

Google AdSense rejected ateliervaluate.com for "Low value content". The audit
found that 15 of the 20 guides rendered under 1,000 visible words, most of it
boilerplate, and that 11 guides had no FAQ block at all. This module holds one
original deep-dive section, a model-specific authentication checklist and (for
the guides that lacked one) a visible FAQ per guide. server.py merges these
into GUIDES after the dictionary literals so the guide template can render:

- a condition-grading table priced off the guide's benchmark,
- a fee-adjusted net-payout table using the same planning rates as the scanner,
- the inspection & authentication checkpoints,
- the long-form deep dive.

Figures are the December 2026 US benchmarks already published in each guide's
table. Nothing here introduces a new price that contradicts those tables.
"""

GUIDE_EDITORIAL = {
    # ------------------------------------------------------------------
    # 1. Rolex Datejust 26mm vs. 31mm
    # ------------------------------------------------------------------
    "rolex-datejust-26mm-vs-31mm": {
        "benchmark": {"label": "Datejust 31mm (ref. 278274)", "resale": 12200, "retail": 9550},
        "category": "watch",
        "deep_dive": (
            "<h2>The 2026–2027 Datejust price ladder in practice</h2>"
            "<p>The table above is a full-set, Jubilee-bracelet benchmark, so the first thing to check on a real "
            "watch is whether it matches that configuration. In December 2026 a steel Datejust 31mm (ref. 278274) "
            "with a fluted bezel on a Jubilee asks about $12,200 against $9,550 at boutique — 128% of retail — while "
            "the same 31mm on an Oyster bracelet or with a smooth bezel typically gives up 5–8 points of retention. "
            "That is $600–$1,000 off the asking price for a bracelet swap, so compare like with like before calling a "
            "piece expensive or cheap.</p>"
            "<p>The Lady-Datejust 28mm sits just behind at $10,400 against $9,350 (111%), and the two-tone 28mm runs "
            "higher in absolute dollars at $14,600 against $13,000 (112%). Below those, the discontinued 26mm is the "
            "value entry: $7,100 for a steel fluted-bezel example against its last $8,200 list (87%), or about $7,600 "
            "for a mother-of-pearl diamond dial that keeps only 72% of its $10,600 sticker. Diamond and motif dials "
            "raise the price you pay in dollars but not the share of retail you recover.</p>"
            "<h2>Condition, completeness and service history</h2>"
            "<p>Condition and paperwork move a Datejust more than most buyers expect. On the 31mm benchmark of $12,200, "
            "an unworn example lifts the figure to about $13,420, an excellent one to $12,810, and a good example "
            "drops about 12% to $10,736; a heavily polished case or a stretched Jubilee bracelet falls further still. "
            "The benchmark itself assumes very good condition with box and card. A full set adds roughly 8% against a "
            "watch-only sale, and a documented service card supports the top of the range on an older reference. An "
            "unpolished case is a selling point in itself.</p>"
            "<p>Always verify the reference number, the serial engraving between the lugs, and that the warranty card "
            "matches the case size before pricing or purchasing. A 31mm ref. 278274 and a 28mm ref. 279174 look alike "
            "in a phone photo and are priced thousands apart.</p>"
            "<h2>What a sale actually nets after fees</h2>"
            "<p>Because the 31mm trades above retail, the channel you sell on decides more of your profit than a small "
            "price concession. At $12,200, a direct sale keeps $12,200, Vestiaire's ~12% planning rate leaves $10,736, "
            "eBay's ~13.25% leaves about $10,584, Poshmark's 20% leaves $9,760 and a ~30% consignment leaves $8,540 — "
            "a $3,660 spread between the best and worst channel. To price a specific watch, scan a photo in the free "
            "valuation tool and use the condition toggles to see the range before you bid.</p>"
        ),
        "auth_checks": [
            "<strong>Reference and size:</strong> confirm the reference (278274 for the steel 31mm, 179174 for the 26mm) and measure the case — a 26mm and a 28mm photograph almost identically.",
            "<strong>Serial and rehaut:</strong> the serial is engraved on the rehaut (inner bezel) at 6 o'clock; it should match the warranty card.",
            "<strong>Bezel and bracelet:</strong> a fluted bezel is 18k white gold on a steel watch; a fluted bezel on a Jubilee bracelet is the configuration the market pays most for.",
            "<strong>Crown and dial:</strong> the winding crown seats flush, the date flips crisply, and a mother-of-pearl or motif dial should show consistent colour under a light.",
            "<strong>Papers and service:</strong> warranty card, booklets and service receipts add value and support the condition grade; this checklist is educational only, not an authentication service.",
        ],
    },

    # ------------------------------------------------------------------
    # 2. Chanel Classic Flap sizes
    # ------------------------------------------------------------------
    "chanel-classic-flap-sizes": {
        "benchmark": {"label": "Classic Flap Medium (black caviar)", "resale": 8200, "retail": 11700},
        "category": "bag",
        "faq_heading": "Chanel Classic Flap resale value: common questions",
        "deep_dive": (
            "<h2>Why a Mini costs less than a Medium yet resells for more</h2>"
            "<p>Chanel's 2 April 2026 US increase left the Classic Flap family on two different ladders. The Mini "
            "Square is $5,400 and the Mini Rectangular $5,600, while the Small starts at $11,300, the Medium/Large at "
            "$11,700 and the Jumbo at $12,600. On the secondary market the Mini Rectangular asks about $5,900 (105% "
            "of retail) and the Mini Square about $5,600 (104%), the Small $8,500 (75%), the Medium $8,200 (70%) and "
            "the Jumbo $7,200 (57%). A Mini therefore costs about half what a Medium costs new and resells for 105% "
            "of its own sticker, while the Medium recovers 70%. The reason is scarcity: Mini flaps rarely reach the "
            "shelf, so buyers pay a premium to skip the wait.</p>"
            "<h2>Leather, colour and hardware: the 5–12 point spread</h2>"
            "<ul>"
            "<li><strong>Caviar vs. lambskin.</strong> Caviar holds roughly 5–12 points more of retail than lambskin, "
            "and it resists the corner wear buyers inspect first. The table assumes caviar with gold-tone hardware.</li>"
            "<li><strong>Colour.</strong> Black, beige and navy sit at the top. Seasonal colours, pastels and novelty "
            "finishes trade softer and take longer to place.</li>"
            "<li><strong>Quilting and hardware.</strong> Puffy, even quilting and clean, unscratched hardware support "
            "the top of the range; flattened quilting or a faded turnlock is the first discount a buyer asks for.</li>"
            "</ul>"
            "<h2>Condition grades on the Classic Flap Medium benchmark</h2>"
            "<p>Against the $8,200 Medium benchmark, an unworn bag is worth about $9,020, an excellent one $8,610, a "
            "very good one the $8,200 benchmark, a good one $7,216 and a fair, visibly worn example $5,904. Add about "
            "8% for a full set — box, dust bag, authenticity card or microchip plate, and receipt — which is worth "
            "about $656 on the Medium.</p>"
            "<h2>Authentication checkpoints before you buy</h2>"
            "<ul>"
            "<li><strong>Interior mark.</strong> Post-2021 flaps carry an embedded metal microchip plate in the "
            "interior; earlier bags carry a serial sticker and a matching authenticity card. A missing or mismatched "
            "card should be priced in.</li>"
            "<li><strong>Turnlock and chain.</strong> The CC turnlock should be crisp and level with clean engraving; "
            "the leather-interlaced chain should be even and the hardware should show consistent plating.</li>"
            "<li><strong>Stitching and quilting.</strong> Even stitch count, aligned quilting across the flap and body, "
            "and a clean interior lining are the baseline.</li>"
            "<li><strong>Dimensions.</strong> Check the size against Chanel's published measurements — 20 cm Mini "
            "Rectangular, 23 cm Small, 25.5 cm Medium — because listings often mislabel a Small as a Medium.</li>"
            "</ul>"
            "<h2>What each size keeps after fees</h2>"
            "<p>At the $8,200 Medium benchmark, a direct sale keeps $8,200, Vestiaire's ~12% planning rate leaves "
            "$7,216, eBay's ~13.25% leaves about $7,114, Poshmark's 20% leaves $6,560 and The RealReal's ~30% leaves "
            "$5,740. On a Mini Rectangular at $5,900 the same rates give $5,192, $5,118, $4,720 and $4,130. Working "
            "rule for 2027: buy the Mini Rectangular in black caviar with gold hardware if retention matters, and buy "
            "a Medium pre-owned near 70% of retail rather than at the boutique.</p>"
        ),
        "extra_faq": [
            ("What is the Chanel Classic Flap resale value by size in 2026–2027?",
             "Mini Rectangular about $5,900 (105% of $5,600 retail), Mini Square about $5,600 (104% of $5,400), Small "
             "$8,500 (75% of $11,300), Medium $8,200 (70% of $11,700) and Jumbo $7,200 (57% of $12,600) — caviar with "
             "gold-tone hardware, full set, after the 2 April 2026 increase."),
            ("Which Chanel Classic Flap size holds its value best?",
             "The Mini Rectangular (105%) and Mini Square (104%) trade at or above retail because boutique supply is "
             "short. The Small and Medium keep 70%–75% of retail and the Jumbo 57%, so bigger is not better on the "
             "secondary market."),
            ("Does caviar leather hold more value than lambskin?",
             "Yes — roughly 5–12 points more of retail. Caviar resists corner wear and holds its shape, while lambskin "
             "shows scuffs and softening sooner; buyers inspect corners and quilting first."),
            ("How much is a Chanel Classic Flap Medium worth after fees?",
             "On the $8,200 benchmark: direct sale $8,200, Vestiaire (~12%) about $7,216, eBay (~13.25%) about $7,114, "
             "Poshmark (20%) $6,560 and The RealReal (~30%) about $5,740 — before shipping and authentication costs."),
            ("How do I date a Chanel Classic Flap?",
             "Bags made from 2021 carry an embedded microchip plate in the interior instead of the older serial sticker "
             "and card. The microchip and card are a dating and consistency check, not proof of authenticity — use a "
             "professional authenticator for a purchase at this level."),
        ],
        "auth_checks": [
            "<strong>Microchip or sticker:</strong> post-2021 flaps carry an embedded metal microchip plate; earlier bags have a serial sticker and matching authenticity card.",
            "<strong>CC turnlock:</strong> crisp, level engraving and a clean closure; a loose or re-plated turnlock is a red flag.",
            "<strong>Quilting and stitching:</strong> even stitch count and aligned quilting across flap and body; the interior should be clean with no dye transfer.",
            "<strong>Chain and leather:</strong> the interlaced chain should be even, with leather running consistently through the links.",
            "<strong>Size label:</strong> measure the bag — 20 cm Mini Rectangular, 23 cm Small, 25.5 cm Medium, 30 cm Jumbo — listings often mislabel sizes.",
        ],
    },

    # ------------------------------------------------------------------
    # 3. Cartier Panthère
    # ------------------------------------------------------------------
    "cartier-panthere-resale": {
        "benchmark": {"label": "Panthère Small steel (WSPN0013)", "resale": 4600, "retail": 5300},
        "category": "watch",
        "deep_dive": (
            "<h2>Generation is the first price lever</h2>"
            "<p>The Panthère's resale value is decided before condition: the post-2017 solid-link bracelet is the version "
            "buyers pay for. Reflecting Cartier's 21 May 2026 US increase, the steel Small (WSPN0013) lists at $5,300 "
            "and asks about $4,600 (87%), the steel Medium (WSPN0015) $6,250 and $5,300 (85%), the two-tone Small "
            "$10,000 and $8,200 (82%), the two-tone Medium $11,400 and $9,300 (82%), and the full 18k gold Small "
            "$28,100 and $22,500 (80%). A 1990s steel-and-gold Small with the older link construction and bracelet "
            "stretch is a different market — around $3,600, less than half a current two-tone Small.</p>"
            "<h2>Condition, bracelet stretch and completeness</h2>"
            "<p>On the $4,600 steel Small benchmark, an unworn example is worth about $5,060, an excellent one $4,830, "
            "a very good one the $4,600 benchmark, a good one $4,048 and a fair example $3,312. A full set adds about "
            "8% — roughly $368 — and paperwork matters on a quartz watch that is often bought as a gift. Bracelet "
            "stretch, caseback scratches, a chipped sapphire cabochon on the crown and a dead battery are the faults "
            "to price against.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Caseback and clasp engravings:</strong> reference and serial numbers should be crisp and match "
            "the certificate; a two-tone watch should have a consistent 18k gold stamp.</li>"
            "<li><strong>Hidden signature and dial:</strong> a genuine Panthère carries fine dial printing and the "
            "Cartier signature in the expected place; a reprinted or misaligned dial is a warning sign.</li>"
            "<li><strong>Bracelet construction:</strong> post-2017 links are solid and articulate without the rattle "
            "and side-to-side play of stretched 1990s bracelets.</li>"
            "<li><strong>Movement and crown:</strong> the quartz movement sets cleanly and the crown's sapphire "
            "cabochon sits flush; a service receipt supports the top of the range.</li>"
            "</ul>"
            "<h2>What a Panthère nets after fees</h2>"
            "<p>At the $4,600 steel Small benchmark, a direct sale keeps $4,600, Vestiaire's ~12% planning rate leaves "
            "$4,048, eBay's ~13.25% leaves about $3,991, Poshmark's 20% leaves $3,680 and The RealReal's ~30% leaves "
            "$3,220. Because steel Panthères already resell close to retail, a 20%–30% fee can swallow most of the "
            "gap — price the channel before you agree on the price.</p>"
        ),
        "auth_checks": [
            "<strong>Caseback and clasp engravings:</strong> reference and serial numbers should be crisp and match the certificate; two-tone watches should carry a consistent 18k gold stamp.",
            "<strong>Hidden signature and dial:</strong> fine dial printing and the Cartier signature in the expected place — a reprinted or misaligned dial is a warning sign.",
            "<strong>Bracelet construction:</strong> post-2017 links are solid and articulate without the rattle and side-to-side play of stretched 1990s bracelets.",
            "<strong>Movement and crown:</strong> the quartz movement sets cleanly and the sapphire cabochon sits flush; a service receipt supports the top of the range.",
            "<strong>Certificate and box:</strong> paperwork should match the reference and serial; a missing set is a deduction.",
        ],
    },

    # ------------------------------------------------------------------
    # 4. Hermès Birkin vs. Kelly
    # ------------------------------------------------------------------
    "hermes-birkin-vs-kelly-resale": {
        "benchmark": {"label": "Birkin 25 (Togo)", "resale": 27000, "retail": 13500},
        "category": "bag",
        "deep_dive": (
            "<h2>Reading the 2026–2027 price list by size</h2>"
            "<p>The January 2026 US boutique list and the December 2026 pre-owned asking levels tell one story: size "
            "decides the premium. On the same leather and hardware, a Birkin 25 asks about $27,000 against $13,500 "
            "new (200%), a Birkin 30 $21,000 against $14,900 (141%) and a Birkin 35 $17,700 against $16,300 (109%). "
            "A Kelly 25 Sellier asks $23,000 against $13,700 (168%), the Kelly 28 Sellier $19,500 against $14,400 "
            "(135%) and the Kelly 32 $19,000 against $16,600 (114%). In a separate 12-month study of 21,327 US Hermès "
            "resales to November 2026, Birkin 25 completed sales ran near 209% of retail — a reminder that asking "
            "prices in any guide sit above what buyers actually pay.</p>"
            "<h2>Condition, stamp year and the full set</h2>"
            "<p>On the $27,000 Birkin 25 benchmark, an unworn bag is worth about $29,700, an excellent one $28,350, a "
            "very good one the $27,000 benchmark, a good one $23,760 and a fair one $19,440; a full set adds roughly "
            "8% to $29,160. Sotheby's reports that a Birkin with visible wear sells for about 30% less than a "
            "store-fresh example, and that bags with a recent stamp — made within the last five years — sell ahead of "
            "older ones. The lock, two keys and clochette matter more than the box.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Blind date stamp:</strong> on a late-2015-or-later Birkin or Kelly it sits inside on the "
            "upper left interior gusset; on older bags it is under the exterior sangles. 2025 is K and 2026 is a "
            "reported G — see our <a href=\"/guides/hermes-date-stamps\">Hermès date stamp guide</a>.</li>"
            "<li><strong>Stitching and sangles:</strong> hand saddle-stitching should be even and slightly angled; the "
            "sangles should sit flat with clean edge paint.</li>"
            "<li><strong>Hardware:</strong> the turnlock, pontets and lock should be cleanly engraved with consistent "
            "palladium or gold plating; the clochette's keys should operate smoothly.</li>"
            "<li><strong>Leather and proportion:</strong> Togo and Epsom in a neutral colour with gold hardware are "
            "the benchmark; check that the listed size matches the bag's proportions against the boutique dimensions.</li>"
            "</ul>"
            "<h2>What a $27,000 Birkin 25 nets</h2>"
            "<p>At the $27,000 benchmark, a direct sale keeps $27,000, Vestiaire's ~12% planning rate leaves $23,760, "
            "eBay's ~13.25% leaves about $23,422, Poshmark's 20% leaves $21,600 and The RealReal's ~30% leaves "
            "$18,900 — an $8,100 gap between direct and the worst channel. On a bag this valuable, an independent "
            "authentication and a bank transfer or escrow service are worth their cost.</p>"
        ),
        "auth_checks": [
            "<strong>Blind stamp:</strong> inside upper-left gusset from late 2015 (2025 = K, 2026 = reported G); under exterior sangles on older bags — a consistency check, never proof of authenticity.",
            "<strong>Hand stitching:</strong> saddle stitching should be even and slightly angled, with no machine-straight runs.",
            "<strong>Sangles and edge paint:</strong> flat, evenly finished sangles with clean edge paint and no lifting.",
            "<strong>Hardware and clochette:</strong> clean engraving, consistent plating, a working turnlock, and keys that turn the lock smoothly.",
            "<strong>Leather and dimensions:</strong> confirm the size (25 / 30 / 35 cm) matches the proportions; Togo and Epsom benchmark the guide.",
        ],
    },

    # ------------------------------------------------------------------
    # 5. Louis Vuitton Neverfull
    # ------------------------------------------------------------------
    "louis-vuitton-neverfull-resale-value": {
        "benchmark": {"label": "Neverfull MM Monogram (with pochette)", "resale": 1700, "retail": 2240},
        "category": "bag",
        "deep_dive": (
            "<h2>Size and canvas: which Neverfull actually sells</h2>"
            "<p>After Louis Vuitton's 27 May 2026 US increase the Monogram PM is $2,160, the MM $2,240 and the GM "
            "$2,310. On the secondary market the MM with its pochette asks about $1,700 (76%), the PM $1,600 (74%) "
            "and the GM $1,650 (71%); a Damier Ebène MM asks about $1,660 (74%). The MM is the volume seller and the "
            "most liquid size, while the GM costs only $70 more new and asks just $50 less used — so the MM is where "
            "most buyers end up.</p>"
            "<h2>Pochette, vachetta and the fault lines</h2>"
            "<p>The matching zip pochette is worth roughly $300–$400 on its own. A Monogram MM without its pochette "
            "falls from about $1,700 to $1,300 — 58% of retail instead of 76% — which is the single largest swing on "
            "this bag. Vachetta patina is next: pale, even honey is the ideal, while dark, uneven patina, water marks "
            "and ink stains pull offers down by another $200–$400. Corner rub, a dirty lining and stretched handles "
            "are the faults buyers price against.</p>"
            "<h2>Condition grades on the $1,700 MM benchmark</h2>"
            "<p>An unmounted, unworn MM is worth about $1,870, an excellent one $1,785, a very good one the $1,700 "
            "benchmark, a good one $1,496 and a fair one $1,224. A full set with dust bag, receipt and box adds about "
            "8% ($136).</p>"
            "<h2>Dating and authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Date code or microchip:</strong> Neverfulls made before March 2021 carry a stamped date code "
            "hidden inside; newer bags use an embedded NFC microchip and no printed code.</li>"
            "<li><strong>Heat stamp and stitching:</strong> the interior leather stamp should be crisp and centred, "
            "and the yellow contrast stitching should be even and unbroken.</li>"
            "<li><strong>Canvas alignment and hardware:</strong> the Monogram pattern should align across panels and "
            "the brass hooks and rings should show clean engraving and consistent colour.</li>"
            "<li><strong>Pochette:</strong> check that the pouch's date code or chip era matches the bag and that its "
            "zipper runs cleanly.</li>"
            "</ul>"
            "<h2>What a Neverfull MM nets after fees</h2>"
            "<p>At the $1,700 benchmark, a direct sale keeps $1,700, Vestiaire's ~12% planning rate leaves $1,496, "
            "eBay's ~13.25% leaves about $1,475, Poshmark's 20% leaves $1,360 and The RealReal's ~30% leaves $1,190. "
            "On a sub-$2,000 bag the flat per-order fees and shipping eat a larger share, so weigh the $300–$400 "
            "pochette swing before you negotiate a lowball offer.</p>"
        ),
        "auth_checks": [
            "<strong>Date code or microchip:</strong> pre-March 2021 bags carry a stamped date code inside; later bags use an embedded NFC microchip.",
            "<strong>Heat stamp:</strong> crisp, centred interior \"LOUIS VUITTON PARIS\" stamp with even lettering.",
            "<strong>Stitching and canvas:</strong> even yellow contrast stitching and Monogram alignment across panels.",
            "<strong>Hardware:</strong> clean brass hook and ring engraving with consistent finish.",
            "<strong>Pochette match:</strong> the pouch's code or chip era should be consistent with the bag.",
        ],
    },

    # ------------------------------------------------------------------
    # 6. Cartier Love Bracelet
    # ------------------------------------------------------------------
    "cartier-love-bracelet-resale": {
        "benchmark": {"label": "Love Classic (18k yellow gold)", "resale": 6250, "retail": 7950},
        "category": "jewelry",
        "faq_heading": "Cartier Love Bracelet resale: common questions",
        "deep_dive": (
            "<h2>The 2026–2027 Love price ladder</h2>"
            "<p>Cartier's December 2026 US list puts the Love Classic (6.1 mm) at $7,950 in yellow or rose gold and "
            "$8,510 in white gold, and the hinged Love Small (3.65 mm) at $5,300. On the secondary market a Classic in "
            "yellow gold asks about $6,250 (79%) and in rose gold about $6,100 (77%), while the Small asks $4,200 "
            "(79%). Diamond-set versions widen the discount: a Classic with four diamonds lists at $13,100 and asks "
            "about $8,300 (63%), and a Small with six diamonds lists at $8,050 and asks $5,600 (70%). Buyers pay for "
            "the gold and the icon, not for the stone premium at retail.</p>"
            "<h2>Sizing, wear and condition tiers</h2>"
            "<p>Sizes 17–19 are the most liquid; size 15 and below sit longer and usually need a price concession. "
            "The screw motif is the wear point — stripped slots, over-polished edges and deep scratches all show. "
            "On the $6,250 Classic benchmark, an unworn bracelet is worth about $6,875, an excellent one $6,562, a "
            "very good one the $6,250 benchmark, a good one $5,500 and a fair one $4,500. With the original "
            "screwdriver, box and certificate, a full set adds roughly 8% to about $6,750.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Hallmark and engraving:</strong> the \"Cartier\" signature, the 750 gold hallmark and a serial "
            "number should be crisp and in the expected positions on the bracelet and screw.</li>"
            "<li><strong>Screw mechanism:</strong> each screw should turn smoothly in its thread and align flush with "
            "the surface; a cross-threaded or seized screw is a repair cost.</li>"
            "<li><strong>Certificate and screwdriver:</strong> the certificate should carry the same serial number as "
            "the bracelet, and the original screwdriver, box and outer packaging support the top of the range.</li>"
            "<li><strong>Weight and finish:</strong> gold weight should feel consistent for the size, and the polished "
            "surface should not show heavy plating loss or a casting seam.</li>"
            "</ul>"
            "<h2>What a Love Classic nets after fees</h2>"
            "<p>At the $6,250 Classic benchmark, a direct sale keeps $6,250, Vestiaire's ~12% planning rate leaves "
            "$5,500, eBay's ~13.25% leaves about $5,422, Poshmark's 20% leaves $5,000 and The RealReal's ~30% leaves "
            "$4,375. A $5,000 sale on Poshmark and a $6,250 direct sale are the same bracelet — price the channel "
            "into your asking price before you list.</p>"
        ),
        "extra_faq": [
            ("What is the Cartier Love Bracelet resale value in 2026–2027?",
             "The Classic (6.1 mm) asks about $6,250 in 18k yellow gold and $6,100 in rose gold against $7,950 retail "
             "(77%–79%), and the hinged Love Small about $4,200 against $5,300 (79%). Diamond-set versions keep a "
             "smaller share: the four-diamond Classic asks about $8,300 against $13,100 (63%)."),
            ("Is the Cartier Love Classic or Love Small worth more?",
             "The Classic keeps a slightly higher percentage (77%–79%, about $6,250) and is the recognised form of the "
             "bracelet. The hinged Small keeps a similar share of its $5,300 sticker (about $4,200) and is easier to "
             "take on and off daily."),
            ("Do diamond Love bracelets hold their value?",
             "Less than plain gold on a percentage basis. The four-diamond Classic lists at $13,100 and asks about "
             "$8,300 (63%); the six-diamond Small lists at $8,050 and asks $5,600 (70%). The premium sits in the "
             "stones, and the secondary market discounts it faster than gold weight."),
            ("How much is a Cartier Love Bracelet worth after fees?",
             "At the $6,250 Classic benchmark: direct sale $6,250, Vestiaire (~12%) about $5,500, eBay (~13.25%) "
             "about $5,422, Poshmark (20%) $5,000 and The RealReal (~30%) about $4,375 — before shipping."),
            ("Which Cartier Love sizes sell fastest?",
             "Sizes 17–19 are the most liquid and usually sell first. Size 15 and below are rarer wrists and sit "
             "longer, often needing a price concession. Buy the size you wear rather than speculating on an unusual one."),
        ],
        "auth_checks": [
            "<strong>Hallmark and serial:</strong> crisp Cartier signature, 750 gold hallmark and serial in the expected position.",
            "<strong>Screw mechanism:</strong> every screw turns smoothly and sits flush; seized or cross-threaded screws are a repair cost.",
            "<strong>Certificate match:</strong> the certificate's serial must match the bracelet, and the original screwdriver and box support the top of the range.",
            "<strong>Finish and weight:</strong> no plating loss, casting seam or excessive polishing; gold weight consistent for the size.",
            "<strong>Size stamp:</strong> confirm the stamped size (16, 17, 18 and so on) matches the seller's listing — sizing cannot be adjusted.",
        ],
    },

    # ------------------------------------------------------------------
    # 7. Omega Speedmaster Hesalite vs Sapphire
    # ------------------------------------------------------------------
    "omega-speedmaster-resale-guide": {
        "benchmark": {"label": "Moonwatch Hesalite (cal. 3861)", "resale": 6300, "retail": 7800},
        "category": "watch",
        "faq_heading": "Omega Speedmaster resale: common questions",
        "deep_dive": (
            "<h2>3861 vs. 1861: the generation gap</h2>"
            "<p>Omega's current Moonwatch runs the Co-Axial Master Chronometer calibre 3861 (2021 onwards). In "
            "December 2026 the Hesalite 3861 lists at $7,800 and asks about $6,300 (81%), and the Sapphire Sandwich "
            "lists at $9,000 and asks $7,200 (80%). The discontinued 1861 generation sits lower: the Hesalite at "
            "$4,300 against its last $5,400 list and the Sapphire at $5,000 against $6,400 (78%). The 3861 is the "
            "current, METAS-certified reference; the 1861 is the value buy.</p>"
            "<h2>Hesalite or Sapphire Sandwich?</h2>"
            "<p>Sapphire carries a higher sticker and a higher absolute resale price, but the Hesalite keeps the "
            "collector appeal and its percentage of retail is just as strong. On the wrist the Hesalite is the "
            "historic moonwatch crystal; the Sapphire shows the movement. Either way, an on-bracelet example trades "
            "above the same watch on a strap, and a documented service adds value on an older 1861.</p>"
            "<h2>Condition, service and the full set</h2>"
            "<p>On the $6,300 Hesalite 3861 benchmark, an unworn watch is worth about $6,930, an excellent one $6,615, "
            "a very good one the $6,300 benchmark, a good one $5,544 and a fair one $4,536. A full set — box, cards, "
            "hang tags and pictograms — adds roughly 8% (about $504) and is worth a premium of $300–$500 in the "
            "table. Deep scratches on the Hesalite crystal can be polished out; a damaged bezel or an unserviced "
            "movement cannot.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Caseback engraving:</strong> the 3861 caseback carries the historic \"FIRST WATCH WORN ON "
            "THE MOON\" engraving and the reference (310.30.42.50.01.001 for Hesalite) should match the papers.</li>"
            "<li><strong>Movement:</strong> the calibre 3861 is METAS-certified; a smooth sweep and correct crown "
            "action are table stakes, and a service receipt supports the top of the range.</li>"
            "<li><strong>Crystal and bezel:</strong> the Hesalite dome shows the etched Omega symbol near the centre; "
            "the black tachymeter bezel should be glossy and unscratched on the 3861.</li>"
            "<li><strong>Bracelet and clasp:</strong> the steel bracelet should have clean clasp engraving and "
            "minimal stretch; a strap watch is worth less than one on its bracelet.</li>"
            "</ul>"
            "<h2>What a Moonwatch nets after fees</h2>"
            "<p>At the $6,300 Hesalite benchmark, a direct sale keeps $6,300, Vestiaire's ~12% planning rate leaves "
            "$5,544, eBay's ~13.25% leaves about $5,465, Poshmark's 20% leaves $5,040 and The RealReal's ~30% leaves "
            "$4,410. Buying at 80%–81% of retail and selling at 80%–81% of retail leaves no room for a 30% fee — "
            "which is why so many Speedmaster sellers list direct or on a low-fee marketplace.</p>"
        ),
        "extra_faq": [
            ("What is the Omega Speedmaster Moonwatch resale value in 2026–2027?",
             "The current 3861 Hesalite asks about $6,300 against $7,800 retail (81%) and the Sapphire Sandwich $7,200 "
             "against $9,000 (80%). The discontinued 1861 Hesalite asks $4,300 against its last $5,400 list (80%) and "
             "the 1861 Sapphire $5,000 against $6,400 (78%)."),
            ("Is the Hesalite or Sapphire Sandwich worth more?",
             "The Sapphire Sandwich is worth more in dollars ($7,200 vs. $6,300) because it lists $1,200 higher, but "
             "the Hesalite keeps almost the same share of retail (81% vs. 80%) and carries the historic collector "
             "appeal. Buy the one you want to wear."),
            ("Does the full set add value to an Omega Speedmaster?",
             "Yes — box, cards, hang tags and pictograms add roughly 8% on the 3861 benchmark (about $504) and "
             "support a $300–$500 full-set premium on the 1861 generation. A documented service also adds value on an "
             "older reference."),
            ("How much is a Speedmaster Moonwatch worth after fees?",
             "On the $6,300 3861 Hesalite benchmark: direct sale $6,300, Vestiaire (~12%) about $5,544, eBay (~13.25%) "
             "about $5,465, Poshmark (20%) $5,040 and The RealReal (~30%) about $4,410 — before shipping."),
            ("Is the calibre 3861 Speedmaster a good buy in 2027?",
             "It is the current METAS-certified reference and the most liquid modern Speedmaster, so it is the safer "
             "modern buy. If budget matters, the 1861 Hesalite gives the same look for $4,300 and softer retention; "
             "either should be bought as a watch to wear, not a flip."),
        ],
        "auth_checks": [
            "<strong>Reference and papers:</strong> 310.30.42.50.01.001 matches the 3861 Hesalite; the warranty card should agree with the case.",
            "<strong>Caseback engraving:</strong> crisp \"FIRST WATCH WORN ON THE MOON\" markings and proper reference engraving.",
            "<strong>Crystal and bezel:</strong> Hesalite dome carries an etched Omega symbol; glossy black bezel free of deep scratches.",
            "<strong>Movement and sweep:</strong> cal. 3861 is METAS-certified — check for a smooth sweep, correct crown action and a service receipt if older.",
            "<strong>Bracelet and clasp:</strong> clean clasp engraving, minimal stretch; on-bracelet is worth more than on a strap.",
        ],
    },

    # ------------------------------------------------------------------
    # 8. Van Cleef & Arpels Alhambra
    # ------------------------------------------------------------------
    "van-cleef-alhambra-resale-value": {
        "benchmark": {"label": "Vintage Alhambra 5-motif (mother-of-pearl)", "resale": 5600, "retail": 5350},
        "category": "jewelry",
        "deep_dive": (
            "<h2>The stone and the motif count matter more than the gold</h2>"
            "<p>The Vintage Alhambra is one of the few fine-jewelry lines that trades at or above retail. With box and "
            "certificate, a mother-of-pearl 5-motif bracelet asks about $5,600 against $5,350 new (105%) and an onyx "
            "bracelet $5,400 against $5,100 (106%). Guilloché gold lists higher at $7,250 but asks about $6,900 (95%) "
            "because the used market has not caught up with the sticker. The single-motif pendant keeps 102% (about "
            "$3,200 against $3,150), the 10-motif necklace 97% ($9,900 against $10,200), and a limited Holiday "
            "pendant can far exceed retail ($5,000 against $3,400, 147%).</p>"
            "<h2>Condition, certificate and wear</h2>"
            "<p>On the $5,600 mother-of-pearl 5-motif benchmark, an unworn bracelet is worth about $6,160, an excellent "
            "one $5,880, a very good one the $5,600 benchmark, a good one $4,928 and a fair one $4,032. A full set adds "
            "roughly 8% to $6,048, and the box and certificate are usually worth 5–8 points of retention on their own. "
            "Mother-of-pearl should show an even sheen with no chipping; onyx should be free of scratches; clasps and "
            "motif edges are the wear points.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Hallmarks and serial:</strong> the VCA signature, 750 gold hallmark and a serial number should "
            "be crisp, in the expected place on each motif's edge or clasp.</li>"
            "<li><strong>Motif uniformity:</strong> each clover should match its neighbours in size, inlay and beading "
            "— uneven stones or sloppy beading are a warning sign.</li>"
            "<li><strong>Clasp and chain:</strong> the clasp should close firmly with clean engraving and minimal "
            "stretch in the chain links.</li>"
            "<li><strong>Certificate and box:</strong> the certificate should match the piece and be offered with the "
            "original box — both support the top of the range.</li>"
            "</ul>"
            "<h2>What an Alhambra bracelet nets after fees</h2>"
            "<p>At the $5,600 mother-of-pearl benchmark, a direct sale keeps $5,600, Vestiaire's ~12% planning rate "
            "leaves $4,928, eBay's ~13.25% leaves about $4,858, Poshmark's 20% leaves $4,480 and The RealReal's ~30% "
            "leaves $3,920. Because the piece already resells near retail, a 20%–30% commission turns a break-even "
            "purchase into a loss — price the channel in from the start.</p>"
        ),
        "auth_checks": [
            "<strong>Hallmarks and serial:</strong> VCA signature, 750 hallmark and serial crisp and in the expected position.",
            "<strong>Motif uniformity:</strong> clovers match in size, stone inlay and beading; mother-of-pearl has an even sheen.",
            "<strong>Clasp and chain:</strong> firm closure, clean engraving, minimal stretch in the links.",
            "<strong>Certificate and box:</strong> paperwork must match the piece's serial and be offered with the original box.",
            "<strong>Stone condition:</strong> no chipping, lifting or scratches on onyx; guilloché motifs should retain their radial finish.",
        ],
    },

    # ------------------------------------------------------------------
    # 9. Chanel Boy vs Classic Flap
    # ------------------------------------------------------------------
    "chanel-boy-bag-vs-classic-flap": {
        "benchmark": {"label": "Classic Flap Medium (black caviar)", "resale": 8200, "retail": 11700},
        "category": "bag",
        "faq_heading": "Chanel Boy vs. Classic Flap resale: common questions",
        "deep_dive": (
            "<h2>The 2026 gap: $4,300 between the two bags</h2>"
            "<p>After Chanel's April 2026 increase, a Medium Classic Flap lists at $11,700 while a Medium Boy sits at "
            "$7,400 — the Boy costs about 63% of the Flap. Resale follows that logic: a black caviar Flap in Small "
            "$8,500 (75%), Medium $8,200 (70%) or Jumbo $7,200 (57%) keeps roughly seven dollars in ten of retail, "
            "while the Boy lands nearer half — Small $3,600 (52%), Old Medium $4,100 (55%) and Large $3,400 (44%). "
            "Chanel prices the Flap as a scarcity asset and the Boy as a fashion product, and buyers treat them that "
            "way second-hand.</p>"
            "<h2>Size and hardware within each line</h2>"
            "<p>On the Flap side, Small and Medium have the deepest buyer pool. On the Boy side, the discontinued Old "
            "Medium (about 25 cm) is the size resellers ask for, and the Large trades softest. Hardware finish matters "
            "more on the Boy: ruthenium and aged-gold chains hide wear, while bright gold shows scratches and plating "
            "loss. Caviar and gold hardware remain the configuration both lines price highest; lambskin and seasonal "
            "colours cost 5–12 points of retention.</p>"
            "<h2>Condition grades and authentication</h2>"
            "<p>On the $8,200 Flap Medium benchmark, an unworn bag is worth about $9,020, an excellent one $8,610, a "
            "very good one $8,200, a good one $7,216 and a fair one $5,904. On the $4,100 Boy Old Medium benchmark, "
            "the same grades run about $4,510, $4,305, $4,100, $3,608 and $2,952. Check the microchip plate or older "
            "serial sticker, the turnlock (CC on the Flap, rectangular push-lock on the Boy), the chain and the "
            "quilting. The Boy's soft calfskin scuffs at the base and its chunky chain scratches hardware — the first "
            "discounts a buyer argues for.</p>"
            "<h2>What each bag nets after fees</h2>"
            "<p>On the $8,200 Flap Medium: direct $8,200, Vestiaire ~$7,216, eBay ~$7,114, Poshmark $6,560, The "
            "RealReal ~$5,740. On the $4,100 Boy Old Medium: direct $4,100, Vestiaire ~$3,608, eBay ~$3,557, "
            "Poshmark $3,280 and The RealReal ~$2,870. The gap between the two bags new is $4,300; second-hand it is "
            "about $4,100 before fees — a Boy bought new has already lost most of that difference.</p>"
        ),
        "extra_faq": [
            ("Is the Chanel Classic Flap or Boy Bag worth more in 2026–2027?",
             "The Classic Flap, by a wide margin. A Medium Flap asks about $8,200 against $11,700 retail (70%), while "
             "an Old Medium Boy asks about $4,100 against $7,400 (55%). A Small Flap ($8,500) is worth more than any "
             "standard Boy."),
            ("Does the Chanel Boy Bag hold its value?",
             "About half of retail at best: Small $3,600 (52%), Old Medium $4,100 (55%) and Large $3,400 (44%). The "
             "Boy follows seasonal fashion cycles, while the Flap is treated as a scarcity asset."),
            ("Which Boy Bag size resells best?",
             "The discontinued Old Medium (about 25 cm) is the size resellers ask for at about $4,100. The Large "
             "(28–30 cm) trades softest at about $3,400 against $7,800 retail."),
            ("How much is a Chanel Classic Flap worth after fees?",
             "On the $8,200 Medium benchmark: direct $8,200, Vestiaire (~12%) about $7,216, eBay (~13.25%) about "
             "$7,114, Poshmark (20%) $6,560 and The RealReal (~30%) about $5,740."),
            ("Do caviar and gold hardware still matter on the Chanel Boy?",
             "Black caviar with gold-tone hardware is the configuration both lines price highest, and on the Boy the "
             "hardware finish matters even more: ruthenium and aged-gold chains hide wear, while bright gold shows "
             "scratches and plating loss."),
        ],
        "auth_checks": [
            "<strong>Microchip or serial:</strong> post-2021 bags carry an embedded microchip plate; earlier ones a serial sticker and matching card.",
            "<strong>Lock hardware:</strong> CC turnlock on the Flap, rectangular push-lock on the Boy — crisp, level and cleanly engraved.",
            "<strong>Chain and leather:</strong> even interlaced chain, consistent leather through the links; the Boy's chunkier chain is the first wear point.",
            "<strong>Quilting and corners:</strong> aligned quilting, puffy stitches and clean corners; the Boy's soft calfskin scuffs at the base.",
            "<strong>Size:</strong> measure the bag — Old Medium about 25 cm, Large 28–30 cm — because mislabelled Boy sizes are common.",
        ],
    },

    # ------------------------------------------------------------------
    # 10. Omega Speedmaster Vintage vs Modern
    # ------------------------------------------------------------------
    "omega-speedmaster-resale": {
        "benchmark": {"label": "145.022 (original dial and bezel)", "resale": 5400, "retail": None},
        "category": "watch",
        "faq_heading": "Vintage vs. modern Speedmaster: common questions",
        "deep_dive": (
            "<h2>Vintage 145.022: originality is the whole price</h2>"
            "<p>A calibre 861 145.022 sells at auction for roughly $3,000–$5,900, while dealers ask $7,400–$9,000 for "
            "the same reference — a 40%–60% spread that makes asking prices a poor guide to value. The money is in "
            "originality: an original DON bezel (the \"Dot Over Ninety\" tachymeter), stepped dial and correct "
            "seahorse caseback lift a 145.022 to about $5,400, while a later example wearing service-replacement "
            "parts settles near $3,100. Price a vintage piece from sold comps, never from the highest Chrono24 ask.</p>"
            "<h2>Modern references: buy below retail</h2>"
            "<p>The current 3861 Moonwatch lists at $7,800 on the bracelet with a Hesalite crystal, and clean "
            "pre-owned examples trade around $6,300–$6,700 — roughly 15%–20% below list for a watch that looks and "
            "runs the same. The 1861 generation sits lower still: the 3570.50 (1996–2014) keeps about 93% of its "
            "$4,500 list at $4,200, and the 2014–21 311.30.42.30.01.005 asks $4,300 against its last $5,400 list "
            "(80%). Pre-moon calibre 321 references (105.012, 145.012) sit far above this table.</p>"
            "<h2>Condition tiers and the full set</h2>"
            "<p>On the $5,400 original 145.022 benchmark, an unworn example is worth about $5,940, an excellent one "
            "$5,670, a very good one the $5,400 benchmark, a good one $4,752 and a fair one $3,888. A full set — box, "
            "papers and hang tags — adds roughly 8% ($432). On a vintage watch a service receipt is good news; a "
            "relumed dial or service replacement bezel is not.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Dial and bezel period:</strong> a stepped dial, applied logo and a DON bezel should be "
            "period-correct for a 145.022; service replacements should be priced in.</li>"
            "<li><strong>Movement and calibre:</strong> a calibre 861 should be stamped and consistent with the "
            "caseback reference; pre-moon 321 watches command separate prices.</li>"
            "<li><strong>Caseback:</strong> the seahorse medallion and reference engraving should be crisp, not "
            "over-polished; case polishing can erase the original lines.</li>"
            "<li><strong>Hands, crown and pushers:</strong> matching lume, correct crown and unslotted pushers are "
            "part of originality and value.</li>"
            "</ul>"
            "<h2>What a Speedmaster nets after fees</h2>"
            "<p>At the $5,400 original 145.022 benchmark, a direct sale keeps $5,400, Vestiaire's ~12% planning rate "
            "leaves $4,752, eBay's ~13.25% leaves about $4,684, Poshmark's 20% leaves $4,320 and The RealReal's ~30% "
            "leaves $3,780. On the $6,300 3861 Hesalite the same channels leave $5,544, $5,465, $5,040 and $4,410 — "
            "on a vintage watch, a specialist auction house's commission and audience can be worth the fee.</p>"
        ),
        "extra_faq": [
            ("What is a vintage Omega Speedmaster 145.022 worth?",
             "About $5,400 with an original dial, hands and DON bezel, or about $3,100 with service-replacement parts. "
             "Auction results for a calibre 861 145.022 run roughly $3,000–$5,900, while dealers ask $7,400–$9,000 "
             "for the same reference."),
            ("Why are dealer prices so much higher than auction results for a vintage Speedmaster?",
             "Dealer asks carry retail margin, restoration work and inventory cost. Realized auction results run 40%–"
             "60% below dealer asks for the same 145.022, so price a vintage piece from sold comps rather than from "
             "the highest listing."),
            ("What is the modern Omega Speedmaster resale value?",
             "A 2021+ calibre 3861 Hesalite asks about $6,300–$6,700 against $7,800 retail (roughly 15%–20% below "
             "list); the 3861 Sapphire Sandwich $7,200 against $9,000 (80%). The 1861 Hesalite asks about $4,300 "
             "against its last $5,400 list."),
            ("How much is an Omega Speedmaster worth after fees?",
             "On the $5,400 145.022 benchmark: direct $5,400, Vestiaire (~12%) about $4,752, eBay (~13.25%) about "
             "$4,684, Poshmark (20%) $4,320, The RealReal (~30%) about $3,780. On the $6,300 3861 Hesalite: $6,300, "
             "$5,544, $5,465, $5,040 and $4,410."),
            ("What adds the most value to a vintage Speedmaster?",
             "Originality. An original DON bezel, stepped dial, matching hands and a correct seahorse caseback lift a "
             "145.022; a service-swapped bezel or relumed dial costs more than the age gains. A documented service "
             "receipt supports value on an otherwise original watch."),
        ],
        "auth_checks": [
            "<strong>Dial and hands:</strong> period-correct stepped dial, applied logo and matching lume; relumed dials lose value.",
            "<strong>Bezel:</strong> original DON (Dot Over Ninety) tachymeter bezel on a 145.022 adds value; service bezels do not.",
            "<strong>Caseback:</strong> crisp seahorse medallion and reference engraving — over-polishing erases value.",
            "<strong>Movement:</strong> calibre 861 stamped and consistent with the reference; pre-moon cal. 321 references are a separate market.",
            "<strong>Crown and pushers:</strong> correct crown and unslotted pushers; service replacement parts should be priced in.",
        ],
    },

    # ------------------------------------------------------------------
    # 11. Bottega Veneta Jodie
    # ------------------------------------------------------------------
    "bottega-veneta-jodie-resale": {
        "benchmark": {"label": "Mini Jodie (black Intrecciato)", "resale": 1800, "retail": 3100},
        "category": "bag",
        "deep_dive": (
            "<h2>The 2024 rename still trips up listings</h2>"
            "<p>Bottega renamed the Jodie line in 2024: the Teen became the Small (36 cm) and the old Small became "
            "simply the Jodie (40 cm), alongside the 26 cm Mini. Always confirm the width on the receipt before you "
            "compare prices — a Mini at $1,800, a Small at $2,400 and a 40 cm Jodie at $2,600 are three different "
            "markets. The Mini keeps the best share of retail (58% of $3,100) because it is the size buyers photograph "
            "and wear daily; a seasonal Mini drops to about $1,600 (48% of $3,300).</p>"
            "<h2>Weave condition is the grade</h2>"
            "<p>Intrecciato leather shows wear by flattening and stretching at the handle, lightening at the corners "
            "and darkening at the edges. On the $1,800 Mini Jodie benchmark, an unworn bag is worth about $1,980, an "
            "excellent one $1,890, a very good one the $1,800 benchmark, a good one $1,584 and a fair one $1,296. A "
            "full set adds about 8% ($144). The Padded Cassette is the value trap at $1,900 against $5,100 (37%): the "
            "padded weave peaked in 2021 and has slid since, so buy it used, not new.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Interior label:</strong> the heat-stamped \"Bottega Veneta Made in Italy\" label and the "
            "small authenticity tag with its serial number should be present and legible.</li>"
            "<li><strong>Intrecciato weave:</strong> strips should be even in width, taut and continuous around the "
            "handle knot; a loose or glued weave is a warning sign.</li>"
            "<li><strong>Zipper and hardware:</strong> zipper pulls and rings should be cleanly finished and engraved, "
            "with no plating flaking.</li>"
            "<li><strong>Knot handle:</strong> the signature knot should be tight, symmetrical and free of cracking "
            "or splitting.</li>"
            "</ul>"
            "<h2>What a Mini Jodie nets after fees</h2>"
            "<p>At the $1,800 benchmark, a direct sale keeps $1,800, Vestiaire's ~12% planning rate leaves $1,584, "
            "eBay's ~13.25% leaves about $1,562, Poshmark's 20% leaves $1,440 and The RealReal's ~30% leaves $1,260. "
            "With the bag already retaining only 58% of retail, the fee can be the difference between a small gain and "
            "a loss — buy pre-owned below the benchmark and price the channel in.</p>"
        ),
        "auth_checks": [
            "<strong>Interior label and serial:</strong> heat-stamped \"Bottega Veneta Made in Italy\" label plus authenticity tag with serial.",
            "<strong>Intrecciato weave:</strong> even strip width, taut and continuous around the handle knot.",
            "<strong>Knot handle:</strong> tight, symmetrical and free of cracking or splitting.",
            "<strong>Zipper and hardware:</strong> clean finish and engraving, no plating flake.",
            "<strong>Measure the width:</strong> 26 cm Mini, 36 cm Small (formerly Teen), 40 cm Jodie (formerly Small).",
        ],
    },

    # ------------------------------------------------------------------
    # 12. Tiffany HardWear vs Cartier Juste un Clou
    # ------------------------------------------------------------------
    "tiffany-hardwear-vs-cartier-juste-un-clou": {
        "benchmark": {"label": "Cartier Juste un Clou Small (18k yellow gold)", "resale": 3200, "retail": 4180},
        "category": "jewelry",
        "deep_dive": (
            "<h2>Gold weight, design premium and the 55% vs. 77% gap</h2>"
            "<p>These bracelets compete for the same wrist and behave very differently once they leave the boutique. "
            "Cartier prices the Juste un Clou close to its gold weight and it is a recognised icon, so the Small in "
            "18k yellow gold asks about $3,200 against $4,180 (77%) and the Classic in white gold $6,400 against "
            "$9,300 (69%). Tiffany HardWear carries a larger design premium: the Micro asks $2,600 against $4,800 "
            "(54%), the Small Link $4,300 against $7,500 (57%), the Medium $5,600 against $9,900 (57%) and the Large "
            "$8,900 against $16,200 (55%). Diamond-set versions of either widen the discount.</p>"
            "<h2>Closure systems, sizing and wear</h2>"
            "<p>The Juste un Clou is sold with two closure systems, and a bracelet sized for one cannot be adjusted to "
            "the other — check which closure the seller has before comparing prices. Sizes 16–18 move fastest. "
            "HardWear links are sized by length, and the most common women's lengths sell first. Scratches and "
            "stretching are the visible wear on both; a bent nail tip or a loose clasp is a repair cost.</p>"
            "<h2>Condition tiers on the Juste un Clou Small benchmark</h2>"
            "<p>Against $3,200, an unworn bracelet is worth about $3,520, an excellent one $3,360, a very good one "
            "$3,200, a good one $2,816 and a fair one $2,304. A full set with box and certificate adds roughly 8% "
            "($256).</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Hallmarks and serial:</strong> the Cartier signature, 750 hallmark and serial (or the "
            "Tiffany &amp; Co. stamp and 750 mark) should be crisp and in the expected place.</li>"
            "<li><strong>Closure:</strong> the nail-head closure or Cartier's hinged clasp should operate smoothly "
            "and sit flush; the two Cartier closure systems are not interchangeable.</li>"
            "<li><strong>Certificate and box:</strong> the certificate should match the serial number on the piece, "
            "and the original box supports the top of the range.</li>"
            "<li><strong>Finish:</strong> no plating loss, casting seams or deep dents; gold weight should feel "
            "consistent for the size.</li>"
            "</ul>"
            "<h2>What each bracelet nets after fees</h2>"
            "<p>On the $3,200 Juste un Clou Small: direct $3,200, Vestiaire ~$2,816, eBay ~$2,776, Poshmark $2,560, "
            "The RealReal ~$2,240. On the $4,300 HardWear Small Link: direct $4,300, Vestiaire ~$3,784, eBay "
            "~$3,730, Poshmark $3,440, The RealReal ~$3,010. A 30% fee turns the HardWear's 57% of retail into "
            "roughly 40% in your pocket — the clearest argument for a low-fee sale.</p>"
        ),
        "auth_checks": [
            "<strong>Hallmarks and serial:</strong> Cartier signature, 750 hallmark and serial, or Tiffany &amp; Co. stamp and 750 mark, crisp and correctly placed.",
            "<strong>Closure system:</strong> nail-head closure or Cartier's hinged clasp operates smoothly; Cartier's two closure systems are not interchangeable.",
            "<strong>Certificate match:</strong> certificate serial agrees with the piece and original box is present.",
            "<strong>Finish:</strong> no plating loss, casting seams or deep dents; consistent gold weight for the size.",
            "<strong>Size:</strong> confirm the stamped Cartier size (16–18 liquid) or HardWear length matches the listing.",
        ],
    },

    # ------------------------------------------------------------------
    # 13. Prada Re-Edition
    # ------------------------------------------------------------------
    "prada-re-edition-nylon-resale": {
        "benchmark": {"label": "Re-Edition 2000 (Re-Nylon)", "resale": 950, "retail": 1320},
        "category": "bag",
        "faq_heading": "Prada Re-Edition resale: common questions",
        "deep_dive": (
            "<h2>The accessories are the value</h2>"
            "<p>The Re-Edition 2005 lists at $2,350 and the Re-Edition 2000 at $1,320, and the difference is almost "
            "entirely the three removable parts on the 2005: the chain handle, the 85 cm adjustable strap and the zip "
            "pouch. Those parts account for roughly $960 of the 2005's price. That is why a complete 2005 asks about "
            "$1,390 (59%) against $1,200 (51%) for the standard listing — and why a 2005 missing the pouch or strap "
            "falls to about $850 (36%) rather than a little below. The Re-Edition 2000 holds a better share (72%, "
            "$950) because it has less to lose; a seasonal colour drops to about $800 (61%).</p>"
            "<h2>Nylon vs. Saffiano and colour</h2>"
            "<p>Re-Nylon is the volume version and the easiest to resell. Saffiano leather costs $600 more new "
            "($2,950) but asks the same share — about $1,500 (51%) — so it does not recover the premium. Black and "
            "desert beige clear fastest; bright seasonal colours sit longer and need a concession.</p>"
            "<h2>Wear points and condition tiers</h2>"
            "<p>Nylon corner rub, the zip pull and the enamel triangle are the wear points. On the $1,200 2005 "
            "benchmark, an unworn bag is worth about $1,320, an excellent one $1,260, a very good one $1,200, a good "
            "one $1,056 and a fair one $864. On the $950 2000 benchmark the same grades run about $1,045, $998, $950, "
            "$836 and $684. A full set adds about 8%.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Enamel triangle logo:</strong> the lettering on the triangle should be crisp, evenly spaced "
            "and properly centred.</li>"
            "<li><strong>Interior plate and zippers:</strong> the interior \"PRADA\" plate and the zipper engraving "
            "should be clean and consistent; the series is heavily counterfeited, so buy from an authenticating "
            "reseller.</li>"
            "<li><strong>Hardware and straps:</strong> clips, chain and strap stitching should be tidy, with no "
            "plating loss on the hardware.</li>"
            "<li><strong>Completeness:</strong> chain, strap, pouch and key ring are part of the design — check what "
            "is actually included before pricing a 2005.</li>"
            "</ul>"
            "<h2>What a Re-Edition nets after fees</h2>"
            "<p>On the $1,200 2005 benchmark: direct $1,200, Vestiaire ~$1,056, eBay ~$1,041, Poshmark $960, The "
            "RealReal ~$840. On the $950 2000: direct $950, Vestiaire ~$836, eBay ~$824, Poshmark $760, The RealReal "
            "~$665. On a sub-$1,000 bag the flat per-order fees and shipping eat a bigger share, so bundle the "
            "accessories and photograph them — it is the cheapest way to protect the price.</p>"
        ),
        "extra_faq": [
            ("What is the Prada Re-Edition 2000 resale value?",
             "About $950 in Re-Nylon against $1,320 retail (72%), or about $800 for a seasonal colour (61%). It is "
             "the simpler bag of the two and keeps a better share of retail because there are fewer accessories to "
             "lose."),
            ("What is the Prada Re-Edition 2005 resale value?",
             "About $1,200 against $2,350 retail (51%), rising to about $1,390 (59%) when the chain, strap, pouch and "
             "key ring are all present, and falling to about $850 (36%) if the pouch or strap is missing."),
            ("Why does a missing strap or pouch cut the Re-Edition 2005's value so much?",
             "Because those parts are the design. The chain handle, adjustable strap and pouch account for roughly "
             "$960 of the bag's $2,350 price, so an incomplete 2005 loses about a third of its value rather than a "
             "few percent."),
            ("Is the Saffiano leather Re-Edition worth more second-hand?",
             "No. Saffiano lists at $2,950 against $2,350 for Re-Nylon but asks about $1,500 (51%) — the same "
             "percentage, so it does not recover the extra $600 at resale. Re-Nylon is the volume version."),
            ("How much is a Prada Re-Edition worth after fees?",
             "On the $1,200 2005 benchmark: direct $1,200, Vestiaire (~12%) about $1,056, eBay (~13.25%) about "
             "$1,041, Poshmark (20%) $960 and The RealReal (~30%) about $840."),
        ],
        "auth_checks": [
            "<strong>Enamel triangle:</strong> crisp, evenly spaced lettering properly centred on the triangle.",
            "<strong>Interior plate and zippers:</strong> clean \"PRADA\" plate and consistent zipper engraving.",
            "<strong>Hardware and straps:</strong> tidy clips, chain and strap stitching, no plating loss.",
            "<strong>Completeness:</strong> chain, strap, pouch and key ring on a 2005 — value depends on them.",
            "<strong>Buy the seller:</strong> the series is heavily counterfeited; buy from an authenticating reseller and compare the bag with sold comps.",
        ],
    },

    # ------------------------------------------------------------------
    # 14. Patek Philippe Aquanaut vs Nautilus
    # ------------------------------------------------------------------
    "patek-philippe-aquanaut-nautilus-resale": {
        "benchmark": {"label": "Aquanaut 5167A (steel)", "resale": 72400, "retail": 27257},
        "category": "watch",
        "faq_heading": "Patek Philippe Aquanaut & Nautilus resale: common questions",
        "deep_dive": (
            "<h2>The allocation premium in 2026–2027</h2>"
            "<p>Almost nothing in Patek Philippe's sports families trades below retail. In December 2026 the steel "
            "Aquanaut 5167A listed at $27,257 and traded near $72,400 — about 2.7 times list — and the discontinued "
            "steel Nautilus 5711/1A, last priced at $34,890, sat near $117,300, over three times its final retail. "
            "The rose-gold Aquanaut 5167R sits near $99,300 and the white-gold Nautilus 5811/1G at about $168,900 "
            "against $82,021 list (206%). The premium is structural: both lines are allocation-gated at authorised "
            "dealers, so very few pieces reach the open market.</p>"
            "<h2>Steel vs. precious metal</h2>"
            "<p>Steel carries the widest multiples over list — the Nautilus 5711/1A at 336% and the Aquanaut 5167A at "
            "266% — because retail for steel is low relative to demand. Precious-metal versions trade above list by a "
            "smaller percentage (the 5811/1G at 206%) because retail already includes the gold. The 5712/1A with moon "
            "phase and date asks about $116,500 (225%) and the 5990/1A travel-time chronograph near $119,900.</p>"
            "<h2>Provenance, condition and polishing</h2>"
            "<p>On the $72,400 Aquanaut 5167A benchmark, an unworn example is worth about $79,640, an excellent one "
            "$76,020, a very good one $72,400, a good one $63,712 and a fair one $52,128. A full set adds roughly 8% "
            "to $78,192. These figures are built largely from dealer asking prices rather than completed sales and "
            "move daily. Polishing is the enemy of value here: a refinished case loses its original bevels and can "
            "cost more than a light scratch. Auction results reward complete, documented examples.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Certificate of origin:</strong> it should carry the reference and serial and match the "
            "caseback engraving; the setting pin and full box support a materially higher figure.</li>"
            "<li><strong>Movement and finishing:</strong> the automatic movement, Geneva hallmarks and rotor "
            "finishing should be inspected by a watchmaker on a purchase at this level.</li>"
            "<li><strong>Case and bracelet:</strong> the 5711's integrated bracelet and the 5167's composite strap "
            "should show original finish; check for polishing, stretched links or aftermarket parts.</li>"
            "<li><strong>Dial and hands:</strong> printing, lume and hand alignment should be perfect — reprints and "
            "swapped parts are the classic traps on high-value steel Pateks.</li>"
            "</ul>"
            "<h2>What an Aquanaut nets after fees</h2>"
            "<p>At the $72,400 benchmark, a direct sale keeps $72,400, Vestiaire's ~12% planning rate leaves $63,712, "
            "eBay's ~13.25% leaves about $62,807, Poshmark's 20% leaves $57,920 and The RealReal's ~30% leaves "
            "$50,680. At this level a specialist auction house or private broker is often worth the commission for "
            "the buyer pool and provenance — and a bank transfer or escrow beats a marketplace payout.</p>"
        ),
        "extra_faq": [
            ("What is the Patek Philippe Aquanaut 5167A resale value in 2026–2027?",
             "About $72,400 against $27,257 retail — roughly 266% of list. The rose-gold 5167R trades near $99,300. "
             "These are December 2026 estimates built largely from dealer asking prices and they move daily."),
            ("What is the Patek Philippe Nautilus 5711/1A worth?",
             "About $117,300 for the discontinued steel 5711/1A, over three times its final $34,890 list (336%). The "
             "white-gold 5811/1G asks about $168,900 against $82,021 (206%) and the 5712/1A about $116,500 (225%)."),
            ("Which Patek sports model holds its value best?",
             "On a multiple of retail, the steel Nautilus 5711/1A (336%) leads the steel Aquanaut 5167A (266%). "
             "Precious-metal references trade above list by a smaller percentage because retail already includes the "
             "metal."),
            ("How much does the box and certificate add to a Patek Philippe?",
             "More than on almost any other watch. Certificate of origin, setting pin, full box and provenance support "
             "a materially higher figure, and a full set adds about 8% on the $72,400 Aquanaut benchmark — about "
             "$5,792."),
            ("How much is an Aquanaut worth after fees?",
             "At the $72,400 benchmark: direct $72,400, Vestiaire (~12%) about $63,712, eBay (~13.25%) about $62,807, "
             "Poshmark (20%) $57,920 and The RealReal (~30%) about $50,680 — before shipping and authentication."),
        ],
        "auth_checks": [
            "<strong>Certificate of origin:</strong> reference and serial match the caseback engraving; setting pin and full box present.",
            "<strong>Movement inspection:</strong> Geneva hallmarks, rotor finishing and calibre correct for the reference — use a watchmaker.",
            "<strong>Case and bracelet:</strong> original finish and bevels; no over-polishing, stretched links or aftermarket parts.",
            "<strong>Dial and hands:</strong> perfect printing, lume and alignment; reprints and swapped parts are common traps.",
            "<strong>Provenance:</strong> auction history, service papers and original invoice support value at this price level.",
        ],
    },

    # ------------------------------------------------------------------
    # 15. Lady Dior sizes
    # ------------------------------------------------------------------
    "dior-lady-dior-sizes-resale": {
        "benchmark": {"label": "Lady Dior Mini (cannage lambskin)", "resale": 3700, "retail": 5500},
        "category": "bag",
        "faq_heading": "Lady Dior resale: common questions",
        "deep_dive": (
            "<h2>The inverted size ladder</h2>"
            "<p>Among Lady Dior sizes, the Mini and the Small (My ABCDior) keep the highest share of retail — about "
            "two-thirds of today's $5,500 and $6,200 stickers — while the classic Medium clears near 40% of its "
            "$6,700 list unless it is pristine and complete. In numbers: Mini $3,700 (67%), Small $4,000 (65%), "
            "Medium $2,700 (40%), and a Medium without its shoulder strap $2,200 (33%). A neutral Mini in blush or "
            "ivory asks about $3,900 (71%). The smallest, cheapest bags keep the largest share.</p>"
            "<h2>Retail history vs. resale</h2>"
            "<p>Dior has raised the Medium steadily — from $4,900 in September 2020 to $6,500 in early 2025 and "
            "$6,700 in December 2026 — while the used market for it has barely moved. That is why the size ladder "
            "inverts: price increases have outrun demand for the larger bag, while the Mini and Small hold their "
            "ground. If you are buying new to resell, the Mini is the safer shape; if you want a Medium for yourself, "
            "buy it pre-owned.</p>"
            "<h2>Strap, charm and leather finish</h2>"
            "<p>The detachable shoulder strap and D-I-O-R charm are part of the value — a Medium without its strap "
            "loses around 12 points. Neutral cannage lambskin holds best; patent and heavily textured finishes soften "
            "faster, and light colours show wear that buyers price against. On the $3,700 Mini benchmark, an unworn "
            "bag is worth about $4,070, an excellent one $3,885, a very good one $3,700, a good one $3,256 and a fair "
            "one $2,664; a full set adds about 8% ($296).</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Interior stamp and date code:</strong> the \"Christian Dior Paris Made in Italy\" stamp and "
            "date code should be crisp and consistent with the bag's era.</li>"
            "<li><strong>Cannage quilting:</strong> the diamond quilting should be even and aligned across the body; "
            "lambskin should be soft and clean at the corners.</li>"
            "<li><strong>Hardware and charm:</strong> the D.I.O.R. letter charms, rings and strap clasps should have "
            "clean engraving and consistent plating.</li>"
            "<li><strong>Completeness:</strong> strap, charm, dust bag and authenticity card are part of the value — "
            "price a missing strap into any offer.</li>"
            "</ul>"
            "<h2>What a Lady Dior nets after fees</h2>"
            "<p>At the $3,700 Mini benchmark, a direct sale keeps $3,700, Vestiaire's ~12% planning rate leaves "
            "$3,256, eBay's ~13.25% leaves about $3,210, Poshmark's 20% leaves $2,960 and The RealReal's ~30% leaves "
            "$2,590. On the $2,700 Medium: direct $2,700, Vestiaire ~$2,376, eBay ~$2,342, Poshmark $2,160, The "
            "RealReal ~$1,890. The Medium's 40% retention is thin enough that a 30% fee can turn a sale into a loss.</p>"
        ),
        "extra_faq": [
            ("What is the Lady Dior resale value by size in 2026–2027?",
             "Mini about $3,700 against $5,500 (67%), Small (My ABCDior) $4,000 against $6,200 (65%), and Medium "
             "$2,700 against $6,700 (40%). With strap, charm, dust bag and authenticity card."),
            ("Which Lady Dior size holds its value best?",
             "The Mini and Small keep about two-thirds of retail, while the Medium clears near 40%. Smaller sizes are "
             "where the demand is, even though they cost less new."),
            ("Why does the Lady Dior Medium resell so poorly?",
             "Dior has raised the Medium steadily from $4,900 in September 2020 to $6,700 in December 2026 while the "
             "used market barely moved, so its retention percentage has fallen even as prices went up."),
            ("Does the strap add value to a Lady Dior?",
             "Yes. The detachable shoulder strap and D-I-O-R charm are part of the value, and a Medium without its "
             "strap loses around 12 points — about $500 — against a complete example."),
            ("How much is a Lady Dior worth after fees?",
             "On the $3,700 Mini benchmark: direct $3,700, Vestiaire (~12%) about $3,256, eBay (~13.25%) about $3,210, "
             "Poshmark (20%) $2,960 and The RealReal (~30%) about $2,590."),
        ],
        "auth_checks": [
            "<strong>Interior stamp and date code:</strong> crisp \"Christian Dior Paris Made in Italy\" stamp and a date code consistent with the era.",
            "<strong>Cannage quilting:</strong> even, aligned diamond quilting; lambskin clean at corners and handles.",
            "<strong>Hardware and charm:</strong> D.I.O.R. letter charms and clasps cleanly engraved with consistent plating.",
            "<strong>Completeness:</strong> strap, charm, dust bag and authenticity card — a missing strap costs around 12 points.",
            "<strong>Leather finish:</strong> neutral lambskin holds best; patent and textured finishes soften faster.",
        ],
    },

    # ------------------------------------------------------------------
    # 16. Goyard Saint Louis
    # ------------------------------------------------------------------
    "goyard-saint-louis-resale": {
        "benchmark": {"label": "Saint Louis PM (classic black/tan)", "resale": 2295, "retail": 1890},
        "category": "bag",
        "faq_heading": "Goyard Saint Louis resale: common questions",
        "extra_faq": [
            ("What is the Goyard Saint Louis PM resale value in 2026–2027?",
             "About $2,295 — the median completed US sale across 1,918 transactions in the year to 6 December 2026, "
             "121% of its $1,890 boutique price. The GM sold for a median $2,595 across 1,187 sales, 125% of $2,080."),
            ("Why does a Goyard Saint Louis sell for more used than new?",
             "Supply. Goyard keeps a short list of US counters, sells only personalised pieces through its site and lets "
             "colours sell out for seasons, so the used median beats the boutique price by $400 to $500."),
            ("Which Goyard Saint Louis colour resells best?",
             "Black is the deepest market at about $2,360 for a PM; green runs about $2,600 (138%) and a scarce run "
             "such as powder pink has cleared near $4,095 (161%). White is the weakest at about $1,795 (95%) because "
             "pale canvas shows soiling and denim rub."),
            ("Does the pouch add value to a Goyard Saint Louis?",
             "Yes — sold with its removable pouch, dust bag and receipt, a Saint Louis adds roughly 10%–15% at any "
             "grade. A bare bag is priced down, and painted initials narrow the buyer pool."),
            ("How much is a Goyard Saint Louis PM worth after fees?",
             "On the $2,295 benchmark: direct $2,295, Vestiaire (~12%) about $2,020, eBay (~13.25%) about $1,991, "
             "Poshmark (20%) $1,836 and The RealReal (~30%) about $1,606 — before shipping."),
        ],
        "deep_dive": (
            "<h2>What the completed-sale medians say</h2>"
            "<p>The Saint Louis is the one Goyard that reliably sells for more used than new. In US boutiques the PM "
            "is $1,890 and the GM $2,080, yet the PM's median completed sale in the year to 6 December 2026 was $2,295 "
            "across 1,918 US transactions (121% of retail) and the GM's $2,595 across 1,187 sales (125%). Live asking "
            "prices run higher still — a median of $2,700 for the PM — so price against completed sales, not against "
            "what a consignment site is asking. The gap is supply: Goyard keeps a short list of US counters and lets "
            "colours sell out for seasons.</p>"
            "<h2>Colour and condition decide the rest</h2>"
            "<p>Colour moves the number more than size. Black is the deepest market at about $2,360 for a PM; white is "
            "the weakest at about $1,795 (95%) because pale canvas shows denim rub and soiling; green runs about "
            "$2,600 (138%) and a scarce run such as powder pink has cleared near $4,095 (161%). On the $2,295 PM "
            "benchmark, an unworn bag is worth about $2,524, an excellent one $2,410, a very good one $2,295, a good "
            "one $2,020 and a fair one $1,652. The removable pouch, dust bag and receipt add roughly 10%–15%; initials "
            "narrow the buyer pool.</p>"
            "<h2>Authentication checkpoints</h2>"
            "<ul>"
            "<li><strong>Goyardine canvas:</strong> the hand-painted chevron pattern should be crisp and consistent "
            "in scale, with the \"GOYARD\" stamp cleanly placed.</li>"
            "<li><strong>Branding and labels:</strong> the \"Made in France\" label inside the pouch and the stamped "
            "handles should be clear and correctly placed.</li>"
            "<li><strong>Corners and handles:</strong> there is no leather on the corners, so the canvas corners and "
            "handle edges wear first — check them against the grade you are paying for.</li>"
            "<li><strong>Pouch and receipt:</strong> the removable pouch should match the bag's colour and era; "
            "receipt and dust bag support the top of the range, and personalisation is a deduction for most buyers.</li>"
            "</ul>"
            "<h2>What a Saint Louis PM nets after fees</h2>"
            "<p>At the $2,295 benchmark, a direct sale keeps $2,295, Vestiaire's ~12% planning rate leaves $2,020, "
            "eBay's ~13.25% leaves about $1,991, Poshmark's 20% leaves $1,836 and The RealReal's ~30% leaves $1,606. "
            "If a boutique has your colour at $1,890, buying there is about $400 below the used median — a rare case "
            "where new beats used.</p>"
        ),
        "auth_checks": [
            "<strong>Goyardine canvas:</strong> crisp, consistent chevron pattern with cleanly placed \"GOYARD\" stamp.",
            "<strong>Labels and handles:</strong> clear \"Made in France\" label inside the pouch and correctly stamped handles.",
            "<strong>Corners and handle edges:</strong> no leather on the corners, so canvas rub and handle-edge wear are the first faults.",
            "<strong>Pouch and receipt:</strong> removable pouch matches the colour and era; receipt and dust bag support the top of the range.",
            "<strong>Personalisation:</strong> painted initials narrow the buyer pool — price them as a deduction, not a bonus.",
        ],
    },

    # ------------------------------------------------------------------
    # 17. 2027 Runway & Haute Couture Trends
    # ------------------------------------------------------------------
    "looking-ahead-haute-couture-runway-trends": {
        "benchmark": {"label": "Kelly 25 Sellier (oxblood Epsom)", "resale": 23000, "retail": 13700},
        "category": "bag",
        "faq_heading": "2027 runway trends & resale: common questions",
        "deep_dive": (
            "<h2>How colour premiums actually pay out</h2>"
            "<p>Runway colour moves into resale faster than any other signal, and the 2027 palette is warm and "
            "wearable: burgundy and oxblood, butter yellow, slate grey and metallic silver. Colour raises asking "
            "prices for about two seasons, then settles back toward the neutral benchmark — buy the colour early and "
            "sell into the peak. The table shows the ceiling: an oxblood Kelly 25 Sellier at $23,000 (168% of "
            "$13,700) is not really a colour premium, it is the size premium in a desirable shade; a butter-yellow "
            "Classic Flap Small at $8,500 (75% of $11,300) or a slate-grey Lady Dior Small at $4,000 (65% of $6,200) "
            "tracks the neutral benchmark rather than beating it. Metallic silver is the exception that pays in a mini "
            "size: a metallic Mini Rectangular asks about $5,700 (102% of $5,600) because it reads as an evening "
            "piece.</p>"
            "<h2>Where the 2027 texture risk sits</h2>"
            "<p>Bouclé and shearling are the retention trap: they photograph beautifully and show wear immediately at "
            "the handle, cuff and base, so a textured bag resells well below a smooth-leather one of the same model — "
            "the table assumes a Chanel 19 flap in shearling or bouclé at $4,200 against $7,200 (58%). Brushed suede "
            "is the middle case: strong demand, unforgiving condition, with a Cassette at about $1,500 (50% of "
            "$3,000). Sculptural, rounded shapes — the slouchy hobo, the soft knot handle — are the durable trend, "
            "which keeps the Jodie family in demand.</p>"
            "<h2>Condition and authentication checks on trend pieces</h2>"
            "<p>On the $23,000 Kelly 25 benchmark, an unworn bag is worth about $25,300, an excellent one $24,150, a "
            "very good one $23,000, a good one $20,240 and a fair one $16,560; a full set adds about 8% to $24,840. "
            "Check the blind date stamp (2025 K, 2026 G), stitching, edge paint and clasps, and treat any "
            "\"trend\" piece as a bag to authenticate independently. A metallic finish can flake at the corners and a "
            "suede bag can be re-napped — both are permanent deductions.</p>"
            "<h2>Putting the trend table to work after fees</h2>"
            "<p>On the $23,000 Kelly, a direct sale keeps $23,000, Vestiaire's ~12% planning rate leaves $20,240, "
            "eBay's ~13.25% leaves about $19,952, Poshmark's 20% leaves $18,400 and The RealReal's ~30% leaves "
            "$16,100. On a seasonal colour that premium has to cover a 20%–30% fee before it is worth chasing. The "
            "rule for 2027: buy colour early and texture late.</p>"
        ),
        "extra_faq": [
            ("Which colours will lift luxury resale in 2027?",
             "Burgundy and oxblood, butter yellow, slate grey and metallic silver. Warm, wearable colours raise asking "
             "prices for about two seasons while buyers can wear them with what they own; metallic silver pays mainly "
             "in mini sizes."),
            ("What are the biggest texture risks for 2027 resale?",
             "Bouclé and shearling are the retention trap — they photograph well but show wear at the handle, cuff "
             "and base, so a shearling Chanel 19 asks about $4,200 against $7,200 (58%). Brushed suede is the middle "
             "case at about 50%."),
            ("Which 2027 silhouette keeps its value?",
             "Sculptural, rounded shapes — the slouchy hobo and soft knot handle — are the durable trend, keeping the "
             "Bottega Veneta Jodie family in demand at about $2,600 for the 40 cm against $5,100 retail (51%)."),
            ("Is a burgundy or oxblood Hermès Kelly worth a premium?",
             "The Kelly 25 Sellier asks about $23,000 against $13,700 (168%) — mostly the size premium in a "
             "desirable shade. Colour premiums fade within about two seasons, so buy the colour you will carry, not "
             "to speculate."),
            ("Do runway trends change what I can get after fees?",
             "Yes — on the $23,000 Kelly 25, direct sale $23,000, Vestiaire (~12%) about $20,240, eBay (~13.25%) "
             "about $19,952, Poshmark (20%) $18,400 and The RealReal (~30%) about $16,100. A trend premium has to "
             "cover the fee before it is worth chasing."),
        ],
        "auth_checks": [
            "<strong>Trend-piece hardware:</strong> metallic finishes, clasps and chains — check for flaking, plating loss and tarnish.",
            "<strong>Texture wear:</strong> bouclé pile, shearling density and suede nap at the handle, cuff and base.",
            "<strong>Interior stamp and date code:</strong> for any branded bag, confirm the stamp, serial or chip and date code era.",
            "<strong>Colour accuracy:</strong> compare the colour under neutral light; dyed or retouched bags lose value fast.",
            "<strong>Condition grade:</strong> price the piece as good or fair if any of the above is visible — trend pieces are graded strictly.",
        ],
    },

    # ------------------------------------------------------------------
    # 18. 2027 New York vs. Paris Street Style
    # ------------------------------------------------------------------
    "looking-ahead-new-york-paris-street-style": {
        "benchmark": {"label": "East-west clutch (caramel or black leather)", "resale": 1750, "retail": 2700},
        "category": "bag",
        "faq_heading": "2027 street style resale: common questions",
        "deep_dive": (
            "<h2>Two city rhythms: speed vs. staying power</h2>"
            "<p>In 2027 New York street style is carrying two ideas at once. Downtown, around SoHo, the east-west "
            "clutch — elongated, carried in the hand, usually caramel or black — has replaced the mini shoulder bag at "
            "about $1,750 against $2,700 (65%), and it is paired with a vintage Rolex on a slim bracelet (a 36 mm "
            "Datejust or two-tone Oyster at about $6,400) or an oversized suede tote at $2,000 against $3,400 (59%). "
            "Those pieces move fast on social and their asking prices peak within a season, so buy to sell quickly.</p>"
            "<p>Paris is quieter and more formal. In Le Marais the structured top-handle box bag is the anchor at "
            "about $2,900 against $4,300 (67%), and in Saint-Germain it is paired with quiet-luxury leather loafers "
            "at about $700 against $1,150 (61%) and a vintage Cartier Tank on a leather strap at about $3,200. "
            "Nothing is logo-forward: the value is read through shape and finish. These pieces move slowly but hold "
            "their share, which makes them the safer things on this page to carry through 2027.</p>"
            "<h2>Vintage watches: buy condition and originality</h2>"
            "<p>A 36 mm vintage Datejust or a small gold Tank resells on condition and originality rather than on "
            "retail. Check the dial, hands and crown against the reference; a service-refinished case or replacement "
            "dial costs more than the age of the watch gains. On modern pieces originality matters less, but the "
            "box and papers still support the top of the range.</p>"
            "<h2>Condition tiers on the east-west clutch benchmark</h2>"
            "<p>Against $1,750, an unworn clutch is worth about $1,925, an excellent one $1,838, a very good one "
            "$1,750, a good one $1,540 and a fair one $1,260; a full set adds roughly 8% ($140). On suede, rub marks "
            "and a flattened nap are permanent; on leather, corner scuffing and hardware scratches grade the piece.</p>"
            "<h2>What the trend pieces net after fees</h2>"
            "<p>On the $1,750 east-west clutch: direct $1,750, Vestiaire ~$1,540, eBay ~$1,518, Poshmark $1,400, The "
            "RealReal ~$1,225. On the $2,900 structured top-handle: direct $2,900, Vestiaire ~$2,552, eBay ~$2,516, "
            "Poshmark $2,320, The RealReal ~$2,030. A SoHo-led piece that spikes for one season rarely clears a 30% "
            "fee — sell it in the peak, on the lowest-fee channel you can.</p>"
        ),
        "extra_faq": [
            ("Which bags are New York street style carrying in 2027?",
             "The east-west clutch in caramel or black leather (about $1,750, 65% of $2,700), an oversized suede tote "
             "in taupe or chocolate (about $2,000, 59% of $3,400) and a vintage Rolex Datejust 36 or two-tone Oyster "
             "(about $6,400) on a slim bracelet."),
            ("Which bags are Paris street style carrying in 2027?",
             "A structured top-handle box bag (about $2,900, 67% of $4,300), quiet-luxury leather loafers (about "
             "$700, 61% of $1,150) and a small vintage Cartier Tank on a leather strap (about $3,200). Nothing is "
             "logo-forward."),
            ("Which 2027 street-style pieces hold value best?",
             "The Paris pieces: a structured top-handle and a vintage Tank move slowly but keep their share of "
             "retail. The New York pieces spike and fade within a season, so buy them to sell quickly."),
            ("Does a vintage Rolex Datejust hold value?",
             "A 36 mm vintage Datejust or two-tone Oyster asks about $6,400, priced on condition and originality "
             "rather than retail. Original dial, hands and crown support the figure; service-refinished cases and "
             "replacement dials pull it down."),
            ("How much is an east-west clutch worth after fees?",
             "On the $1,750 benchmark: direct $1,750, Vestiaire (~12%) about $1,540, eBay (~13.25%) about $1,518, "
             "Poshmark (20%) $1,400 and The RealReal (~30%) about $1,225."),
        ],
        "auth_checks": [
            "<strong>Vintage watch originality:</strong> original dial, hands and crown against the reference; beware service-refinished cases.",
            "<strong>Suede and leather:</strong> suede rub marks and flattened nap are permanent; check corner scuffing and hardware scratches.",
            "<strong>Branded pieces:</strong> interior stamp, serial or date code and hardware engraving for any designer bag.",
            "<strong>Structured top-handle:</strong> shape retention, edge paint and clasp alignment — a collapsed bag loses its grade.",
            "<strong>Vintage Tank:</strong> dial printing, case plating or solid gold hallmarks, and a correct crown.",
        ],
    },

    # ------------------------------------------------------------------
    # 19. Hermès Date Stamps (FAQ stays at its 6 entries)
    # ------------------------------------------------------------------
    "hermes-date-stamps": {
        "benchmark": {"label": "Birkin 25 (Togo, recent stamp)", "resale": 27000, "retail": 13500},
        "category": "bag",
        "deep_dive": (
            "<h2>Putting the stamp year into a 2026–2027 valuation</h2>"
            "<p>Use the chart above to date a bag, then adjust the 2026–2027 benchmark for its stamp era. A recent "
            "stamp (2022–2026: U, B, W, K, a reported G) carries the full premium — a Togo Birkin 25 asks about "
            "$27,000 against $13,500 retail (200%) and a Birkin 30 about $21,000 against $14,900 (141%). A 2015–2021 "
            "plain-letter bag is now five or more years old and sits behind a recent example in the same condition, "
            "while boxed 1997–2014 and circled or plain 1945–1996 bags trade on rarity, leather and provenance rather "
            "than on the letter. Sotheby's notes that a bag with visible wear sells for about 30% or more below a "
            "store-fresh example of the same specification.</p>"
            "<h2>Condition and fee math on a $27,000 Birkin 25</h2>"
            "<p>Against the $27,000 benchmark, an unworn bag is worth about $29,700, an excellent one $28,350, a very "
            "good one $27,000, a good one $23,760 and a fair one $19,440; a full set adds about 8% to $29,160. After "
            "fees, a direct sale keeps $27,000, Vestiaire's ~12% planning rate leaves $23,760, eBay's ~13.25% leaves "
            "about $23,422, Poshmark's 20% leaves $21,600 and The RealReal's ~30% leaves $18,900. A one-era-newer "
            "stamp or a full set can be worth more than a channel upgrade — check both before you sell.</p>"
            "<h2>What the stamp can and cannot tell you</h2>"
            "<p>The stamp is a production-date clue and a consistency check, never proof of authenticity: "
            "counterfeiters copy plausible stamps and Hermès publishes no official letter table. A stamp in the wrong "
            "place for its model and year, a printed or smudged mark, or a craftsperson string that looks applied "
            "rather than pressed is a reason to walk away or to insist on independent authentication. Use this chart "
            "for dating and pricing, not for verification.</p>"
        ),
        "auth_checks": [
            "<strong>Blind stamp placement:</strong> inside the upper-left interior gusset from late 2015 (2025 = K, 2026 = reported G); under the exterior sangles on earlier bags — a consistency check only.",
            "<strong>Stitching and sangles:</strong> even hand saddle-stitching and flat sangles with clean edge paint; machine-straight stitching is a red flag.",
            "<strong>Hardware and lock:</strong> clean engraving, consistent plating, a working turnlock, and a clochette whose keys turn the lock smoothly.",
            "<strong>Leather and interior:</strong> Togo or Epsom grain consistent with the listed model, clean interior, and proportions that match the stated size.",
            "<strong>Papers and receipt:</strong> box, dust bag and a dated receipt support the top of the range; the stamp alone never authenticates a bag.",
        ],
    },

    # ------------------------------------------------------------------
    # 20. Hermès Constance (FAQ stays at its 6 entries)
    # ------------------------------------------------------------------
    "hermes-constance-resale-value": {
        "benchmark": {"label": "Constance 18 (Epsom)", "resale": 11400, "retail": 10600},
        "category": "bag",
        "deep_dive": (
            "<h2>Using the Constance benchmarks after fees</h2>"
            "<p>On the $11,400 Constance 18 benchmark, an unworn bag is worth about $12,540, an excellent one "
            "$11,970, a very good one $11,400, a good one $10,032 and a fair one $8,208; a full set adds about 8% to "
            "$12,312. After fees, a direct sale keeps $11,400, Vestiaire's ~12% planning rate leaves $10,032, eBay's "
            "~13.25% leaves about $9,890, Poshmark's 20% leaves $9,120 and The RealReal's ~30% leaves $7,980. A bag "
            "that sells for its $10,600 boutique price still leaves the seller roughly $7,420 on a 30% consignment — "
            "the buyer's price is not what you keep.</p>"
            "<h2>What to watch in the January 2027 boutique list</h2>"
            "<p>Hermès has confirmed another price increase for 2027, smaller than January 2026's. A higher sticker "
            "mechanically lowers the retention percentage if resale does not follow, and the Constance resale market "
            "has been cooling — the median pre-owned ask for an 18 slipped about 5% from October to mid-December "
            "2026. Our 2027 read stands: the Constance 18 around 100%–110% of the new sticker for pre-owned Epsom, "
            "the 24 near 85%–95%, the To Go around 105%–115% and the Slim 70%–75%, to be checked against the January "
            "2027 list and first-quarter auction results.</p>"
            "<h2>Authentication and condition checks</h2>"
            "<p>Check the blind date stamp (2025 K, 2026 a reported G), the H clasp, corner and edge-paint wear, and "
            "the leather of the flap and gusset. Box, dust bag, felt protector, the mirror on versions that have one, "
            "and a receipt add at any grade; a bare bag is priced down. As with every Hermès piece, the stamp is a "
            "consistency check, not an authentication — use an independent specialist for a purchase at this level.</p>"
        ),
        "auth_checks": [
            "<strong>H clasp:</strong> the signature clasp should close firmly and sit flush, with clean engraving and consistent gold or palladium plating.",
            "<strong>Blind stamp:</strong> inside the bag in the expected place for its era (2025 = K, 2026 = reported G) — a dating consistency check, not proof of authenticity.",
            "<strong>Corners and edge paint:</strong> Constance bags are structured, so corner wear, edge-paint lifting and flap pressure show clearly and are priced against.",
            "<strong>Leather and strap:</strong> Epsom grain should be even; the shoulder strap should show no cracking at the holes and the gusset should hold its shape.",
            "<strong>Completeness:</strong> box, dust bag, felt protector, the mirror on versions that have one, and a receipt add at any grade.",
        ],
    },
    # ------------------------------------------------------------------
    # 21. Rolex Datejust 36 (added 2026-12-22)
    # ------------------------------------------------------------------
    "rolex-datejust-36-resale-value": {
        "benchmark": {"label": "Datejust 36 (ref. 126234)", "resale": 12000, "retail": 9900},
        "category": "watch",
        "deep_dive": (
            "<h2>What a Datejust 36 actually nets after fees</h2><p>On the $12,000 Datejust 36 (ref. 126234) benchmark, an unworn watch is worth about $13,200, an excellent one $12,600, a very good one $12,000, a good one $10,560 and a fair one $8,640; a full set adds about 8% to $12,960. After fees, a direct sale keeps $12,000, Vestiaire's ~12% planning rate leaves $10,560, eBay's ~13.25% leaves about $10,410, Poshmark's 20% leaves $9,600 and The RealReal's ~30% leaves $8,400 — a $3,600 spread between the best and worst channel. A watch that sells at its $9,900 list price still leaves the seller roughly $6,930 on a 30% consignment — the buyer's price is not what you keep. Watch-specific marketplaces such as Chrono24 have their own seller fees; confirm the current published rate before you list.</p>"
            "<h2>Asking prices are not sold prices</h2><p>The gap between what dealers ask and what watches fetch is wider on the Datejust 36 than on a sports Rolex. The 126234's median completed sale was $12,000 (Watch Price Tracker, 43 sales in 90 days to 4 December 2026), against a median ask of $13,500 and a pre-owned median ask of $14,220 on 136 Chrono24 listings (Chrono Candy, 3 December 2026). WatchCharts' estimated private-sale value of $12,227 sits next to the sold median, while its dealer figure is $13,298; Loupe's active-listing model reads $14,241 because it is built from what is listed, not what changed hands. Certified Pre-Owned examples ask a median $16,500 because the authorized dealer adds a warranty and a service check. Read an ask as an upper bound, not a valuation.</p>"
            "<h2>Dials and bracelets in dollars, not percentages</h2><p>The dial premiums in the 771-listing study are modest in percentage terms and large in dollars on a $12,000 watch: a fluted-motif dial adds about $2,200 on the 126234 and $2,500 on the 126200; mother-of-pearl adds $3,200 on the 126234; mint green $1,000; Wimbledon $800. A Jubilee bracelet adds about 7% — roughly $840 on the benchmark — for a $200 list-price premium. That is why the market pays most for a fluted bezel on a Jubilee with a textured dial, and why a white-dial, Oyster-bracelet, smooth-bezel watch sits at the bottom of the 126200's $8,300–$15,740 listing range. The same logic runs the other way on a sale: if you have both bracelets from a swap, include both — a matched extra bracelet adds several hundred dollars.</p>"
            "<h2>The 2027 outlook in three readings</h2><p>Three numbers frame 2027. First, the January 2027 US list: unconfirmed as of mid-December 2026, but after the 2026 rises — about 7% in January, then about 5% on gold and 2.5% on two-tone in June — and with gold down to about $3,640 an ounce, the tariff at 12.5% and a stronger dollar, the trade expects only a small steel increase and little on two-tone or gold. Second, the resale index: the WatchCharts Rolex index was up 3.2% over the year to 11 December 2026, still 16% below its five-year high, and it rose just 0.5% in the third quarter — the smallest gain in seven quarters — with the stock of watches for sale at a record. Third, the ask-versus-sold gap on the 126234 (about 12%), which has to narrow before asking prices can drift higher. Our 2027 read: pre-owned 126234 examples around 115%–125% of the new US list, unworn 150%–160%; the 126200 100%–110%; the two-tone 126233 95%–105%; the previous-generation 116234 105%–115% of its last $7,950 list. Treat these as outlooks, not forecasts.</p>"
            "<h2>Reference checks before you buy or sell</h2><p>Confirm the reference number on the rehaut (between the lugs) and on the warranty card: 126234 for the steel-and-white-gold fluted 36, 126200 for the smooth steel 36, 126233 for yellow Rolesor, 126231 for Everose Rolesor and 116234 for the previous generation. Check that the dial printing is crisp, the indices aligned, the Cyclops magnification clean and the lume even; check the Jubilee for stretch at the pins and the bezel fluting for rounded, over-polished edges. A warranty card, box, booklets and hang tags add value, and a service receipt from the last three years supports the top of the range. This is a consistency checklist for pricing, not an authentication — use an independent specialist for a purchase at this level.</p>"
        ),
        "auth_checks": [
            "<strong>Reference number:</strong> 126234 is the steel-and-white-gold fluted 36, 126200 the smooth steel 36, 126233 yellow Rolesor, 126231 Everose Rolesor and 116234 the previous generation — match the rehaut engraving and the warranty card before pricing.",
            "<strong>Dial and hands:</strong> original dial with sharp printing, aligned indices, even lume and clean Cyclops magnification; a refinished or aftermarket dial, diamonds or bezel cuts 20%–30% on older references.",
            "<strong>Bracelet:</strong> Jubilee (five-link) or Oyster (three-link); check for stretch at the pins, clasp wear, end-link fit and the correct gold content on two-tone links.",
            "<strong>Case, bezel and crown:</strong> fluting should be crisp rather than polished flat, lug edges should not be rounded by heavy polishing, and the crown should screw down and wind smoothly.",
            "<strong>Completeness and service:</strong> warranty card, box, booklets and hang tags; a box without papers costs about 8%, and a documented Rolex service in the last three years is worth $300–$500. This checklist is educational only, not an authentication service.",
        ],
    },

    # ------------------------------------------------------------------
    # 22. Rolex Submariner (added 2026-12-25)
    # ------------------------------------------------------------------
    "rolex-submariner-resale-value": {
        "benchmark": {"label": "Submariner 124060", "resale": 12300, "retail": 10050},
        "category": "watch",
        "deep_dive": (
            "<h2>What a Submariner actually nets after fees</h2>"
            "<p>On the $12,300 Submariner 124060 benchmark, an unworn watch is worth about $13,530, an excellent one "
            "$12,915, a very good one $12,300, a good one $10,824 and a fair one $8,856; a full set adds about 8% to "
            "$13,284. After fees, a direct sale keeps $12,300, Vestiaire's ~12% planning rate leaves $10,824, eBay's "
            "~13.25% leaves about $10,670, Poshmark's 20% leaves $9,840 and The RealReal's ~30% leaves $8,610 — a "
            "$3,690 spread between the best and worst channel. A watch that sells at its $10,050 list price still "
            "leaves the seller roughly $7,035 on a 30% consignment — the buyer's price is not what you keep. "
            "Watch-specific marketplaces such as Chrono24 have their own seller fees; confirm the current published "
            "rate before you list.</p>"
            "<h2>Asking prices are not sold prices</h2>"
            "<p>The gap between what dealers ask and what watches fetch is consistent across the Submariner line: the "
            "124060's median asking price was $13,500 against a $12,300 sold median (+9.8%), the 126610LN's $14,500 "
            "against $13,650 (+6.2%) and the 16610's $9,800 against $9,000 (+8.9%). WatchCharts' estimated "
            "private-sale values on 24 December 2026 were $11,990 for the 124060 and $13,182 for the 126610LN, close "
            "to the sold medians, while its dealer figures were $13,101 and $14,376. Bob's Watches' sold medians — "
            "$14,595 for the 124060, $15,795 for the 126610LN and $16,195 for the LV — include dealer inspection and "
            "warranty, and Certified Pre-Owned asks more again: the cheapest CPO 16610 was $11,250 and the cheapest "
            "CPO 126610LN $16,500 in September 2026 (RLXCPO). Read an ask as an upper bound, not a valuation.</p>"
            "<h2>The reference ladder in dollars</h2>"
            "<p>Each rung of the ladder is roughly $2,000–$4,000 apart. The 126610LN at $13,650 is $1,350 above the "
            "124060's $12,300 and $4,650 above the 16610's $9,000; the 126610LV at $14,200 adds about $550 for the "
            "green bezel; the discontinued 116610LN at $11,263 sits $2,387 below the current Date and $2,263 above "
            "the 16610, with the no-date 114060 at $10,300 between them. Two outliers break the ladder: the "
            "116610LV Hulk at $18,457 (Bob's Watches median $21,995) and the 16610LV Kermit at roughly "
            "$18,000–$20,000 for a standard example. Bob's Watches' quarterly median for the 116610LN rose 21% from "
            "$11,445 in the first quarter of 2025 to $13,095 in the third quarter of 2026 — a discontinued ceramic "
            "reference outperforming the current one in cash because its supply is fixed.</p>"
            "<h2>The 2027 outlook in three readings</h2>"
            "<p>Three numbers frame 2027. First, the 1 January US list: WatchPro reported on 23 December 2026 that "
            "Rolex's steel prices will rise 10%–15% while gold and two-tone stay frozen — unconfirmed by Rolex — "
            "which would put the 124060 near $11,060–$11,560 and the 126610LN near $12,485–$13,050, narrowing the "
            "premium if resale does not follow. Second, the WatchCharts Rolex index: 27,379 on 24 December 2026, "
            "down 1.6% over a month, up 1.8% over a year and down 17.4% over five years, with Rolex up just 0.5% in "
            "the third quarter of 2026. Third, supply: Morgan Stanley found secondary inventory across the six "
            "largest brands up almost 20% year on year. Our 2027 read: the 124060 around 105%–115% of the new US "
            "list, the 126610LN 100%–110%, the 126610LV 105%–115%, two-tone and gold 70%–85%, and the discontinued "
            "116610LN and 114060 115%–130% of their last lists. Treat these as outlooks, not forecasts.</p>"
            "<h2>Reference checks before you buy or sell</h2>"
            "<p>Confirm the reference number on the warranty card and the case: 124060 for the no-date 41 mm, "
            "126610LN for the black Submariner Date, 126610LV for the green-bezel Starbucks, 116610LN and 114060 for "
            "the previous 40 mm generation, 16610 for the five-digit aluminum-bezel Date and 116610LV for the "
            "green-dial Hulk. Check the dial printing, the Chromalight lume, the Cerachrom insert for chips or "
            "aftermarket replacement, the bracelet for stretch at the pins and the clasp for the correct Oysterlock "
            "and Glidelock. A warranty card, box, booklets and hang tags add value, and a service receipt from the "
            "last three years supports the top of the range. This is a consistency checklist for pricing, not an "
            "authentication — use an independent specialist for a purchase at this level.</p>"
        ),
        "auth_checks": [
            "<strong>Reference number:</strong> 124060 is the no-date 41 mm, 126610LN the black Submariner Date, 126610LV the green-bezel Starbucks, 116610LN and 114060 the previous 40 mm generation, 16610 the five-digit aluminum-bezel Date and 116610LV the green-dial Hulk — match the case engraving and the warranty card before pricing.",
            "<strong>Dial and hands:</strong> sharp printing, aligned indices, even Chromalight lume and clean Mercedes hands; a refinished dial, aftermarket parts or mismatched lume cuts value on any reference.",
            "<strong>Bezel insert:</strong> Cerachrom ceramic on the 116610, 114060, 124060 and 126610 should be glossy and unchipped with crisp numerals; the aluminum insert on a 16610 should show even fade if original, not a fresh aftermarket sticker.",
            "<strong>Bracelet and clasp:</strong> Oyster three-link bracelet with solid end links and the Oysterlock clasp with Glidelock extension on the 41 mm; check for stretch at the pins, clasp wear and correct clasp codes.",
            "<strong>Completeness and service:</strong> warranty card, box, booklets and hang tags; a watch without papers typically sells for about 12% less (BQ Watches), and a documented Rolex service in the last three years supports the top of the range. This checklist is educational only, not an authentication service.",
        ],
    },
}
