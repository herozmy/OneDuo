# 仅从 Apple 官方地址下载，并验证签名后提取安装器需要的 MSI。
$ErrorActionPreference = 'Stop'
$dest = Join-Path $PSScriptRoot 'drivers'
New-Item -ItemType Directory -Force $dest | Out-Null
$seven = (Get-Command 7z -ErrorAction Stop).Source
function Get-AppleMsi($url, $msi, $name) {
    $work = Join-Path $env:TEMP "oneduo-$name"
    New-Item -ItemType Directory -Force $work | Out-Null
    $setup = Join-Path $work 'setup.exe'
    Invoke-WebRequest $url -OutFile $setup
    $sig = Get-AuthenticodeSignature $setup
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Apple Inc') {
        throw "Apple installer signature check failed: $name"
    }
    & $seven x $setup "-o$work/extracted" -y | Out-Null
    if ($LASTEXITCODE -gt 1) { throw "Cannot extract $name" }
    $file = Get-ChildItem (Join-Path $work 'extracted') -Filter $msi -Recurse | Select-Object -First 1
    if (-not $file) { throw "Missing $msi in $name" }
    Copy-Item $file.FullName (Join-Path $dest $msi)
}
Get-AppleMsi 'https://www.apple.com/itunes/download/win64' 'AppleMobileDeviceSupport64.msi' 'itunes'
Get-AppleMsi 'https://download.info.apple.com/Mac_OS_X/061-8098.20100603.gthyu/BonjourPSSetup.exe' 'Bonjour64.msi' 'bonjour'
