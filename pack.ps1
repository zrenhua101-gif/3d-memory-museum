# ============================================================================
#  Package the project into two ZIP files under .\dist
#
#    3D_Memory_Museum.zip          portable runtime  (x64 + x86 + models)
#    3D_Memory_Museum_source.zip   complete project (source + screenshots
#                                  evidence + runtime)
#
#  Run build_release.bat first so museum.exe / museum_x86.exe exist.
# ============================================================================
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
if (-not $root) { $root = (Get-Location).Path }
$dist = Join-Path $root 'dist'
New-Item -ItemType Directory -Force -Path $dist | Out-Null

foreach ($f in @('museum.exe', 'museum_x86.exe', 'play.bat', 'museum.cpp')) {
    if (-not (Test-Path (Join-Path $root $f))) {
        throw "Missing $f - run build_release.bat first."
    }
}

$temp = Join-Path $env:TEMP ('museum_pack_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $temp | Out-Null

try {
    # ------------------------------------------------------------ portable
    $portableName = '3D_Memory_Museum'
    $stage = Join-Path $temp $portableName
    New-Item -ItemType Directory -Path $stage | Out-Null
    Copy-Item (Join-Path $root 'museum.exe')     $stage -Force
    Copy-Item (Join-Path $root 'museum_x86.exe') $stage -Force
    Copy-Item (Join-Path $root 'play.bat')       $stage -Force
    Copy-Item (Join-Path $root 'models')         $stage -Recurse -Force
    foreach ($a in @('README_CN.txt', 'README_KO.txt', 'PREVIEW.jpg', 'PREVIEW_6views.jpg')) {
        $src = Join-Path $root (Join-Path 'dist_assets' $a)
        if (Test-Path $src) { Copy-Item $src $stage -Force }
    }

    $portableZip = Join-Path $dist '3D_Memory_Museum.zip'
    if (Test-Path $portableZip) { Remove-Item $portableZip -Force }
    Compress-Archive -Path $stage -DestinationPath $portableZip -CompressionLevel Optimal
    Write-Host ('portable : ' + $portableZip)

    # ------------------------------------------------------------ source
    $sourceName = '3D_Memory_Museum_source'
    $src = Join-Path $temp $sourceName
    New-Item -ItemType Directory -Path $src | Out-Null
    $files = @(
        'museum.cpp', 'museum.sln', 'museum.vcxproj', 'museum.vcxproj.filters',
        'build_release.bat', 'run.bat', 'play.bat', 'pack.ps1',
        'museum.exe', 'museum_x86.exe',
        'TEST_REPORT.md'
    )
    foreach ($f in $files) {
        $p = Join-Path $root $f
        if (Test-Path $p) { Copy-Item $p $src -Force }
    }
    Get-ChildItem $root -Filter '*.txt' -File | Copy-Item -Destination $src -Force
    foreach ($d in @('patch', 'models', 'test_evidence')) {
        $p = Join-Path $root $d
        if (Test-Path $p) { Copy-Item $p $src -Recurse -Force }
    }
    foreach ($a in @('README_CN.txt', 'README_KO.txt', 'PREVIEW.jpg', 'PREVIEW_6views.jpg')) {
        $p = Join-Path $root (Join-Path 'dist_assets' $a)
        if (Test-Path $p) { Copy-Item $p $src -Force }
    }
    Copy-Item (Join-Path $root 'screenshots') $src -Recurse -Force

    $sourceZip = Join-Path $dist '3D_Memory_Museum_source.zip'
    if (Test-Path $sourceZip) { Remove-Item $sourceZip -Force }
    Compress-Archive -Path $src -DestinationPath $sourceZip -CompressionLevel Optimal
    Write-Host ('source   : ' + $sourceZip)
}
finally {
    Remove-Item $temp -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Host ''
Write-Host '=============================================='
Get-ChildItem $dist -Filter '*.zip' | ForEach-Object {
    Write-Host (' ' + $_.Name + '  ' + [math]::Round($_.Length / 1MB, 2) + ' MB')
}
Write-Host '=============================================='
