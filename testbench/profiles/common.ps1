# common.ps1 - helper functions for the test profile scripts.
# Dot-source it:  . "$PSScriptRoot\common.ps1"
# Runs on the Windows VM in Windows PowerShell 5.1, from a folder outside the user profile
# (for example C:\testbench), so the scripts do not show up in the content list.
# Needs an elevated (administrator) session: Set-TimeZone and winget installs require it.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Copy-Fixtures {
    <#
    .SYNOPSIS
    Copies fixture files into the user's folders.
    .DESCRIPTION
    $Source contains Documents\, Pictures\, Desktop\ ... as in the committed fixtures.
    Each top-level folder is copied into the matching known folder of the current user
    (Desktop and Documents may be redirected, so the real path is asked from Windows).
    #>
    param([Parameter(Mandatory)][string]$Source)

    if (-not (Test-Path -LiteralPath $Source -PathType Container)) {
        throw "Fixture folder not found: $Source"
    }
    $known = @{
        Desktop   = [Environment]::GetFolderPath('Desktop')
        Documents = [Environment]::GetFolderPath('MyDocuments')
        Pictures  = [Environment]::GetFolderPath('MyPictures')
        Music     = [Environment]::GetFolderPath('MyMusic')
        Videos    = [Environment]::GetFolderPath('MyVideos')
        Downloads = Join-Path $env:USERPROFILE 'Downloads'
    }
    foreach ($dir in Get-ChildItem -LiteralPath $Source -Directory) {
        if (-not $known.ContainsKey($dir.Name)) { throw "No user folder for fixture folder '$($dir.Name)'" }
        $target = $known[$dir.Name]
        New-Item -ItemType Directory -Path $target -Force | Out-Null
        # Copy the content of the folder, keep sub folders.
        Copy-Item -Path (Join-Path $dir.FullName '*') -Destination $target -Recurse -Force
        Write-Host "Copied $($dir.Name) -> $target"
    }
}

function Install-WingetApp {
    <#
    .SYNOPSIS
    Installs one application with winget. Version is optional; without it winget installs the latest.
    #>
    param(
        [Parameter(Mandatory)][string]$Id,
        [string]$Version
    )

    # --source winget: use only the winget community repository, not the Microsoft Store source.
    $wingetArgs = @('install', '--exact', '--id', $Id, '--source', 'winget',
        '--accept-source-agreements', '--accept-package-agreements', '--silent')
    if ($Version) { $wingetArgs += @('--version', $Version) }

    Write-Host "winget $($wingetArgs -join ' ')"
    & winget @wingetArgs
    $code = $LASTEXITCODE
    # Two winget codes mean "already there, nothing to do". Fine for a re-run, but say so:
    #   0x8A150061 (-1978335135) package already installed
    #   0x8A15002B (-1978335189) installed, and no applicable upgrade (winget tries to upgrade)
    # The version actually present is recorded by list_content.ps1, so a wrong version
    # would still show up when the two builds are compared.
    if ($code -eq -1978335135 -or $code -eq -1978335189) {
        Write-Warning "$Id is already installed; nothing changed."
    }
    elseif ($code -ne 0) {
        throw "winget install $Id failed with exit code $code"
    }
}

function Set-KeyboardLayout {
    <#
    .SYNOPSIS
    Sets the keyboard layout and keeps the display language.
    .DESCRIPTION
    Profiles use English as display language (see test_profiles.md). So the language list stays
    en-US and only its keyboard (input method) is replaced. German (Germany) keyboard =
    layout id 00000407; the input method tip is "<language id>:<layout id>".
    #>
    param(
        [string]$LanguageTag = 'en-US',
        [string]$LanguageId = '0409',
        [Parameter(Mandatory)][string]$LayoutId   # for example 00000407
    )

    $list = New-WinUserLanguageList -Language $LanguageTag
    $list[0].InputMethodTips.Clear()
    $list[0].InputMethodTips.Add("${LanguageId}:${LayoutId}")
    Set-WinUserLanguageList -LanguageList $list -Force
    Write-Host "Keyboard layout set to ${LanguageId}:${LayoutId}"
}

function Set-TimeZoneByName {
    <#
    .SYNOPSIS
    Sets the time zone by Windows ID. Europe/Berlin is 'W. Europe Standard Time',
    Europe/London is 'GMT Standard Time'.
    #>
    param([Parameter(Mandatory)][string]$WindowsId)

    Set-TimeZone -Id $WindowsId
    Write-Host "Time zone set to $WindowsId"
}

function Set-Wallpaper {
    <#
    .SYNOPSIS
    Copies a wallpaper file to %LOCALAPPDATA%\testbench\ and makes it the desktop wallpaper.
    .DESCRIPTION
    The file is kept outside Pictures\ and Documents\, so it does not change the file counts of
    the profile. Its hash is recorded under settings by list_content.ps1.
    #>
    param([Parameter(Mandatory)][string]$Source)

    if (-not (Test-Path -LiteralPath $Source -PathType Leaf)) { throw "Wallpaper not found: $Source" }
    $folder = Join-Path $env:LOCALAPPDATA 'testbench'
    New-Item -ItemType Directory -Path $folder -Force | Out-Null
    $target = Join-Path $folder (Split-Path -Leaf $Source)
    Copy-Item -LiteralPath $Source -Destination $target -Force

    # Registry values, then tell Windows to reload the wallpaper.
    $desktop = 'HKCU:\Control Panel\Desktop'
    Set-ItemProperty -Path $desktop -Name WallPaper -Value $target
    Set-ItemProperty -Path $desktop -Name WallpaperStyle -Value '10'   # fill
    Set-ItemProperty -Path $desktop -Name TileWallpaper -Value '0'

    if (-not ('TestbenchNative.Wallpaper' -as [type])) {
        Add-Type -Namespace TestbenchNative -Name Wallpaper -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll", CharSet = System.Runtime.InteropServices.CharSet.Unicode, SetLastError = true)]
public static extern bool SystemParametersInfo(int uiAction, int uiParam, string pvParam, int fWinIni);
'@
    }
    # SPI_SETDESKWALLPAPER = 20; flags: update ini file (1) + send change (2)
    if (-not [TestbenchNative.Wallpaper]::SystemParametersInfo(20, 0, $target, 3)) {
        throw "SystemParametersInfo failed (error $([Runtime.InteropServices.Marshal]::GetLastWin32Error()))"
    }
    Write-Host "Wallpaper set to $target"
}
