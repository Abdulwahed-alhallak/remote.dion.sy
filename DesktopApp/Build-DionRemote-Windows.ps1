$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$Csc = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path $Csc)) {
  throw "csc.exe not found at $Csc"
}

$EngineExe = Join-Path $Root 'build-cache\rustdesk-1.5.5-x86_64.exe'
$ExpectedSha = '24102101febd3cecd44a31b015c36221bb21bd5369a580435252b43353888cd9'
if (-not (Test-Path $EngineExe)) {
  throw "Missing verified engine: $EngineExe"
}
$ActualSha = (Get-FileHash -Algorithm SHA256 -Path $EngineExe).Hash.ToLower()
if ($ActualSha -ne $ExpectedSha) {
  throw "Engine SHA-256 mismatch: $ActualSha != $ExpectedSha"
}

$Dist = Join-Path $Root 'dist'
New-Item -ItemType Directory -Force -Path $Dist | Out-Null

$OutSetup = Join-Path $Dist 'DionRemote-1.0.0-Setup.exe'
$Ico = Join-Path $Root 'branding\icons\dion-remote.ico'
$WordNavy = Join-Path $Root 'branding\brand\wordmark-navy.png'
$WordWhite = Join-Path $Root 'branding\brand\wordmark-white.png'
$Src = Join-Path $Root 'DesktopApp\DionRemoteLauncher.cs'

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
  /r:Microsoft.CSharp.dll `
  /resource:"$EngineExe,DionRemote.Engine.exe" `
  /resource:"$WordNavy,DionRemote.wordmark-navy.png" `
  /resource:"$WordWhite,DionRemote.wordmark-white.png" `
  /resource:"$Ico,DionRemote.app.ico" `
  $Src

if ($LASTEXITCODE -ne 0) {
  throw "csc.exe failed with exit code $LASTEXITCODE"
}

# Also copy verified standalone portable pre-configured EXE, MSI, and Android APK
$Token = '0nI3ETMxIjO5NnLu9Wak5SZ09WblJnI6ISehxWZyJCLik3cu42bpRmLlR3btVmcv8iOzBHd0hmI6ISawFmIsISPrRjc2g0RxUjMMZzc6VkYiVVV5pUbWR2UwNzdFpnQw4GUwhkU5FEcEJjd4JiOikXZrJCLik3cu42bpRmLlR3btVmciojI0N3boJye'
Copy-Item $EngineExe (Join-Path $Dist "DionRemote--$Token.exe") -Force
Copy-Item (Join-Path $Root 'build-cache\rustdesk-1.5.5-x86_64.msi') (Join-Path $Dist 'DionRemote-1.0.0-x64.msi') -Force
Copy-Item (Join-Path $Root 'build-cache\rustdesk-1.5.5-universal-signed.apk') (Join-Path $Dist 'DionRemote-1.0.0-android.apk') -Force

# Also provide a clean short-named portable EXE ZIP containing the auto-configured binary
$PortableZip = Join-Path $Dist 'DionRemote-1.0.0-Portable.zip'
if (Test-Path $PortableZip) { Remove-Item -Force $PortableZip }
Compress-Archive -Path (Join-Path $Dist "DionRemote--$Token.exe") -DestinationPath $PortableZip -Force
Remove-Item -Force (Join-Path $Dist "DionRemote--$Token.exe")

# Compute SHA-256 sums
$Sums = Get-ChildItem $Dist -File | Where-Object { $_.Name -ne 'SHA256SUMS.txt' } | Sort-Object Name | ForEach-Object {
  "$((Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLower())  $($_.Name)"
}
$Sums | Set-Content (Join-Path $Dist 'SHA256SUMS.txt') -Encoding ASCII

Write-Output "=== BUILT WINDOWS & ANDROID PACKAGES ==="
Get-ChildItem $Dist -File | Select-Object Name,@{n='MB';e={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize
