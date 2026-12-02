# Feasibility check p4: reduced office profile

## Setup
- Date of build 1 and build 2: 2 December 2026
- Snapshot: win-base-winget (see baseline/environment.md)
- Scripts: office_min.ps1, common.ps1 and list_content.ps1 as merged in PR #6 (main commit d4b23f8; `git diff` shows `testbench/` there is identical to the state of the last change before build 2). The VM ran the scripts from the shared repo folder (`Y:\testbench`), so it used the host working tree. The state was not recorded during the build; it is derived from the git history, not from a record made at build time:
  - Last changes (2026-12-02, host time): `common.ps1` 08:52, `office_min.ps1` (fixed versions) 09:52. `run1.json` was written at 09:50, `run2.json` at 10:10, after the last change.
  - No later change touches `testbench/` (the later commits of the branch only add this document and the run files), and `git status` showed no uncommitted changes in `testbench/`.
  - Not covered: an uncommitted edit made and reverted during the build. Build 1 ran before the versions were fixed (`run1.json` at 09:50, `office_min.ps1` change at 09:52). From the next profile builds on, `git rev-parse --short HEAD` and `git status --short testbench` are recorded before each build.
- Fixtures: `testbench/fixtures/` as merged in PR #6 (main commit d4b23f8; last change 2026-12-01 20:45, before both builds). The file list of both runs (88 files) matches `fixtures.sha256` exactly, path by path and hash by hash, and the wallpaper hash of both runs equals the hash of `office.jpg` in `fixtures.sha256`.

## What the profile contains
- Files: 88 (from run2.json)

  | Folder | Files |
  |---|---|
  | `Desktop` | 3 |
  | `Documents/Work` | 45 |
  | `Documents/Archive/2024` | 10 |
  | `Documents/Archive/2025` | 10 |
  | `Documents/Archive/2026` | 10 |
  | `Pictures` | 10 |

- Applications (from run2.json, as installed):
  - 7-Zip 26.06.00.0 (winget id `7zip.7zip`; registry name "7-Zip 26.06 (x64 edition)")
  - Thunderbird 161.0 (winget id `Mozilla.Thunderbird`; registry name "Mozilla Thunderbird (x64 en-US)")
- Settings (as recorded in run2.json):
  - Keyboard layout: `0409:00000407` (English (United States) language with the German (Germany) keyboard)
  - Time zone: `W. Europe Standard Time`
  - Wallpaper: `office.jpg`, SHA-256 `64b3d52ea290b9edca3efa4c4cef6342737ced2c7c1639e56152d432a400f6ac`

Scope: the reduced office profile from test_profiles.md ("Build order for the feasibility check"). Not included: the 600 MB video, application data, Microsoft 365. These follow in sprint 1 (b1).

The registry section lists 6 programs, the same in both runs (run2.json). Two are the installed applications; the other four are not part of the profile:

| Registry name | Version | Origin |
|---|---|---|
| 7-Zip 26.06 (x64 edition) | 26.06.00.0 | profile (installed by `office_min.ps1`) |
| Mozilla Thunderbird (x64 en-US) | 161.0 | profile (installed by `office_min.ps1`) |
| Mozilla Maintenance Service | 161.0 | installed together with Thunderbird |
| Oracle VirtualBox Guest Additions 7.2.8 | 7.2.8.173730 | test bench (in snapshot win-base) |
| Microsoft Edge | 158.0.4370.45 | Windows |
| Microsoft OneDrive | 26.212.1029.0006 | Windows |

The winget section lists 15 packages. Besides `7zip.7zip` and `Mozilla.Thunderbird`, these are 13 Windows and Store components: Microsoft.AppInstaller, Microsoft.DotNet.Native.Runtime, Microsoft.Edge, Microsoft.OneDrive, Microsoft.Outlook, Microsoft.Teams, Microsoft.UI.Xaml.2.8, Microsoft.VCLibs.14, Microsoft.VCLibs.Desktop.14, Microsoft.WindowsAppRuntime.1.5, .1.6 and .1.8, and Microsoft.WindowsTerminal.

## Result
- compare_content.py (`python testbench/compare_content.py docs/thesis/feasibility/p4/run1.json docs/thesis/feasibility/p4/run2.json`, exit code 0):

  ```
  identical
  ```

- Conclusion: the profile can be rebuilt exactly. Two builds from the same snapshot gave identical content lists (files, programs from the registry, packages from winget, settings).

## Problems found and how they were solved
1. winget on a fresh Windows 11 install: the winget source failed to update ("Cancelled", 0x8a15000f). Fixed by installing the source package (source.msix) by hand and updating the sources; the fix is part of snapshot win-base-winget. The install command now uses --source winget.
2. FixtureRoot had no default and had to be typed; it now defaults to ..\fixtures.
3. Build 1 installed the latest versions; the versions were then fixed in office_min.ps1 before build 2.

## Consequences for the test bench
- Every build starts from win-base-winget.
- Application versions are fixed in the profile scripts.
- The registry and winget lists include programs that belong to the test bench or to Windows itself (e.g. VirtualBox Guest Additions, Microsoft Edge, OneDrive, the Store components). They must be listed in the baseline as excluded from measurement, or recorded with their expected result. The migration tool would otherwise find them on Windows and try to map them to Linux.
- Windows time zone IDs differ from Linux (IANA) names. Verification needs a fixed mapping (e.g. W. Europe Standard Time → Europe/Berlin), defined with the verification rules (p7).
