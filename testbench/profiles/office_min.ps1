# office_min.ps1 - reduced office profile for the feasibility check (task p4).
# See baseline/test_profiles.md, "Build order for the feasibility check":
# the office files without the 600 MB video, 7-Zip and Thunderbird, keyboard layout German (Germany),
# time zone Europe/Berlin and the wallpaper office.jpg.
#
# Run on the Windows VM (elevated PowerShell) from a folder outside the user profile, for example:
#   C:\testbench\profiles\office_min.ps1 -FixtureRoot C:\testbench\fixtures
#
# VERSIONS: the defaults below are $null on purpose. Build 1 installs the latest versions.
# After build 1, the versions found in run1.json are written into the two parameters below
# (rule 3 in test_profiles.md: versions stay fixed from the first successful build).
# TODO(build 2): replace $null with the versions from run1.json and record the date here.
#   Versions fixed on: <date>, from: run1.json (list_content.ps1 output of build 1).

param(
    [Parameter(Mandatory)][string]$FixtureRoot,
    [string]$SevenZipVersion = $null,
    [string]$ThunderbirdVersion = $null
)

. "$PSScriptRoot\common.ps1"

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
