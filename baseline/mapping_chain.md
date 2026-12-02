# Mapping chain

How the tool maps a Windows application to a Linux package. This is the procedure measured in the mapping evaluation (exposé, Section 4.5). Fixed at G1 together with the rest of `baseline/`; changes after G1 need an entry in `docs/thesis/CHANGELOG_BASELINE.md`.

The chain is the target. It is built in sprint 2 (`src/analysis/matching.py`). The current code does not do this (see "Current code" below).

---

## M1. The chain

Each application is tried against the stages in this order. The first stage that finds a match gives the result; later stages are not tried.

| Stage | Name | What it does | Runs in |
|---|---|---|---|
| 1 | `exact` | The normalised Windows name equals the normalised `windows_name` of a row in `configs/linux_ms_map.csv`. | all modes |
| 2 | `fuzzy` | No exact match; the most similar `windows_name` in the table has a similarity at or above the threshold. | all modes |
| 3 | `repology` | The application is not in the table (stages 1 and 2 found nothing): the normalised Windows name is looked up as a project name in Repology (same-name lookup). | Expert mode only |

| # | Rule |
|---|---|
| M1.1 | **Normalising** (lower case, punctuation and version numbers removed) is defined once in `matching.py` and used by all stages. |
| M1.2 | **Each result records its stage:** `exact`, `fuzzy`, `repology` or `none`, together with the package and, for `fuzzy`, the similarity. The stage is kept in the readiness report and in `migration_report.json` so that the evaluation can count matches and correct matches per stage. |
| M1.3 | **No match in any stage** gives stage `none`; the readiness report predicts `not_migrated` with reason `no_mapping` for every such application (it cannot use the reference set). Verification reports `no_equivalent` instead when the reference set names no suitable equivalent (`verification_rules.md` V3.5). |
| M1.4 | **Guided and Balanced mode stay offline:** stages 1 and 2 only. Stage 3 never runs outside Expert mode (CLAUDE.md rule 5). The mapping evaluation therefore runs in Expert mode. |
| M1.5 | **Fixed before any evaluation run:** the similarity threshold of stage 2, and the rule for accepting a Repology hit in stage 3 (which repository, which package name). Both are developed on `testbench/dev_apps.csv` (M2.2) in sprint 2 and frozen at G2 (tag `tool-g2`). Their values are recorded in `src/analysis/matching.py` at that tag, not in this file, so that fixing them does not change the baseline after G1. |

---

## M2. Keeping the evaluation independent

| # | Rule |
|---|---|
| M2.1 | **No entries in `configs/linux_ms_map.csv` may be added or changed for applications in the reference set (`reference_set.csv`) before the evaluation.** The table and the reference set stay independent; otherwise the evaluation would measure the table that was written to fit it. |
| M2.2 | **Development applications.** Changes to the matching procedure (normalising, threshold, Repology rule) are developed and tested only with a separate list of applications, `testbench/dev_apps.csv`, to be created in sprint 2. No application of the reference set is on that list. |
| M2.3 | After the evaluation, changes to the table or the procedure are allowed, but the evaluated version stays tagged (`results-g3`) and the results are not recomputed with the changed version. |

---

## Current code (differs from M1)

Findings C12 and C13 of `docs/thesis/consistency_check.md`, on `main` at commit 0dc7d44:

- The GUI and the CLI use `RecommendationService` (`src/services/recommendation_service.py`), which calls `resolve_mapping` of engine 1 (`src/analysis/dynamic_rules.py`). Engine 2 (`src/services/recommendations/app_recommender.py`) is reachable only through `services/registry.py` and `core/workflow.py`.
- There is no separate exact stage: `resolve_mapping` scores a name that contains the table name as 0.95 (substring) and otherwise uses a similarity of at least 0.6 (`dynamic_rules.py:64-73`). User overrides match by substring (`dynamic_rules.py:47`).
- Repology never finds a package. It only checks whether the package the table already proposed exists (`recommendation_service.py:57-100, 179-186`). Applications without a match in the table are skipped and appear in no output (`software_mapping.py:279-280`).
- Engine 2 matches by substring in both directions and queries Repology without a mode check (`app_recommender.py:108-134`). It reads the key `name`, which the software inventory does not have (it has `DisplayName`), so it matches the first table row for every entry.

The chain in M1 replaces both engines in sprint 2. Until then, results of the current tool are not results of this chain.
