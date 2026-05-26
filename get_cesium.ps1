$r = Invoke-RestMethod -Uri 'https://api.github.com/repos/CesiumGS/cesium/releases/latest'
Write-Host "Tag: "
Write-Host "Name: "
Write-Host "Zipball: "
foreach ($a in $r.assets) {
    Write-Host "  Asset:  -> "
}
