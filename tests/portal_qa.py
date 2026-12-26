#!/usr/bin/env python3
"""Playwright end-to-end visual, functional, RTL/LTR, and responsive QA for WebApp/."""
from __future__ import annotations

import base64
import functools
import http.server
import json
import socketserver
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORTAL_DIR = ROOT / "WebApp"
OUT_DIR = Path(tempfile.gettempdir()) / "dion-remote-portal-qa"
OUT_DIR.mkdir(parents=True, exist_ok=True)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        pass


def start_server() -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(PORTAL_DIR))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def run_qa() -> int:
    httpd, port = start_server()
    base_url = f"http://127.0.0.1:{port}"
    errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                viewports = [
                    (320, 740),
                    (390, 844),
                    (768, 1024),
                    (1024, 768),
                    (1440, 900),
                ]
                for w, h in viewports:
                    page = browser.new_page(viewport={"width": w, "height": h})
                    page_errors: list[str] = []
                    console_errors: list[str] = []
                    page.on("pageerror", lambda err: page_errors.append(str(err)))
                    page.on(
                        "console",
                        lambda msg: console_errors.append(f"{msg.text} ({msg.location.get('url', '')})")
                        if msg.type == "error" and "/api/health" not in msg.location.get("url", "")
                        else None,
                    )
                    # Route /api/health to clean JSON offline check for static QA (no noise)
                    page.route(
                        "**/api/health",
                        lambda route: route.fulfill(
                            status=503,
                            content_type="application/json",
                            body=json.dumps({"ok": False}),
                        ),
                    )
                    page.goto(base_url, wait_until="networkidle")

                    overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
                    if overflow:
                        sw = page.evaluate("() => document.documentElement.scrollWidth")
                        errors.append(f"Horizontal overflow at {w}x{h}: scrollWidth={sw} > {w}")

                    if page_errors:
                        errors.append(f"Page errors at {w}x{h}: {page_errors}")
                    if console_errors:
                        errors.append(f"Console errors at {w}x{h}: {console_errors}")

                    # Verify all images decoded properly (no broken images)
                    broken_imgs = page.evaluate(
                        """() => Array.from(document.images)
                            .filter(img => {
                                const style = window.getComputedStyle(img);
                                return style.display !== 'none' && (!img.complete || img.naturalWidth === 0);
                            })
                            .map(img => img.getAttribute('src'))"""
                    )
                    if broken_imgs:
                        errors.append(f"Broken images at {w}x{h}: {broken_imgs}")

                    if w in (390, 1440):
                        page.screenshot(path=str(OUT_DIR / f"portal-ar-light-{w}.png"), full_page=True)
                    page.close()

                # Functional + Theme + Online state + Config Encoder verification at 1440x900
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.route(
                    "**/api/health",
                    lambda route: route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps({"ok": True, "service": "dion-remote", "stack": "oss"}),
                    ),
                )
                page.goto(base_url, wait_until="networkidle")

                state_attr = page.locator("#server-status-pill").get_attribute("data-state")
                if state_attr != "online":
                    errors.append(f"Expected online state when /api/health returns 200 ok, got {state_attr}")

                # Verify Android Full card exposes both direct APK and companion ADB Installer ZIP
                adb_link = page.locator('a[data-companion-id="android-adb-installer"]')
                if adb_link.count() != 1 or not adb_link.is_visible():
                    errors.append("Missing visible companion ADB installer link inside Android Full card")
                else:
                    adb_href = adb_link.get_attribute("href") or ""
                    adb_txt = (adb_link.text_content() or "").strip()
                    if not adb_href.endswith("-android-adb-installer.zip"):
                        errors.append(f"Unexpected ADB bundle href: {adb_href}")
                    if adb_txt != "مثبّت ADB":
                        errors.append(f"Expected AR ADB button label 'مثبّت ADB', got {adb_txt!r}")

                # Verify exact RustDesk 1.5.5 custom_server.rs test vector via portal JS encoder
                official_vector = "0nI900VsFHZVBVdIlncwpHS4V0bOZ0dtVldrpVO4JHdCp0YV5WdzUGZzdnYRVjI6ISeltmIsISMuEjLx4SMiojI0N3boJye"
                encoded = page.evaluate(
                    "() => window.DionRemoteConfig.encodeRustDeskConfig('1.1.1.1', '5Qbwsde3unUcJBtrx9ZkvUmwFNoExHzpryHuPUdqlWM=', '', '')"
                )
                rev = encoded[::-1]
                pad = "=" * ((-len(rev)) % 4)
                decoded_a = json.loads(base64.urlsafe_b64decode(rev + pad).decode("utf-8"))
                rev_off = official_vector[::-1]
                pad_off = "=" * ((-len(rev_off)) % 4)
                decoded_b = json.loads(base64.urlsafe_b64decode(rev_off + pad_off).decode("utf-8"))
                if decoded_a != decoded_b:
                    errors.append(f"Portal encoder mismatch: {decoded_a} != {decoded_b}")

                # Test validation error on empty key
                page.fill("#cfg-key", "")
                page.click('#config-form button[type="submit"]')
                if not page.locator("#cfg-output").is_hidden():
                    errors.append("Config output should stay hidden when public key is empty")

                # Test valid config generation
                page.fill("#cfg-key", "DionTestEd25519PubKey1234567890ABCDEFGHIJK=")
                page.click('#config-form button[type="submit"]')
                if page.locator("#cfg-output").is_hidden():
                    errors.append("Config output did not reveal after valid submission")
                cli_text = page.locator("#cfg-cli").text_content() or ""
                if not cli_text.startswith('dion-remote.exe --config "'):
                    errors.append(f"Unexpected CLI output: {cli_text}")

                # Dark theme screenshot + wordmark visibility + computed color verification
                page.click('[data-theme-set="dark"]')
                page.evaluate("() => window.scrollTo({top: 0, behavior: 'instant'})")
                page.wait_for_timeout(150)
                dark_bg = page.evaluate("() => window.getComputedStyle(document.body).backgroundColor")
                if dark_bg != "rgb(10, 10, 12)":
                    errors.append(f"Expected Dion dark canvas rgb(10, 10, 12), got {dark_bg}")
                dark_wordmark_visible = page.locator(".dr-wordmark-dark").is_visible()
                light_wordmark_visible = page.locator(".dr-wordmark-light").is_visible()
                if not dark_wordmark_visible or light_wordmark_visible:
                    errors.append("Dark theme wordmark swap failed")
                page.screenshot(path=str(OUT_DIR / "portal-ar-dark-1440.png"), full_page=True)

                # Natural theme screenshot + computed color verification
                page.click('[data-theme-set="natural"]')
                page.evaluate("() => window.scrollTo({top: 0, behavior: 'instant'})")
                page.wait_for_timeout(150)
                nat_bg = page.evaluate("() => window.getComputedStyle(document.body).backgroundColor")
                if nat_bg != "rgb(241, 241, 233)":
                    errors.append(f"Expected Dion natural canvas rgb(241, 241, 233), got {nat_bg}")
                page.screenshot(path=str(OUT_DIR / "portal-ar-natural-1440.png"), full_page=True)

                # English LTR mode screenshot + live feedback re-translation check
                page.click("#lang-toggle")
                page.wait_for_timeout(150)
                dir_attr = page.evaluate("() => document.documentElement.dir")
                if dir_attr != "ltr":
                    errors.append(f"Expected dir=ltr after toggle, got {dir_attr}")
                fb_en = page.locator("#cfg-feedback").text_content() or ""
                if fb_en != "Config token ready":
                    errors.append(f"Expected translated feedback in EN, got {fb_en!r}")
                adb_txt_en = (page.locator('a[data-companion-id="android-adb-installer"]').text_content() or "").strip()
                if adb_txt_en != "ADB Installer":
                    errors.append(f"Expected EN ADB button label 'ADB Installer', got {adb_txt_en!r}")
                page.click('[data-theme-set="light"]')
                page.evaluate("() => window.scrollTo({top: 0, behavior: 'instant'})")
                page.wait_for_timeout(150)
                light_bg = page.evaluate("() => window.getComputedStyle(document.body).backgroundColor")
                if light_bg != "rgb(250, 250, 250)":
                    errors.append(f"Expected Dion light canvas rgb(250, 250, 250), got {light_bg}")
                page.screenshot(path=str(OUT_DIR / "portal-en-light-1440.png"), full_page=True)
                page.close()
            finally:
                browser.close()
    finally:
        httpd.shutdown()

    if errors:
        print("PORTAL QA FAILED:")
        for e in errors:
            print("  -", e)
        return 1

    print(f"PORTAL QA PASSED (5 viewports, online/offline states, themes, RTL/LTR, encoder vector). Screenshots: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(run_qa())
