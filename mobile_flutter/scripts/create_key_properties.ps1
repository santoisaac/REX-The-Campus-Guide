param()

# Usage: $env:KEYSTORE_PASSWORD='...'; $env:KEY_PASSWORD='...'; $env:KEY_ALIAS='rex_key'; .\create_key_properties.ps1
$keystorePassword = $env:KEYSTORE_PASSWORD
$keyPassword = $env:KEY_PASSWORD
$keyAlias = $env:KEY_ALIAS
if (-not $keyAlias) { $keyAlias = 'rex_key' }
$storeFile = $env:STORE_FILE
if (-not $storeFile) { $storeFile = '..\rex_release.jks' }

if (-not $keystorePassword -or -not $keyPassword) {
    Write-Error "Please set KEYSTORE_PASSWORD and KEY_PASSWORD environment variables."
    exit 1
}

$outDir = Join-Path -Path (Get-Location) -ChildPath "android"
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir | Out-Null }

$content = @"
storePassword=$keystorePassword
keyPassword=$keyPassword
keyAlias=$keyAlias
storeFile=$storeFile
"@

$path = Join-Path $outDir 'key.properties'
Set-Content -Path $path -Value $content -Encoding UTF8
Write-Host "Created $path"
