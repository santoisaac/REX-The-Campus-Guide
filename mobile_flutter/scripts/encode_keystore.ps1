param(
    [string]$Keystore = "rex_release.jks"
)

if (-not (Test-Path $Keystore)) {
    Write-Error "Keystore not found: $Keystore"
    exit 1
}

[byte[]]$bytes = Get-Content -Path $Keystore -Encoding Byte
$b64 = [System.Convert]::ToBase64String($bytes)
Write-Output $b64
