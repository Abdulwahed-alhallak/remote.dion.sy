#!/usr/bin/env python3
"""Generate Dion Remote Android adaptive, round, legacy, and notification icons."""
from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "branding" / "icons" / "android"
CHROME = r"C:\Users\DION-SERVER\AppData\Local\ms-playwright\chromium-1223\chrome-win64\chrome.exe"

# Official Dion Remote glyph + stamp from dion-remote-icon.svg (white on transparent)
GLYPH_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" fill="none">
  <g transform="translate(284 240) scale(19)" fill="none" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
    <path d="M12 5H5.5a2 2 0 0 0-2 2v8.5a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2V13M12 17.5v3M8.5 20.5h7M15.4 7a3.2 3.2 0 0 1 3.2 3.2M15.4 3.8a6.4 6.4 0 0 1 6.4 6.4M15.4 10.1h.08"/>
  </g>
  <g transform="translate(648 748.318) scale(1.675015)">
    <g fill="#FFFFFF" transform="matrix(1 0 0 -1 87.096 70.257)">
      <path d="M0 0 L-82.855 0 C-85.197 0 -87.096 1.906 -87.096 4.259 C-87.096 6.612 -85.197 8.518 -82.855 8.518 L0 8.518 C15.769 8.518 28.599 20.455 28.599 35.128 C28.599 49.801 15.769 61.739 0 61.739 L-82.855 61.739 C-85.197 61.739 -87.096 63.646 -87.096 65.998 C-87.096 68.351 -85.197 70.257 -82.855 70.257 L0 70.257 C20.447 70.257 37.082 54.499 37.082 35.128 C37.082 15.758 20.447 0 0 0"/>
    </g>
  </g>
</svg>
"""

# Adaptive foreground: scaled cleanly to fit inside Android 66/108 safe zone
FG_HTML = f"""<!doctype html><html><body style="margin:0;background:transparent;overflow:hidden">
<div style="width:100vw;height:100vh;display:flex;align-items:center;justify-content:center">
  <div style="width:62%;height:62%">{GLYPH_SVG}</div>
</div></body></html>"""

# Full-bleed round icon (Dion dark gradient + white glyph inside safe inner padding)
ROUND_HTML = f"""<!doctype html><html><body style="margin:0;background:transparent;overflow:hidden">
<div style="width:100vw;height:100vh;border-radius:50%;background:linear-gradient(135deg,#0F172A 0%,#0A0A0C 100%);display:flex;align-items:center;justify-content:center;box-sizing:border-box;border:1.5px solid #393939">
  <div style="width:82%;height:82%">{GLYPH_SVG}</div>
</div></body></html>"""

# Notification status bar silhouette (pure white monitor + signal on transparent)
STAT_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
  <path d="M12 5H5.5a2 2 0 0 0-2 2v8.5a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2V13M12 17.5v3M8.5 20.5h7M15.4 7a3.2 3.2 0 0 1 3.2 3.2M15.4 3.8a6.4 6.4 0 0 1 6.4 6.4M15.4 10.1h.08"/>
</svg>
"""
STAT_HTML = f"""<!doctype html><html><body style="margin:0;background:transparent;overflow:hidden">
<div style="width:100vw;height:100vh;display:flex;align-items:center;justify-content:center">
  <div style="width:88%;height:88%">{STAT_SVG}</div>
</div></body></html>"""

DENSITIES = {
    "mdpi": (48, 108, 24),
    "hdpi": (72, 162, 36),
    "xhdpi": (96, 216, 48),
    "xxhdpi": (144, 324, 72),
    "xxxhdpi": (192, 432, 96),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        ctx = browser.new_context(device_scale_factor=1)
        page = ctx.new_page()

        for density, (round_px, fg_px, stat_px) in DENSITIES.items():
            d_dir = OUT / f"mipmap-{density}"
            d_dir.mkdir(parents=True, exist_ok=True)

            page.set_viewport_size({"width": fg_px, "height": fg_px})
            page.set_content(FG_HTML)
            page.screenshot(path=str(d_dir / "ic_launcher_foreground.png"), omit_background=True)

            page.set_viewport_size({"width": round_px, "height": round_px})
            page.set_content(ROUND_HTML)
            page.screenshot(path=str(d_dir / "ic_launcher_round.png"), omit_background=True)

            page.set_viewport_size({"width": stat_px, "height": stat_px})
            page.set_content(STAT_HTML)
            page.screenshot(path=str(d_dir / "ic_stat_logo.png"), omit_background=True)

        browser.close()
    print(f"GENERATED_ANDROID_ICONS_IN={OUT}")


if __name__ == "__main__":
    main()
