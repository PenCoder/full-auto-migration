"""Tests for the test bench helpers: fixture generator and content list comparison. No VM, no network."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "testbench" / "fixtures"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


compare_content = _load("compare_content", ROOT / "testbench" / "compare_content.py")

BASE = {
    "schema_version": "1.1",
    "files": [{"path": "Documents/a.pdf", "sha256": "aa"}, {"path": "Desktop/b.txt", "sha256": "bb"}],
    "apps_registry": [{"display_name": "7-Zip 24.09 (x64)", "version": "24.09"},
                      {"display_name": "Mozilla Thunderbird", "version": "140.0"},
                      {"display_name": "Mozilla Thunderbird", "version": "139.0"}],
    "apps_winget": [{"id": "7zip.7zip", "version": "24.09"}],
    "settings": {"keyboard_layout": ["0409:00000407"], "time_zone": "W. Europe Standard Time",
                 "wallpaper": {"file_name": "office.jpg", "sha256": "cc"}},
}


def test_identical(tmp_path, capsys):
    import json
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps(BASE), encoding="utf-8")
    b.write_text(json.dumps(BASE), encoding="utf-8")
    assert compare_content.main([str(a), str(b)]) == 0
    assert capsys.readouterr().out.strip() == "identical"


def test_differences_are_reported():
    other = copy.deepcopy(BASE)
    other["files"][0]["sha256"] = "zz"                              # changed
    other["files"].append({"path": "Pictures/c.jpg", "sha256": "dd"})  # added
    other["apps_winget"] = []                                       # removed
    other["apps_registry"][1]["version"] = "141.0"                  # one of two versions changed
    other["settings"]["time_zone"] = "GMT Standard Time"            # changed setting
    lines = compare_content.compare(BASE, other)
    text = "\n".join(lines)
    assert "files: changed: Documents/a.pdf" in text
    assert "files: only in second: Pictures/c.jpg" in text
    assert "apps_winget: only in first:  7zip.7zip" in text
    assert "apps_registry: changed: Mozilla Thunderbird" in text
    assert "7-Zip 24.09" not in text
    assert "settings: changed: time_zone" in text
    assert "Desktop/b.txt" not in text


def test_duplicate_path_is_an_error():
    bad = copy.deepcopy(BASE)
    bad["files"].append({"path": "Documents/a.pdf", "sha256": "ee"})
    with pytest.raises(ValueError):
        compare_content.compare(bad, BASE)


def test_committed_fixtures_match_manifest_and_counts():
    manifest = (FIXTURES / "fixtures.sha256").read_text(encoding="ascii").splitlines()
    assert manifest, "manifest is empty"
    for line in manifest:
        digest, rel = line.split("  ", 1)
        assert hashlib.sha256((FIXTURES / rel).read_bytes()).hexdigest() == digest, rel
    office = FIXTURES / "office"

    def count(pattern: str) -> int:
        return len(list(office.glob(pattern)))

    # test_profiles.md, profile 1, without the 600 MB video
    assert count("Documents/Work/*.docx") == 20
    assert count("Documents/Work/*.xlsx") == 10
    assert count("Documents/Work/*.pdf") == 10
    assert count("Documents/Work/*.pptx") == 5
    assert all(count(f"Documents/Archive/{y}/*.pdf") == 10 for y in (2024, 2025, 2026))
    assert count("Pictures/*.jpg") == 10
    assert sorted(p.suffix for p in (office / "Desktop").iterdir()) == [".docx", ".pdf", ".txt"]
    assert (FIXTURES / "office.jpg").is_file()


def test_generator_reproduces_committed_fixtures():
    pytest.importorskip("PIL")
    generator = _load("make_fixtures", FIXTURES / "make_fixtures.py")
    # Only the document formats are compared here: they depend on no library. JPEG bytes depend on
    # the Pillow/libjpeg version and are checked by `make_fixtures.py --check` instead.
    fresh = generator.office_files()
    for rel, data in fresh.items():
        if rel.endswith(".jpg"):
            continue
        assert (FIXTURES / "office" / rel).read_bytes() == data, rel
