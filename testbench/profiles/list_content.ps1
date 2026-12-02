# list_content.ps1 - writes the content list of the current user as sorted JSON.
# Contains: files (relative path + SHA-256), installed programs from the registry uninstall keys
# (display name + version), installed packages from winget (id + version), and the three settings
# (keyboard layout, time zone, wallpaper). The two program lists are separate sections so they can
# be compared. No dates or timestamps, so two builds of the same profile give identical files.
#
#   C:\testbench\profiles\list_content.ps1 -OutputPath C:\testbench\out\run1.json

param(
    [Parameter(Mandatory)][string]$OutputPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-SortedByOrdinal {
    # Ordinal sort: same order on every machine and PowerShell version (Sort-Object is culture-aware).
    param([string[]]$Keys)
    $copy = [string[]]@($Keys)
    [Array]::Sort($copy, [StringComparer]::Ordinal)
    return $copy
}

# --- files ---------------------------------------------------------------
$folders = [ordered]@{
    Desktop   = [Environment]::GetFolderPath('Desktop')
    Documents = [Environment]::GetFolderPath('MyDocuments')
    Downloads = Join-Path $env:USERPROFILE 'Downloads'
    Music     = [Environment]::GetFolderPath('MyMusic')
    Pictures  = [Environment]::GetFolderPath('MyPictures')
    Videos    = [Environment]::GetFolderPath('MyVideos')
}
$hashByPath = @{}
foreach ($name in $folders.Keys) {
    $root = $folders[$name]
    if (-not (Test-Path -LiteralPath $root -PathType Container)) { continue }
    # -Force includes hidden files. Only desktop.ini is left out: Windows creates it by itself
    # in known folders, it is not user content.
    $items = Get-ChildItem -LiteralPath $root -Recurse -File -Force |
        Where-Object { $_.Name -ne 'desktop.ini' }
    foreach ($f in $items) {
        $relative = $f.FullName.Substring($root.TrimEnd('\').Length + 1).Replace('\', '/')
        $hashByPath["$name/$relative"] = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
}
$files = @()
foreach ($key in (Get-SortedByOrdinal -Keys @($hashByPath.Keys))) {
    $files += [ordered]@{ path = $key; sha256 = $hashByPath[$key] }
}

# --- applications (registry uninstall keys) --------------------------------
# 64-bit and 32-bit (WOW6432Node) machine keys, and the current user's key.
# Entries without a DisplayName are skipped (updates, leftovers); so are system components
# (SystemComponent = 1). An identical name + version found twice (for example in two hives)
# is listed once; the same name with two versions is listed twice.
$uninstallKeys = @(
    'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'
)
function Get-RegistryValue {
    # Value of a registry property, or '' if the entry does not have it (StrictMode-safe).
    param($Entry, [string]$Name)
    $prop = $Entry.PSObject.Properties[$Name]
    if ($null -eq $prop -or $null -eq $prop.Value) { return '' }
    return $prop.Value
}
$programKeys = @{}   # "name<NUL>version" -> record
foreach ($path in $uninstallKeys) {
    foreach ($entry in @(Get-ItemProperty -Path $path -ErrorAction SilentlyContinue)) {
        $displayName = [string](Get-RegistryValue $entry 'DisplayName')
        if ($displayName.Trim() -eq '') { continue }
        if ("$(Get-RegistryValue $entry 'SystemComponent')" -eq '1') { continue }
        $displayVersion = ([string](Get-RegistryValue $entry 'DisplayVersion')).Trim()
        $programKeys[$displayName.Trim() + [char]0 + $displayVersion] = [ordered]@{
            display_name = $displayName.Trim(); version = $displayVersion }
    }
}
$apps_registry = @()
foreach ($key in (Get-SortedByOrdinal -Keys @($programKeys.Keys))) { $apps_registry += $programKeys[$key] }

# --- applications (winget) -----------------------------------------------
# "winget export --include-versions" gives id and version as JSON, so no table parsing is needed.
$exportFile = Join-Path ([IO.Path]::GetTempPath()) ('winget_export_' + [Guid]::NewGuid().ToString('N') + '.json')
try {
    & winget export --output $exportFile --include-versions --accept-source-agreements | Out-Null
    if (-not (Test-Path -LiteralPath $exportFile)) { throw "winget export failed (exit code $LASTEXITCODE)" }
    $export = Get-Content -LiteralPath $exportFile -Raw -Encoding UTF8 | ConvertFrom-Json
}
finally {
    Remove-Item -LiteralPath $exportFile -Force -ErrorAction SilentlyContinue
}
$versionById = @{}
foreach ($source in $export.Sources) {
    foreach ($pkg in $source.Packages) {
        $versionById[[string]$pkg.PackageIdentifier] = [string]$pkg.Version
    }
}
$apps_winget = @()
foreach ($key in (Get-SortedByOrdinal -Keys @($versionById.Keys))) {
    $apps_winget += [ordered]@{ id = $key; version = $versionById[$key] }
}

# --- settings --------------------------------------------------------------
$keyboard = @()
foreach ($lang in Get-WinUserLanguageList) {
    foreach ($tip in $lang.InputMethodTips) { $keyboard += $tip }
}
$keyboard = Get-SortedByOrdinal -Keys $keyboard

$wallpaperPath = (Get-ItemProperty -Path 'HKCU:\Control Panel\Desktop' -Name WallPaper).WallPaper
$wallpaper = [ordered]@{ file_name = ''; sha256 = '' }
if ($wallpaperPath -and (Test-Path -LiteralPath $wallpaperPath -PathType Leaf)) {
    $wallpaper.file_name = Split-Path -Leaf $wallpaperPath
    $wallpaper.sha256 = (Get-FileHash -LiteralPath $wallpaperPath -Algorithm SHA256).Hash.ToLowerInvariant()
}

$settings = [ordered]@{
    keyboard_layout = @($keyboard)
    time_zone       = (Get-TimeZone).Id
    wallpaper       = $wallpaper
}

# --- write -----------------------------------------------------------------
$content = [ordered]@{
    schema_version = '1.1'
    files          = @($files)
    apps_registry  = @($apps_registry)
    apps_winget    = @($apps_winget)
    settings       = $settings
}
# ConvertTo-Json (5.1) turns a one-element array into a plain object when it is piped,
# so the object is passed with -InputObject.
$json = ConvertTo-Json -InputObject $content -Depth 6
$outDir = Split-Path -Parent $OutputPath
if ($outDir) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
# UTF-8 without BOM, so Python reads it with encoding utf-8.
[IO.File]::WriteAllText($OutputPath, $json, (New-Object Text.UTF8Encoding($false)))
Write-Host "Wrote $OutputPath ($($files.Count) files, $($apps_registry.Count) registry programs, $($apps_winget.Count) winget packages)"
