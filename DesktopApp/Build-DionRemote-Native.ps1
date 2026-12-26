$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$Csc = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$ReleaseDir = 'F:\Tools\dr-build\rustdesk-src\flutter\build\windows\x64\runner\Release'
if (-not (Test-Path (Join-Path $ReleaseDir 'rustdesk.exe'))) {
  throw "Native build output missing: $ReleaseDir\rustdesk.exe"
}

$Stage = Join-Path $Root 'build-cache\dion-remote-native-win'
if (Test-Path $Stage) { Remove-Item -Recurse -Force $Stage }
New-Item -ItemType Directory -Force -Path $Stage | Out-Null

# Copy full native compiled Flutter + Rust + hwcodec bundle
Copy-Item -Path "$ReleaseDir\*" -Destination $Stage -Recurse -Force

# Rename executable cleanly to DionRemote.exe (matches APP_NAME = "DionRemote", no spaces)
Move-Item -Path (Join-Path $Stage 'rustdesk.exe') -Destination (Join-Path $Stage 'DionRemote.exe') -Force

# Include official Dion Remote icon and AGPL-3.0 notice
Copy-Item (Join-Path $Root 'branding\icons\dion-remote.ico') (Join-Path $Stage 'dion-remote.ico') -Force
Copy-Item 'F:\Tools\dr-build\rustdesk-src\NOTICE-DION-REMOTE.txt' (Join-Path $Stage 'NOTICE-DION-REMOTE.txt') -Force

$Dist = Join-Path $Root 'dist'
New-Item -ItemType Directory -Force -Path $Dist | Out-Null

$BrandCfg = Get-Content (Join-Path $Root 'client\brand.config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$DionVersion = if ($BrandCfg.version) { $BrandCfg.version } else { '1.0.1' }

$BundleZip = Join-Path $Dist "DionRemote-$DionVersion-Portable.zip"
if (Test-Path $BundleZip) { Remove-Item -Force $BundleZip }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($Stage, $BundleZip, [System.IO.Compression.CompressionLevel]::Optimal, $false)

$OutSetup = Join-Path $Dist "DionRemote-$DionVersion-Setup.exe"
$Ico = Join-Path $Root 'branding\icons\dion-remote.ico'
$WordNavy = Join-Path $Root 'branding\brand\wordmark-navy.png'
$WordWhite = Join-Path $Root 'branding\brand\wordmark-white.png'
$Src = Join-Path $Root 'DesktopApp\DionRemoteNativeSetup.cs'

& $Csc `
  /nologo `
  /target:winexe `
  /optimize+ `
  /platform:x64 `
  /out:$OutSetup `
  /win32icon:$Ico `
  /r:System.dll `
  /r:System.Drawing.dll `
  /r:System.Windows.Forms.dll `
  /r:System.IO.Compression.dll `
  /r:System.IO.Compression.FileSystem.dll `
  /r:Microsoft.CSharp.dll `
  /resource:"$BundleZip,DionRemote.NativeBundle.zip" `
  /resource:"$WordNavy,DionRemote.wordmark-navy.png" `
  /resource:"$WordWhite,DionRemote.wordmark-white.png" `
  /resource:"$Ico,DionRemote.app.ico" `
  $Src

if ($LASTEXITCODE -ne 0) {
  throw "csc.exe failed with exit code $LASTEXITCODE"
}

$Sums = Get-ChildItem $Dist -File | Where-Object { $_.Name -ne 'SHA256SUMS.txt' } | Sort-Object Name | ForEach-Object {
  "$((Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLower())  $($_.Name)"
}
$Sums | Set-Content (Join-Path $Dist 'SHA256SUMS.txt') -Encoding ASCII

Write-Output '=== NATIVE DION REMOTE PACKAGES READY ==='
Get-ChildItem $Dist -File | Select-Object Name,@{n='MB';e={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize
Get-Content (Join-Path $Dist 'SHA256SUMS.txt')
