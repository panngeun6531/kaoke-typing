# Download one file and refuse it unless its SHA-256 matches the pin.
# Used by .github/workflows/build-installer.yml for every build input
# (boost, librime, NSIS, WinSparkle); the pins live in that workflow.
#
# Usage:  pwsh tools/fetch_pinned.ps1 -Url <url> -Sha256 <hex> -OutFile <path>
param(
    [Parameter(Mandatory)][string]$Url,
    [Parameter(Mandatory)][string]$Sha256,
    [Parameter(Mandatory)][string]$OutFile,
    [int]$Attempts = 5
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$expected = $Sha256.ToLowerInvariant()
if ($expected -notmatch '^[0-9a-f]{64}$') { throw "not a SHA-256: $Sha256" }
$dir = Split-Path -Parent $OutFile
if ($dir) { New-Item -ItemType Directory -Force $dir | Out-Null }

for ($i = 1; $i -le $Attempts; $i++) {
    try {
        Write-Host "Downloading $Url (attempt $i/$Attempts)"
        # The Wget user agent makes SourceForge redirect straight to a mirror.
        Invoke-WebRequest -Uri $Url -OutFile $OutFile -UserAgent "Wget" -MaximumRedirection 10
        break
    } catch {
        Write-Host "  failed: $($_.Exception.Message)"
        if ($i -eq $Attempts) { throw "could not download $Url" }
        Start-Sleep -Seconds (5 * $i)
    }
}

$actual = (Get-FileHash -Algorithm SHA256 -Path $OutFile).Hash.ToLowerInvariant()
if ($actual -ne $expected) {
    Remove-Item -Force $OutFile
    throw "SHA-256 mismatch for ${Url}: expected $expected, got $actual (file deleted)"
}
Write-Host "SHA-256 verified: $actual  $OutFile"
