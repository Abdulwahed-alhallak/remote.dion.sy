# بحث GitHub: بدائل TeamViewer و AnyDesk مفتوحة المصدر

تاريخ التحقق: `2026-12-25` (عبر `gh api` مباشرة).

## مصفوفة المقارنة

| المشروع | النجوم | الرخصة | آخر إصدار | التقنية | النقل / الجدار الناري | العربية / RTL | التقييم لـ Dion Remote |
|---|---:|---|---|---|---|---|---|
| [`rustdesk/rustdesk`](https://github.com/rustdesk/rustdesk) + [`rustdesk-server`](https://github.com/rustdesk/rustdesk-server) | 137,540 + 11,055 | AGPL-3.0 | `1.5.5` / `1.1.16` | Rust + Flutter | P2P + TCP/UDP (`21115-21117`) + WebSocket (`21118-21119`) | جاهزة (`src/lang/ar.rs`) + RTL | الخيار المعتمد |
| [`lejianwen/rustdesk-api`](https://github.com/lejianwen/rustdesk-api) | 3,307 | MIT | `v2.7` | Go + Web Admin | HTTP/HTTPS (`21114`) | واجهة ويب متعددة اللغات | بديل مجاني لـ Server Pro |
| [`LewisOrton/tailremote`](https://github.com/LewisOrton/tailremote) | 16,631 | AGPL-3.0 | نشط | C + WebRTC | يحتاج Tailscale / LAN | غير مدعوم افتراضياً | ممتاز داخلياً، لا يناسب الزبائن |
| [`kunkundi/crossdesk`](https://github.com/kunkundi/crossdesk) | 14,877 | GPL-3.0 | `v1.7.13-4` | C++ (xmake) + WebRTC | P2P + TURN + SRTP | تشكيل عربي صعب | جيد، لكنه أصعب بالتخصيص |
| [`Ylianst/MeshCentral`](https://github.com/Ylianst/MeshCentral) | 7,970 | Apache-2.0 | نشط | Node.js + Web | Agent + WebSocket/WebRTC | جزئي | ممتاز لإدارة الأسطول (RMM) |
| [`immense/Remotely`](https://github.com/immense/Remotely) | 5,091 | GPL-3.0 | متوقف `2024-12` | .NET 8 + Blazor | SignalR + WebRTC | غير مكتمل | غير مستحسن (متوقف) |
| [`miroslavpejic85/p2p`](https://github.com/miroslavpejic85/p2p) | 4,107 | MIT | نشط | C# | P2P بسيط | غير مكتمل | خفيف، بلا ميزات كاملة |
| [`sqlpxc/airhand`](https://github.com/sqlpxc/airhand) | 2,601 | MIT | `v0.5.8` | Rust + Tauri/React | QUIC فقط (`UDP 4433`) | إنجليزي/صيني فقط | سريع جداً لكنه قيد التطوير |

## سبب اعتماد RustDesk 1.5.5 + Server 1.1.16 + API v2.7

1. **مجاني ومفتوح المصدر 100%**: يغطي `hbbs` و`hbbr` و`lejianwen/rustdesk-api` جميع مزايا TeamViewer/AnyDesk (الاتصال، دفتر العناوين، المجموعات، السجلات، لوحة الإدارة، عميل الويب) دون شراء Server Pro.
2. **يعمل خلف الشبكات المقيدة**: يدعم TCP وUDP وWebSocket عبر HTTPS (`443`) على عكس `Airhand` المعتمد على `UDP 4433` فقط والذي ينقطع عند حجب QUIC/UDP.
3. **الزبائن والعمل معاً**: نسخة محمولة (`EXE`) بلا تثبيت للزبائن، ونسخة `MSI` مع خدمة Windows (UAC وشاشة القفل وإعادة التشغيل) لأجهزة العمل.
4. **متوافق مع هوية `branding.dion.sy`**: واجهته مبنية بـ Flutter وهوية دايون توفر بالفعل حزمة `dion_design_system.dart` وملفات CSS/الخطوط والأيقونات.
5. **العربية جاهزة**: يحتوي `src/lang/ar.rs` على ترجمة عربية كاملة (68KB)، يحدّثها سكربت التخصيص باسم `دايون ريموت`.

## التزام الرخص

- **RustDesk & RustDesk Server (`AGPL-3.0`)**: يُسمح بالاستخدام التجاري والتعديل وإعادة التسمية مجاناً، بشرط إتاحة الكود المصدري المعدل تحت `AGPL-3.0` لمستخدمي النسخة المعدلة والشبكة، مع إزالة علامات RustDesk التجارية وتوضيح أن `Dion Remote` مبني على المشروع المفتوح المصدر.
- **rustdesk-api (`MIT`)**: يسمح بالاستخدام والتعديل مع حفظ إشعار الحقوق.
- **الخطوط (`Inter`, `Vazirmatn`, `Cairo`)**: محفوظة مع ملفات الرخص (`OFL` / `LICENSE`) داخل `branding/design-system/fonts/`.

## متى نعيد تقييم Airhand؟

عند استقرار إصدار `1.0` وإضافة احتياطي TCP/WebSocket ودعم العربية، يمكن اعتماده كخيار ثانٍ للألعاب والمونتاج عالي الإطارات (120fps AV1).
