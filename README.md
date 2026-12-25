# Dion Remote — دايون ريموت

منصة تحكم عن بُعد مفتوحة المصدر ومجانية بالكامل بهوية **دايون الإبداعية** (`branding.dion.sy` الإصدار `1.7.0`)، مبنية على:

- [`rustdesk/rustdesk`](https://github.com/rustdesk/rustdesk) (`1.5.5` — `AGPL-3.0`)
- [`rustdesk/rustdesk-server`](https://github.com/rustdesk/rustdesk-server) (`1.1.16` — `AGPL-3.0`)
- [`lejianwen/rustdesk-api`](https://github.com/lejianwen/rustdesk-api) (`v2.7` — `MIT`)

## مكونات المشروع

| المجلد | الوظيفة |
|---|---|
| `branding/` | أصول هوية دايون المعتمدة + أيقونات Dion Remote المولدة + نظام التصميم والخطوط |
| `server/` | خادم الاستضافة الذاتية (`hbbs` + `hbbr` + `api` + Caddy/Nginx + سكربتات الإعداد والنسخ) |
| `client/` | إعدادات التخصيص وسكربت تطبيق هوية دايون على RustDesk `1.5.5` + مولد الإعداد الفوري |
| `portal/` | بوابة الويب `Remote.dion.sy` لتحميل التطبيقات وتوليد الإعداد وفحص الخادم |
| `.github/workflows/` | بناء تلقائي لنسخ Windows EXE/MSI وAndroid APK وLinux DEB مع `SHA256SUMS.txt` |
| `scripts/` | توليد الأيقونات وفحص عزل الهوية البصرية (`check-brand-isolation.mjs`) |
| `docs/` | نتائج بحث GitHub ومقارنة المشاريع والرخص |

## البدء السريع

1. **فحص الهوية والاختبارات محلياً**:
   ```powershell
   npm run check:brand
   npm run test:client
   npm run test:portal
   ```
2. **معاينة بوابة الويب محلياً**:
   ```powershell
   python -m http.server 8090 --directory portal
   ```
3. **تشغيل الخادم على VPS** (`Ubuntu 22.04/24.04` مع `remote.dion.sy`):
   راجع [`server/README.ar.md`](server/README.ar.md).
4. **بناء تطبيق Dion Remote بعلامة دايون الكاملة**:
   ارفع المستودع العام على GitHub (`AGPL-3.0`) وأضف المتغير `DION_RS_PUB_KEY` ثم شغّل `Build Dion Remote Client` من GitHub Actions.

## الرخصة والإفصاح

يخضع هذا المشروع لمتطلبات `AGPL-3.0` الخاصة بـ RustDesk و`MIT` الخاصة بـ `rustdesk-api`. عند توزيع ملفات ثنائية معدلة أو تشغيل خادم معدل للجمهور يجب إبقاء المصدر المعدل متاحاً للمستخدمين. `Dion Remote` مشروع مستقل مبني على البرمجيات مفتوحة المصدر المذكورة وليس إصداراً رسمياً من RustDesk.
