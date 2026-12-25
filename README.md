# Dion Remote — دايون ريموت

منصة تحكم عن بُعد مفتوحة المصدر ومجانية بالكامل بهوية **دايون الإبداعية** (`branding.dion.sy` الإصدار `1.7.0`)، تعمل على خادم خاص حي في `https://remote.dion.sy`:

- [`rustdesk/rustdesk`](https://github.com/rustdesk/rustdesk) (`1.5.5` — `AGPL-3.0`)
- [`rustdesk/rustdesk-server`](https://github.com/rustdesk/rustdesk-server) (`1.1.16` — `AGPL-3.0`)
- [`lejianwen/rustdesk-api`](https://github.com/lejianwen/rustdesk-api) (`v2.7` — `MIT`)

## النسخ المنشورة حالياً (`https://remote.dion.sy/downloads/`)

| المنصة | الملف | المزايا الرئيسية |
|---|---|---|
| Windows مثبّت | `DionRemote-1.0.0-Setup.exe` | تثبيت في `C:\Program Files\DionOne\DionRemote` + خدمة نظام + LAN ذكي |
| Windows محمول | `DionRemote-1.0.0-Portable.zip` | تشغيل فوري بلا تثبيت للدعم السريع |
| Android تحكم | `DionRemote-1.0.0-android-controller.apk` | `arm64-v8a` بأقل الصلاحيات (بدون `BIND_ACCESSIBILITY_SERVICE`) للتحكم بالكمبيوترات |
| Android كامل | `DionRemote-1.0.0-android.apk` | `arm64-v8a` تحكم بالاتجاهين بالهاتف (يتطلب `adb install` أو تعطيل فحص Play Protect مؤقتاً) |
| Linux x64 | `DionRemote-1.0.0-linux-amd64.tar.gz` | حزمة أصلية مترجمة بهوية دايون وميزة LAN الذكي |
| الويب | `https://remote.dion.sy/webclient/` | وصول فوري عبر المتصفح |

> حزمة `macOS DMG` بانتظار البناء لأنها تتطلب جهاز macOS وXcode.

## الشبكة والاكتشاف الذكي (LAN)

- **المنافذ على الخادم (`remote.dion.sy`):** `21115/tcp`، `21116/tcp+udp`، `21117/tcp`، واحتياطي WebSocket عبر `wss://remote.dion.sy/ws/id` و`/ws/relay` (`443`).
- **الاتصال المحلي الذكي على كل الأجهزة:**
  - `direct-server` مفعل افتراضياً (`21118/tcp`) مع خيار إيقافه (`N`).
  - اكتشاف UDP `21119` بالبث الموجّه للشبكة الفرعية وتجاهل أنفاق VPN `/32` وعناوين `169.254.x.x`.
  - مستمع LAN مشفر `21120/tcp` يتحقق من `SignedId` ومفتاح السيرفر `RS_PUB_KEY` قبل تجاوز الوسيط (`relay`).

## البنية والنسخ الاحتياطي

| المسار | الوظيفة |
|---|---|
| `branding/` | أصول هوية دايون المعتمدة + أيقونات Windows وAndroid التكيفية والدائرية والإشعارات |
| `client/` | إعدادات التخصيص وسكربت الرقعة الموحد `apply-dion-branding.py` واختبارات `pytest` |
| `windows/` | سكربت ومثبّت Windows الأصلي `DionRemoteNativeSetup.cs` |
| `portal/` | بوابة الويب `remote.dion.sy` ومولّد الإعداد وسجل `manifest.json` |
| `server/` | Docker Compose (`hbbs` + `hbbr` + `api`) وسكربت `backup-server.sh` (نسخ يومي `03:15` مع حفظ `14` يوماً) |
| `scripts/` | توليد الأيقونات وفحص عزل الهوية البصرية `check-brand-isolation.mjs` |

## الفحوص المحلية

```powershell
npm run check:brand
npm run test:client
```

## أمان مهم

- احتفظ بنسخة احتياطية آمنة من مفتاح توقيع Android (`F:\Tools\dr-build\keystore\dion-remote-release.jks` و`key.properties`) خارج المستودع.
- غيّر كلمة مرور لوحة الإدارة الأولية على `https://remote.dion.sy/_admin/`.
- يخضع المشروع لمتطلبات `AGPL-3.0` الخاصة بـ RustDesk و`MIT` الخاصة بـ `rustdesk-api`.
