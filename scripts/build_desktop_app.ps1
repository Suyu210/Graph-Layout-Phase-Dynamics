param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$BuildRoot = Join-Path $Root "tmp\desktop_app_pyinstaller"
$ReleaseRoot = Join-Path $Root "outputs\desktop_app\app_r1_windows_portable"
$Spec = Join-Path $Root "packaging\desktop_app\GraphVisualization.spec"
$Readme = Join-Path $Root "packaging\desktop_app\README.txt"

New-Item -ItemType Directory -Force -Path $BuildRoot, $ReleaseRoot | Out-Null

& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --workpath (Join-Path $BuildRoot "work") `
    --distpath $ReleaseRoot `
    $Spec

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

$AppDir = Join-Path $ReleaseRoot "GraphVisualization"
Copy-Item -LiteralPath $Readme -Destination (Join-Path $AppDir "README.txt") -Force

$BuildInfo = [ordered]@{
    product = "GraphVisualization"
    release = "APP-R1"
    packaging = "PyInstaller onedir"
    built_at = (Get-Date).ToString("o")
    python = (& $Python --version 2>&1 | Out-String).Trim()
}
$BuildInfo | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $AppDir "BUILD_INFO.json") -Encoding UTF8

$Checksums = Get-ChildItem -LiteralPath $AppDir -Recurse -File |
    Where-Object { $_.Name -ne "SHA256SUMS.txt" } |
    Sort-Object FullName |
    ForEach-Object {
        $RelativePath = $_.FullName.Substring($AppDir.Length + 1).Replace('\', '/')
        "{0}  {1}" -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $RelativePath
    }
$Checksums | Set-Content -LiteralPath (Join-Path $AppDir "SHA256SUMS.txt") -Encoding UTF8

Write-Output $AppDir
