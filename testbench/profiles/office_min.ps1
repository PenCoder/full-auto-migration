# office_min.ps1 - reduced office profile for the feasibility check (task p4).
# See baseline/test_profiles.md, "Build order for the feasibility check":
# the office files without the 600 MB video, 7-Zip and Thunderbird, keyboard layout German (Germany),
# time zone Europe/Berlin and the wallpaper office.jpg.
#
# Run on the Windows VM (elevated PowerShell) from a folder outside the user profile, for example:
#   C:\testbench\profiles\office_min.ps1
# The fixtures are expected in ..\fixtures next to the profiles folder; -FixtureRoot overrides that.
#
# VERSIONS: fixed on 2026-12-02 (rule 3 in test_profiles.md: versions stay fixed from the first
# successful build). Build 1 installed the latest versions without -Version; the versions below are
# the ones build 1 recorded in run1.json (list_content.ps1: apps_winget, same in apps_registry):
#   7zip.7zip            26.06   (build 1 recorded 26.06.00.0 as the installed version; the
#                                 version in the winget manifest is 26.06)
#   Mozilla.Thunderbird  161.0
# Do not change them until submission.

param(
    [string]$FixtureRoot = (Join-Path $PSScriptRoot '..\fixtures'),
    [string]$SevenZipVersion = '26.06',
    [string]$ThunderbirdVersion = '161.0'
)

. "$PSScriptRoot\common.ps1"

$FixtureRoot = (Resolve-Path -LiteralPath $FixtureRoot).Path

# Files
Copy-Fixtures -Source (Join-Path $FixtureRoot 'office')

# Applications
Install-WingetApp -Id '7zip.7zip' -Version $SevenZipVersion
Install-WingetApp -Id 'Mozilla.Thunderbird' -Version $ThunderbirdVersion

# Settings
Set-KeyboardLayout -LayoutId '00000407'                      # German (Germany)
Set-TimeZoneByName -WindowsId 'W. Europe Standard Time'     # Europe/Berlin
Set-Wallpaper -Source (Join-Path $FixtureRoot 'office.jpg')

Write-Host 'office_min profile built.'
