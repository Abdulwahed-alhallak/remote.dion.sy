#!/usr/bin/env python3
"""
Idempotent Dion Remote white-label patcher for pinned RustDesk 1.5.5 source trees.

Applies:
  - Dion Remote identity (app name, org, bundle ID, Windows Runner.rc, Android manifest/gradle)
  - Hardcoded self-hosted rendezvous server, API server, and Ed25519 public key
  - Dion Creative 1.7.0 monochrome theme tokens in Flutter MyTheme + dion_design_system.dart
  - Official Dion Remote icons/SVGs generated from branding.dion.sy
  - Polished Arabic brand strings in src/lang/ar.rs (values only, lookup keys preserved)
  - AGPL-3.0 attribution notice (NOTICE-DION-REMOTE.txt)

Usage:
  python client/scripts/apply-dion-branding.py \
    --source-dir /path/to/rustdesk-1.5.5 \
    --rendezvous-server remote.dion.sy \
    --api-server https://remote.dion.sy \
    --pub-key "<id_ed25519.pub>"
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CONFIG = ROOT / "client" / "brand.config.json"
ICONS_DIR = ROOT / "branding" / "icons"
FLUTTER_DION_LIB = ROOT / "branding" / "design-system" / "lib" / "dion_design_system.dart"

MOJIBAKE_RE = re.compile(r"\uFFFD|طھط|ط§ظ„|ط¹ظ„|ظ…ط")


def replace_exact_or_already_done(
    text: str,
    pattern: str,
    replacement: str,
    already_marker: str,
    label: str,
    flags: int = 0,
) -> tuple[str, bool]:
    """Apply regex replacement once; succeed idempotently if already_marker exists."""
    updated, count = re.subn(pattern, replacement, text, count=1, flags=flags)
    if count == 1:
        return updated, True
    if already_marker in text:
        return text, False
    raise RuntimeError(f"Patch anchor not found for {label}: {pattern}")


def patch_hbb_common_config(
    source_dir: Path,
    cfg: dict,
    rendezvous_server: str,
    pub_key: str,
) -> list[str]:
    changed: list[str] = []
    target = source_dir / "libs" / "hbb_common" / "src" / "config.rs"
    if not target.exists():
        raise FileNotFoundError(f"Missing required file: {target}")
    text = target.read_text(encoding="utf-8")
    original = text

    org = cfg["org"]
    app_name = cfg["appName"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", app_name):
        raise ValueError(
            f"appName {app_name!r} must match RustDesk 1.5.5 rule ^[A-Za-z0-9][A-Za-z0-9_-]*$ (no spaces)."
        )

    text, _ = replace_exact_or_already_done(
        text,
        r'pub static ref ORG: RwLock<String> = RwLock::new\("[^"]+"\.to_owned\(\)\);',
        f'pub static ref ORG: RwLock<String> = RwLock::new("{org}".to_owned());',
        f'RwLock::new("{org}".to_owned())',
        "ORG",
    )
    text, _ = replace_exact_or_already_done(
        text,
        r'pub static ref APP_NAME: RwLock<String> = RwLock::new\("[^"]+"\.to_owned\(\)\);',
        f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{app_name}".to_owned());',
        f'RwLock::new("{app_name}".to_owned())',
        "APP_NAME",
    )
    text, _ = replace_exact_or_already_done(
        text,
        r'pub const RENDEZVOUS_SERVERS: &\[&str\]\s*=\s*&\[[^\]]+\];',
        f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{rendezvous_server}"];',
        f'&["{rendezvous_server}"]',
        "RENDEZVOUS_SERVERS",
    )
    text, _ = replace_exact_or_already_done(
        text,
        r'pub const RS_PUB_KEY: &str = "[^"]*";',
        f'pub const RS_PUB_KEY: &str = "{pub_key}";',
        f'pub const RS_PUB_KEY: &str = "{pub_key}";',
        "RS_PUB_KEY",
    )

    if text != original:
        changed.append(str(target.relative_to(source_dir)))
        target.write_text(text, encoding="utf-8")
    return changed


def patch_common_rs(source_dir: Path, api_server: str) -> list[str]:
    target = source_dir / "src" / "common.rs"
    if not target.exists():
        raise FileNotFoundError(f"Missing required file: {target}")
    text = target.read_text(encoding="utf-8")
    original = text

    clean_api = api_server.rstrip("/")
    text, _ = replace_exact_or_already_done(
        text,
        r'"https://admin\.rustdesk\.com"\.to_owned\(\)',
        f'"{clean_api}".to_owned()',
        f'"{clean_api}".to_owned()',
        "default API server in get_api_server_",
    )

    if text != original:
        target.write_text(text, encoding="utf-8")
        return [str(target.relative_to(source_dir))]
    return []


def patch_flutter_theme(source_dir: Path, cfg: dict) -> list[str]:
    changed: list[str] = []
    target = source_dir / "flutter" / "lib" / "common.dart"
    if not target.exists():
        raise FileNotFoundError(f"Missing required file: {target}")
    text = target.read_text(encoding="utf-8")
    original = text

    t = cfg["theme"]
    replacements = [
        ("grayBg", r"static const Color grayBg = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color grayBg = Color({t['lightCanvas']});"),
        ("accent", r"static const Color accent = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color accent = Color({t['lightAction']});"),
        ("accent50", r"static const Color accent50 = Color\(0x[0-9A-Fa-f]{8}\);", "static const Color accent50 = Color(0x77171717);"),
        ("accent80", r"static const Color accent80 = Color\(0x[0-9A-Fa-f]{8}\);", "static const Color accent80 = Color(0xAA171717);"),
        ("canvasColor", r"static const Color canvasColor = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color canvasColor = Color({t['darkCanvas']});"),
        ("border", r"static const Color border = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color border = Color({t['lightBorder']});"),
        ("idColor", r"static const Color idColor = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color idColor = Color({t['lightIdColor']});"),
        ("button", r"static const Color button = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color button = Color({t['lightAction']});"),
    ]
    for label, pat, rep in replacements:
        text, _ = replace_exact_or_already_done(text, pat, rep, rep, f"MyTheme.{label}")

    text = text.replace(
        "primary: Colors.blue, secondary: accent, background: grayBg",
        f"primary: Color({t['lightAction']}), secondary: accent, background: grayBg",
    )
    text = text.replace(
        "primary: Colors.blue,\n      secondary: accent,\n      background: Color(0xFF24252B),",
        f"primary: Color({t['darkAction']}),\n      secondary: Color({t['darkAction']}),\n      background: Color({t['darkSurface']}),",
    )
    text = text.replace("cardColor: Color(0xFF24252B),", f"cardColor: Color({t['darkSurface']}),")
    text = text.replace(
        "scaffoldBackgroundColor: Color(0xFF18191E),\n    dialogBackgroundColor: Color(0xFF18191E),",
        f"scaffoldBackgroundColor: Color({t['darkCanvas']}),\n    dialogBackgroundColor: Color({t['darkSurface']}),",
    )
    text = text.replace(
        "side: BorderSide(\n          width: 1,\n          color: Color(0xFF24252B),",
        "side: BorderSide(\n          width: 1,\n          color: Color(0xFF393939),",
    )
    text = text.replace("fillColor: Color(0xFF24252B),", "fillColor: Color(0xFF1F1F1F),")
    text = text.replace(
        "elevatedButtonTheme: ElevatedButtonThemeData(\n      style: ElevatedButton.styleFrom(\n        backgroundColor: MyTheme.accent,\n        foregroundColor: Colors.white,",
        f"elevatedButtonTheme: ElevatedButtonThemeData(\n      style: ElevatedButton.styleFrom(\n        backgroundColor: Color({t['darkAction']}),\n        foregroundColor: Color({t['darkTextOnAction']}),",
    )
    text = text.replace(
        "labelLarge: TextStyle(\n        fontSize: 16.0,\n        fontWeight: FontWeight.bold,\n        color: accent80,",
        "labelLarge: TextStyle(\n        fontSize: 16.0,\n        fontWeight: FontWeight.bold,\n        color: Color(0xFFF5F5F5),",
    )
    text = text.replace(
        "outlinedButtonTheme: OutlinedButtonThemeData(\n      style: OutlinedButton.styleFrom(\n        backgroundColor: Color(0xFF24252B),",
        "outlinedButtonTheme: OutlinedButtonThemeData(\n      style: OutlinedButton.styleFrom(\n        backgroundColor: Color(0xFF1F1F1F),",
    )

    if text != original:
        target.write_text(text, encoding="utf-8")
        changed.append(str(target.relative_to(source_dir)))

    # Ensure mobile Remote ID field follows active theme primary contrast
    mob_conn = source_dir / "flutter" / "lib" / "mobile" / "pages" / "connection_page.dart"
    if mob_conn.exists():
        mc = mob_conn.read_text(encoding="utf-8")
        mc_orig = mc
        mc = mc.replace(
            "style: const TextStyle(\n                          fontFamily: 'WorkSans',\n                          fontWeight: FontWeight.bold,\n                          fontSize: 30,\n                          color: MyTheme.idColor,",
            "style: TextStyle(\n                          fontFamily: 'WorkSans',\n                          fontWeight: FontWeight.bold,\n                          fontSize: 30,\n                          color: Theme.of(context).colorScheme.primary,",
        )
        if mc != mc_orig:
            mob_conn.write_text(mc, encoding="utf-8")
            changed.append(str(mob_conn.relative_to(source_dir)))

    if FLUTTER_DION_LIB.exists():
        dst = source_dir / "flutter" / "lib" / "dion_design_system.dart"
        shutil.copy2(FLUTTER_DION_LIB, dst)
        changed.append(str(dst.relative_to(source_dir)))
    return changed


def patch_windows_runner(source_dir: Path, cfg: dict) -> list[str]:
    changed: list[str] = []
    target = source_dir / "flutter" / "windows" / "runner" / "Runner.rc"
    if not target.exists():
        raise FileNotFoundError(f"Missing required file: {target}")
    text = target.read_text(encoding="utf-8")
    original = text

    app_name = cfg.get("appNameDisplay", cfg["appName"])
    company = cfg["company"]
    slug = cfg["slug"]
    notice = f"{app_name} (based on RustDesk, AGPL-3.0)"

    pairs = [
        ("CompanyName", r'(VALUE "CompanyName", )"[^"]+"', rf'\1"{company}"', f'VALUE "CompanyName", "{company}"'),
        ("FileDescription", r'(VALUE "FileDescription", )"[^"]+"', rf'\1"{app_name}"', f'VALUE "FileDescription", "{app_name}"'),
        ("InternalName", r'(VALUE "InternalName", )"[^"]+"', rf'\1"{slug}"', f'VALUE "InternalName", "{slug}"'),
        ("LegalCopyright", r'(VALUE "LegalCopyright", )"[^"]+"', rf'\1"{notice}"', f'VALUE "LegalCopyright", "{notice}"'),
        ("OriginalFilename", r'(VALUE "OriginalFilename", )"[^"]+"', rf'\1"{slug}.exe"', f'VALUE "OriginalFilename", "{slug}.exe"'),
        ("ProductName", r'(VALUE "ProductName", )"[^"]+"', rf'\1"{app_name}"', f'VALUE "ProductName", "{app_name}"'),
    ]
    for label, pat, rep, marker in pairs:
        text, _ = replace_exact_or_already_done(text, pat, rep, marker, f"Runner.rc.{label}")

    if text != original:
        target.write_text(text, encoding="utf-8")
        changed.append(str(target.relative_to(source_dir)))

    win_rs = source_dir / "src" / "platform" / "windows.rs"
    install_sub = cfg.get("windowsInstallDir", "DionOne\\DionRemote").replace("\\", "\\\\")
    if win_rs.exists():
        wtext = win_rs.read_text(encoding="utf-8")
        worig = wtext
        wrep = f'format!("{{}}\\\\{install_sub}", pf)'
        wtext, count = re.subn(
            r'format!\("\{\}\\\\{\}", pf, crate::get_app_name\(\)\)',
            lambda _: wrep,
            wtext,
            count=1,
        )
        if count == 0 and wrep not in wtext:
            raise RuntimeError("Patch anchor not found for windows.rs.get_default_install_path")
        if wtext != worig:
            win_rs.write_text(wtext, encoding="utf-8")
            changed.append(str(win_rs.relative_to(source_dir)))

    return changed


def patch_android(source_dir: Path, cfg: dict) -> list[str]:
    changed: list[str] = []
    app_id = cfg["applicationId"]
    app_name = cfg.get("appNameDisplay", cfg["appName"])

    gradle = source_dir / "flutter" / "android" / "app" / "build.gradle"
    if not gradle.exists():
        raise FileNotFoundError(f"Missing required file: {gradle}")
    gtext = gradle.read_text(encoding="utf-8")
    gorig = gtext
    gtext, _ = replace_exact_or_already_done(
        gtext,
        r'namespace\s+"[^"]+"',
        f'namespace "{app_id}"',
        f'namespace "{app_id}"',
        "android.namespace",
    )
    gtext, _ = replace_exact_or_already_done(
        gtext,
        r'applicationId\s+"[^"]+"',
        f'applicationId "{app_id}"',
        f'applicationId "{app_id}"',
        "android.applicationId",
    )
    if gtext != gorig:
        gradle.write_text(gtext, encoding="utf-8")
        changed.append(str(gradle.relative_to(source_dir)))

    manifest = source_dir / "flutter" / "android" / "app" / "src" / "main" / "AndroidManifest.xml"
    if not manifest.exists():
        raise FileNotFoundError(f"Missing required file: {manifest}")
    mtext = manifest.read_text(encoding="utf-8")
    morig = mtext
    mtext, _ = replace_exact_or_already_done(
        mtext,
        r'android:label="(?:RustDesk|' + re.escape(app_name) + r')"',
        f'android:label="{app_name}"',
        f'android:label="{app_name}"',
        "AndroidManifest.appLabel",
    )
    mtext = mtext.replace('android:label="RustDesk Input"', f'android:label="{app_name} Input"')
    if mtext != morig:
        manifest.write_text(mtext, encoding="utf-8")
        changed.append(str(manifest.relative_to(source_dir)))
    return changed


def patch_english_and_ui_links(source_dir: Path, cfg: dict) -> list[str]:
    changed: list[str] = []
    app_name = cfg.get("appNameDisplay", cfg["appName"])
    website = cfg["websiteUrl"].rstrip("/")

    # Patch English display values only (never mutate lookup keys)
    en_rs = source_dir / "src" / "lang" / "en.rs"
    if en_rs.exists():
        text = en_rs.read_text(encoding="utf-8")
        original = text
        entry_re = re.compile(r'(\(\s*"(?:[^"\\]|\\.)*"\s*,\s*")((?:[^"\\]|\\.)*)("\s*\))')

        def sub_en_val(match: re.Match[str]) -> str:
            val = match.group(2)
            val = val.replace("the RustDesk network", f"the {app_name} server")
            val = val.replace("RustDesk Pro", app_name)
            val = val.replace("RustDesk", app_name)
            return f"{match.group(1)}{val}{match.group(3)}"

        text = entry_re.sub(sub_en_val, text)
        if text != original:
            en_rs.write_text(text, encoding="utf-8")
            changed.append(str(en_rs.relative_to(source_dir)))

    # Patch hardcoded title in desktop tab bar
    tabbar = source_dir / "flutter" / "lib" / "desktop" / "widgets" / "tabbar_widget.dart"
    if tabbar.exists():
        ttext = tabbar.read_text(encoding="utf-8")
        torig = ttext
        ttext = ttext.replace('const Text(\n                              "RustDesk",', f'const Text(\n                              "{app_name}",')
        ttext = ttext.replace('child: const Text(\n                              "RustDesk",', f'child: const Text(\n                              "{app_name}",')
        if ttext != torig:
            tabbar.write_text(ttext, encoding="utf-8")
            changed.append(str(tabbar.relative_to(source_dir)))

    # Replace hardcoded rustdesk.com UI links with Dion Remote portal
    link_targets = [
        "flutter/lib/common.dart",
        "flutter/lib/desktop/pages/connection_page.dart",
        "flutter/lib/desktop/pages/desktop_home_page.dart",
        "flutter/lib/desktop/pages/desktop_setting_page.dart",
        "flutter/lib/desktop/pages/install_page.dart",
        "flutter/lib/mobile/pages/connection_page.dart",
        "flutter/lib/mobile/pages/settings_page.dart",
    ]
    for rel in link_targets:
        fp = source_dir / rel
        if not fp.exists():
            continue
        ftext = fp.read_text(encoding="utf-8")
        forig = ftext
        ftext = re.sub(r"https://rustdesk\.com(?:/[^\s'\")]*)?", website, ftext)
        ftext = ftext.replace("'rustdesk.com'", f"'{cfg['domain']}'")
        if ftext != forig:
            fp.write_text(ftext, encoding="utf-8")
            changed.append(rel)

    return changed


def patch_arabic_strings(source_dir: Path, cfg: dict) -> list[str]:
    target = source_dir / "src" / "lang" / "ar.rs"
    if not target.exists():
        raise FileNotFoundError(f"Missing required file: {target}")
    text = target.read_text(encoding="utf-8")
    original = text
    app_name_ar = cfg["appNameAr"]

    # Replace ONLY inside the second tuple element (Arabic value), never touching English lookup keys
    entry_re = re.compile(r'(\(\s*"(?:[^"\\]|\\.)*"\s*,\s*")((?:[^"\\]|\\.)*)("\s*\))')

    def sub_value(match: re.Match[str]) -> str:
        val = match.group(2)
        val = val.replace("RustDesk Pro", app_name_ar)
        val = val.replace("RustDesk", app_name_ar)
        val = val.replace("شبكة دايون ريموت", "خادم دايون ريموت")
        return f"{match.group(1)}{val}{match.group(3)}"

    text = entry_re.sub(sub_value, text)

    if MOJIBAKE_RE.search(text):
        raise RuntimeError("Mojibake detected in patched src/lang/ar.rs")

    if text != original:
        target.write_text(text, encoding="utf-8")
        return [str(target.relative_to(source_dir))]
    return []


def copy_brand_icons(source_dir: Path) -> list[str]:
    copied: list[str] = []
    mappings = [
        ("dion-remote.ico", "res/icon.ico"),
        ("tray-icon.ico", "res/tray-icon.ico"),
        ("icon-256.png", "res/icon.png"),
        ("icon-32.png", "res/32x32.png"),
        ("icon-64.png", "res/64x64.png"),
        ("icon-128.png", "res/128x128.png"),
        ("icon-256.png", "res/128x128@2x.png"),
        ("dion-remote-icon.svg", "res/logo.svg"),
        ("dion-remote-header.svg", "res/logo-header.svg"),
        ("dion-remote-icon.svg", "flutter/assets/icon.svg"),
        ("dion-remote.ico", "flutter/windows/runner/resources/app_icon.ico"),
        ("icon-48.png", "flutter/android/app/src/main/res/mipmap-mdpi/ic_launcher.png"),
        ("icon-64.png", "flutter/android/app/src/main/res/mipmap-hdpi/ic_launcher.png"),
        ("icon-128.png", "flutter/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png"),
        ("icon-192.png", "flutter/android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png"),
        ("icon-256.png", "flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png"),
    ]
    for src_name, dst_rel in mappings:
        src = ICONS_DIR / src_name
        if not src.exists():
            raise FileNotFoundError(f"Missing generated Dion icon: {src}")
        dst = source_dir / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(dst_rel)
    return copied


def write_agpl_notice(source_dir: Path, cfg: dict) -> list[str]:
    notice = source_dir / "NOTICE-DION-REMOTE.txt"
    content = (
        f"{cfg['appName']} ({cfg['appNameAr']})\n"
        f"Custom branded build based on open-source RustDesk {cfg['upstream']['tag']}.\n"
        f"License: {cfg['upstream']['license']}\n"
        f"Source: {cfg['sourceRepoUrl']}\n"
        f"Upstream: https://github.com/rustdesk/rustdesk\n"
        "This software is not an official release of RustDesk.\n"
    )
    notice.write_text(content, encoding="utf-8")
    return ["NOTICE-DION-REMOTE.txt"]


def apply_branding(
    source_dir: Path,
    config_path: Path,
    rendezvous_server: str,
    api_server: str,
    pub_key: str,
    skip_icons: bool = False,
) -> dict[str, list[str]]:
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    if not pub_key or len(pub_key.strip()) < 16:
        raise ValueError("A valid server Ed25519 public key (--pub-key) is required.")
    if not rendezvous_server.strip():
        raise ValueError("--rendezvous-server must not be empty.")
    if not api_server.strip().startswith(("https://", "http://")):
        raise ValueError("--api-server must start with https:// or http://.")

    report: dict[str, list[str]] = {}
    report["hbb_common"] = patch_hbb_common_config(source_dir, cfg, rendezvous_server.strip(), pub_key.strip())
    report["common_rs"] = patch_common_rs(source_dir, api_server.strip())
    report["flutter_theme"] = patch_flutter_theme(source_dir, cfg)
    report["windows"] = patch_windows_runner(source_dir, cfg)
    report["android"] = patch_android(source_dir, cfg)
    report["arabic"] = patch_arabic_strings(source_dir, cfg)
    report["ui_brand"] = patch_english_and_ui_links(source_dir, cfg)
    report["icons"] = [] if skip_icons else copy_brand_icons(source_dir)
    report["notice"] = write_agpl_notice(source_dir, cfg)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply Dion Remote branding to RustDesk 1.5.5 source tree")
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--rendezvous-server", default="remote.dion.sy")
    parser.add_argument("--api-server", default="https://remote.dion.sy")
    parser.add_argument("--pub-key", required=True)
    parser.add_argument("--skip-icons", action="store_true")
    args = parser.parse_args()

    report = apply_branding(
        args.source_dir.resolve(),
        args.config.resolve(),
        args.rendezvous_server,
        args.api_server,
        args.pub_key,
        skip_icons=args.skip_icons,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
