#!/usr/bin/env python3
"""Generate crisp Dion Remote app icons from branding.dion.sy vector source."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND_DIR = ROOT / "branding" / "brand"
OUT_DIR = ROOT / "branding" / "icons"
PORTAL_ICON_DIR = ROOT / "portal" / "assets" / "icons"

SYMBOL_SVG = BRAND_DIR / "print" / "symbol-white.svg"
BRAND_MANIFEST = BRAND_DIR / "manifest.json"


def extract_d_path() -> tuple[str, str]:
    raw = SYMBOL_SVG.read_text(encoding="utf-8")
    path_match = re.search(r'<path\s+d="([^"]+)"', raw)
    g_match = re.search(r'<g[^>]*transform="([^"]+)"', raw)
    if not path_match or not g_match:
        raise ValueError("Could not parse vector path or transform from symbol-white.svg")
    return path_match.group(1), g_match.group(1)


def build_app_icon_svg(d_path: str, inner_transform: str, size: int = 512, rounded: bool = True) -> str:
    # Keep generous safe clear space around the 124.178 x 70.257 glyph
    target_w = size * 0.64
    scale = target_w / 124.178
    target_h = 70.257 * scale
    tx = (size - target_w) / 2.0
    ty = (size - target_h) / 2.0
    rx = int(round(size * 0.21)) if rounded else 0
    stroke_w = max(1.0, size * 0.008)
    inset = stroke_w / 2.0
    rect_size = size - stroke_w
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">
  <title>Dion Remote Icon</title>
  <rect x="{inset:.2f}" y="{inset:.2f}" width="{rect_size:.2f}" height="{rect_size:.2f}" rx="{rx}" ry="{rx}" fill="#0A0A0C" stroke="#2A2A2E" stroke-width="{stroke_w:.2f}"/>
  <g transform="translate({tx:.3f} {ty:.3f}) scale({scale:.6f})">
    <g fill="#FFFFFF" transform="{inner_transform}">
      <path d="{d_path}"/>
    </g>
  </g>
</svg>
"""


def build_tray_svg(d_path: str, inner_transform: str, size: int = 256) -> str:
    # Higher fill ratio for small taskbar/tray legibility (16px-32px)
    target_w = size * 0.72
    scale = target_w / 124.178
    target_h = 70.257 * scale
    tx = (size - target_w) / 2.0
    ty = (size - target_h) / 2.0
    rx = int(round(size * 0.22))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">
  <title>Dion Remote Tray</title>
  <rect width="{size}" height="{size}" rx="{rx}" ry="{rx}" fill="#0A0A0C"/>
  <g transform="translate({tx:.3f} {ty:.3f}) scale({scale:.6f})">
    <g fill="#FFFFFF" transform="{inner_transform}">
      <path d="{d_path}"/>
    </g>
  </g>
</svg>
"""


def build_logo_header_svg(d_path: str, inner_transform: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="320" height="64" viewBox="0 0 320 64">
  <title>Dion Remote</title>
  <rect x="4" y="4" width="56" height="56" rx="12" fill="#0A0A0C" stroke="#2A2A2E" stroke-width="1"/>
  <g transform="translate(14.0 21.8) scale(0.289906)">
    <g fill="#FFFFFF" transform="{inner_transform}">
      <path d="{d_path}"/>
    </g>
  </g>
  <text x="76" y="39" fill="#171717" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="24" font-weight="700" letter-spacing="-0.02em">Dion Remote</text>
</svg>
"""


def write_ico(png_entries: list[tuple[int, bytes]], out_path: Path) -> None:
    """Write standard PNG-in-ICO file (supported on Windows Vista through 11)."""
    count = len(png_entries)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries = bytearray()
    payload = bytearray()
    for dim, data in png_entries:
        b_dim = 0 if dim >= 256 else dim
        entries.extend(struct.pack("<BBBBHHII", b_dim, b_dim, 0, 0, 1, 32, len(data), offset))
        payload.extend(data)
        offset += len(data)
    out_path.write_bytes(header + bytes(entries) + bytes(payload))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def render_svgs_with_playwright(svg_jobs: list[tuple[Path, int, Path]]) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for svg_path, px, out_png in svg_jobs:
                page = browser.new_page(viewport={"width": px, "height": px}, device_scale_factor=1)
                svg_text = svg_path.read_text(encoding="utf-8")
                page.set_content(
                    f"""<!doctype html><html><head><style>
                    html,body{{margin:0;padding:0;background:transparent;width:{px}px;height:{px}px;overflow:hidden;}}
                    svg{{display:block;width:{px}px;height:{px}px;}}
                    </style></head><body>{svg_text}</body></html>"""
                )
                page.screenshot(path=str(out_png), omit_background=True)
                page.close()
        finally:
            browser.close()


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PORTAL_ICON_DIR.mkdir(parents=True, exist_ok=True)

    d_path, inner_transform = extract_d_path()

    app_svg = OUT_DIR / "dion-remote-icon.svg"
    square_svg = OUT_DIR / "dion-remote-square.svg"
    tray_svg = OUT_DIR / "dion-remote-tray.svg"
    header_svg = OUT_DIR / "dion-remote-header.svg"

    app_svg.write_text(build_app_icon_svg(d_path, inner_transform, 512, rounded=True), encoding="utf-8")
    square_svg.write_text(build_app_icon_svg(d_path, inner_transform, 512, rounded=False), encoding="utf-8")
    tray_svg.write_text(build_tray_svg(d_path, inner_transform, 256), encoding="utf-8")
    header_svg.write_text(build_logo_header_svg(d_path, inner_transform), encoding="utf-8")

    # Render rounded icon PNGs + square PWA/iOS maskable PNGs + crisp tray sizes
    jobs = [
        (app_svg, 512, OUT_DIR / "icon-512.png"),
        (app_svg, 256, OUT_DIR / "icon-256.png"),
        (app_svg, 192, OUT_DIR / "icon-192.png"),
        (app_svg, 128, OUT_DIR / "icon-128.png"),
        (app_svg, 64, OUT_DIR / "icon-64.png"),
        (app_svg, 48, OUT_DIR / "icon-48.png"),
        (app_svg, 32, OUT_DIR / "icon-32.png"),
        (app_svg, 24, OUT_DIR / "icon-24.png"),
        (app_svg, 16, OUT_DIR / "icon-16.png"),
        (square_svg, 512, OUT_DIR / "pwa-512x512.png"),
        (square_svg, 192, OUT_DIR / "pwa-192x192.png"),
        (square_svg, 180, OUT_DIR / "apple-touch-icon.png"),
        (tray_svg, 48, OUT_DIR / "tray-48.png"),
        (tray_svg, 32, OUT_DIR / "tray-32.png"),
        (tray_svg, 24, OUT_DIR / "tray-24.png"),
        (tray_svg, 16, OUT_DIR / "tray-16.png"),
    ]
    render_svgs_with_playwright(jobs)

    # Multi-size ICO files for Windows EXE and system tray
    ico_sizes = [16, 24, 32, 48, 64, 128, 256]
    write_ico(
        [(s, (OUT_DIR / f"icon-{s}.png").read_bytes()) for s in ico_sizes],
        OUT_DIR / "dion-remote.ico",
    )
    tray_sizes = [16, 24, 32, 48]
    write_ico(
        [(s, (OUT_DIR / f"tray-{s}.png").read_bytes()) for s in tray_sizes],
        OUT_DIR / "tray-icon.ico",
    )

    # Mirror web icons into portal/assets/icons/
    for name in [
        "dion-remote-icon.svg",
        "pwa-512x512.png",
        "pwa-192x192.png",
        "apple-touch-icon.png",
        "icon-64.png",
        "icon-32.png",
    ]:
        shutil.copy2(OUT_DIR / name, PORTAL_ICON_DIR / name)
    shutil.copy2(OUT_DIR / "icon-64.png", PORTAL_ICON_DIR / "favicon.png")

    # Build authoritative manifest of Dion Remote icons & source brand assets
    brand_data = json.loads(BRAND_MANIFEST.read_text(encoding="utf-8"))
    generated = []
    for f in sorted(OUT_DIR.iterdir()):
        if f.is_file() and f.name != "dion-remote-manifest.json":
            generated.append({
                "file": f.name,
                "bytes": f.stat().st_size,
                "sha256": sha256_file(f),
            })

    out_manifest = {
        "brand": "Dion Remote",
        "parentBrand": brand_data["brand"],
        "brandVersion": "1.7.0",
        "sourceSymbolSha256": sha256_file(SYMBOL_SVG),
        "generatedAt": "2026-12-25",
        "assets": generated,
    }
    (OUT_DIR / "dion-remote-manifest.json").write_text(
        json.dumps(out_manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Generated {len(generated)} Dion Remote icon assets successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
