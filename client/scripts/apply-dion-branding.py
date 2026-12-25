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
    # Keep namespace matching Kotlin/JNI package com.carriez.flutter_hbb while branding applicationId
    gtext, _ = replace_exact_or_already_done(
        gtext,
        r'namespace\s+"[^"]+"',
        'namespace "com.carriez.flutter_hbb"',
        'namespace "com.carriez.flutter_hbb"',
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
    mtext = re.sub(r'\s+package="com\.carriez\.flutter_hbb"', "", mtext)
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

    # Brand Android adaptive icon background, colors, strings, and floating/check drawables
    res_dir = source_dir / "flutter" / "android" / "app" / "src" / "main" / "res"
    if res_dir.exists():
        xml_updates = {
            "values/ic_launcher_background.xml": (
                '<?xml version="1.0" encoding="utf-8"?>\n'
                "<resources>\n"
                '    <color name="ic_launcher_background">#0A0A0C</color>\n'
                "</resources>\n"
            ),
            "values/colors.xml": (
                '<?xml version="1.0" encoding="utf-8"?>\n'
                "<resources>\n"
                '    <color name="primary">#FF171717</color>\n'
                "</resources>\n"
            ),
            "values/strings.xml": (
                "<resources>\n"
                f'    <string name="app_name">{app_name}</string>\n'
                f'    <string name="accessibility_service_description">Allow other devices to control your phone using virtual touch, when {app_name} screen sharing is established</string>\n'
                f'    <string name="foreground_service_special_use_subtype">Keeps the {app_name} remote desktop host available for authorized unattended connections and foreground notifications without starting screen capture before user approval.</string>\n'
                "</resources>\n"
            ),
            "drawable/check_blue.xml": (
                '<vector android:height="24dp" android:tint="#171717"\n'
                '    android:viewportHeight="24" android:viewportWidth="24"\n'
                '    android:width="24dp" xmlns:android="http://schemas.android.com/apk/res/android">\n'
                '    <path android:fillColor="@android:color/white" android:pathData="M9,16.17L4.83,12l-1.42,1.41L9,19 21,7l-1.41,-1.41z"/>\n'
                "</vector>\n"
            ),
            "drawable/floating_window.xml": (
                '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="320dp" android:height="320dp" android:viewportWidth="32" android:viewportHeight="32">\n'
                '    <path android:fillColor="#0A0A0C" android:strokeColor="#393939" android:strokeWidth="1" android:pathData="M16,0.5A15.5,15.5 0,1 1,15.999 0.5z"/>\n'
                '    <path android:fillColor="#00000000" android:strokeColor="#FFFFFF" android:strokeWidth="1.5" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M15,9.5H10a1.6,1.6 0,0 0,-1.6 1.6v6.8a1.6,1.6 0,0 0,1.6 1.6h10.4a1.6,1.6 0,0 0,1.6 -1.6v-2.4M15.2,19.5v2.4M12.4,21.9h5.6M18,11.1a2.5,2.5 0,0 1,2.5 2.5M18,8.6a5,5 0,0 1,5 5M18,13.6h0.1"/>\n'
                "</vector>\n"
            ),
        }
        for rel, content in xml_updates.items():
            fp = res_dir / rel
            if fp.exists():
                cur = fp.read_text(encoding="utf-8")
                if cur != content:
                    fp.write_text(content, encoding="utf-8")
                    changed.append(str(fp.relative_to(source_dir)))

    # Brand mobile AppBar title ("Dion Remote" with space)
    mob_home = source_dir / "flutter" / "lib" / "mobile" / "pages" / "home_page.dart"
    if mob_home.exists():
        htext = mob_home.read_text(encoding="utf-8")
        horig = htext
        htext = htext.replace("return Text(bind.mainGetAppNameSync());", f'return const Text("{app_name}");')
        htext = htext.replace(
            'title: Text("${bind.mainGetAppNameSync()} (Preview)"),',
            f'title: const Text("{app_name} (Preview)"),',
        )
        if htext != horig:
            mob_home.write_text(htext, encoding="utf-8")
            changed.append(str(mob_home.relative_to(source_dir)))

    # Restyle mobile ScamWarningDialog to Dion monochrome tokens while keeping anti-scam notice intact
    mob_srv = source_dir / "flutter" / "lib" / "mobile" / "pages" / "server_page.dart"
    if mob_srv.exists():
        stext = mob_srv.read_text(encoding="utf-8")
        sorig = stext
        marker = "// dion-monochrome-scam-dialog"
        if marker not in stext:
            new_build = """  @override
  Widget build(BuildContext context) {
    // dion-monochrome-scam-dialog
    final isButtonLocked = _countdown > 0;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final surface = isDark ? const Color(0xFF171717) : const Color(0xFFFFFFFF);
    final borderColor = isDark ? const Color(0xFF393939) : const Color(0xFFDADADA);
    final fgPrimary = isDark ? const Color(0xFFF5F5F5) : const Color(0xFF171717);
    final fgSecondary = isDark ? const Color(0xFFD4D4D4) : const Color(0xFF404040);
    final actionBg = isDark ? const Color(0xFFF2F2F2) : const Color(0xFF171717);
    final actionFg = isDark ? const Color(0xFF171717) : const Color(0xFFFFFFFF);

    return AlertDialog(
      backgroundColor: Colors.transparent,
      contentPadding: EdgeInsets.zero,
      content: SingleChildScrollView(
        child: Container(
          decoration: BoxDecoration(
            color: surface,
            borderRadius: BorderRadius.circular(16.0),
            border: Border.all(color: borderColor, width: 1.0),
          ),
          padding: const EdgeInsets.all(22.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.warning_amber_rounded, color: fgPrimary, size: 22),
                  const SizedBox(width: 8),
                  Text(
                    translate("Warning"),
                    style: TextStyle(
                      color: fgPrimary,
                      fontWeight: FontWeight.w700,
                      fontSize: 18.0,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Text(
                translate("scam_title"),
                style: TextStyle(
                  color: fgPrimary,
                  fontWeight: FontWeight.w700,
                  fontSize: 19.0,
                ),
              ),
              const SizedBox(height: 12),
              Text(
                "${translate("scam_text1")}\\n\\n${translate("scam_text2")}",
                style: TextStyle(
                  color: fgSecondary,
                  fontWeight: FontWeight.w400,
                  fontSize: 14.5,
                  height: 1.45,
                ),
              ),
              const SizedBox(height: 12),
              Row(
                children: <Widget>[
                  Checkbox(
                    value: show_warning,
                    activeColor: actionBg,
                    checkColor: actionFg,
                    side: BorderSide(color: borderColor, width: 1.4),
                    onChanged: (value) {
                      setState(() {
                        show_warning = value!;
                      });
                    },
                  ),
                  Expanded(
                    child: Text(
                      translate("Don't show again"),
                      style: TextStyle(
                        color: fgPrimary,
                        fontWeight: FontWeight.w500,
                        fontSize: 14.0,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                mainAxisAlignment: MainAxisAlignment.end,
                children: [
                  OutlinedButton(
                    onPressed: () {
                      Navigator.of(context).pop();
                    },
                    style: OutlinedButton.styleFrom(
                      foregroundColor: fgPrimary,
                      side: BorderSide(color: borderColor, width: 1.0),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10.0),
                      ),
                    ),
                    child: Text(
                      translate("Decline"),
                      style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.0),
                    ),
                  ),
                  const SizedBox(width: 10),
                  ElevatedButton(
                    onPressed: isButtonLocked
                        ? null
                        : () {
                            Navigator.of(context).pop();
                            _serverModel.toggleService();
                            if (show_warning) {
                              bind.mainSetLocalOption(
                                  key: "show-scam-warning", value: "N");
                            }
                          },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: actionBg,
                      foregroundColor: actionFg,
                      elevation: 0,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10.0),
                      ),
                    ),
                    child: Text(
                      isButtonLocked
                          ? "${translate("I Agree")} (${_countdown}s)"
                          : translate("I Agree"),
                      style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.0),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }"""
            pat = r"  @override\r?\n  Widget build\(BuildContext context\) \{\r?\n    final isButtonLocked = _countdown > 0;[\s\S]*?contentPadding: EdgeInsets\.all\(0\.0\),\r?\n    \);\r?\n  \}"
            stext, count = re.subn(pat, lambda _: new_build, stext, count=1)
            if count != 1:
                raise RuntimeError("Patch anchor not found for mobile ScamWarningDialog build()")
        if stext != sorig:
            mob_srv.write_text(stext, encoding="utf-8")
            changed.append(str(mob_srv.relative_to(source_dir)))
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

    # Copy Android adaptive foreground, round, and monochrome notification icons
    android_icons = ICONS_DIR / "android"
    if android_icons.exists():
        for src in sorted(android_icons.rglob("*.png")):
            rel = src.relative_to(android_icons).as_posix()
            dst_rel = f"flutter/android/app/src/main/res/{rel}"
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


def patch_smart_lan(source_dir: Path) -> list[str]:
    """Enable direct-server by default, subnet-directed LAN discovery, and E2EE LAN auto-routing."""
    changed: list[str] = []

    # 1. Default direct-server to enabled ("" -> true, explicit "N" still disables)
    cfg_rs = source_dir / "libs" / "hbb_common" / "src" / "config.rs"
    if cfg_rs.exists():
        text = cfg_rs.read_text(encoding="utf-8")
        orig = text
        marker = "// dion-smart-lan: direct-server defaults true"
        if marker not in text:
            text, count = re.subn(
                r'([ \t]*)\|\| option == keys::OPTION_DIRECT_SERVER\r?\n',
                rf"\1{marker}\n",
                text,
                count=1,
            )
            if count != 1:
                raise RuntimeError("Patch anchor not found for config.rs OPTION_DIRECT_SERVER default")
        if text != orig:
            cfg_rs.write_text(text, encoding="utf-8")
            changed.append(str(cfg_rs.relative_to(source_dir)))

    # 2. Keep Dart option2bool / bool2option in sync with config.rs
    common_dart = source_dir / "flutter" / "lib" / "common.dart"
    if common_dart.exists():
        text = common_dart.read_text(encoding="utf-8")
        orig = text
        marker = "// dion-smart-lan: kOptionDirectServer defaults true"
        if marker not in text:
            text, n1 = re.subn(
                r'([ \t]*)option == kOptionDirectServer \|\|\r?\n',
                rf"\1{marker}\n",
                text,
                count=2,
            )
            if n1 != 2:
                raise RuntimeError(f"Expected 2 kOptionDirectServer anchors in common.dart, found {n1}")
        if text != orig:
            common_dart.write_text(text, encoding="utf-8")
            changed.append(str(common_dart.relative_to(source_dir)))

    # 3. Trigger LAN discovery once when desktop connection page opens
    conn_dart = source_dir / "flutter" / "lib" / "desktop" / "pages" / "connection_page.dart"
    if conn_dart.exists():
        text = conn_dart.read_text(encoding="utf-8")
        orig = text
        marker = "bind.mainDiscover(); // dion-smart-lan"
        if marker not in text:
            text, count = re.subn(
                r"(_allPeersLoader\.init\(setState\);)",
                rf"\1\n    {marker}",
                text,
                count=1,
            )
            if count != 1:
                raise RuntimeError("Patch anchor not found for connection_page.dart auto-discover")
        if text != orig:
            conn_dart.write_text(text, encoding="utf-8")
            changed.append(str(conn_dart.relative_to(source_dir)))

    # 4. Upgrade src/lan.rs with subnet-directed broadcasts (skips VPN /32 & APIPA) + async find_peer_lan_ip
    lan_rs = source_dir / "src" / "lan.rs"
    if lan_rs.exists():
        text = lan_rs.read_text(encoding="utf-8")
        orig = text
        marker = "pub async fn find_peer_lan_ip("
        if marker not in text:
            # Handle AddrInUse gracefully in start_listening so portable clients stay quiet alongside service
            old_bind = "    let socket = std::net::UdpSocket::bind(addr)?;"
            new_bind = """    let socket = match std::net::UdpSocket::bind(addr) {
        Ok(s) => s,
        Err(err) if err.kind() == std::io::ErrorKind::AddrInUse => {
            log::debug!("lan discovery listener already bound on {}", addr);
            return Ok(());
        }
        Err(err) => return Err(err.into()),
    };"""
            if old_bind not in text:
                raise RuntimeError("Patch anchor not found for lan.rs start_listening bind")
            text = text.replace(old_bind, new_bind, 1)

            # Replace create_broadcast_sockets + send_query with subnet-directed broadcast logic
            start_anchor = "fn create_broadcast_sockets() -> Vec<UdpSocket> {"
            end_anchor = "fn wait_response("
            if start_anchor not in text or end_anchor not in text:
                raise RuntimeError("Patch anchor not found for lan.rs broadcast helpers")
            s_idx = text.index(start_anchor)
            e_idx = text.index(end_anchor)
            new_block = """fn subnet_broadcast(addr: Ipv4Addr, netmask: Ipv4Addr) -> Option<Ipv4Addr> {
    let mask = u32::from(netmask);
    if mask == 0 || mask == u32::MAX {
        return None;
    }
    if addr.is_loopback() || addr.is_unspecified() || addr.is_link_local() || addr.is_multicast() {
        return None;
    }
    Some(Ipv4Addr::from((u32::from(addr) & mask) | !mask))
}

fn create_broadcast_targets() -> Vec<(UdpSocket, Vec<Ipv4Addr>)> {
    let mut targets = Vec::new();
    let mut seen_addrs = HashSet::new();
    #[cfg(not(any(target_os = "ios")))]
    for interface in default_net::get_interfaces() {
        for ipv4 in &interface.ipv4 {
            if let Some(bcast) = subnet_broadcast(ipv4.addr, ipv4.netmask) {
                if seen_addrs.insert(ipv4.addr) {
                    if let Ok(s) = UdpSocket::bind(SocketAddr::from((ipv4.addr, 0))) {
                        if s.set_broadcast(true).is_ok() {
                            let mut dests = vec![bcast];
                            if bcast != Ipv4Addr::BROADCAST {
                                dests.push(Ipv4Addr::BROADCAST);
                            }
                            targets.push((s, dests));
                        }
                    }
                }
            }
        }
    }
    if targets.is_empty() {
        if let Ok(s) = UdpSocket::bind(SocketAddr::from((Ipv4Addr::UNSPECIFIED, 0))) {
            if s.set_broadcast(true).is_ok() {
                targets.push((s, vec![Ipv4Addr::BROADCAST]));
            }
        }
    }
    targets
}

fn build_ping_packet() -> ResultType<Vec<u8>> {
    let mut msg_out = Message::new();
    #[cfg(any(target_os = "android", target_os = "ios"))]
    let id = crate::ui_interface::get_id();
    #[cfg(not(any(target_os = "android", target_os = "ios")))]
    let id = Config::get_id();
    let peer = PeerDiscovery {
        cmd: "ping".to_owned(),
        id,
        ..Default::default()
    };
    msg_out.set_peer_discovery(peer);
    Ok(msg_out.write_to_bytes()?)
}

fn send_query() -> ResultType<Vec<UdpSocket>> {
    let targets = create_broadcast_targets();
    if targets.is_empty() {
        bail!("Found no bindable ipv4 addresses");
    }
    let out = build_ping_packet()?;
    let port = get_broadcast_port();
    let mut sockets = Vec::with_capacity(targets.len());
    for (socket, dests) in targets {
        for dest in dests {
            allow_err!(socket.send_to(&out, SocketAddr::from((dest, port))));
        }
        sockets.push(socket);
    }
    log::info!("discover ping sent");
    Ok(sockets)
}

struct DropAbort(Vec<tokio::task::JoinHandle<()>>);
impl Drop for DropAbort {
    fn drop(&mut self) {
        for h in self.0.drain(..) {
            h.abort();
        }
    }
}

pub async fn find_peer_lan_ip(target_id: &str, timeout_ms: u64) -> Option<String> {
    if !config::option2bool(
        "enable-lan-discovery",
        &Config::get_option("enable-lan-discovery"),
    ) {
        return None;
    }
    if target_id.is_empty() || !crate::common::is_valid_untrusted_peer_id(target_id) {
        return None;
    }
    let self_id = Config::get_id();
    if target_id == self_id {
        return None;
    }
    let targets = create_broadcast_targets();
    if targets.is_empty() {
        return None;
    }
    let out = build_ping_packet().ok()?;
    let port = get_broadcast_port();
    let mut cached_ips = Vec::new();
    for peer in &config::LanPeers::load().peers {
        if peer.id == target_id {
            for ip_str in peer.ip_mac.keys() {
                if let Ok(ip) = ip_str.parse::<Ipv4Addr>() {
                    if !ip.is_loopback() && !ip.is_unspecified() && !ip.is_link_local() {
                        cached_ips.push(ip);
                    }
                }
            }
        }
    }

    let (tx, mut rx) = unbounded_channel::<(String, PeerDiscovery)>();
    let mut handles = Vec::new();
    for (std_sock, dests) in targets {
        if std_sock.set_nonblocking(true).is_err() {
            continue;
        }
        let Ok(sock) = tokio::net::UdpSocket::from_std(std_sock) else {
            continue;
        };
        for dest in dests {
            let _ = sock.send_to(&out, SocketAddr::from((dest, port))).await;
        }
        for ip in &cached_ips {
            let _ = sock.send_to(&out, SocketAddr::from((*ip, port))).await;
        }
        let tx_c = tx.clone();
        let wanted = target_id.to_owned();
        handles.push(tokio::spawn(async move {
            let mut buf = [0u8; 2048];
            loop {
                let Ok((len, addr)) = sock.recv_from(&mut buf).await else {
                    break;
                };
                if let Ok(msg_in) = Message::parse_from_bytes(&buf[..len]) {
                    if let Some(rendezvous_message::Union::PeerDiscovery(p)) = msg_in.union {
                        if p.cmd == "pong" && p.id == wanted {
                            let _ = tx_c.send((addr.ip().to_string(), p));
                            break;
                        }
                    }
                }
            }
        }));
    }
    drop(tx);
    let _guard = DropAbort(handles);

    let found = tokio::time::timeout(
        std::time::Duration::from_millis(timeout_ms),
        rx.recv(),
    )
    .await
    .ok()
    .flatten()?;

    let (ip_str, p) = found;
    log::info!("LAN discovery matched peer {} at {}", target_id, ip_str);
    let mut peers = config::LanPeers::load().peers;
    let new_entry = config::DiscoveryPeer {
        id: p.id,
        ip_mac: HashMap::from([(ip_str.clone(), p.mac)]),
        username: p.username,
        hostname: p.hostname,
        platform: p.platform,
        online: true,
    };
    if let Some(pos) = peers.iter().position(|x| x.is_same_peer(&new_entry)) {
        peers.remove(pos);
    }
    peers.insert(0, new_entry);
    config::LanPeers::store(&peers);
    Some(ip_str)
}

"""
            text = text[:s_idx] + new_block + text[e_idx:]

            # Also skip self by ID inside wait_response
            old_self = 'if local_mac.is_empty() && p.mac.is_empty() || local_mac != p.mac {'
            new_self = 'if p.id != Config::get_id() && (local_mac.is_empty() && p.mac.is_empty() || local_mac != p.mac) {'
            if old_self not in text:
                raise RuntimeError("Patch anchor not found for lan.rs self-filter")
            text = text.replace(old_self, new_self, 1)

        if text != orig:
            lan_rs.write_text(text, encoding="utf-8")
            changed.append(str(lan_rs.relative_to(source_dir)))

    # 5. Start E2EE-authenticated LAN listener (RENDEZVOUS_PORT + 4 = 21120) and LAN responder on portable builds
    rm_rs = source_dir / "src" / "rendezvous_mediator.rs"
    if rm_rs.exists():
        text = rm_rs.read_text(encoding="utf-8")
        orig = text
        marker = "direct_lan_secure_server("
        if marker not in text:
            old_spawn = """        let server_cloned = server.clone();
        tokio::spawn(async move {
            direct_server(server_cloned).await;
        });"""
            new_spawn = """        let server_cloned = server.clone();
        let server_cloned_lan = server.clone();
        tokio::spawn(async move {
            direct_server(server_cloned).await;
        });
        tokio::spawn(async move {
            direct_lan_secure_server(server_cloned_lan).await;
        });"""
            if old_spawn not in text:
                raise RuntimeError("Patch anchor not found for rendezvous_mediator.rs direct_server spawn")
            text = text.replace(old_spawn, new_spawn, 1)

            old_flag = "let start_lan_listening = crate::platform::is_installed();"
            new_flag = "let start_lan_listening = true; // dion-smart-lan: portable + installed responder"
            if old_flag not in text:
                raise RuntimeError("Patch anchor not found for rendezvous_mediator.rs start_lan_listening")
            text = text.replace(old_flag, new_flag, 1)

            lan_fn = """
async fn direct_lan_secure_server(server: ServerPtr) {
    let port = RENDEZVOUS_PORT + 4;
    let mut listener = None;
    loop {
        let disabled = !option2bool(
            OPTION_DIRECT_SERVER,
            &Config::get_option(OPTION_DIRECT_SERVER),
        ) || !option2bool(
            "enable-lan-discovery",
            &Config::get_option("enable-lan-discovery"),
        ) || option2bool("stop-service", &Config::get_option("stop-service"));
        if !disabled && listener.is_none() {
            match hbb_common::tcp::listen_any(port as _).await {
                Ok(l) => {
                    listener = Some(l);
                    log::info!(
                        "Secure LAN direct server listening on: {:?}",
                        listener.as_ref().map(|l| l.local_addr())
                    );
                }
                Err(err) => {
                    if err.to_string().to_lowercase().contains("in use") {
                        log::debug!("Secure LAN direct port {} already in use", port);
                    } else {
                        log::warn!("Failed to start secure LAN direct server on {}: {}", port, err);
                    }
                    sleep(10.).await;
                    continue;
                }
            }
        }
        if let Some(l) = listener.as_mut() {
            if disabled {
                log::info!("Exit secure LAN direct access listen");
                listener = None;
                continue;
            }
            if let Ok(Ok((stream, addr))) = hbb_common::timeout(1000, l.accept()).await {
                stream.set_nodelay(true).ok();
                log::info!("secure LAN direct access from {}", addr);
                let local_addr = stream
                    .local_addr()
                    .unwrap_or(Config::get_any_listen_addr(true));
                let server = server.clone();
                tokio::spawn(async move {
                    allow_err!(
                        crate::server::create_tcp_connection(
                            server,
                            hbb_common::Stream::from(stream, local_addr),
                            addr,
                            true,
                            ConnectionMeta::default(),
                        )
                        .await
                    );
                });
            }
        } else {
            sleep(1.).await;
        }
    }
}
"""
            text = text + lan_fn

        if text != orig:
            rm_rs.write_text(text, encoding="utf-8")
            changed.append(str(rm_rs.relative_to(source_dir)))

    # 6. Race E2EE-verified LAN direct connection (21120) against relay when punch falls back
    client_rs = source_dir / "src" / "client.rs"
    if client_rs.exists():
        text = client_rs.read_text(encoding="utf-8")
        orig = text
        marker = "crate::lan::find_peer_lan_ip("
        if marker not in text:
            old_pk = "                        signed_id_pk = rr.pk().into();"
            new_pk = """                        signed_id_pk = rr.pk().into();
                        if !interface.is_force_relay() && !signed_id_pk.is_empty() {
                            let peer_lan = peer.clone();
                            let lan_port = (RENDEZVOUS_PORT + 4) as u16;
                            connect_futures.push(
                                async move {
                                    let lan_ip = crate::lan::find_peer_lan_ip(&peer_lan, 450)
                                        .await
                                        .ok_or_else(|| anyhow!("peer not discovered on LAN"))?;
                                    let target = format!("{}:{}", lan_ip, lan_port);
                                    log::info!(
                                        "Trying secure LAN direct connection to {} ({})",
                                        peer_lan,
                                        target
                                    );
                                    let conn = connect_tcp_local(
                                        target,
                                        None,
                                        800,
                                    )
                                    .await?;
                                    Ok((conn, None, "LAN", true))
                                }
                                .boxed(),
                            );
                        }"""
            if old_pk not in text:
                raise RuntimeError("Patch anchor not found for client.rs RelayResponse signed_id_pk")
            text = text.replace(old_pk, new_pk, 1)

            old_err = '                            Err(e) if typ == "WebRTC" => {'
            new_err = '                            Err(e) if typ == "WebRTC" || typ == "LAN" => {'
            if old_err not in text:
                raise RuntimeError("Patch anchor not found for client.rs secure fallback match")
            text = text.replace(old_err, new_err, 1)

        if text != orig:
            client_rs.write_text(text, encoding="utf-8")
            changed.append(str(client_rs.relative_to(source_dir)))

    return changed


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
    report["smart_lan"] = patch_smart_lan(source_dir)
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
