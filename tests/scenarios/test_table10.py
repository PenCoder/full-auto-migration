"""Test scenarios of exposé Table 10 as pytest stubs (task p9, G1).

Every test is marked ``scenario`` and ``xfail`` until the tool can do what the scenario says. The
concrete asserts below are already written against the names fixed in the baseline:

- item ids: ``baseline/app_set.yaml`` (``appdata:<application>:<data type>``, ``credential_stores``)
- states and reason codes: ``baseline/readiness_rules.yaml`` (``reason_codes``)
- report: ``migration_report.json`` as defined in ``baseline/verification_rules.md`` V0
- observed result: ``items.json`` of ``testbench/linux/verify.py`` (``docs/thesis/REPO_PLAN.md`` Section 5)

The functions ``run_migration`` and ``RunResult`` are the one place where the tests meet the tool. They
do not exist yet: ``run_migration`` raises ``NotImplementedError``, so each test ends as xfail at the
"Act" step. The shape of ``RunResult`` is an assumption; adjust it when the run command (#26) exists.
The tests must not use the network (CLAUDE.md rule 7).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
BASELINE = REPO_ROOT / "baseline"


def _load_yaml(name: str) -> dict[str, Any]:
    return yaml.safe_load((BASELINE / name).read_text(encoding="utf-8"))


APP_SET = _load_yaml("app_set.yaml")
READINESS_RULES = _load_yaml("readiness_rules.yaml")

# The one final reason-code list (readiness_rules.yaml, reason_codes) and the three item states.
REASON_CODES = {code for group in READINESS_RULES["reason_codes"].values() for code in group}
STATES = {"automatic", "manual", "not_migrated"}
SHA256 = re.compile(r"[0-9a-f]{64}")

# Planned unattended configuration of a test profile (issue #11, testbench/configs/).
VALID_CONFIG = REPO_ROOT / "testbench" / "configs" / "office.yaml"


# ---------------------------------------------------------------------------
# The seam to the tool (does not exist yet)
# ---------------------------------------------------------------------------

@dataclass
class RunResult:
    """What a run of the unattended migration leaves behind (assumed shape)."""

    exit_code: int
    output: str                                   # stdout and stderr together
    prompts: list[str]                            # interactive prompts, including pkexec requests
    report: dict[str, Any]                        # migration_report.json (verification_rules V0)
    report_markdown_exists: bool                  # migration_report.md (V0.2)
    bundle_entries: list[dict[str, Any]] = field(default_factory=list)   # manifest: item_id, relative_path, sha256
    converted_files: list[str] = field(default_factory=list)             # files in the transfer format (path B)
    observed: dict[str, dict[str, Any]] = field(default_factory=dict)    # items.json of verify.py, by item_id
    tree_changed: bool = False                    # bundle folder or target home differ from before the run


def run_migration(workdir: Path, config: Path | None = None, **options: Any) -> RunResult:
    """Run export, bundle, restore and verification for the profile in ``workdir``.

    Options used by the scenarios: ``data_types`` (item ids to migrate), ``fail_import`` (item ids whose
    import is made to fail), ``set_entry`` (config entry to overwrite, as ``(key path, value)``).
    """
    raise NotImplementedError(
        "unattended run command: issue #26 (run), #27 (configuration checks), #23 (application data), "
        "#24 (migration_report.json)"
    )


def _item(report: dict[str, Any], item_id: str) -> dict[str, Any]:
    """The one entry of migration_report.json for ``item_id`` (V0.3: one entry per item)."""
    entries = [entry for entry in report["items"] if entry["item_id"] == item_id]
    assert len(entries) == 1, f"expected exactly one report entry for {item_id}, found {len(entries)}"
    return entries[0]


# ---------------------------------------------------------------------------
# Scenario 1: application data of an application in the set, path A or B
# ---------------------------------------------------------------------------

# Sprint in which the module of each application is built (REPO_PLAN, Step 2). The report entry
# (migration_report.json, issue #24) arrives in sprint 3.
_MODULE_SPRINT = {"firefox": 2, "edge": 2, "thunderbird": 3, "outlook": 3}


def _scenario1_cases() -> list[Any]:
    cases = []
    for data_type in APP_SET["data_types"]:
        if data_type["path"] not in ("A", "B"):     # path C: no automatic transfer, see verification V4.8
            continue
        application = data_type["id"].split(":")[1]
        reason = f"not implemented, sprint {_MODULE_SPRINT[application]}"
        cases.append(pytest.param(
            data_type, id=data_type["id"], marks=pytest.mark.xfail(reason=reason, strict=False)
        ))
    return cases


@pytest.mark.scenario
@pytest.mark.parametrize("data_type", _scenario1_cases())
def test_scenario1_application_data_is_migrated(data_type: dict[str, Any], tmp_path: Path) -> None:
    """Scenario: Application in the set installed on Windows (path A or B).

    Expected: data exported, converted if required, bundled with checksums and imported on Linux.
    """
    item_id = data_type["id"]

    # Arrange: a Windows profile whose data store for this data type holds the records of the test
    #   profile (the ``source_of_truth`` of the entry in app_set.yaml); the application is closed.
    # Act: export on Windows, bundle, restore and import on Linux, then verify (unattended).
    run = run_migration(tmp_path, data_types=[item_id])

    # Assert: exported and bundled with checksums.
    bundled = [entry for entry in run.bundle_entries if entry["item_id"] == item_id]
    assert bundled, f"nothing of {item_id} in the bundle"
    assert all(SHA256.fullmatch(entry["sha256"]) for entry in bundled)

    # Assert: converted if required (path B only; path A copies the application's own files).
    if data_type["path"] == "B":
        assert run.converted_files, f"{item_id} (path B) has no file in the transfer format"

    # Assert: the report entry (verification_rules V0).
    item = _item(run.report, item_id)
    assert item["layer"] == "application_data"
    assert item["state"] == "automatic"
    assert item["reason_code"] is None

    # Assert: imported on Linux - all records transferred (items.json of verify.py, V4.4).
    observed = run.observed[item_id]
    assert observed["state"] == "automatic"
    assert observed["detail"]["records_transferred"] == observed["detail"]["records_expected"]


# ---------------------------------------------------------------------------
# Scenario 2: application data cannot be imported
# ---------------------------------------------------------------------------

@pytest.mark.scenario
@pytest.mark.xfail(reason="not implemented, sprint 3", strict=False)
def test_scenario2_import_failure_gives_manual_step(tmp_path: Path) -> None:
    """Scenario: Application data cannot be imported.

    Expected: item state manual, instructions in migration_report.json, restore continues.
    """
    failing = "appdata:thunderbird:contacts"      # any data type of path A or B would do

    # Arrange: a profile with all layers; the import of ``failing`` is made to fail.
    # Act: run the migration (unattended).
    run = run_migration(tmp_path, fail_import=[failing])

    # Assert: the item is a manual step with instructions in the report.
    item = _item(run.report, failing)
    assert item["state"] == "manual"
    assert item["reason_code"] in REASON_CODES
    assert isinstance(item["instructions"], str) and item["instructions"].strip()
    assert run.report_markdown_exists                       # migration_report.md, V0.2

    # Assert: the restore continues - the run ends normally and the other layers have entries.
    assert run.exit_code == 0
    layers = {entry["layer"] for entry in run.report["items"]}
    assert {"files", "applications", "application_data", "settings"} <= layers
    assert any(e["layer"] == "files" and e["state"] == "automatic" for e in run.report["items"])


# ---------------------------------------------------------------------------
# Scenario 3: credentials in application data
# ---------------------------------------------------------------------------

@pytest.mark.scenario
@pytest.mark.xfail(reason="not implemented, sprint 2", strict=False)
def test_scenario3_credentials_are_not_exported(tmp_path: Path) -> None:
    """Scenario: Credentials found in application data.

    Expected: not exported; state not_migrated, reason excluded_by_design.
    """
    stores = APP_SET["credential_stores"]          # Firefox, Edge and Thunderbird credential stores

    # Arrange: profiles with the credential files of ``stores`` present (logins.json, key4.db, Login Data).
    # Act: run the migration (unattended).
    run = run_migration(tmp_path)

    for store in stores:
        # Assert: one item per credential store found, not migrated by design.
        item = _item(run.report, store["id"])
        assert item["state"] == "not_migrated"
        assert item["reason_code"] == "excluded_by_design"
        assert "excluded_by_design" in REASON_CODES

        # Assert: not exported - no file of the store is in the bundle.
        bundled_names = {Path(entry["relative_path"]).name for entry in run.bundle_entries}
        assert not bundled_names & set(store["files"]), f"{store['id']}: credential file in the bundle"
    # (V4.9, the check that Linux holds no saved logins from Windows, is done by verify.py.)


# ---------------------------------------------------------------------------
# Scenarios 4 and 5: configuration file (unattended mode)
# ---------------------------------------------------------------------------

@pytest.mark.scenario
@pytest.mark.xfail(reason="not implemented, sprint 1", strict=False)
def test_scenario4_valid_configuration_runs_without_prompts(tmp_path: Path) -> None:
    """Scenario: Valid configuration file.

    Expected: migration runs without prompts (unattended mode).
    """
    # Arrange: the unattended configuration of a test profile (testbench/configs/, issue #11);
    #   standard input is closed, so a prompt would end the run.
    # Act: run the migration with the configuration only.
    run = run_migration(tmp_path, config=VALID_CONFIG)

    # Assert: it finished by itself, without a question and without an elevation prompt (pkexec).
    assert run.exit_code == 0
    assert run.prompts == []

    # Assert: every item ends in one of the three states, and a reason code unless it is automatic
    #   (CLAUDE.md rule 6).
    assert run.report["schema_version"]
    for entry in run.report["items"]:
        assert entry["state"] in STATES
        if entry["state"] != "automatic":
            assert entry["reason_code"] in REASON_CODES


@pytest.mark.scenario
@pytest.mark.xfail(reason="not implemented, sprint 1", strict=False)
def test_scenario5_invalid_configuration_stops_before_any_change(tmp_path: Path) -> None:
    """Scenario: Invalid configuration file.

    Expected: run stops before any change and names the invalid entry.
    """
    invalid_entry = "source_system.file_types"

    # Arrange: the valid configuration with one entry of the wrong type (a string instead of a mapping
    #   of file extensions to true/false); record the state of the bundle folder and the target home.
    # Act: run the migration with that configuration.
    run = run_migration(tmp_path, config=VALID_CONFIG, set_entry=(invalid_entry, "yes"))

    # Assert: the run stopped with an error and the message names the entry.
    assert run.exit_code != 0
    assert invalid_entry in run.output

    # Assert: nothing was changed - no bundle, no restored file, no setting.
    assert run.tree_changed is False
