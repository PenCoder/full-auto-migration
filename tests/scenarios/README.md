# Table 10 test scenarios

Pytest stubs for the five scenarios of exposé Table 10 (task p9). All tests are marked `scenario` and
`xfail` (not strict): they end as *xfailed* now and turn to *xpassed* when the tool does what the scenario
says. Then the `xfail` mark is removed in the pull request that implements it.

```bash
pytest -p no:flake8 tests/scenarios -m scenario -rx
```

The tests meet the tool in one place, `run_migration()` in `test_table10.py`. The asserts use item ids from
`baseline/app_set.yaml`, reason codes from `baseline/readiness_rules.yaml` and the report format of
`baseline/verification_rules.md` V0.

| Test | Table 10 row (scenario → expected behaviour) | xfail reason | Issues |
|---|---|---|---|
| `test_scenario1_application_data_is_migrated[appdata:firefox:bookmarks]` | Application in the set installed on Windows (path A or B) → data exported, converted if required, bundled with checksums and imported on Linux | sprint 2 | #23, Firefox module (REPO_PLAN, to be created), #24 |
| `…[appdata:firefox:history]` | same | sprint 2 | #23, Firefox module, #24 |
| `…[appdata:edge:bookmarks]` | same (path B: converted to the HTML bookmark file) | sprint 2 | #23, Edge module, #24 |
| `…[appdata:thunderbird:local_messages]` | same | sprint 3 | #23, Thunderbird module, #24 |
| `…[appdata:thunderbird:contacts]` | same | sprint 3 | #23, Thunderbird module, #24 |
| `…[appdata:thunderbird:account_settings]` | same | sprint 3 | #23, Thunderbird module, #24 |
| `…[appdata:outlook:contacts]` | same (path B: converted from vCard 2.1) | sprint 3 | #23, Outlook contacts module, #24 |
| `test_scenario2_import_failure_gives_manual_step` | Application data cannot be imported → item marked as manual step with instructions; restore continues | sprint 3 | #24 (instructions in `migration_report.json`), #23 (import failure handling), #13 (restore continues after one bad item) |
| `test_scenario3_credentials_are_not_exported` | Credentials found in application data → not exported; item marked as not migrated by design | sprint 2 | #23 (the three credential store items), #24 (report entries) |
| `test_scenario4_valid_configuration_runs_without_prompts` | Valid configuration file → migration runs without prompts | sprint 1 | #26 (run command), #17 (no prompts), #11 (configs), #27 |
| `test_scenario5_invalid_configuration_stops_before_any_change` | Invalid configuration file → run stops before any change and names the invalid entry | sprint 1 | #27 |

Notes:

- The path C mailbox (`appdata:outlook:mailbox`) is covered by verification rule V4.8, not by Table 10, which names
  only path A or B. Scenario 1 therefore has seven cases.
- The scenario 1 tests check the report entry from #24 (sprint 3). A Firefox or Edge test therefore cannot turn
  green before #24, even though its module is built in sprint 2.
- The module issues for Firefox, Edge, Thunderbird and Outlook contacts are listed in REPO_PLAN (Step 2) but do not
  exist as GitHub issues yet.
