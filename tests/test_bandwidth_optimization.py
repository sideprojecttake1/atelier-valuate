"""Bandwidth/caching regression tests for the Render 5 GB drain fix (2026-12-24).

Atelier Valuate's 21 guide PNGs were 8.88 MB and Flask served /static/* with
``Cache-Control: no-cache``, so Cloudflare passed every crawler request through
to Render. These tests hold the fix in place:

- every guide has a lightweight WebP illustration (800x1000) for <img> and an
  800x420 JPEG social card for og:image;
- the whole static/guides directory stays well under a quarter of its old size;
- /static/* returns a one-year immutable Cache-Control with an ETag;
- HTML pages stay no-cache, and ads.txt / API responses are untouched;
- every image URL rendered on the homepage, the guide index, the guide pages,
  JSON-LD and og:image resolves locally with no 404s;
- old .png guide URLs redirect 301 to the WebP instead of 404ing.

Run from the repo root:

    python3 -m pytest tests/test_bandwidth_optimization.py -q
"""

import json
import os
import re

import server

CLIENT = server.app.test_client()
GUIDES_DIR = os.path.join(os.path.dirname(server.__file__), "static", "guides")
STATIC_CACHE = "public, max-age=31536000, immutable"


def _dir_bytes(path):
    return sum(
        os.path.getsize(os.path.join(root, name))
        for root, _dirs, files in os.walk(path)
        for name in files
    )


def test_every_guide_has_optimized_webp_and_jpeg_social_card():
    for slug, guide in server.GUIDES.items():
        name = server.guide_image_name(slug, guide)
        webp = os.path.join(GUIDES_DIR, f"{name}.webp")
        og = os.path.join(GUIDES_DIR, "og", f"{name}.jpg")
        assert os.path.exists(webp), f"{slug}: missing {webp}"
        assert os.path.exists(og), f"{slug}: missing {og}"
        with open(webp, "rb") as fh:
            header = fh.read(32)
        assert header[:4] == b"RIFF" and header[8:12] == b"WEBP", slug
        assert header[12:16] == b"VP8 ", slug
        width = int.from_bytes(header[26:28], "little") & 0x3FFF
        height = int.from_bytes(header[28:30], "little") & 0x3FFF
        assert (width, height) == (800, 1000), slug
        with open(og, "rb") as fh:
            assert fh.read(3) == b"\xff\xd8\xff", slug
        assert not os.path.exists(os.path.join(GUIDES_DIR, f"{name}.png")), slug


def test_static_guides_directory_is_at_least_75_percent_smaller():
    # Before the 2026-12-24 pass: 9,370,843 bytes (21 PNGs at 8.88 MB).
    total = _dir_bytes(GUIDES_DIR)
    assert total < 9370843 * 0.25, f"static/guides is {total} bytes"
    assert total < 2_500_000


def test_static_assets_are_public_immutable_with_etag():
    slug = next(iter(server.GUIDES))
    name = server.guide_image_name(slug, server.GUIDES[slug])
    resp = CLIENT.get(f"/static/guides/{name}.webp")
    assert resp.status_code == 200
    assert resp.headers.get("Content-Type") == "image/webp"
    assert resp.headers.get("Cache-Control") == STATIC_CACHE
    etag = resp.headers.get("ETag")
    assert etag

    # Conditional revalidation still works without downloading the body again.
    again = CLIENT.get(f"/static/guides/{name}.webp", headers={"If-None-Match": etag})
    assert again.status_code == 304
    assert again.headers.get("Cache-Control") == STATIC_CACHE

    og = CLIENT.get("/static/guides/og/" + name + ".jpg")
    assert og.status_code == 200
    assert og.headers.get("Content-Type") == "image/jpeg"
    assert og.headers.get("Cache-Control") == STATIC_CACHE

    cover = CLIENT.get(server.GUIDE_COVER)
    assert cover.status_code == 200
    assert cover.headers.get("Cache-Control") == STATIC_CACHE


def test_html_stays_no_cache_and_ads_txt_api_are_untouched():
    for path in ("/", f"/guides/{next(iter(server.GUIDES))}", "/guides"):
        cache = CLIENT.get(path).headers.get("Cache-Control", "")
        assert "no-cache" in cache and "must-revalidate" in cache, path

    for path in ("/ads.txt", "/app-ads.txt"):
        resp = CLIENT.get(path)
        assert resp.status_code == 200
        assert "immutable" not in (resp.headers.get("Cache-Control") or "")

    api = CLIENT.get("/api/public-config")
    assert api.status_code == 200
    assert api.headers.get("Cache-Control") == "private, no-store"


def _local_images(html):
    return set(re.findall(r'(?:src|content)="(?:https://ateliervaluate\.com)?(/static/[^"?]+)', html))


def test_homepage_guide_index_and_all_guides_have_zero_broken_images():
    pages = ["/", "/guides"] + [f"/guides/{s}" for s in server.GUIDES]
    checked = 0
    for page in pages:
        resp = CLIENT.get(page)
        assert resp.status_code == 200, page
        html = resp.get_data(as_text=True)
        urls = _local_images(html)
        assert urls, page
        for url in urls:
            img = CLIENT.get(url)
            assert img.status_code == 200, f"{page}: broken {url}"
            checked += 1
        # og:image must be the JPEG social card, and it must exist.
        og = re.search(r'<meta property="og:image" content="([^"]+)"', html)
        assert og, page
        og_path = og.group(1).replace(server.SITE_URL, "").split("?")[0]
        assert og_path.startswith("/static/guides/og/") and og_path.endswith(".jpg"), og_path
        assert CLIENT.get(og_path).status_code == 200, og_path
    assert checked >= len(pages)


def test_article_jsonld_image_is_webp_and_resolves():
    slug = next(iter(server.GUIDES))
    html = CLIENT.get(f"/guides/{slug}").get_data(as_text=True)
    block = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1)
    graph = json.loads(block)["@graph"]
    article = next(n for n in graph if n["@type"] == "Article")
    assert article["image"].split("?")[0].endswith(".webp")
    path = article["image"].replace(server.SITE_URL, "").split("?")[0]
    assert CLIENT.get(path).status_code == 200


def test_old_png_guide_urls_redirect_to_webp():
    slug = next(iter(server.GUIDES))
    name = server.guide_image_name(slug, server.GUIDES[slug])
    resp = CLIENT.get(f"/static/guides/{name}.png")
    assert resp.status_code == 301
    assert resp.headers["Location"].startswith(f"/static/guides/{name}.webp")
    assert CLIENT.get(f"/static/guides/{name}.png").headers.get("Cache-Control") != STATIC_CACHE
    assert CLIENT.get("/static/guides/does-not-exist.png").status_code == 404


def test_homepage_preview_images_point_at_webp():
    html = CLIENT.get("/").get_data(as_text=True)
    for name in ("rolex-datejust-26mm-vs-31mm", "hermes-birkin-vs-kelly-resale",
                 "cartier-panthere-resale"):
        assert f"/static/guides/{name}.webp" in html
        assert f"/static/guides/{name}.png" not in html
