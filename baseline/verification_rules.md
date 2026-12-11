# Verification rules

How each migration item is checked on Linux Mint after a test-bench run, and which state it receives.
Fixed at G1 (frozen together with `app_set.yaml`, `test_profiles.md` and `readiness_rules.yaml`).
Changes after G1 need an entry in `docs/thesis/CHANGELOG_BASELINE.md`.

The rules are implemented in `testbench/linux/verify.py`, one function per layer. The script writes `items.json` per run (format in `docs/thesis/REPO_PLAN.md`, Section 5).

---

## V0. Migration report

The tool writes a migration report after the restore. Verification refers to it where a rule says "the migration report" (V2.4, V3.4, V4.8).

| # | Rule |
|---|---|
| V0.1 | **File.** `migration_report.json`, with `schema_version` and a list `items`. There is one entry per migration item: `item_id`, `layer` (`files`, `applications`, `application_data`, `settings`), `state` (`automatic`, `manual`, `not_migrated`), `reason_code` (from the list in `readiness_rules.yaml`, `reason_codes`; `null` for `automatic`) and `instructions` (text for the user; `null` if there are none). |
| V0.2 | **Readable version.** `migration_report.md` has the same content as a Markdown document, for the user. |
| V0.3 | **One entry per item, also for items the tool skipped:** files (also oversized, excluded or not selected files), applications (also those without a mapping), application data types, settings. Nothing is dropped without an entry (CLAUDE.md rule 6). |
| V0.4 | **Item ids.** Files `file:<relative path with />` (for example `file:Documents/Work/a.docx`); applications `app:<winget id>` (for example `app:7zip.7zip`, `app:Microsoft.Edge`; the id is the column `winget_id` of `reference_set.csv`). An application that winget does not know gets the id `local:<name>` in `reference_set.csv` (`app:local:microsoft-365-apps`, `app:local:outlook-classic`); application data `appdata:<application>:<data type>` as in `app_set.yaml`; settings `setting:keyboard_layout`, `setting:regional_format`, `setting:time_zone`, `setting:wallpaper`, `setting:dark_mode`, `setting:default_browser`, `setting:default_mail_app` (S1–S7, V5). |
| V0.5 | **Role in the measurement.** The states in the report are the tool's own statement. They are not the measured result: `verify.py` decides each item's state from the Linux system (V1.1). The report is used only to check that an entry exists and carries the required reason code or instructions. |
| V0.6 | **Only place to look.** `migration_report.json` (and its Markdown version) is the only place where verification looks for item states and instructions. The settings guidance file and the final report may feed into it, but they are not checked themselves. |

---

## V1. General rules

| # | Rule |
|---|---|
| V1.1 | **Reference.** The expected content is the content list written on Windows by `list_content.ps1` after the profile was built (files with SHA-256, applications with version, application data records, settings with values). Nothing is checked against memory or the tool's own report. |
| V1.2 | **States.** Every item ends in exactly one state: `automatic` (migrated and verified), `manual` (the tool gave instructions; they are not carried out), `not_migrated`. Only `automatic` counts as complete. |
| V1.3 | **Reason codes.** Every item that is not `automatic` gets a reason code from the list in `readiness_rules.yaml` (`reason_codes`), the same list the readiness report uses. Failures caused by the tool itself are grouped later as "tool defect" in the analysis, not during verification. |
| V1.4 | **When to verify.** After the restore has finished, the test user logs out and in once (settings such as the keyboard layout apply at login). Then all applications are closed and `verify.py` runs. |
| V1.5 | **No changes during verification.** `verify.py` only reads. Databases are copied to a temporary folder and read there. The one exception is the launch check (V3.3), which starts and closes each application. |
| V1.6 | **Unverifiable items.** If an item cannot be checked (e.g. a file is missing on Windows by mistake), it gets state `not_migrated` with reason `unverifiable`, and the run is noted for review. |
| V1.7 | **Test-bench programs.** Programs that belong to Windows or to the test bench, not to the profile, are excluded from measurement (list in V3.6). |
| V1.8 | **Repetition.** Each profile runs three times from the same snapshots. Each run produces its own `items.json`. Items whose state differs between runs are marked "unstable" in the analysis. |

---

## V2. Files

| # | Rule |
|---|---|
| V2.1 | **Item.** One file from the content list. |
| V2.2 | **Automatic** if the file exists at its expected Linux path and its SHA-256 matches the content list. The expected path keeps the folder structure below the user's standard folder: `Documents\Work\a.docx` → `~/Documents/Work/a.docx`. |
| V2.3 | **Folder mapping.** Standard Windows folders map to the standard Linux folders: Desktop → `~/Desktop`, Documents → `~/Documents`, Downloads → `~/Downloads`, Music → `~/Music`, Pictures → `~/Pictures`, Videos → `~/Videos`. Other top-level folders are expected below the tool's fallback folder (`~/Restored_Migration/<folder>/`). This is the mapping the tool uses (`restore_service._resolve_destination`); if the tool changes it, this table is updated through change control. |
| V2.4 | **Size rule.** Files over 500 MiB (524,288,000 bytes) are expected as `not_migrated` with reason `size_limit`. Verified as correct if the file is absent on Linux and the migration report (V0) has an entry for it with state `not_migrated` and reason `size_limit`. |
| V2.5 | **Missing or different file:** `not_migrated`, with the reason that fits: `excluded_folder` (the file lies in a folder the tool never copies), `not_selected` (its type or folder is not selected in the configuration), `copy_failed` (it did not get into the bundle), `write_failed` (the bundle has it but it was not written on Linux), `hash_mismatch` (it arrived with a different SHA-256). A file without any of these causes is `not_migrated` with reason `unverifiable` and the run is noted for review. Each of these files has an entry in the migration report (V0.3). |
| V2.6 | **Not counted:** `desktop.ini` and other files Windows creates by itself (same exclusion as in `list_content.ps1`). |
| V2.7 | **Precedence.** If a file has more than one cause, the first of these applies: `not_selected`, `excluded_folder`, `size_limit` (the order of the readiness rules R-F1 to R-F3 and of the checks in the tool). |

---

## V3. Applications

| # | Rule |
|---|---|
| V3.1 | **Item.** One application from the profile's application table. |
| V3.2 | **Expected equivalent.** Taken from the reference set (`reference_set.csv`), not from the tool's mapping. |
| V3.3 | **Automatic** if (a) the expected equivalent is installed (`dpkg -s <package>` reports "install ok installed", or the external package is present), and (b) it passes the launch check: started from its `.desktop` entry in the test user's session, its process is still running 30 seconds later; then it is closed. |
| V3.4 | **Manual** if the tool did not install it but the migration report (V0) has an entry for the application with state `manual`, reason `external_package` and non-empty `instructions` (e.g. external packages such as Spotify or VS Code). |
| V3.5 | **Not migrated** in all other cases, with a reason: `no_equivalent` (none in the reference set; expected result), `no_mapping` (the reference set names an equivalent but the tool found no mapping), `not_installed`, `launch_failed`, or `wrong_equivalent` (the tool installed a different application than the reference set names). A wrong equivalent also counts as a false positive in the mapping evaluation. |
| V3.6 | **Excluded from measurement:** the programs on the list `excluded_programs` (an input of the readiness report, see `readiness_rules.yaml`, rule R-A0). For measured runs this is the registry list of snapshot `win-base`, recorded once in `environment.md`; it includes VirtualBox Guest Additions, Microsoft Edge WebView2 Runtime, Microsoft Edge Update, Mozilla Maintenance Service and App Installer/winget. These programs create no item in the readiness report and are not verified. |
| V3.7 | **Completeness for this layer** is counted only over applications that have a suitable equivalent in the reference set (exposé, Section 2). Applications without one are listed separately. |

---

## V4. Application data

| # | Rule |
|---|---|
| V4.1 | **Item.** One data type of one application in one profile (`app_set.yaml`), e.g. `appdata:firefox:bookmarks`. |
| V4.2 | **Where to read.** From the profile the application actually loads: Firefox and Thunderbird use the `[Install…]` section of `profiles.ini` first, otherwise the profile with `Default=1`. |
| V4.3 | **Record match.** A record counts as transferred if all its identifying fields (`verification.identifying_fields` in `app_set.yaml`) match a record in the reference. Other fields are compared and reported separately (share of fields preserved). |
| V4.4 | **Automatic** if every reference record is transferred. The share of records transferred (e.g. 98 of 100) is always reported. |
| V4.5 | **Manual** if the import failed but the data is in the bundle and `migration_report.json` gives instructions to import it by hand (reason: the specific reason, e.g. `write_failed`). **Not migrated** if fewer than all records are transferred and no such instructions exist: reason `incomplete_transfer` if some arrived, otherwise the specific reason (`version_mismatch` if the application refused or reset its data, `source_not_found` if the source store was missing). A `version_mismatch` item is always `not_migrated`. |
| V4.6 | **Path B folders.** Edge bookmarks are expected in the Firefox folder "From Microsoft Edge"; Edge's "Favorites bar" and "Other favorites" become subfolders of the same names. Outlook contacts are expected in the Thunderbird address book "From Outlook". |
| V4.7 | **Path A and B together.** Path A data is checked for loss after path B was merged in: the Firefox and Thunderbird records from the profile must still all be present. |
| V4.8 | **Path C (Outlook mailbox).** Expected `manual` with reason `proprietary_format`. Verified as correct if the migration report (V0) has an entry `appdata:outlook:mailbox` with state `manual`, reason `proprietary_format` and non-empty `instructions`. The mail is not expected in Thunderbird. |
| V4.9 | **Credentials.** Expected `not_migrated` with reason `excluded_by_design`. Verified as correct if the Linux profile contains no saved logins from Windows: `logins.json` is absent or empty, and `key4.db` is not the Windows file (different SHA-256; Firefox and Thunderbird create their own). |
| V4.10 | **Thunderbird account settings.** Automatic if the account "Local test account" exists in `prefs.js` and its local folder path exists inside the Linux profile. |

---

## V5. Settings

| # | Item id | Setting | Read on Linux with | Automatic if |
|---|---|---|---|---|
| S1 | `setting:keyboard_layout` | Keyboard layout | `localectl status` and the Cinnamon keyboard settings | The XKB layout equals the mapped Windows layout (table V5.4) |
| S2 | `setting:regional_format` | Regional format | `localectl status` (LC_* values) | The locale equals the mapped Windows format (e.g. `de-DE` → `de_DE.UTF-8`) |
| S3 | `setting:time_zone` | Time zone | `timedatectl show -p Timezone` | The time zone equals the mapped Windows ID (table V5.5) |
| S4 | `setting:wallpaper` | Wallpaper | `gsettings get org.cinnamon.desktop.background picture-uri` | The file it points to has the same SHA-256 as the Windows wallpaper |
| S5 | `setting:dark_mode` | Dark mode | `gsettings get org.cinnamon.desktop.interface gtk-theme` | Dark on Windows ↔ a dark theme on Linux (theme name contains "Dark") |
| S6 | `setting:default_browser` | Default browser | `xdg-settings get default-web-browser` | The Linux default is the expected equivalent of the Windows default (e.g. Edge → `firefox.desktop`) |
| S7 | `setting:default_mail_app` | Default mail app (only if a mail app is installed on Windows) | `xdg-mime query default x-scheme-handler/mailto` | The Linux default is the expected equivalent of the Windows default (e.g. Outlook or Thunderbird → `thunderbird.desktop`) |

| # | Rule |
|---|---|
| V5.1 | **One list.** The setting items are exactly S1–S7. `test_profiles.md` (all four profiles and the coverage table) uses the same list. The display language is not an item (English in all profiles). |
| V5.2 | **S7 exists only if a mail app is installed** on Windows; the content list records the default. Profiles without a mail app have six setting items. |
| V5.3 | A setting without an apply rule in the tool is expected as `manual` with reason `not_supported`. |

**V5.4 Keyboard layout mapping (Windows keyboard ID → XKB layout)**

The content list records the input method tip, for example `0409:00000407`; the keyboard ID is the part after the colon.

| Windows | Linux |
|---|---|
| `00000407` German (Germany) | `de` |
| `00000409` English (United States) | `us` |
| `00000809` English (United Kingdom) | `gb` |

**V5.5 Time zone mapping (Windows ID → IANA name, from the Unicode CLDR `windowsZones` table)**

| Windows | Linux |
|---|---|
| `W. Europe Standard Time` | `Europe/Berlin` |
| `GMT Standard Time` | `Europe/London` |

Only the values used in the profiles are listed. Further values are added from the same sources before G1 if a profile changes.

---

## V6. Prediction comparison (RQ2)

| # | Rule |
|---|---|
| V6.1 | Predicted states (`readiness.json`) and observed states (`items.json`) are joined by `item_id`. |
| V6.2 | Results: a 3 × 3 confusion matrix with the number of items per state, overall agreement, and precision and recall per state. |
| V6.3 | An application predicted `automatic` that fails installation or the launch check counts as a prediction error, and is also reported separately, so wrong mappings and failed installations can be told apart. |
| V6.4 | Items present in only one of the two files are listed and reviewed; they are not silently dropped. |