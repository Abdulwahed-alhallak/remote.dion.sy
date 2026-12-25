// Pure-Dart core logic for Dion Remote self-hosted updater (zero external deps).
// Enforces strict HTTPS origin restriction and RFC 6234 streaming SHA-256 checks.
import 'dart:convert';
import 'dart:typed_data';

const String kDionVersion = '__DION_VERSION__';
const int kDionBuild = __DION_BUILD__;
const String kDionManifestUrl = '__DION_MANIFEST_URL__';
const String kDionAllowedHost = 'remote.dion.sy';
const String kDionAllowedPathPrefix = '/downloads/';
const String kDionEngineVersion = '1.5.5';
const int kDionMaxDownloadBytes = 150 * 1024 * 1024;
const String kDionAndroidSlot =
    String.fromEnvironment('DION_ANDROID_SLOT', defaultValue: 'android-apk');

final RegExp _kSha256HexRe = RegExp(r'^[0-9a-f]{64}$');
final RegExp _kSafeFileNameRe = RegExp(r'^[A-Za-z0-9._-]+$');

bool isValidSha256(String value) {
  return _kSha256HexRe.hasMatch(value.trim().toLowerCase());
}

String? resolveAllowedDownloadUrl(String raw) {
  final trimmed = raw.trim();
  if (trimmed.isEmpty) return null;

  Uri uri;
  if (trimmed.startsWith(kDionAllowedPathPrefix)) {
    final fileName = trimmed.substring(kDionAllowedPathPrefix.length);
    if (fileName.isEmpty ||
        fileName == '.' ||
        fileName == '..' ||
        fileName.contains('..') ||
        !_kSafeFileNameRe.hasMatch(fileName)) {
      return null;
    }
    uri = Uri(
      scheme: 'https',
      host: kDionAllowedHost,
      path: '$kDionAllowedPathPrefix$fileName',
    );
  } else {
    final parsed = Uri.tryParse(trimmed);
    if (parsed == null) return null;
    if (parsed.scheme != 'https') return null;
    if (parsed.host.toLowerCase() != kDionAllowedHost) return null;
    if (parsed.userInfo.isNotEmpty) return null;
    if (parsed.hasPort && parsed.port != 443) return null;
    if (parsed.hasQuery || parsed.hasFragment) return null;
    if (!parsed.path.startsWith(kDionAllowedPathPrefix)) return null;
    final fileName = parsed.path.substring(kDionAllowedPathPrefix.length);
    if (fileName.isEmpty ||
        fileName == '.' ||
        fileName == '..' ||
        fileName.contains('..') ||
        !_kSafeFileNameRe.hasMatch(fileName)) {
      return null;
    }
    uri = Uri(
      scheme: 'https',
      host: kDionAllowedHost,
      path: parsed.path,
    );
  }

  return uri.toString();
}

int compareSemver(String a, String b) {
  List<int>? parseParts(String raw) {
    final clean = raw.trim().replaceFirst(RegExp(r'^[vV]'), '');
    final parts = clean.split('.');
    if (parts.length != 3) return null;
    final nums = <int>[];
    for (final p in parts) {
      if (p.isEmpty) return null;
      final n = int.tryParse(p);
      if (n == null || n < 0) return null;
      nums.add(n);
    }
    return nums;
  }

  final pa = parseParts(a);
  final pb = parseParts(b);
  if (pa == null || pb == null) return 0;
  for (var i = 0; i < 3; i++) {
    if (pa[i] != pb[i]) return pa[i] < pb[i] ? -1 : 1;
  }
  return 0;
}

bool isUpdateNewer({
  required int remoteBuild,
  required String remoteVersion,
  required int localBuild,
  required String localVersion,
}) {
  if (remoteBuild > 0 && localBuild > 0) {
    if (remoteBuild != localBuild) {
      return remoteBuild > localBuild;
    }
  }
  return compareSemver(remoteVersion, localVersion) > 0;
}

String? selectReleaseSlot({
  required bool isWindows,
  required bool isAndroid,
  required bool isLinux,
  required String androidSlot,
}) {
  if (isWindows) return 'windows-x64-exe';
  if (isAndroid) {
    return androidSlot == 'android-controller-apk'
        ? 'android-controller-apk'
        : 'android-apk';
  }
  if (isLinux) return 'linux-amd64-deb';
  return null;
}

class DionUpdateInfo {
  final String version;
  final int build;
  final String slot;
  final String url;
  final String fileName;
  final String sha256;
  final String size;
  final bool mandatory;
  final String notesAr;
  final String notesEn;

  const DionUpdateInfo({
    required this.version,
    required this.build,
    required this.slot,
    required this.url,
    required this.fileName,
    required this.sha256,
    required this.size,
    required this.mandatory,
    required this.notesAr,
    required this.notesEn,
  });
}

DionUpdateInfo? parseUpdateManifest(
  String body, {
  required String slot,
  required int localBuild,
  required String localVersion,
}) {
  final decoded = jsonDecode(body);
  if (decoded is! Map<String, dynamic>) {
    throw const FormatException('Invalid manifest root');
  }
  final product = decoded['product']?.toString() ?? '';
  if (product != 'Dion Remote') {
    throw const FormatException('Unexpected manifest product');
  }

  final releasesRaw = decoded['releases'];
  if (releasesRaw is! List) {
    throw const FormatException('Missing releases list');
  }

  Map<String, dynamic>? matched;
  for (final item in releasesRaw) {
    if (item is Map<String, dynamic> && item['id']?.toString() == slot) {
      matched = item;
      break;
    }
  }
  if (matched == null) return null;

  final remoteVersion =
      (matched['version'] ?? decoded['version'] ?? '').toString().trim();
  if (remoteVersion.isEmpty) return null;

  final buildRaw = matched['build'] ?? decoded['build'];
  final remoteBuild = buildRaw is int
      ? buildRaw
      : int.tryParse(buildRaw?.toString() ?? '') ?? 0;

  if (!isUpdateNewer(
    remoteBuild: remoteBuild,
    remoteVersion: remoteVersion,
    localBuild: localBuild,
    localVersion: localVersion,
  )) {
    return null;
  }

  final safeUrl = resolveAllowedDownloadUrl(matched['url']?.toString() ?? '');
  if (safeUrl == null) {
    throw const FormatException('Blocked untrusted download URL');
  }
  final sha = (matched['sha256'] ?? '').toString().trim().toLowerCase();
  if (!isValidSha256(sha)) {
    throw const FormatException('Invalid SHA-256 checksum');
  }
  final fileName = safeUrl.substring(safeUrl.lastIndexOf('/') + 1);
  final size = (matched['size'] ?? '').toString().trim();
  final mandatory = (matched['mandatory'] ?? decoded['mandatory']) == true;
  final notesAr = (matched['notesAr'] ?? decoded['notesAr'] ?? '').toString().trim();
  final notesEn = (matched['notesEn'] ?? decoded['notesEn'] ?? '').toString().trim();

  return DionUpdateInfo(
    version: remoteVersion,
    build: remoteBuild,
    slot: slot,
    url: safeUrl,
    fileName: fileName,
    sha256: sha,
    size: size,
    mandatory: mandatory,
    notesAr: notesAr,
    notesEn: notesEn,
  );
}

/// Streaming RFC 6234 SHA-256 hasher (zero external package dependencies).
class DionSha256 {
  static const List<int> _k = <int>[
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1,
    0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
    0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147,
    0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
    0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
    0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
  ];

  final Uint32List _h = Uint32List.fromList(const <int>[
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
  ]);
  final Uint8List _buffer = Uint8List(64);
  final Uint32List _w = Uint32List(64);
  int _bufLen = 0;
  int _totalBytes = 0;
  bool _finalized = false;

  void add(List<int> data) {
    if (_finalized) {
      throw StateError('DionSha256 already finalized');
    }
    var offset = 0;
    final len = data.length;
    _totalBytes += len;
    while (offset < len) {
      final take = (64 - _bufLen) < (len - offset) ? (64 - _bufLen) : (len - offset);
      _buffer.setRange(_bufLen, _bufLen + take, data, offset);
      _bufLen += take;
      offset += take;
      if (_bufLen == 64) {
        _processBlock(_buffer);
        _bufLen = 0;
      }
    }
  }

  String digestHex() {
    if (!_finalized) {
      final bitLen = _totalBytes * 8;
      _buffer[_bufLen++] = 0x80;
      if (_bufLen > 56) {
        while (_bufLen < 64) {
          _buffer[_bufLen++] = 0;
        }
        _processBlock(_buffer);
        _bufLen = 0;
      }
      while (_bufLen < 56) {
        _buffer[_bufLen++] = 0;
      }
      final hi = (bitLen ~/ 0x100000000) & 0xffffffff;
      final lo = bitLen & 0xffffffff;
      _buffer[56] = (hi >> 24) & 0xff;
      _buffer[57] = (hi >> 16) & 0xff;
      _buffer[58] = (hi >> 8) & 0xff;
      _buffer[59] = hi & 0xff;
      _buffer[60] = (lo >> 24) & 0xff;
      _buffer[61] = (lo >> 16) & 0xff;
      _buffer[62] = (lo >> 8) & 0xff;
      _buffer[63] = lo & 0xff;
      _processBlock(_buffer);
      _finalized = true;
    }

    final sb = StringBuffer();
    for (var i = 0; i < 8; i++) {
      sb.write(_h[i].toRadixString(16).padLeft(8, '0'));
    }
    return sb.toString();
  }

  static int _rotr(int x, int n) => ((x >>> n) | (x << (32 - n))) & 0xffffffff;

  void _processBlock(Uint8List block) {
    final w = _w;
    for (var i = 0; i < 16; i++) {
      final j = i * 4;
      w[i] = ((block[j] << 24) |
              (block[j + 1] << 16) |
              (block[j + 2] << 8) |
              block[j + 3]) &
          0xffffffff;
    }
    for (var i = 16; i < 64; i++) {
      final s0 = _rotr(w[i - 15], 7) ^ _rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
      final s1 = _rotr(w[i - 2], 17) ^ _rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) & 0xffffffff;
    }

    var a = _h[0];
    var b = _h[1];
    var c = _h[2];
    var d = _h[3];
    var e = _h[4];
    var f = _h[5];
    var g = _h[6];
    var h = _h[7];

    for (var i = 0; i < 64; i++) {
      final s1 = _rotr(e, 6) ^ _rotr(e, 11) ^ _rotr(e, 25);
      final ch = (e & f) ^ ((~e & 0xffffffff) & g);
      final temp1 = (h + s1 + ch + _k[i] + w[i]) & 0xffffffff;
      final s0 = _rotr(a, 2) ^ _rotr(a, 13) ^ _rotr(a, 22);
      final maj = (a & b) ^ (a & c) ^ (b & c);
      final temp2 = (s0 + maj) & 0xffffffff;

      h = g;
      g = f;
      f = e;
      e = (d + temp1) & 0xffffffff;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) & 0xffffffff;
    }

    _h[0] = (_h[0] + a) & 0xffffffff;
    _h[1] = (_h[1] + b) & 0xffffffff;
    _h[2] = (_h[2] + c) & 0xffffffff;
    _h[3] = (_h[3] + d) & 0xffffffff;
    _h[4] = (_h[4] + e) & 0xffffffff;
    _h[5] = (_h[5] + f) & 0xffffffff;
    _h[6] = (_h[6] + g) & 0xffffffff;
    _h[7] = (_h[7] + h) & 0xffffffff;
  }

  static String hashBytes(List<int> bytes) {
    final h = DionSha256();
    h.add(bytes);
    return h.digestHex();
  }
}
