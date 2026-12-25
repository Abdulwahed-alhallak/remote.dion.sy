# عميل Dion Remote (دايون ريموت)

يطبّق [`scripts/apply-dion-branding.py`](scripts/apply-dion-branding.py) هوية **دايون الإبداعية** وإعدادات خادم `remote.dion.sy` على الكود المصدري المثبّت لـ `rustdesk/rustdesk` الإصدار `1.5.5` (وحدة `hbb_common` المرجعية `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`).

## طريقتا الاستخدام

1. **التشغيل الفوري (بلا انتظار بناء)**:
   ```powershell
   python client/scripts/generate-rustdesk-config.py `
     --host remote.dion.sy `
     --api https://remote.dion.sy `
     --relay remote.dion.sy:21117 `
     --key "<PUBLIC_KEY>" `
     --format cli
   ```
   الناتج مطابق حرفياً لخوارزمية `src/custom_server.rs` في RustDesk `1.5.5`.

2. **بناء نسخة بهوية دايون الكاملة**:
   - أضف المتغير `DION_RS_PUB_KEY` في `Settings -> Secrets and variables -> Actions`.
   - شغّل سير العمل `Build Dion Remote Client` في GitHub Actions.
   - تُنتج ملفات Windows x64 وLinux amd64 مع `SHA256SUMS.txt`.

## الاختبارات

```powershell
python -m pytest client/tests -v
```
