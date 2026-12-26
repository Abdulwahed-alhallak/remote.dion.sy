$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$BrandCfg = Get-Content (Join-Path $Root 'client\brand.config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$DionVersion = [string]$BrandCfg.version
$Dist = Join-Path $Root 'dist'
$ApkName = "DionRemote-$DionVersion-android.apk"
$ApkPath = Join-Path $Dist $ApkName

if (-not (Test-Path $ApkPath)) {
  throw "Missing Full Android APK: $ApkPath"
}

$PlatformTools = 'C:\Android\Sdk\platform-tools'
$AdbFiles = @('adb.exe', 'AdbWinApi.dll', 'AdbWinUsbApi.dll', 'NOTICE.txt')
foreach ($f in $AdbFiles) {
  $src = Join-Path $PlatformTools $f
  if (-not (Test-Path $src)) {
    throw "Missing Android Platform Tools file: $src"
  }
}

$ApkSha256 = (Get-FileHash -Algorithm SHA256 -Path $ApkPath).Hash.ToLower()
$BundleName = "DionRemote-$DionVersion-android-adb-installer.zip"
$BundlePath = Join-Path $Dist $BundleName

$StageDir = Join-Path ([System.IO.Path]::GetTempPath()) ("dion-adb-bundle-" + [System.Guid]::NewGuid().ToString('N'))
$StageRoot = Join-Path $StageDir "DionRemote-$DionVersion-Android-ADB"
$StageAdb = Join-Path $StageRoot 'adb'

New-Item -ItemType Directory -Force -Path $StageAdb | Out-Null

try {
  Copy-Item $ApkPath (Join-Path $StageRoot $ApkName) -Force
  foreach ($f in $AdbFiles) {
    Copy-Item (Join-Path $PlatformTools $f) (Join-Path $StageAdb $f) -Force
  }

  $BatContent = @"
@echo off
setlocal
title Dion Remote $DionVersion - Android ADB Installer

if not exist "%~dp0Install-DionRemote-Android.ps1" (
  echo.
  echo [ERROR] Please extract the ZIP archive first before running this installer.
  echo         Right-click the ZIP file and choose "Extract All", then run this file again.
  echo.
  pause
  exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-DionRemote-Android.ps1"
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
"@
  [System.IO.File]::WriteAllText(
    (Join-Path $StageRoot 'Install-DionRemote-Android.bat'),
    $BatContent,
    (New-Object System.Text.ASCIIEncoding)
  )

  $Ps1Content = @"
`$ErrorActionPreference = 'Stop'

`$AppVersion = '$DionVersion'
`$ApkName = '$ApkName'
`$ExpectedSha256 = '$ApkSha256'
`$BaseDir = `$PSScriptRoot
`$AdbExe = Join-Path `$BaseDir 'adb\adb.exe'
`$ApkPath = Join-Path `$BaseDir `$ApkName

Write-Host '======================================================' -ForegroundColor Cyan
Write-Host "  Dion Remote `$AppVersion - Android Full ADB Installer" -ForegroundColor Cyan
Write-Host '======================================================' -ForegroundColor Cyan
Write-Host ''

if (-not (Test-Path `$AdbExe) -or -not (Test-Path `$ApkPath)) {
  Write-Host '[ERROR] Missing required bundle files.' -ForegroundColor Red
  Write-Host '        Extract the entire ZIP archive before running Install-DionRemote-Android.bat.' -ForegroundColor Yellow
  exit 1
}

Write-Host '[1/3] Verifying APK SHA-256 integrity...' -ForegroundColor White
`$ActualSha256 = (Get-FileHash -Algorithm SHA256 -Path `$ApkPath).Hash.ToLower()
if (`$ActualSha256 -ne `$ExpectedSha256) {
  Write-Host "[ERROR] SHA-256 mismatch!" -ForegroundColor Red
  Write-Host "        Expected: `$ExpectedSha256" -ForegroundColor Red
  Write-Host "        Actual:   `$ActualSha256" -ForegroundColor Red
  exit 2
}
Write-Host "      Verified: `$(`$ActualSha256.Substring(0, 16))..." -ForegroundColor Green
Write-Host ''

Write-Host '[2/3] Starting ADB server and detecting Android device...' -ForegroundColor White
try {
  `$prevEap = `$ErrorActionPreference
  `$ErrorActionPreference = 'Continue'
  & `$AdbExe start-server *> `$null
  Start-Sleep -Seconds 1
  `$ErrorActionPreference = `$prevEap

  `$TargetSerial = `$null
  `$TriedLibUsb = `$false
  while (-not `$TargetSerial) {
    `$prevEap = `$ErrorActionPreference
    `$ErrorActionPreference = 'Continue'
    `$RawLines = & `$AdbExe devices 2>`$null
    `$ErrorActionPreference = `$prevEap
    `$Devices = @()
    foreach (`$line in `$RawLines) {
      if (`$line -match '^([^\s]+)\s+(device|unauthorized|offline|authorizing)\s*`$') {
        `$Devices += [PSCustomObject]@{
          Serial = `$Matches[1]
          State  = `$Matches[2]
        }
      }
    }

    if (`$Devices.Count -eq 0 -and -not `$TriedLibUsb) {
      `$TriedLibUsb = `$true
      Write-Host '      Retrying USB detection with WinUSB/libusb backend...' -ForegroundColor DarkGray
      `$prevEap = `$ErrorActionPreference
      `$ErrorActionPreference = 'Continue'
      & `$AdbExe kill-server *> `$null
      Start-Sleep -Milliseconds 400
      `$env:ADB_LIBUSB = '1'
      & `$AdbExe start-server *> `$null
      Start-Sleep -Seconds 1
      `$ErrorActionPreference = `$prevEap
      continue
    }

    `$Ready = @(`$Devices | Where-Object { `$_.State -eq 'device' })
    `$Unauth = @(`$Devices | Where-Object { `$_.State -eq 'unauthorized' -or `$_.State -eq 'authorizing' })
    `$Offline = @(`$Devices | Where-Object { `$_.State -eq 'offline' })

    if (`$Ready.Count -eq 1) {
      `$TargetSerial = `$Ready[0].Serial
      Write-Host "      Connected device: `$TargetSerial" -ForegroundColor Green
      break
    }

    if (`$Ready.Count -gt 1) {
      Write-Host ''
      Write-Host 'Multiple Android devices detected:' -ForegroundColor Yellow
      for (`$i = 0; `$i -lt `$Ready.Count; `$i++) {
        Write-Host "  [`$(`$i + 1)] `$(`$Ready[`$i].Serial)"
      }
      `$choice = Read-Host 'Enter device number (or Q to quit)'
      if (`$choice -match '^[qQ]`$') { exit 3 }
      `$idx = 0
      if ([int]::TryParse(`$choice, [ref]`$idx) -and `$idx -ge 1 -and `$idx -le `$Ready.Count) {
        `$TargetSerial = `$Ready[`$idx - 1].Serial
        break
      }
      Write-Host 'Invalid selection. Try again.' -ForegroundColor Red
      continue
    }

    Write-Host ''
    if (`$Unauth.Count -gt 0) {
      Write-Host '[WAITING] Device detected but unauthorized.' -ForegroundColor Yellow
      Write-Host '          Unlock your Android device and tap "Allow USB debugging".' -ForegroundColor Yellow
    } elseif (`$Offline.Count -gt 0) {
      Write-Host '[WAITING] Device is offline. Unplug and reconnect the USB cable.' -ForegroundColor Yellow
    } else {
      Write-Host '[WAITING] No Android device detected.' -ForegroundColor Yellow
      Write-Host '          1. On Android: Settings -> About -> tap Build Number 7 times.'
      Write-Host '          2. Open Developer Options -> enable USB debugging.'
      Write-Host '          3. Connect the USB cable and tap Allow on the device.'
    }

    `$retry = Read-Host 'Press Enter to retry (or Q then Enter to quit)'
    if (`$retry -match '^[qQ]`$') {
      Write-Host 'Installation cancelled by user.' -ForegroundColor Yellow
      exit 3
    }
  }

  Write-Host ''
  Write-Host "[3/3] Installing `$ApkName onto `$TargetSerial..." -ForegroundColor White
  `$prevEap = `$ErrorActionPreference
  `$ErrorActionPreference = 'Continue'
  `$InstallOutput = (& `$AdbExe -s `$TargetSerial install -r `$ApkPath 2>&1 | Out-String)
  `$ExitCode = `$LASTEXITCODE
  `$ErrorActionPreference = `$prevEap
  Write-Host `$InstallOutput.Trim()

  if (`$ExitCode -ne 0 -or (`$InstallOutput -notmatch 'Success')) {
    Write-Host ''
    Write-Host '[ERROR] ADB installation failed.' -ForegroundColor Red
    Write-Host '        Check USB connection and confirm "Install via USB" is allowed in Developer Options.' -ForegroundColor Yellow
    exit 4
  }

  Write-Host ''
  Write-Host '======================================================' -ForegroundColor Green
  Write-Host "  SUCCESS: Dion Remote `$AppVersion installed cleanly!" -ForegroundColor Green
  Write-Host '======================================================' -ForegroundColor Green
  Write-Host 'Next on Android:' -ForegroundColor White
  Write-Host '  1. Open Dion Remote.'
  Write-Host '  2. Tap Share Screen -> Start Service and grant Input Control when prompted.'
  exit 0
}
finally {
  `$ErrorActionPreference = 'Continue'
  & `$AdbExe kill-server *> `$null
}
"@
  [System.IO.File]::WriteAllText(
    (Join-Path $StageRoot 'Install-DionRemote-Android.ps1'),
    $Ps1Content,
    (New-Object System.Text.UTF8Encoding($true))
  )

  # Validate generated PS1 script syntax strictly before zipping
  $ParseTokens = $null
  $ParseErrors = $null
  [System.Management.Automation.Language.Parser]::ParseFile(
    (Join-Path $StageRoot 'Install-DionRemote-Android.ps1'),
    [ref]$ParseTokens,
    [ref]$ParseErrors
  ) | Out-Null
  if ($ParseErrors -and $ParseErrors.Count -gt 0) {
    throw ("Generated Install-DionRemote-Android.ps1 has syntax errors: " + ($ParseErrors | ForEach-Object { $_.Message } | Out-String))
  }

  $ReadmeContent = @"
دايون ريموت ($DionVersion) — حزمة تثبيت أندرويد الكامل عبر ADB
==============================================================

تحتوي هذه الحزمة على تطبيق أندرويد الكامل ($ApkName) مدمجاً مع أداة ADB الرسمية لتثبيته مباشرة من كمبيوتر ويندوز دون حظر Play Protect.

خطوات التثبيت:
1. فك ضغط هذا الملف بالكامل (استخراج الكل / Extract All).
2. على جهاز الأندرويد: الإعدادات -> حول الجهاز -> اضغط رقم الإصدار 7 مرات لتفعيل خيارات المطور.
3. من خيارات المطور فعّل "تصحيح أخطاء USB" (USB debugging).
4. وصّل جهاز الأندرويد بالكمبيوتر عبر كابل USB واضغط "سماح" عند ظهور رسالة التفويض.
5. شغّل الملف Install-DionRemote-Android.bat وانتظر رسالة النجاح.

--------------------------------------------------------------
Dion Remote ($DionVersion) — Android Full ADB Installer Bundle
--------------------------------------------------------------

1. Extract this entire ZIP archive first.
2. On Android: enable Developer Options -> USB debugging.
3. Connect the Android device via USB and tap Allow on the prompt.
4. Double-click Install-DionRemote-Android.bat.

SHA-256 ($ApkName): $ApkSha256
Android Platform Tools license notice: adb\NOTICE.txt
"@
  [System.IO.File]::WriteAllText(
    (Join-Path $StageRoot 'README.txt'),
    $ReadmeContent,
    (New-Object System.Text.UTF8Encoding($true))
  )

  if (Test-Path $BundlePath) {
    Remove-Item -Force $BundlePath
  }
  Compress-Archive -Path $StageRoot -DestinationPath $BundlePath -CompressionLevel Optimal -Force

  $BundleSha = (Get-FileHash -Algorithm SHA256 -Path $BundlePath).Hash.ToLower()
  $BundleSizeBytes = (Get-Item $BundlePath).Length
  $BundleMb = [math]::Round($BundleSizeBytes / 1MB, 1)

  # Refresh dist/SHA256SUMS.txt while preserving cross-platform artifacts (e.g. Linux tarball built on VPS)
  $SumsPath = Join-Path $Dist 'SHA256SUMS.txt'
  $SumMap = [ordered]@{}
  if (Test-Path $SumsPath) {
    foreach ($line in Get-Content $SumsPath) {
      if ($line -match '^([0-9a-fA-F]{64})\s+(.+)$') {
        $SumMap[$Matches[2].Trim()] = $Matches[1].ToLower()
      }
    }
  }
  foreach ($f in (Get-ChildItem $Dist -File | Where-Object { $_.Name -ne 'SHA256SUMS.txt' })) {
    $SumMap[$f.Name] = (Get-FileHash -Algorithm SHA256 $f.FullName).Hash.ToLower()
  }
  $SortedLines = $SumMap.Keys | Sort-Object | ForEach-Object { "$($SumMap[$_])  $_" }
  $SortedLines | Set-Content $SumsPath -Encoding ASCII

  Write-Output "ADB BUNDLE OK | $BundleName | ${BundleMb} MB ($BundleSizeBytes bytes)"
  Write-Output "  APK_SHA256=$ApkSha256"
  Write-Output "  ZIP_SHA256=$BundleSha"
}
finally {
  if (Test-Path $StageDir) {
    Remove-Item -Recurse -Force $StageDir
  }
}
