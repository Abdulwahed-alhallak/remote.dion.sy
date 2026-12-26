#!/usr/bin/env node
/**
 * Automated brand-isolation gate for Dion Remote (Remote.dion.sy).
 * Verifies:
 *  1. Every Dion Creative asset matches its SHA-256 in branding/brand/manifest.json.
 *  2. Every generated Dion Remote icon matches branding/icons/dion-remote-manifest.json.
 *  3. Portal assets mirror authoritative hashes exactly (no stale/foreign icons).
 *  4. No foreign client/sister-brand identifiers leak into WebApp/, client/, server/.
 *  5. Zero emoji characters in WebApp/ UI source files.
 *  6. Font license files are preserved.
 *  7. Zero mojibake/replacement characters across source files.
 */
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const errors = [];

function sha256(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

function readJson(relPath) {
  const full = path.join(ROOT, relPath);
  if (!fs.existsSync(full)) {
    errors.push(`Missing required manifest: ${relPath}`);
    return null;
  }
  return JSON.parse(fs.readFileSync(full, "utf8"));
}

// 1. Authoritative Dion Creative assets
const brandManifest = readJson("branding/brand/manifest.json");
if (brandManifest) {
  for (const asset of brandManifest.assets) {
    const p = path.join(ROOT, "branding", "brand", asset.file);
    if (!fs.existsSync(p)) {
      errors.push(`Missing brand asset: branding/brand/${asset.file}`);
      continue;
    }
    const actual = sha256(p);
    if (actual !== asset.sha256.toLowerCase()) {
      errors.push(`SHA-256 mismatch: branding/brand/${asset.file} (got ${actual})`);
    }
  }
}

// 2. Generated Dion Remote icons
const iconManifest = readJson("branding/icons/dion-remote-manifest.json");
const iconHashes = new Map();
if (iconManifest) {
  for (const asset of iconManifest.assets) {
    const p = path.join(ROOT, "branding", "icons", asset.file);
    if (!fs.existsSync(p)) {
      errors.push(`Missing generated icon: branding/icons/${asset.file}`);
      continue;
    }
    const actual = sha256(p);
    iconHashes.set(asset.file, actual);
    if (actual !== asset.sha256.toLowerCase()) {
      errors.push(`SHA-256 mismatch: branding/icons/${asset.file} (got ${actual})`);
    }
  }
}

// 3. Portal icon/brand mirrors match authoritative SHA-256
const portalIconChecks = [
  ["WebApp/assets/icons/dion-remote-icon.svg", "dion-remote-icon.svg"],
  ["WebApp/assets/icons/pwa-512x512.png", "pwa-512x512.png"],
  ["WebApp/assets/icons/pwa-192x192.png", "pwa-192x192.png"],
  ["WebApp/assets/icons/apple-touch-icon.png", "apple-touch-icon.png"],
  ["WebApp/assets/icons/icon-64.png", "icon-64.png"],
  ["WebApp/assets/icons/icon-32.png", "icon-32.png"],
  ["WebApp/assets/icons/favicon.png", "icon-64.png"],
];
for (const [portalRel, iconName] of portalIconChecks) {
  const full = path.join(ROOT, portalRel);
  if (!fs.existsSync(full)) {
    errors.push(`Missing portal icon mirror: ${portalRel}`);
    continue;
  }
  const expected = iconHashes.get(iconName);
  if (expected && sha256(full) !== expected) {
    errors.push(`Portal icon hash drift: ${portalRel} != branding/icons/${iconName}`);
  }
}

if (brandManifest) {
  const mirroredBrandFiles = [
    "wordmark-navy.png",
    "wordmark-white.png",
    "symbol-navy.png",
    "symbol-white.png",
    "favicon-navy.png",
    "favicon-white.png",
    "pattern-graphite.svg",
    "pattern-silver.svg",
  ];
  for (const name of mirroredBrandFiles) {
    const srcAsset = brandManifest.assets.find((a) => a.file === name);
    const full = path.join(ROOT, "WebApp", "assets", "brand", name);
    if (!fs.existsSync(full)) {
      errors.push(`Missing portal brand mirror: WebApp/assets/brand/${name}`);
      continue;
    }
    if (srcAsset && sha256(full) !== srcAsset.sha256.toLowerCase()) {
      errors.push(`Portal brand hash drift: WebApp/assets/brand/${name}`);
    }
  }
}

// 4. Font licenses preserved
for (const lic of [
  "branding/design-system/fonts/Cairo-OFL.txt",
  "branding/design-system/fonts/Inter-LICENSE.txt",
  "branding/design-system/fonts/Vazirmatn-OFL.txt",
  "WebApp/assets/design-system/fonts/Cairo-OFL.txt",
  "WebApp/assets/design-system/fonts/Inter-LICENSE.txt",
  "WebApp/assets/design-system/fonts/Vazirmatn-OFL.txt",
]) {
  if (!fs.existsSync(path.join(ROOT, lic))) {
    errors.push(`Missing font license: ${lic}`);
  }
}

// 5. Foreign brand isolation + mojibake + zero-emoji scan
const forbiddenBrands = [
  "daralshifaa",
  "fatwaclinic",
  "dermaklinic",
  "albasselalmadani",
  "abdulwahedalhallak",
  "theslot",
  "medona",
  "karnazi",
  "rivalcompany",
  "dalilukum",
  "itqan.sy",
  "padoks",
  "sukounalbunyan",
  "dion-clinic",
  "com.carriez.flutter_hbb",
  "Purslane Tech",
];

// Exclude apply-dion-branding.py & its tests from matching upstream strings it intentionally replaces
const skipContentCheck = new Set([
  path.normalize("client/scripts/apply-dion-branding.py"),
  path.normalize("client/tests/test_apply_branding.py"),
  path.normalize("scripts/check-brand-isolation.mjs"),
]);

const textExts = new Set([".html", ".css", ".js", ".mjs", ".json", ".py", ".md", ".yml", ".yaml", ".sh", ".conf"]);
const emojiRe = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u;
const mojibakeRe = /\uFFFD|طھط|ط§ظ„|ط¹ظ„|ظ…ط/;

function walk(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === ".git" || entry.name === "node_modules" || entry.name === "__pycache__" || entry.name === ".pytest_cache") {
      continue;
    }
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(full));
    else out.push(full);
  }
  return out;
}

for (const dir of ["WebApp", "client", "server", "docs", "scripts"]) {
  const fullDir = path.join(ROOT, dir);
  if (!fs.existsSync(fullDir)) continue;
  for (const file of walk(fullDir)) {
    const ext = path.extname(file).toLowerCase();
    if (!textExts.has(ext)) continue;
    const rel = path.normalize(path.relative(ROOT, file));
    const rawBuf = fs.readFileSync(file);
    if (ext === ".json" && rawBuf.length >= 3 && rawBuf[0] === 0xef && rawBuf[1] === 0xbb && rawBuf[2] === 0xbf) {
      errors.push(`Forbidden UTF-8 BOM in JSON file ${rel} (breaks strict JSON parsers like Dart jsonDecode)`);
    }
    const text = rawBuf.toString("utf8");

    if (mojibakeRe.test(text) && !skipContentCheck.has(rel)) {
      errors.push(`Corrupted text / mojibake detected in ${rel}`);
    }
    if (dir === "WebApp" && emojiRe.test(text)) {
      errors.push(`Forbidden emoji detected in portal file ${rel}`);
    }
    if (!skipContentCheck.has(rel)) {
      const lower = text.toLowerCase();
      for (const term of forbiddenBrands) {
        if (lower.includes(term.toLowerCase())) {
          errors.push(`Forbidden foreign brand/upstream token "${term}" found in ${rel}`);
        }
      }
    }
  }
}

if (errors.length > 0) {
  console.error("BRAND ISOLATION FAILED:");
  for (const e of errors) console.error("  - " + e);
  process.exit(1);
}

console.log(
  `BRAND ISOLATION PASSED (${brandManifest.assets.length} brand assets, ${iconManifest.assets.length} generated icons, portal mirrors, licenses, mojibake & emoji checks clean).`
);
