"""Compare two content lists written by testbench/profiles/list_content.ps1.

    python testbench/compare_content.py run1.json run2.json

Prints every difference (files, apps_registry, apps_winget, settings), or "identical". Exit code 0 if identical, 1 if not.
Used for the feasibility check: build the profile twice, the two lists must be identical.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def load(path: Path) -> dict[str, Any]:
    """Read a content list (UTF-8, with or without BOM)."""
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _diff_table(section: str, a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    """Differences between two {key: value} tables."""
    lines = []
    for key in sorted(a.keys() - b.keys()):
        lines.append(f"{section}: only in first:  {key} = {a[key]}")
    for key in sorted(b.keys() - a.keys()):
        lines.append(f"{section}: only in second: {key} = {b[key]}")
    for key in sorted(a.keys() & b.keys()):
        if a[key] != b[key]:
            lines.append(f"{section}: changed: {key}: {a[key]} -> {b[key]}")
    return lines


def _as_table(entries: list[dict[str, Any]], key: str, value: str, section: str) -> dict[str, Any]:
    """Turn a list of records into {key: value}. A duplicate key is an error, not silently merged."""
    table: dict[str, Any] = {}
    for entry in entries:
        if entry[key] in table:
            raise ValueError(f"{section}: duplicate {key} {entry[key]!r}")
        table[entry[key]] = entry[value]
    return table


def _versions_by_name(entries: list[dict[str, Any]]) -> dict[str, list[str]]:
    """{display_name: sorted list of versions} for the registry program list."""
    table: dict[str, list[str]] = {}
    for entry in entries:
        table.setdefault(entry["display_name"], []).append(entry["version"])
    return {name: sorted(versions) for name, versions in table.items()}


def compare(first: dict[str, Any], second: dict[str, Any]) -> list[str]:
    """Return a list of difference lines; empty means identical."""
    lines: list[str] = []
    if first.get("schema_version") != second.get("schema_version"):
        lines.append(f"schema_version: {first.get('schema_version')} -> {second.get('schema_version')}")
    lines += _diff_table("files", _as_table(first["files"], "path", "sha256", "files"),
                         _as_table(second["files"], "path", "sha256", "files"))
    # Registry: the same display name may appear with several versions, so compare version lists.
    lines += _diff_table("apps_registry", _versions_by_name(first["apps_registry"]),
                         _versions_by_name(second["apps_registry"]))
    lines += _diff_table("apps_winget", _as_table(first["apps_winget"], "id", "version", "apps_winget"),
                         _as_table(second["apps_winget"], "id", "version", "apps_winget"))
    lines += _diff_table("settings", first["settings"], second["settings"])
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args(argv)
    lines = compare(load(args.first), load(args.second))
    print("\n".join(lines) if lines else "identical")
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
