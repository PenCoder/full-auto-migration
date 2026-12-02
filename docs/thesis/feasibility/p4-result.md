# Feasibility check p4: reduced office profile

## Setup
- Date of build 1 and build 2: not recorded in the files (the content lists contain no dates by design). **To be filled in by the author.**
- Snapshot: win-base-winget (see baseline/environment.md)
- Scripts: office_min.ps1, list_content.ps1 at commit 377c26b (last commit of office_min.ps1 and common.ps1; it fixed the versions) and 45a42d6 (last commit of list_content.ps1). Build 2 used office_min.ps1 with the fixed versions, so it ran at 377c26b or later; the commit actually checked out on the VM is not recorded in the files and should be confirmed by the author.
- Fixtures: commit a4a2b79 (last commit touching `testbench/fixtures/`). The file list of both runs (88 files) matches `fixtures.sha256` exactly, path by path and hash by hash, and the wallpaper hash of both runs equals the hash of `office.jpg` in `fixtures.sha256`.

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

Both runs list 6 programs in the registry section and 15 packages in the winget section.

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
