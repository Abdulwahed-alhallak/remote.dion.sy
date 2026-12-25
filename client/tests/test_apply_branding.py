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

    (base / "libs" / "hbb_common" / "src" / "config.rs").write_text(
        """lazy_static::lazy_static! {
    pub static ref ORG: RwLock<String> = RwLock::new("com.carriez".to_owned());
    pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());
}
pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];
pub const RS_PUB_KEY: &str = "UPSTREAM_PLACEHOLDER_KEY_VALUE_123456=";
""",
        encoding="utf-8",
    )

    (base / "src" / "common.rs").write_text(
        """fn get_api_server_(api: String, custom: String) -> String {
    "https://admin.rustdesk.com".to_owned()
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
    assert 'RwLock::new("Dion Remote".to_owned())' in cfg_rs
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
