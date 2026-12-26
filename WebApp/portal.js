(() => {
  "use strict";

  const THEME_KEY = "dion-remote:theme";
  const LANG_KEY = "dion-remote:lang";
  const VALID_THEMES = new Set(["light", "dark", "natural"]);

  const I18N = {
    ar: {
      skipToMain: "انتقال للمحتوى",
      productName: "دايون ريموت",
      navDownloads: "التحميل",
      navSetup: "الإعداد",
      navModes: "الاستخدام",
      navOpenSource: "المصدر",
      statusChecking: "فحص الخادم",
      statusOnline: "الخادم متصل",
      statusOffline: "معاينة محلية",
      statusNoteChecking: "جارٍ فحص المسار الحي",
      statusNoteOnline: "بوابة وخادم جاهزان",
      statusNoteOffline: "الخادم غير متصل حالياً",
      heroTitle: "دايون ريموت",
      heroSubtitle: "تحكم سريع ومجاني بالكامل",
      ctaDownload: "تحميل التطبيق",
      ctaSetup: "إعداد سريع",
      panelTitle: "بيانات الخادم",
      kvHost: "المضيف",
      kvRelay: "التمرير",
      kvFallback: "الاحتياطي",
      kvBase: "المحرك",
      openWeb: "عميل الويب",
      openAdmin: "لوحة الإدارة",
      recheck: "إعادة فحص",
      downloadsTitle: "نسخ التطبيق",
      downloadsPendingNote: "تُضاف الروابط بعد البناء",
      downloadsReadyNote: "إصدار جاهز مع بصمة",
      downloadsLoadError: "تعذر قراءة سجل النسخ",
      btnPending: "بانتظار البناء",
      btnDownload: "تحميل الآن",
      btnAdbBundle: "مثبّت ADB",
      adbBundleNote: "حزمة APK مع ADB",
      platWinPortable: "ويندوز مثبّت",
      platWinPortableNote: "نسخة دايون الأصلية الكاملة",
      platWinZip: "ويندوز محمول",
      platWinZipNote: "تشغيل فوري بلا تثبيت",
      platAndroid: "أندرويد كامل",
      platAndroidNote: "تحكم كامل بالاتجاهين",
      platAndroidCtrl: "أندرويد تحكم",
      platAndroidCtrlNote: "للتحكم بالكمبيوتر فقط",
      platLinux: "لينكس",
      platLinuxNote: "حزمة لينكس أصلية 64-بت",
      platMac: "ماك",
      platMacNote: "أجهزة ماك الحديثة",
      platWeb: "المتصفح",
      platWebNote: "وصول عبر الويب مباشرة",
      modesTitle: "أوضاع العمل",
      modesNote: "دعم الزبائن وأجهزة الشركة",
      modeClientTitle: "دعم الزبائن",
      modeClientNote: "تشغيل مباشر بلا تثبيت",
      modeWorkTitle: "أجهزة العمل",
      modeWorkNote: "وصول دائم وصلاحيات النظام",
      modeFirewallTitle: "شبكات مقيدة",
      modeFirewallNote: "تجاوز عبر منفذ 443",
      setupTitle: "مولّد الإعداد",
      setupNote: "ربط فوري بالخادم الخاص",
      lblHost: "المضيف",
      lblRelay: "التمرير",
      lblApi: "واجهة API",
      lblKey: "المفتاح العام",
      btnGenerate: "توليد الرمز",
      errHostKey: "أدخل المضيف والمفتاح",
      errApiUrl: "رابط API غير صالح",
      okGenerated: "تم توليد الرمز",
      outToken: "رمز الإعداد",
      outCli: "أمر ويندوز",
      btnCopy: "نسخ",
      btnCopied: "تم النسخ",
      btnCopyFail: "فشل النسخ",
      researchTitle: "بحث GitHub",
      researchNote: "مشاريع مفتوحة المصدر موثقة",
      thRepo: "المشروع",
      thStars: "النجوم",
      thLicense: "الرخصة",
      thStack: "التقنية",
      thStatus: "الاختيار",
      pickActive: "معتمد",
      pickInternal: "داخلي فقط",
      pickAlt: "بديل",
      pickRmm: "إدارة أسطول",
      pickFuture: "مراقب مستقبلاً",
      footerOrg: "دايون الإبداعية",
      footerNotice: "مبني على RustDesk الحر",
    },
    en: {
      skipToMain: "Skip content",
      productName: "Dion Remote",
      navDownloads: "Downloads",
      navSetup: "Setup",
      navModes: "Modes",
      navOpenSource: "Source",
      statusChecking: "Checking server",
      statusOnline: "Server online",
      statusOffline: "Local preview",
      statusNoteChecking: "Probing live health endpoint",
      statusNoteOnline: "Portal and relay ready",
      statusNoteOffline: "Server unreachable right now",
      heroTitle: "Dion Remote",
      heroSubtitle: "Fast free remote desktop",
      ctaDownload: "Get app",
      ctaSetup: "Quick setup",
      panelTitle: "Server details",
      kvHost: "Host",
      kvRelay: "Relay",
      kvFallback: "Fallback",
      kvBase: "Engine",
      openWeb: "Web client",
      openAdmin: "Admin console",
      recheck: "Recheck",
      downloadsTitle: "App builds",
      downloadsPendingNote: "Links appear after build",
      downloadsReadyNote: "Signed release checksums ready",
      downloadsLoadError: "Release manifest load failed",
      btnPending: "Build pending",
      btnDownload: "Download",
      btnAdbBundle: "ADB Installer",
      adbBundleNote: "Bundled APK with ADB",
      platWinPortable: "Windows Setup",
      platWinPortableNote: "Full native Dion build",
      platWinZip: "Windows Portable",
      platWinZipNote: "Run directly no install",
      platAndroid: "Android Full",
      platAndroidNote: "Two-way phone control",
      platAndroidCtrl: "Android Control",
      platAndroidCtrlNote: "Control PCs least privilege",
      platLinux: "Linux x64",
      platLinuxNote: "Native Linux x64 bundle",
      platMac: "macOS DMG",
      platMacNote: "Apple Silicon and Intel",
      platWeb: "Web Client",
      platWebNote: "Browser access no install",
      modesTitle: "Work modes",
      modesNote: "Client support and teams",
      modeClientTitle: "Client support",
      modeClientNote: "Run directly without install",
      modeWorkTitle: "Work devices",
      modeWorkNote: "Unattended access with service",
      modeFirewallTitle: "Restricted nets",
      modeFirewallNote: "WebSocket fallback port 443",
      setupTitle: "Config builder",
      setupNote: "Instant self-host pairing",
      lblHost: "Host",
      lblRelay: "Relay",
      lblApi: "API URL",
      lblKey: "Public key",
      btnGenerate: "Build token",
      errHostKey: "Host and key required",
      errApiUrl: "Invalid API URL",
      okGenerated: "Config token ready",
      outToken: "Config token",
      outCli: "Windows CLI",
      btnCopy: "Copy",
      btnCopied: "Copied",
      btnCopyFail: "Copy failed",
      researchTitle: "GitHub research",
      researchNote: "Verified open-source candidates",
      thRepo: "Repository",
      thStars: "Stars",
      thLicense: "License",
      thStack: "Stack",
      thStatus: "Choice",
      pickActive: "Adopted",
      pickInternal: "Internal only",
      pickAlt: "Alternative",
      pickRmm: "Fleet RMM",
      pickFuture: "Watchlist",
      footerOrg: "Dion Creative",
      footerNotice: "Built on open RustDesk",
    },
  };

  const PLATFORM_SLOTS = [
    { id: "windows-x64-exe", titleKey: "platWinPortable", noteKey: "platWinPortableNote", icon: "desktop", badge: "EXE" },
    { id: "windows-x64-portable", titleKey: "platWinZip", noteKey: "platWinZipNote", icon: "download", badge: "ZIP" },
    { id: "android-controller-apk", titleKey: "platAndroidCtrl", noteKey: "platAndroidCtrlNote", icon: "mobile", badge: "APK" },
    {
      id: "android-apk",
      companionId: "android-adb-installer",
      companionBtnKey: "btnAdbBundle",
      companionNoteKey: "adbBundleNote",
      titleKey: "platAndroid",
      noteKey: "platAndroidNote",
      icon: "mobile",
      badge: "FULL",
    },
    { id: "linux-amd64-deb", titleKey: "platLinux", noteKey: "platLinuxNote", icon: "code", badge: "LINUX" },
    { id: "macos-dmg", titleKey: "platMac", noteKey: "platMacNote", icon: "devices", badge: "DMG" },
  ];

  let currentLang = "ar";
  let releaseData = null;
  let releaseLoadError = false;
  let serverState = "checking";
  let lastFeedbackKey = null;

  function safeGetStorage(key) {
    try {
      return window.localStorage.getItem(key);
    } catch {
      return null;
    }
  }

  function safeSetStorage(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch {
      // ignore restricted storage modes
    }
  }

  function t(key) {
    return (I18N[currentLang] && I18N[currentLang][key]) || I18N.ar[key] || key;
  }

  function applyTheme(theme) {
    const next = VALID_THEMES.has(theme) ? theme : "light";
    document.documentElement.setAttribute("data-theme", next);
    safeSetStorage(THEME_KEY, next);
    document.querySelectorAll("[data-theme-set]").forEach((btn) => {
      btn.setAttribute("aria-pressed", String(btn.getAttribute("data-theme-set") === next));
    });
  }

  function applyLang(lang) {
    currentLang = lang === "en" ? "en" : "ar";
    document.documentElement.lang = currentLang;
    document.documentElement.dir = currentLang === "ar" ? "rtl" : "ltr";
    safeSetStorage(LANG_KEY, currentLang);

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      el.textContent = t(key);
    });

    const toggle = document.getElementById("lang-toggle");
    if (toggle) {
      toggle.textContent = currentLang === "ar" ? "EN" : "ع";
    }
    const feedback = document.getElementById("cfg-feedback");
    if (feedback && lastFeedbackKey) {
      feedback.textContent = t(lastFeedbackKey);
    }
    renderServerStatus();
    renderDownloads();
  }

  function renderServerStatus() {
    const pill = document.getElementById("server-status-pill");
    const label = document.getElementById("server-status-label");
    const note = document.getElementById("server-status-note");
    if (!pill || !label || !note) return;
    pill.setAttribute("data-state", serverState);
    if (serverState === "online") {
      label.textContent = t("statusOnline");
      note.textContent = t("statusNoteOnline");
    } else if (serverState === "offline") {
      label.textContent = t("statusOffline");
      note.textContent = t("statusNoteOffline");
    } else {
      label.textContent = t("statusChecking");
      note.textContent = t("statusNoteChecking");
    }
  }

  async function probeServerHealth(retries = 1) {
    serverState = "checking";
    renderServerStatus();
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 8000);
    try {
      const res = await fetch("/api/health", {
        cache: "no-store",
        signal: controller.signal,
        headers: { Accept: "application/json" },
      });
      const contentType = res.headers.get("content-type") || "";
      if (!res.ok || !contentType.includes("application/json")) {
        serverState = "offline";
        return;
      }
      const data = await res.json();
      serverState = data && data.ok === true && data.service === "dion-remote" ? "online" : "offline";
    } catch {
      if (retries > 0) {
        window.clearTimeout(timer);
        return probeServerHealth(retries - 1);
      }
      serverState = "offline";
    } finally {
      window.clearTimeout(timer);
      renderServerStatus();
      renderDownloads();
    }
  }

  function renderDownloads() {
    const grid = document.getElementById("downloads-grid");
    const meta = document.getElementById("release-meta");
    if (!grid || !meta) return;

    const map = new Map();
    if (releaseData && Array.isArray(releaseData.releases)) {
      for (const item of releaseData.releases) {
        if (item && item.id && item.url) {
          map.set(item.id, item);
        }
      }
    }

    if (releaseLoadError) {
      meta.textContent = t("downloadsLoadError");
    } else if (map.size > 0) {
      meta.textContent = t("downloadsReadyNote");
    } else {
      meta.textContent = t("downloadsPendingNote");
    }

    grid.textContent = "";
    for (const slot of PLATFORM_SLOTS) {
      const card = document.createElement("article");
      card.className = "dr-card dr-dl-card";

      const top = document.createElement("div");
      top.className = "dr-dl-top";

      const iconWrap = document.createElement("div");
      iconWrap.className = "dr-icon-badge";
      const iconImg = document.createElement("img");
      iconImg.src = `assets/design-system/icons/${slot.icon}.svg`;
      iconImg.alt = "";
      iconImg.width = 20;
      iconImg.height = 20;
      iconWrap.appendChild(iconImg);

      const badge = document.createElement("span");
      badge.className = "dr-pill dr-pill-neutral";
      const badgeBdi = document.createElement("bdi");
      badgeBdi.textContent = slot.badge;
      badge.appendChild(badgeBdi);

      top.appendChild(iconWrap);
      top.appendChild(badge);

      const title = document.createElement("h3");
      title.className = "dr-card-title";
      title.textContent = t(slot.titleKey);

      const note = document.createElement("p");
      note.className = "dr-card-note";
      note.textContent = t(slot.noteKey);

      card.appendChild(top);
      card.appendChild(title);
      card.appendChild(note);

      const rel = map.get(slot.id);
      const actions = document.createElement("div");
      actions.className = "dr-dl-actions";

      if (rel) {
        const metaLine = document.createElement("div");
        metaLine.className = "dr-dl-meta";
        metaLine.dir = "ltr";
        const shortHash = rel.sha256 ? `SHA256 ${String(rel.sha256).slice(0, 12)}...` : "";
        metaLine.textContent = [rel.version, rel.size, shortHash].filter(Boolean).join(" · ");
        card.appendChild(metaLine);

        const link = document.createElement("a");
        link.className = "dr-btn dr-btn-primary dr-btn-sm";
        link.href = rel.url;
        link.setAttribute("download", "");
        link.textContent = t("btnDownload");
        actions.appendChild(link);

        const comp = slot.companionId ? map.get(slot.companionId) : null;
        if (comp) {
          const compBox = document.createElement("div");
          compBox.className = "dr-dl-companion";

          const compLink = document.createElement("a");
          compLink.className = "dr-btn dr-btn-secondary dr-btn-sm";
          compLink.href = comp.url;
          compLink.setAttribute("download", "");
          compLink.setAttribute("data-companion-id", slot.companionId);

          const compIcon = document.createElement("img");
          compIcon.src = "assets/design-system/icons/download.svg";
          compIcon.alt = "";
          compIcon.width = 16;
          compIcon.height = 16;

          const compLabel = document.createElement("span");
          compLabel.textContent = t(slot.companionBtnKey);
          compLink.appendChild(compIcon);
          compLink.appendChild(compLabel);
          compBox.appendChild(compLink);

          if (slot.companionNoteKey) {
            const compNote = document.createElement("div");
            compNote.className = "dr-dl-companion-note";
            compNote.textContent = t(slot.companionNoteKey);
            compBox.appendChild(compNote);
          }

          const compMeta = document.createElement("div");
          compMeta.className = "dr-dl-meta";
          compMeta.dir = "ltr";
          const compHash = comp.sha256 ? `SHA256 ${String(comp.sha256).slice(0, 12)}...` : "";
          compMeta.textContent = ["ZIP", comp.size, compHash].filter(Boolean).join(" · ");
          compBox.appendChild(compMeta);

          actions.appendChild(compBox);
        }
      } else if (slot.href && serverState === "online") {
        const link = document.createElement("a");
        link.className = "dr-btn dr-btn-secondary dr-btn-sm";
        link.href = slot.href;
        link.textContent = t("openWeb");
        actions.appendChild(link);
      } else {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "dr-btn dr-btn-ghost dr-btn-sm";
        btn.disabled = true;
        btn.textContent = t("btnPending");
        actions.appendChild(btn);
      }

      card.appendChild(actions);

      grid.appendChild(card);
    }
  }

  async function loadReleaseManifest() {
    try {
      const res = await fetch("downloads/manifest.json?v=dion-remote-20261226-4", { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const contentType = res.headers.get("content-type") || "";
      if (!contentType.includes("json")) throw new Error("Non-JSON manifest");
      releaseData = await res.json();
      releaseLoadError = false;
    } catch {
      releaseData = null;
      releaseLoadError = true;
    }
    renderDownloads();
  }

  // Exact match with RustDesk 1.5.5 src/custom_server.rs:
  // compact JSON -> UTF-8 bytes -> URL-safe Base64 without padding -> reversed
  function encodeRustDeskConfig(host, key, api, relay) {
    const payload = { host: host.trim(), key: key.trim() };
    if (api && api.trim()) payload.api = api.trim();
    if (relay && relay.trim()) payload.relay = relay.trim();

    const json = JSON.stringify(payload);
    const bytes = new TextEncoder().encode(json);
    let binary = "";
    for (let i = 0; i < bytes.length; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    const b64 = btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    return b64.split("").reverse().join("");
  }

  function setupConfigForm() {
    const form = document.getElementById("config-form");
    const feedback = document.getElementById("cfg-feedback");
    const output = document.getElementById("cfg-output");
    const tokenEl = document.getElementById("cfg-token");
    const cliEl = document.getElementById("cfg-cli");
    if (!form || !feedback || !output || !tokenEl || !cliEl) return;

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const host = document.getElementById("cfg-host").value.trim();
      const relay = document.getElementById("cfg-relay").value.trim();
      const api = document.getElementById("cfg-api").value.trim();
      const key = document.getElementById("cfg-key").value.trim();

      if (!host || !key) {
        feedback.removeAttribute("data-kind");
        lastFeedbackKey = "errHostKey";
        feedback.textContent = t(lastFeedbackKey);
        output.hidden = true;
        return;
      }
      if (api && !/^https?:\/\/[^/\s]+/i.test(api)) {
        feedback.removeAttribute("data-kind");
        lastFeedbackKey = "errApiUrl";
        feedback.textContent = t(lastFeedbackKey);
        output.hidden = true;
        return;
      }

      const token = encodeRustDeskConfig(host, key, api, relay);
      tokenEl.textContent = token;
      cliEl.textContent = `dion-remote.exe --config "${token}"`;
      output.hidden = false;
      feedback.setAttribute("data-kind", "ok");
      lastFeedbackKey = "okGenerated";
      feedback.textContent = t(lastFeedbackKey);
    });

    document.querySelectorAll("[data-copy-target]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const targetId = btn.getAttribute("data-copy-target");
        const target = document.getElementById(targetId);
        const label = btn.querySelector("span");
        if (!target || !label) return;
        const original = t("btnCopy");
        try {
          await navigator.clipboard.writeText(target.textContent || "");
          label.textContent = t("btnCopied");
        } catch {
          label.textContent = t("btnCopyFail");
        }
        window.setTimeout(() => {
          label.textContent = original;
        }, 1600);
      });
    });
  }

  // Expose encoder strictly for automated regression testing
  window.DionRemoteConfig = { encodeRustDeskConfig };

  document.addEventListener("DOMContentLoaded", () => {
    const savedTheme = safeGetStorage(THEME_KEY);
    if (savedTheme && VALID_THEMES.has(savedTheme)) {
      applyTheme(savedTheme);
    } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      applyTheme("dark");
    } else {
      applyTheme("light");
    }

    document.querySelectorAll("[data-theme-set]").forEach((btn) => {
      btn.addEventListener("click", () => applyTheme(btn.getAttribute("data-theme-set")));
    });

    const savedLang = safeGetStorage(LANG_KEY);
    applyLang(savedLang === "en" ? "en" : "ar");

    const langToggle = document.getElementById("lang-toggle");
    if (langToggle) {
      langToggle.addEventListener("click", () => {
        applyLang(currentLang === "ar" ? "en" : "ar");
      });
    }

    const recheckBtn = document.getElementById("btn-recheck");
    if (recheckBtn) {
      recheckBtn.addEventListener("click", probeServerHealth);
    }

    setupConfigForm();
    loadReleaseManifest();
    probeServerHealth();
  });
})();
