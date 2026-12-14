# Download the prebuilt librime (Windows, MSVC x64) used by tools/rime_session.py
# and tools/rime_eval.py and unpack it into <repo>/librime/. librime is BSD-3-Clause licensed; the
# binaries are only used for local testing and are never committed
# (librime/ is in .gitignore).
#
# Usage:  powershell -ExecutionPolicy Bypass -File tools/get_librime.ps1 [-Version 1.13.1]
param(
    [string]$Version = "1.13.1"
)

# Pinned release assets: asset name and SHA-256 (computed from a fresh download).
# To support another -Version, add its asset name and hash here first.
$pinned = @{
    "1.13.1" = @{
        Name   = "rime-1c23358-Windows-msvc-x64.7z"
        Sha256 = "05fcf8cc2d058a0186dd9f04d6e021ad41687db50dc81e85cf655dfabfdf0009"
    }
}

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

if (-not $pinned.ContainsKey($Version)) {
    throw "librime $Version has no pinned SHA-256 in tools/get_librime.ps1; add its asset name and hash to `$pinned first"
}
$pin = $pinned[$Version]

$repoRoot = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $repoRoot "librime"
$apiUrl = "https://api.github.com/repos/rime/librime/releases/tags/$Version"

Write-Host "Querying $apiUrl"
# On CI, GITHUB_TOKEN (if set) avoids the anonymous API rate limit.
$apiHeaders = @{ "User-Agent" = "rime-eval-fetch" }
if ($env:GITHUB_TOKEN) { $apiHeaders["Authorization"] = "Bearer $env:GITHUB_TOKEN" }
$release = Invoke-RestMethod -Uri $apiUrl -Headers $apiHeaders
$asset = $release.assets |
    Where-Object { $_.name -eq $pin.Name } |
    Select-Object -First 1
if ($null -eq $asset) {
    Write-Host "Assets in release ${Version}:"
    $release.assets | ForEach-Object { Write-Host "  $($_.name)" }
    throw "Pinned asset $($pin.Name) not found in librime release $Version"
}

New-Item -ItemType Directory -Force $dest | Out-Null
$archive = Join-Path $dest $asset.name
Write-Host "Downloading $($asset.name) ($($asset.size) bytes)"
# Download through the API asset endpoint (api.github.com) first; fall back to
# the github.com browser URL. Some networks only allow one of the two hosts.
try {
    Invoke-WebRequest -Uri $asset.url -OutFile $archive `
        -Headers ($apiHeaders + @{ "Accept" = "application/octet-stream" })
} catch {
    Write-Host "API download failed ($($_.Exception.Message)); trying $($asset.browser_download_url)"
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $archive
}

$actual = (Get-FileHash -Algorithm SHA256 -Path $archive).Hash.ToLowerInvariant()
if ($actual -ne $pin.Sha256) {
    Remove-Item -Force $archive
    throw "SHA-256 mismatch for $($asset.name): expected $($pin.Sha256), got $actual (file deleted)"
}
Write-Host "SHA-256 verified: $actual"

# The Windows 10/11 bsdtar (libarchive) reads .7z archives.
$tar = Join-Path $env:SystemRoot "System32\tar.exe"
Write-Host "Extracting into $dest"
& $tar -xf $archive -C $dest
if ($LASTEXITCODE -ne 0) { throw "tar failed to extract $archive (exit $LASTEXITCODE)" }
Remove-Item -Force $archive

# tools/rime_session.py drives rime.dll through ctypes. The Windows release
# assets do not ship rime_api_console.exe, so the DLL and the public header
# (struct layouts) are all that is needed.
$required = @("dist\lib\rime.dll", "dist\include\rime_api.h")
$missing = @()
foreach ($rel in $required) {
    if (-not (Test-Path (Join-Path $dest $rel))) { $missing += $rel }
}
if ($missing.Count -gt 0) {
    Write-Host "Contents of ${dest}\dist:"
    Get-ChildItem -Recurse (Join-Path $dest "dist") -ErrorAction SilentlyContinue |
        ForEach-Object { Write-Host "  $($_.FullName.Substring($dest.Length + 1))" }
    throw "librime $Version ($($asset.name)) is missing: $($missing -join ', ')"
}
Set-Content -Encoding ascii -Path (Join-Path $dest "VERSION.txt") -Value "$Version $($asset.name)"
Write-Host "OK: librime $Version ($($asset.name), SHA-256 verified) in $dest"
