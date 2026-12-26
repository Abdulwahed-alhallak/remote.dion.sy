$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$BrandCfg = Get-Content (Join-Path $Root 'client\brand.config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$DionVersion = [string]$BrandCfg.version
$DionBuild = [int]$BrandCfg.build
# Keep Android versionCode strictly above previous RustDesk 1.5.5+73 (2073 on arm64-v8a split-per-abi)
$AndroidBuildNumber = 72 + $DionBuild

$FlutterBin = 'F:\Tools\dr-build\flutter\bin\flutter.bat'
$FlutterDir = 'F:\Tools\dr-build\rustdesk-src\flutter'
$ManifestPath = Join-Path $FlutterDir 'android\app\src\main\AndroidManifest.xml'
$ApkOut = Join-Path $FlutterDir 'build\app\outputs\flutter-apk\app-arm64-v8a-release.apk'
$Dist = Join-Path $Root 'dist'
New-Item -ItemType Directory -Force -Path $Dist | Out-Null

$env:PUB_CACHE = 'F:\Tools\cache\PubCache'
$env:VCPKG_ROOT = 'F:\Tools\dr-build\vcpkg'
$env:ANDROID_HOME = 'C:\Android\Sdk'
$env:ANDROID_NDK_HOME = 'C:\Android\Sdk\ndk\28.2.13676358'
$env:JAVA_HOME = 'C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot'

$BuildTools = 'C:\Android\Sdk\build-tools\35.0.0'
$ApkSigner = Join-Path $BuildTools 'apksigner.bat'
$Aapt = Join-Path $BuildTools 'aapt.exe'

$OriginalManifest = [System.IO.File]::ReadAllText($ManifestPath, [System.Text.Encoding]::UTF8)

function Verify-Apk([string]$ApkPath, [string]$Label, [bool]$ExpectControlled) {
  & $ApkSigner verify --print-certs $ApkPath | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "apksigner verify failed for $Label" }
  $badging = & $Aapt dump badging $ApkPath | Select-Object -First 1
  $xml = & $Aapt dump xmltree $ApkPath AndroidManifest.xml | Out-String
  $hasInput = [bool]($xml -match 'InputService')
  $hasA11y = [bool]($xml -match 'BIND_ACCESSIBILITY_SERVICE')
  $hasOverlay = [bool]($xml -match 'SYSTEM_ALERT_WINDOW')
  $hasMediaProj = [bool]($xml -match 'MEDIA_PROJECTION')
  if ($hasInput -ne $ExpectControlled -or $hasA11y -ne $ExpectControlled -or $hasOverlay -ne $ExpectControlled -or $hasMediaProj -ne $ExpectControlled) {
    throw "Manifest invariant failed for ${Label}: Input=$hasInput A11Y=$hasA11y Overlay=$hasOverlay MediaProj=$hasMediaProj (expected $ExpectControlled)"
  }
  $hash = (Get-FileHash -Algorithm SHA256 $ApkPath).Hash.ToLower()
  $mb = [math]::Round((Get-Item $ApkPath).Length / 1MB, 2)
  Write-Output "$Label OK | ${mb} MB | $badging"
  Write-Output "  PERMS Input=$hasInput A11Y=$hasA11y Overlay=$hasOverlay MediaProj=$hasMediaProj"
  Write-Output "  SHA256=$hash"
}

try {
  Set-Location $FlutterDir

  # 1. Build Full APK (two-way control)
  Write-Output "=== [1/2] Building DionRemote-$DionVersion-android.apk (Full, buildNumber=$AndroidBuildNumber) ==="
  & $FlutterBin build apk --release --no-pub --target-platform android-arm64 --split-per-abi `
    --build-name=$DionVersion --build-number=$AndroidBuildNumber `
    --dart-define=DION_ANDROID_SLOT=android-apk
  if ($LASTEXITCODE -ne 0) { throw "Full APK build failed: $LASTEXITCODE" }
  $FullDst = Join-Path $Dist "DionRemote-$DionVersion-android.apk"
  Copy-Item $ApkOut $FullDst -Force
  Verify-Apk $FullDst "FULL" $true

  # 2. Build Controller APK (least-privilege, avoids Play Protect accessibility block)
  Write-Output "=== [2/2] Building DionRemote-$DionVersion-android-controller.apk (Controller, buildNumber=$AndroidBuildNumber) ==="
  $ctrlManifest = $OriginalManifest
  $ctrlManifest = [regex]::Replace($ctrlManifest, '\s*<uses-permission android:name="android\.permission\.FOREGROUND_SERVICE_MEDIA_PROJECTION"\s*/>\r?\n?', "`n")
  $ctrlManifest = [regex]::Replace($ctrlManifest, '\s*<uses-permission android:name="android\.permission\.SYSTEM_ALERT_WINDOW"\s*/>\r?\n?', "`n")
  $ctrlManifest = [regex]::Replace($ctrlManifest, '\s*<service\s+android:name="\.InputService"[\s\S]*?</service>\r?\n?', "`n")
  $ctrlManifest = $ctrlManifest.Replace('specialUse|mediaProjection|microphone', 'specialUse|microphone')
  if ($ctrlManifest -match 'InputService|BIND_ACCESSIBILITY_SERVICE|SYSTEM_ALERT_WINDOW|MEDIA_PROJECTION|mediaProjection') {
    throw 'Controller manifest still contains stripped controlled-device permissions!'
  }
  [System.IO.File]::WriteAllText($ManifestPath, $ctrlManifest, [System.Text.Encoding]::UTF8)

  & $FlutterBin build apk --release --no-pub --target-platform android-arm64 --split-per-abi `
    --build-name=$DionVersion --build-number=$AndroidBuildNumber `
    --dart-define=DION_ANDROID_SLOT=android-controller-apk
  if ($LASTEXITCODE -ne 0) { throw "Controller APK build failed: $LASTEXITCODE" }
  $CtrlDst = Join-Path $Dist "DionRemote-$DionVersion-android-controller.apk"
  Copy-Item $ApkOut $CtrlDst -Force
  Verify-Apk $CtrlDst "CTRL" $false
}
finally {
  [System.IO.File]::WriteAllText($ManifestPath, $OriginalManifest, [System.Text.Encoding]::UTF8)
  Write-Output 'AndroidManifest.xml restored cleanly.'
}
