#!/usr/bin/env python3
"""Optimize Atelier Valuate guide artwork for bandwidth.

The original guide illustrations were 1000x1250 PNGs averaging ~440 KB each
(9.3 MB across 21 guides), and every request reached Render because Flask
serves static files with ``Cache-Control: no-cache``.  This script turns each
source PNG into:

* ``static/guides/<name>.webp``    — 800x1000 lossy WebP for the page <img>
* ``static/guides/og/<name>.jpg``  — 800x420 progressive JPEG social card for
  ``og:image`` (Facebook/LinkedIn/WeChat do not reliably read WebP)

Run from the repository root after adding a new guide illustration:

    python3 scripts/optimize_guide_images.py                # build both assets
    python3 scripts/optimize_guide_images.py --delete-source  # and remove the PNG

Only source ``*.png`` files in ``static/guides`` are touched; the Field Guide
cover (``field-guide-cover.jpg``) is already a small JPEG and is left alone.
Requires Pillow (a local tooling dependency, not part of the Render runtime).
"""
from __future__ import annotations

import argparse
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDES_DIR = os.path.join(ROOT, "static", "guides")
OG_DIR = os.path.join(GUIDES_DIR, "og")

WEBP_SIZE = (800, 1000)
WEBP_QUALITY = 76
OG_SIZE = (800, 420)
OG_QUALITY = 68


def _cover_crop(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Resize to fill ``size`` (preserving aspect) and centre-crop the overflow."""
    target_w, target_h = size
    scale = max(target_w / im.width, target_h / im.height)
    resized = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    left = (resized.width - target_w) // 2
    top = (resized.height - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def optimize(png_path: str, delete_source: bool = False) -> tuple[int, int]:
    name = os.path.splitext(os.path.basename(png_path))[0]
    os.makedirs(OG_DIR, exist_ok=True)
    with Image.open(png_path) as src:
        im = src.convert("RGB")

    webp_path = os.path.join(GUIDES_DIR, f"{name}.webp")
    og_path = os.path.join(OG_DIR, f"{name}.jpg")

    # The page hero is 4:5; keep the full composition at 800x1000.
    portrait = im.resize(WEBP_SIZE, Image.LANCZOS)
    portrait.save(webp_path, "WEBP", quality=WEBP_QUALITY, method=6)

    # Social cards are 1.91:1 (summary_large_image / og:image).
    _cover_crop(im, OG_SIZE).save(
        og_path, "JPEG", quality=OG_QUALITY, optimize=True, progressive=True
    )

    if delete_source:
        os.remove(png_path)

    return os.path.getsize(webp_path), os.path.getsize(og_path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--delete-source",
        action="store_true",
        help="remove the source PNG after both optimized assets are written",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        help="limit to a guide name (without .png); repeatable",
    )
    args = parser.parse_args()

    if not os.path.isdir(GUIDES_DIR):
        print(f"guides directory not found: {GUIDES_DIR}", file=sys.stderr)
        return 1

    only = set(args.only)
    sources = sorted(
        os.path.join(GUIDES_DIR, f)
        for f in os.listdir(GUIDES_DIR)
        if f.lower().endswith(".png") and (not only or f[:-4] in only)
    )
    if not sources:
        print("no source PNGs found in static/guides")
        return 0

    total_before = total_webp = total_og = 0
    for png in sources:
        before = os.path.getsize(png)
        webp_size, og_size = optimize(png, delete_source=args.delete_source)
        total_before += before
        total_webp += webp_size
        total_og += og_size
        print(
            f"{os.path.basename(png)}: {before / 1024:.0f} KB -> "
            f"webp {webp_size / 1024:.0f} KB + og {og_size / 1024:.0f} KB "
            f"({100 * (1 - (webp_size + og_size) / before):.1f}% smaller)"
        )
    after = total_webp + total_og
    print(
        f"TOTAL {len(sources)} guides: {total_before / 1048576:.2f} MB -> "
        f"{after / 1048576:.2f} MB ({100 * (1 - after / total_before):.1f}% smaller)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
