"""Overseer Pass 5 mobile fixes (2026-12-18).

1. Key phone controls reach the 44px tap-target floor.
2. The shared guide-table CSS (min-width: 580px) is scoped to .table-scroll so
   the inline-styled /weekly-finds digest preview fits a 390px phone instead of
   forcing a sideways scroll that hid the Est. spread column.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def fetch(path):
    return server.app.test_client().get(path).get_data(as_text=True)


def media_blocks(css, width=640):
    """Every brace-matched @media (max-width: Npx) { ... } block in a stylesheet."""
    out = []
    for m in re.finditer(r"@media\s*\(max-width:\s*%dpx\)\s*\{" % width, css):
        i = m.end() - 1
        depth = 0
        for j in range(i, len(css)):
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0:
                    out.append(css[m.start():j + 1])
                    break
    return out


def rule_bodies(block, sel):
    pat = r"(?<![\w.\-])" + re.escape(sel) + r"(?:\s*,[^{}]+)?\s*\{([^}]*)\}"
    return re.findall(pat, block)


def has_min44(css, sel):
    return any(("min-height: 44px" in b or "height: 44px" in b)
               for block in media_blocks(css) for b in rule_bodies(block, sel))


def test_homepage_phone_tap_targets_reach_44px():
    html = read_index()
    blocks = media_blocks(html)
    home_block = next((b for b in blocks if ".cur-btn" in b), "")
    assert home_block, "homepage 640px tap-target block missing"
    for sel in (".cur-btn", ".lang-btn", ".theme-btn", ".btn", ".dropzone label",
                ".reset-link", ".adj-pill", ".deal-input", ".share-btn", ".partner-chip",
                ".history-pill", ".gd-scope-reset", ".gd-cta", ".gd-lock-cta", ".u1k-cta",
                ".gd-page-btn", ".gd-page-num", ".auth-link", "footer a"):
        bodies = rule_bodies(home_block, sel)
        assert bodies and any("min-height: 44px" in b or "height: 44px" in b for b in bodies), sel
    for sel in (".cur-btn", ".lang-btn"):
        assert any("min-width: 44px" in b for b in rule_bodies(home_block, sel)), sel
    # The compact u1k pager override (28px at <=480px) is superseded at <=640px.
    assert ".u1k-pagination .gd-page-num { width: 44px; height: 44px; }" in home_block
    assert ".u1k-pagination .gd-page-btn { min-height: 44px;" in home_block
    # Theme toggle shares the currency row on phones so the header stays compact.
    assert ".head-right .theme-btn { order: 3; }" in home_block
    assert ".head-right .lang-switch { order: 4; }" in home_block


def test_shared_layout_css_tap_targets_and_scoped_tables():
    css = server.LAYOUT_CSS
    # No bare table selector: only .table-scroll tables keep the 580px minimum.
    assert not re.search(r"^\s*table\s*\{", css, re.M)
    assert ".table-scroll table { width: 100%; border-collapse: collapse; min-width: 580px;" in css
    for sel in ("thead th", "tbody td", "tbody tr:nth-child(even) td", "tbody tr:last-child td",
                "tbody td:first-child", "tbody td.num"):
        assert not re.search(r"^\s*" + re.escape(sel) + r"\s*\{", css, re.M), sel
        assert ".table-scroll " + sel in css, sel
    for sel in (".brand", ".site-nav a", ".site-footer a", ".btn", ".all-guides", ".faq summary", ".rel"):
        assert has_min44(css, sel), sel
    block = next(b for b in media_blocks(css) if ".site-nav a" in b)
    assert "padding: 0 4px" in block


def test_weekly_finds_digest_preview_fits_phone():
    html = fetch("/weekly-finds")
    assert ".wf-email-frame table { min-width: 0 !important; }" in html
    assert any(".wf-email-frame { min-width: 0; }" in b for b in media_blocks(html))
    assert has_min44(html, ".wf-theme-btn")
    assert has_min44(html, ".wf-faq summary")


def test_japan_deals_and_field_guide_tap_targets():
    jp = fetch("/japan-deals")
    for sel in (".jp-theme-btn", ".jp-lang a", ".jp-chip", ".jp-signin", ".jp-secondary", ".jp-faq summary"):
        assert has_min44(jp, sel), sel
    # .jp-price-box .jp-secondary (0,2,0) would otherwise keep its 40px height
    assert ".jp-price-box .jp-secondary { min-height: 44px; }" in jp
    fg = fetch("/field-guide")
    assert has_min44(fg, ".fg-faq summary")
