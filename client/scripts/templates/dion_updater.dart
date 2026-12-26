// Self-hosted update checker & SHA-256 verified updater for Dion Remote.
import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:url_launcher/url_launcher.dart';

import 'dion_updater_core.dart';
import 'models/platform_model.dart';

class DionUpdater {
  static bool _started = false;
  static bool _checking = false;
  static bool _dialogOpen = false;
  static Timer? _initialTimer;
  static Timer? _periodicTimer;

  static bool _isArabic(BuildContext context) {
    try {
      final opt = bind.mainGetLocalOption(key: 'lang').trim().toLowerCase();
      if (opt.startsWith('ar')) return true;
      if (opt.isNotEmpty) return false;
    } catch (_) {}
    final locale = Localizations.maybeLocaleOf(context);
    return locale?.languageCode.toLowerCase() == 'ar';
  }

  static void start(BuildContext? Function() contextGetter) {
    if (_started || kIsWeb) return;
    _started = true;
    _initialTimer = Timer(const Duration(seconds: 6), () {
      final ctx = contextGetter();
      if (ctx != null && ctx.mounted) {
        unawaited(checkNow(ctx, manual: false));
      }
    });
    _periodicTimer = Timer.periodic(const Duration(hours: 6), (_) {
      final ctx = contextGetter();
      if (ctx != null && ctx.mounted) {
        unawaited(checkNow(ctx, manual: false));
      }
    });
  }

  static void stop() {
    _initialTimer?.cancel();
    _periodicTimer?.cancel();
    _initialTimer = null;
    _periodicTimer = null;
    _started = false;
  }

  static String? _currentSlot() {
    return selectReleaseSlot(
      isWindows: Platform.isWindows,
      isAndroid: Platform.isAndroid,
      isLinux: Platform.isLinux,
      androidSlot: kDionAndroidSlot,
    );
  }

  static Future<File> _skipMarkerFile() async {
    final dir = await getTemporaryDirectory();
    return File('${dir.path}${Platform.pathSeparator}dion-remote-skip-version.txt');
  }

  static Future<bool> _isSkipped(String version) async {
    try {
      final f = await _skipMarkerFile();
      if (!await f.exists()) return false;
      return (await f.readAsString()).trim() == version;
    } catch (_) {
      return false;
    }
  }

  static Future<void> _setSkipped(String version) async {
    try {
      final f = await _skipMarkerFile();
      await f.writeAsString(version.trim());
    } catch (_) {}
  }

  static Future<void> checkNow(
    BuildContext context, {
    bool manual = true,
  }) async {
    if (kIsWeb || _checking || _dialogOpen) return;
    final slot = _currentSlot();
    if (slot == null) return;

    _checking = true;
    final client = http.Client();
    try {
      final uri = Uri.parse(
        '$kDionManifestUrl?t=${DateTime.now().millisecondsSinceEpoch}',
      );
      final req = http.Request('GET', uri)
        ..followRedirects = false
        ..headers['Accept'] = 'application/json'
        ..headers['Cache-Control'] = 'no-cache';

      final streamed = await client.send(req).timeout(const Duration(seconds: 10));
      if (streamed.statusCode != 200) {
        throw HttpException('HTTP ${streamed.statusCode}');
      }
      final ct = (streamed.headers['content-type'] ?? '').toLowerCase();
      if (!ct.contains('json')) {
        throw const FormatException('Unexpected manifest content type');
      }
      final body = await streamed.stream.bytesToString().timeout(const Duration(seconds: 10));
      final info = parseUpdateManifest(
        body,
        slot: slot,
        localBuild: kDionBuild,
        localVersion: kDionVersion,
      );

      if (!context.mounted) return;

      if (info == null) {
        if (manual) {
          await _showInfoDialog(
            context,
            isAr: _isArabic(context),
            titleAr: 'محدث بالكامل',
            titleEn: 'Up to date',
            bodyAr: 'دايون ريموت $kDionVersion',
            bodyEn: 'Dion Remote $kDionVersion',
          );
        }
        return;
      }

      if (!manual && !info.mandatory && await _isSkipped(info.version)) {
        return;
      }

      if (!context.mounted) return;
      _dialogOpen = true;
      await showDialog<void>(
        context: context,
        barrierDismissible: !info.mandatory,
        builder: (ctx) => _DionUpdateDialog(
          info: info,
          isAr: _isArabic(ctx),
        ),
      );
    } catch (e) {
      debugPrint('DionUpdater check error: $e');
      if (manual && context.mounted) {
        await _showInfoDialog(
          context,
          isAr: _isArabic(context),
          titleAr: 'تعذر الفحص',
          titleEn: 'Check failed',
          bodyAr: 'تحقق من الاتصال بالخادم',
          bodyEn: 'Cannot reach update server',
        );
      }
    } finally {
      client.close();
      _dialogOpen = false;
      _checking = false;
    }
  }

  static Future<void> _showInfoDialog(
    BuildContext context, {
    required bool isAr,
    required String titleAr,
    required String titleEn,
    required String bodyAr,
    required String bodyEn,
  }) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final surface = isDark ? const Color(0xFF171717) : const Color(0xFFFFFFFF);
    final border = isDark ? const Color(0xFF393939) : const Color(0xFFDADADA);
    final fg = isDark ? const Color(0xFFF5F5F5) : const Color(0xFF171717);
    final fgSub = isDark ? const Color(0xFFD4D4D4) : const Color(0xFF525252);
    final btnBg = isDark ? const Color(0xFFF2F2F2) : const Color(0xFF171717);
    final btnFg = isDark ? const Color(0xFF171717) : const Color(0xFFFFFFFF);

    return showDialog<void>(
      context: context,
      builder: (ctx) => Directionality(
        textDirection: isAr ? TextDirection.rtl : TextDirection.ltr,
        child: AlertDialog(
          backgroundColor: surface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
            side: BorderSide(color: border, width: 1),
          ),
          title: Text(
            isAr ? titleAr : titleEn,
            style: TextStyle(color: fg, fontWeight: FontWeight.w700, fontSize: 16),
          ),
          content: Text(
            isAr ? bodyAr : bodyEn,
            style: TextStyle(color: fgSub, fontSize: 14),
          ),
          actions: [
            ElevatedButton(
              onPressed: () => Navigator.of(ctx).pop(),
              style: ElevatedButton.styleFrom(
                backgroundColor: btnBg,
                foregroundColor: btnFg,
                elevation: 0,
              ),
              child: Text(isAr ? 'حسناً' : 'OK'),
            ),
          ],
        ),
      ),
    );
  }
}

class _DionUpdateDialog extends StatefulWidget {
  final DionUpdateInfo info;
  final bool isAr;

  const _DionUpdateDialog({
    required this.info,
    required this.isAr,
  });

  @override
  State<_DionUpdateDialog> createState() => _DionUpdateDialogState();
}

class _DionUpdateDialogState extends State<_DionUpdateDialog> {
  bool _busy = false;
  double? _progress;
  String? _status;
  bool _isError = false;

  Future<void> _onUpdatePressed() async {
    if (_busy) return;
    final info = widget.info;
    final isAr = widget.isAr;

    if (!Platform.isWindows) {
      final uri = Uri.tryParse(info.url);
      if (uri != null &&
          uri.scheme == 'https' &&
          uri.host.toLowerCase() == kDionAllowedHost &&
          uri.path.startsWith(kDionAllowedPathPrefix)) {
        await launchUrl(uri, mode: LaunchMode.externalApplication);
      }
      if (mounted && !info.mandatory) {
        Navigator.of(context).pop();
      }
      return;
    }

    setState(() {
      _busy = true;
      _isError = false;
      _progress = 0;
      _status = isAr ? 'جارٍ التنزيل' : 'Downloading';
    });

    final client = http.Client();
    File? partFile;
    try {
      final safeUrl = resolveAllowedDownloadUrl(info.url);
      if (safeUrl == null) {
        throw const FormatException('Blocked untrusted download URL');
      }
      final tempDir = await getTemporaryDirectory();
      final finalPath = '${tempDir.path}${Platform.pathSeparator}${info.fileName}';
      partFile = File('$finalPath.part');
      if (await partFile.exists()) {
        await partFile.delete();
      }

      final req = http.Request('GET', Uri.parse(safeUrl))
        ..followRedirects = false
        ..headers['Cache-Control'] = 'no-cache';

      final resp = await client.send(req).timeout(const Duration(seconds: 25));
      if (resp.statusCode != 200) {
        throw HttpException('HTTP ${resp.statusCode}');
      }
      final total = resp.contentLength ?? 0;
      if (total > kDionMaxDownloadBytes) {
        throw const FormatException('File exceeds size limit');
      }

      final sink = partFile.openWrite();
      final hasher = DionSha256();
      var received = 0;
      try {
        await for (final chunk in resp.stream.timeout(const Duration(seconds: 90))) {
          received += chunk.length;
          if (received > kDionMaxDownloadBytes) {
            throw const FormatException('File exceeds size limit');
          }
          sink.add(chunk);
          hasher.add(chunk);
          if (mounted && total > 0) {
            setState(() {
              _progress = (received / total).clamp(0.0, 1.0);
            });
          }
        }
        await sink.flush();
      } finally {
        await sink.close();
      }

      if (mounted) {
        setState(() {
          _progress = 1.0;
          _status = isAr ? 'التحقق من البصمة' : 'Verifying checksum';
        });
      }

      final digest = hasher.digestHex();
      if (digest != info.sha256) {
        if (await partFile.exists()) {
          await partFile.delete();
        }
        throw const FormatException('SHA-256 mismatch');
      }

      final finalFile = File(finalPath);
      if (await finalFile.exists()) {
        await finalFile.delete();
      }
      await partFile.rename(finalPath);

      final isInstalled = Platform.resolvedExecutable
          .toLowerCase()
          .contains(r'\dionone\dionremote\');
      await Process.start(
        finalPath,
        isInstalled ? const ['--install-now'] : const [],
        mode: ProcessStartMode.detached,
      );

      if (mounted) {
        setState(() {
          _busy = false;
          _status = isAr ? 'بدأ التثبيت' : 'Installer launched';
        });
        if (!info.mandatory) {
          Navigator.of(context).pop();
        }
      }
    } catch (e) {
      debugPrint('DionUpdater install error: $e');
      try {
        if (partFile != null && await partFile.exists()) {
          await partFile.delete();
        }
      } catch (_) {}
      if (mounted) {
        setState(() {
          _busy = false;
          _isError = true;
          _progress = null;
          _status = e.toString().contains('SHA-256')
              ? (isAr ? 'فشل التحقق' : 'Checksum mismatch')
              : (isAr ? 'فشل التنزيل' : 'Download failed');
        });
      }
    } finally {
      client.close();
    }
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isAr;
    final info = widget.info;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final surface = isDark ? const Color(0xFF171717) : const Color(0xFFFFFFFF);
    final border = isDark ? const Color(0xFF393939) : const Color(0xFFDADADA);
    final fg = isDark ? const Color(0xFFF5F5F5) : const Color(0xFF171717);
    final fgSub = isDark ? const Color(0xFFD4D4D4) : const Color(0xFF525252);
    final btnBg = isDark ? const Color(0xFFF2F2F2) : const Color(0xFF171717);
    final btnFg = isDark ? const Color(0xFF171717) : const Color(0xFFFFFFFF);
    final note = isAr
        ? (info.notesAr.isNotEmpty ? info.notesAr : info.notesEn)
        : (info.notesEn.isNotEmpty ? info.notesEn : info.notesAr);

    return Directionality(
      textDirection: isAr ? TextDirection.rtl : TextDirection.ltr,
      child: AlertDialog(
        backgroundColor: surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: BorderSide(color: border, width: 1),
        ),
        title: Row(
          children: [
            Icon(Icons.system_update_alt_rounded, color: fg, size: 20),
            const SizedBox(width: 8),
            Text(
              isAr ? 'تحديث متوفر' : 'Update ready',
              style: TextStyle(color: fg, fontWeight: FontWeight.w700, fontSize: 16),
            ),
          ],
        ),
        content: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 340),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '$kDionVersion -> ${info.version}',
                style: TextStyle(
                  color: fg,
                  fontWeight: FontWeight.w700,
                  fontSize: 18,
                  letterSpacing: 0.2,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                [if (info.size.isNotEmpty) info.size, 'SHA-256'].join(' · '),
                style: TextStyle(color: fgSub, fontSize: 12),
              ),
              if (note.isNotEmpty) ...[
                const SizedBox(height: 10),
                Text(
                  note,
                  style: TextStyle(color: fgSub, fontSize: 13.5, height: 1.4),
                ),
              ],
              if (_progress != null) ...[
                const SizedBox(height: 14),
                LinearProgressIndicator(
                  value: _progress,
                  backgroundColor: border,
                  color: btnBg,
                  minHeight: 5,
                ),
              ],
              if (_status != null) ...[
                const SizedBox(height: 8),
                Text(
                  _status!,
                  style: TextStyle(
                    color: _isError ? Colors.redAccent : fgSub,
                    fontSize: 12.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ],
          ),
        ),
        actions: [
          if (!info.mandatory && !_busy)
            OutlinedButton(
              onPressed: () async {
                await DionUpdater._setSkipped(info.version);
                if (context.mounted) Navigator.of(context).pop();
              },
              style: OutlinedButton.styleFrom(
                foregroundColor: fg,
                side: BorderSide(color: border, width: 1),
              ),
              child: Text(isAr ? 'لاحقاً' : 'Later'),
            ),
          ElevatedButton(
            onPressed: _busy ? null : _onUpdatePressed,
            style: ElevatedButton.styleFrom(
              backgroundColor: btnBg,
              foregroundColor: btnFg,
              elevation: 0,
            ),
            child: Text(
              Platform.isWindows
                  ? (isAr ? 'تحديث الآن' : 'Update now')
                  : (isAr ? 'تحميل التحديث' : 'Download'),
            ),
          ),
        ],
      ),
    );
  }
}
