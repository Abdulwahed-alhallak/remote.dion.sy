"""Regression tests for Dion Remote branding patcher and config encoder."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent


def load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


config_mod = load_module("gen_cfg", "client/scripts/generate-rustdesk-config.py")
patch_mod = load_module("apply_brand", "client/scripts/apply-dion-branding.py")


def build_minimal_rustdesk_fixture(base: Path) -> None:
    (base / "libs" / "hbb_common" / "src").mkdir(parents=True)
    (base / "src" / "lang").mkdir(parents=True)
    (base / "flutter" / "lib").mkdir(parents=True)
    (base / "flutter" / "windows" / "runner").mkdir(parents=True)
    (base / "flutter" / "android" / "app" / "src" / "main").mkdir(parents=True)
    kt_dir = base / "flutter" / "android" / "app" / "src" / "main" / "kotlin" / "com" / "carriez" / "flutter_hbb"
    kt_dir.mkdir(parents=True)

    (base / "libs" / "hbb_common" / "src" / "config.rs").write_text(
        """lazy_static::lazy_static! {
    pub static ref ORG: RwLock<String> = RwLock::new("com.carriez".to_owned());
    pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());
}
pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];
pub const RS_PUB_KEY: &str = "UPSTREAM_PLACEHOLDER_KEY_VALUE_123456=";
pub fn option2bool(option: &str, value: &str) -> bool {
    if option.starts_with("allow-")
        || option == keys::OPTION_DIRECT_SERVER
    { value == "Y" } else { value != "N" }
}
""",
        encoding="utf-8",
    )

    (base / "src" / "common.rs").write_text(
        """fn get_api_server_(api: String, custom: String) -> String {
    "https://admin.rustdesk.com".to_owned()
}
pub fn check_software_update() {
    if is_custom_client() {
        return;
    }
}
#[tokio::main(flavor = "current_thread")]
pub async fn do_check_software_update() -> hbb_common::ResultType<()> {
    Ok(())
}
#[test]
fn preserves_upstream_test_literal() {
    let u = "https://admin.rustdesk.com";
    assert!(!u.is_empty());
}
""",
        encoding="utf-8",
    )

    (base / "flutter" / "lib" / "common.dart").write_text(
        """class MyTheme {
  static const Color grayBg = Color(0xFFEFEFF2);
  static const Color accent = Color(0xFF0071FF);
  static const Color accent50 = Color(0x770071FF);
  static const Color accent80 = Color(0xAA0071FF);
  static const Color canvasColor = Color(0xFF212121);
  static const Color border = Color(0xFFCCCCCC);
  static const Color idColor = Color(0xFF00B6F0);
  static const Color button = Color(0xFF2C8CFF);
  static ThemeData lightTheme = ThemeData(
    colorScheme: ColorScheme.light(primary: Colors.blue, secondary: accent, background: grayBg),
  );
  static ThemeData darkTheme = ThemeData(
    cardColor: Color(0xFF24252B),
    colorScheme: ColorScheme.dark(
      primary: Colors.blue,
      secondary: accent,
      background: Color(0xFF24252B),
    ),
  );
}
bool option2bool(String option, String value) {
  if (option.startsWith("allow-") ||
      option == kOptionDirectServer ||
      option == kOptionForceAlwaysRelay) { return value == "Y"; }
  return value != "N";
}
String bool2option(String option, bool b) {
  if (option.startsWith("allow-") ||
      option == kOptionDirectServer ||
      option == kOptionForceAlwaysRelay) { return b ? "Y" : ""; }
  return b ? "Y" : "N";
}
""",
        encoding="utf-8",
    )

    (base / "src" / "platform").mkdir(parents=True)
    (base / "src" / "platform" / "windows.rs").write_text(
        """fn get_default_install_path() -> String {
    let pf = "C:\\\\Program Files".to_owned();
    format!("{}\\\\{}", pf, crate::get_app_name())
}
""",
        encoding="utf-8",
    )
    (base / "flutter" / "windows" / "runner" / "Runner.rc").write_text(
        """VALUE "CompanyName", "Purslane Tech Pte. Ltd." "\\0"
VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"
VALUE "InternalName", "rustdesk" "\\0"
VALUE "LegalCopyright", "Copyright © 2024 Purslane Tech Pte. Ltd." "\\0"
VALUE "OriginalFilename", "rustdesk.exe" "\\0"
VALUE "ProductName", "RustDesk" "\\0"
""",
        encoding="utf-8",
    )

    (base / "flutter" / "android" / "app" / "build.gradle").write_text(
        """android {
    namespace "com.carriez.flutter_hbb"
    defaultConfig {
        applicationId "com.carriez.flutter_hbb"
    }
}
""",
        encoding="utf-8",
    )

    (base / "flutter" / "android" / "app" / "src" / "main" / "AndroidManifest.xml").write_text(
        """<application android:label="RustDesk">
    <service android:label="RustDesk Input" />
</application>
""",
        encoding="utf-8",
    )

    (kt_dir / "MainService.kt").write_text(
        """const val DEFAULT_NOTIFY_TITLE = "RustDesk"
fun initNotification() {
    val channelId = "RustDesk"
    val channelName = "RustDesk Service"
    val channel = NotificationChannel(channelId, channelName, 0).apply {
        description = "RustDesk Service Channel"
    }
    channel.lightColor = Color.BLUE
}
""",
        encoding="utf-8",
    )

    (kt_dir / "BootReceiver.kt").write_text(
        """Toast.makeText(context, "RustDesk is Open", Toast.LENGTH_LONG).show()
""",
        encoding="utf-8",
    )

    (base / "src" / "lang" / "ar.rs").write_text(
        """pub static ref T: HashMap<&'static str, &'static str> = [
    ("connect_status", "جاري الاتصال بشبكة RustDesk..."),
    ("About RustDesk", "حول RustDesk"),
    ("Pro", "ترقية إلى RustDesk Pro"),
].iter().cloned().collect();
""",
        encoding="utf-8",
    )


def test_encode_config_matches_official_rustdesk_vector():
    # Official vector from rustdesk/rustdesk@1.5.5 src/custom_server.rs
    token = config_mod.encode_config(
        host="1.1.1.1",
        key="5Qbwsde3unUcJBtrx9ZkvUmwFNoExHzpryHuPUdqlWM=",
    )
    decoded = config_mod.decode_config(token)
    assert decoded == {
        "host": "1.1.1.1",
        "key": "5Qbwsde3unUcJBtrx9ZkvUmwFNoExHzpryHuPUdqlWM=",
    }
    assert "=" not in token
    official_decoded = config_mod.decode_config(
        "0nI900VsFHZVBVdIlncwpHS4V0bOZ0dtVldrpVO4JHdCp0YV5WdzUGZzdnYRVjI6ISeltmIsISMuEjLx4SMiojI0N3boJye"
    )
    assert official_decoded == decoded


def test_encode_config_rejects_missing_fields():
    with pytest.raises(ValueError):
        config_mod.encode_config(host="", key="abc1234567890123")
    with pytest.raises(ValueError):
        config_mod.encode_config(host="remote.dion.sy", key="")


def test_apply_branding_is_complete_and_idempotent(tmp_path: Path):
    build_minimal_rustdesk_fixture(tmp_path)
    test_key = "DionTestEd25519PubKey1234567890ABCDEFGHIJK="

    report1 = patch_mod.apply_branding(
        tmp_path,
        ROOT / "client" / "brand.config.json",
        "remote.dion.sy",
        "https://remote.dion.sy/",
        test_key,
    )
    assert report1["hbb_common"]
    assert report1["icons"]

    # Verify core replacements
    cfg_rs = (tmp_path / "libs/hbb_common/src/config.rs").read_text(encoding="utf-8")
    assert 'RwLock::new("sy.dion".to_owned())' in cfg_rs
    assert 'RwLock::new("DionRemote".to_owned())' in cfg_rs
    assert '&["remote.dion.sy"]' in cfg_rs
    assert f'RS_PUB_KEY: &str = "{test_key}";' in cfg_rs

    # Verify unit test string literal inside src/common.rs stays intact
    common_rs = (tmp_path / "src/common.rs").read_text(encoding="utf-8")
    assert '"https://remote.dion.sy".to_owned()' in common_rs
    assert 'let u = "https://admin.rustdesk.com";' in common_rs

    # Verify Arabic lookup keys stay untouched while display values are branded
    ar_rs = (tmp_path / "src/lang/ar.rs").read_text(encoding="utf-8")
    assert '("About RustDesk", "حول دايون ريموت")' in ar_rs
    assert "خادم دايون ريموت" in ar_rs
    assert "RustDesk Pro" not in ar_rs

    # Verify Windows install dir patched to DionOne\DionRemote
    win_rs = (tmp_path / "src/platform/windows.rs").read_text(encoding="utf-8")
    assert 'format!("{}\\\\DionOne\\\\DionRemote", pf)' in win_rs

    # Verify Android notification title/channel and boot toast are branded cleanly
    ms_kt = (
        tmp_path / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainService.kt"
    ).read_text(encoding="utf-8")
    assert 'const val DEFAULT_NOTIFY_TITLE = "Dion Remote"' in ms_kt
    assert 'val channelId = "dion_remote_service"' in ms_kt
    assert 'val channelName = "Dion Remote Service"' in ms_kt
    assert 'notificationManager.deleteNotificationChannel("RustDesk")' in ms_kt
    assert 'description = "Dion Remote Service Channel"' in ms_kt
    assert "channel.lightColor = Color.BLACK" in ms_kt
    br_kt = (
        tmp_path / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/BootReceiver.kt"
    ).read_text(encoding="utf-8")
    assert '"Dion Remote is Open"' in br_kt

    # Verify Dion icons and AGPL notice copied
    assert (tmp_path / "res/icon.ico").exists()
    assert (tmp_path / "flutter/windows/runner/resources/app_icon.ico").exists()
    assert (tmp_path / "flutter/lib/dion_design_system.dart").exists()
    assert "AGPL-3.0" in (tmp_path / "NOTICE-DION-REMOTE.txt").read_text(encoding="utf-8")

    # Second run must succeed idempotently with zero text diffs
    report2 = patch_mod.apply_branding(
        tmp_path,
        ROOT / "client" / "brand.config.json",
        "remote.dion.sy",
        "https://remote.dion.sy",
        test_key,
    )
    assert report2["hbb_common"] == []
    assert report2["common_rs"] == []
    assert report2["windows"] == []
    assert report2["android"] == []
    assert report2["arabic"] == []
    assert report2["updater"] == []


def test_apply_branding_fails_loud_on_missing_anchor(tmp_path: Path):
    build_minimal_rustdesk_fixture(tmp_path)
    (tmp_path / "libs/hbb_common/src/config.rs").write_text("// broken anchor", encoding="utf-8")
    with pytest.raises(RuntimeError, match="ORG"):
        patch_mod.apply_branding(
            tmp_path,
            ROOT / "client" / "brand.config.json",
            "remote.dion.sy",
            "https://remote.dion.sy",
            "DionTestEd25519PubKey1234567890ABCDEFGHIJK=",
            skip_icons=True,
        )


def test_patch_smart_lan_is_complete_and_idempotent(tmp_path: Path):
    (tmp_path / "libs/hbb_common/src").mkdir(parents=True)
    (tmp_path / "flutter/lib/desktop/pages").mkdir(parents=True)
    (tmp_path / "src").mkdir(parents=True)

    (tmp_path / "libs/hbb_common/src/config.rs").write_text(
        'pub fn option2bool(option: &str, value: &str) -> bool {\n'
        '    if option.starts_with("allow-")\n'
        '        || option == keys::OPTION_DIRECT_SERVER\n'
        '    { value == "Y" } else { value != "N" }\n'
        '}\n',
        encoding="utf-8",
    )
    (tmp_path / "flutter/lib/common.dart").write_text(
        'bool option2bool(String option, String value) {\n'
        '  if (option.startsWith("allow-") ||\n'
        '      option == kOptionDirectServer ||\n'
        '      option == kOptionForceAlwaysRelay) { return value == "Y"; }\n'
        '  return value != "N";\n'
        '}\n'
        'String bool2option(String option, bool b) {\n'
        '  if (option.startsWith("allow-") ||\n'
        '      option == kOptionDirectServer ||\n'
        '      option == kOptionForceAlwaysRelay) { return b ? "Y" : ""; }\n'
        '  return b ? "Y" : "N";\n'
        '}\n',
        encoding="utf-8",
    )
    (tmp_path / "flutter/lib/desktop/pages/connection_page.dart").write_text(
        "  void initState() {\n    _allPeersLoader.init(setState);\n  }\n",
        encoding="utf-8",
    )
    (tmp_path / "src/lan.rs").write_text(
        "pub(super) fn start_listening() -> ResultType<()> {\n"
        "    let socket = std::net::UdpSocket::bind(addr)?;\n"
        "    Ok(())\n"
        "}\n"
        "fn create_broadcast_sockets() -> Vec<UdpSocket> {\n    vec![]\n}\n"
        "fn send_query() -> ResultType<Vec<UdpSocket>> {\n    Ok(vec![])\n}\n"
        "fn wait_response() {\n"
        "    if local_mac.is_empty() && p.mac.is_empty() || local_mac != p.mac {}\n"
        "}\n",
        encoding="utf-8",
    )
    (tmp_path / "src/rendezvous_mediator.rs").write_text(
        "        let server_cloned = server.clone();\n"
        "        tokio::spawn(async move {\n"
        "            direct_server(server_cloned).await;\n"
        "        });\n"
        "        let start_lan_listening = crate::platform::is_installed();\n",
        encoding="utf-8",
    )
    (tmp_path / "src/client.rs").write_text(
        "                        signed_id_pk = rr.pk().into();\n"
        '                            Err(e) if typ == "WebRTC" => {\n',
        encoding="utf-8",
    )

    first = patch_mod.patch_smart_lan(tmp_path)
    assert len(first) == 6
    assert "dion-smart-lan: direct-server defaults true" in (tmp_path / "libs/hbb_common/src/config.rs").read_text(encoding="utf-8")
    assert "pub async fn find_peer_lan_ip(" in (tmp_path / "src/lan.rs").read_text(encoding="utf-8")
    assert "direct_lan_secure_server(" in (tmp_path / "src/rendezvous_mediator.rs").read_text(encoding="utf-8")
    assert "create_tcp_connection(" in (tmp_path / "src/rendezvous_mediator.rs").read_text(encoding="utf-8")
    assert 'typ == "WebRTC" || typ == "LAN"' in (tmp_path / "src/client.rs").read_text(encoding="utf-8")

    # Idempotency check
    second = patch_mod.patch_smart_lan(tmp_path)
    assert second == []


def test_patch_self_hosted_updater_is_complete_and_idempotent(tmp_path: Path):
    import json

    (tmp_path / "flutter/lib/desktop/pages").mkdir(parents=True)
    (tmp_path / "flutter/lib/mobile/pages").mkdir(parents=True)
    (tmp_path / "src").mkdir(parents=True)

    (tmp_path / "flutter/lib/desktop/pages/desktop_home_page.dart").write_text(
        "import 'package:flutter/material.dart';\n"
        "class _State {\n"
        "  void initState() {\n"
        "    WidgetsBinding.instance.addObserver(this);\n"
        "  }\n"
        "  void dispose() {\n"
        "    WidgetsBinding.instance.removeObserver(this);\n"
        "    super.dispose();\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    (tmp_path / "flutter/lib/mobile/pages/home_page.dart").write_text(
        "import 'package:flutter/material.dart';\n"
        "class _Mob {\n"
        "  void initState() {\n"
        "    super.initState();\n"
        "    initPages();\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    (tmp_path / "flutter/lib/desktop/pages/desktop_setting_page.dart").write_text(
        "import 'package:flutter/material.dart';\n"
        "class _AboutState {\n"
        "  Widget build() {\n"
        "    return Column(children: [\n"
        "              SelectionArea(\n"
        "                  child: Text('${translate('Version')}: $version')\n"
        "                      .marginSymmetric(vertical: 4.0)),\n"
        "              Container(\n"
        "                decoration: const BoxDecoration(color: Color(0xFF2c8cff)),\n"
        "                child: const Text('old'),\n"
        "              ).marginSymmetric(vertical: 4.0)\n"
        "    ]);\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    (tmp_path / "flutter/lib/mobile/pages/settings_page.dart").write_text(
        "import 'package:flutter/material.dart';\n"
        "class _MobSet {\n"
        "  Widget build() {\n"
        "    return Column(children: [\n"
        "            SettingsTile(\n"
        "                title: Text('${translate('Version')}: $version'),\n"
        "            ),\n"
        "            SettingsTile(\n"
        "              title: Text(translate(\"Privacy Statement\")),\n"
        "            ),\n"
        "    ]);\n"
        "  }\n"
        "}\n"
        "void showAbout() { Text('Version: $version'); }\n",
        encoding="utf-8",
    )
    (tmp_path / "src/common.rs").write_text(
        "pub fn check_software_update() {\n"
        "    if is_custom_client() {\n"
        "        return;\n"
        "    }\n"
        "}\n"
        '#[tokio::main(flavor = "current_thread")]\n'
        "pub async fn do_check_software_update() -> hbb_common::ResultType<()> {\n"
        "    Ok(())\n"
        "}\n",
        encoding="utf-8",
    )

    cfg = json.loads((ROOT / "client/brand.config.json").read_text(encoding="utf-8"))
    first = patch_mod.patch_self_hosted_updater(tmp_path, cfg)
    assert len(first) == 7

    core = (tmp_path / "flutter/lib/dion_updater_core.dart").read_text(encoding="utf-8")
    assert f"const String kDionVersion = '{cfg['version']}';" in core
    assert f"const int kDionBuild = {cfg['build']};" in core
    assert "__DION_VERSION__" not in core

    desk_set = (tmp_path / "flutter/lib/desktop/pages/desktop_setting_page.dart").read_text(encoding="utf-8")
    assert "DionUpdater.checkNow" in desk_set
    assert "0xFF2c8cff" not in desk_set
    assert "$app_ar" not in desk_set

    common_rs = (tmp_path / "src/common.rs").read_text(encoding="utf-8")
    assert "dion-self-hosted-update-check" in common_rs
    assert "validate_dion_download_url" in common_rs
    assert "parse_dion_manifest_update" in common_rs

    second = patch_mod.patch_self_hosted_updater(tmp_path, cfg)
    assert second == []

