---
name: disk-scan-reporter
description: Inspect Windows disk usage, deep-scan explicitly requested directories, and execute exact user-approved cleanup batches in the same chat; use for capacity review, not tool migration.
metadata:
  portability: host-adapted
  distribution: review-required
  requires: [windows, python, workspace-manifest, workspace-cli-for-cleanup]
---

# Disk Scan Reporter

Produce metadata-only storage evidence, then continue in the same chat when the user requests deeper inspection or approves an exact cleanup batch.

## Authority

Default to read-only inspection and report writing. Scheduled runs use the configured automatic plan; thresholds and `review_only` constrain automatic promotion only. An explicit request for a named directory authorizes its bounded read-only deep scan without another confirmation or TASK. It does not authorize deletion.

For user-approved cleanup, read [cleanup.md](references/cleanup.md). That branch uses `environment_cleanup_apply` and `environment_write`, with an automatically managed TASK and exact-path lease. The separate standing 30-day report-retention exception is limited to generated files in the external reports directory; it uses a dedicated TASK and lease on every scan. Reports, risk labels and prior deletions authorize no other cleanup. Keep system protection, links, source repositories and configured private/runtime exclusions intact; stop on a denied operation without changing mechanisms.

## Run

1. Resolve `runtime_roots.workspace_governance` from `workspace_manifest.yaml`. Read `disk-scan-reporter/config/scan_config.json` and `audit_policy.json` below that root. If either file is missing, stop scanning. Initialize only when both external files are absent, under an active `external_write` TASK whose resolved route scope covers the exact config paths, plus a validated lease scoped to those paths. Use `--migrate-current` only if a current local `config/scan_config.json` still exists; otherwise initialize from the tracked generic examples. If only one external file exists, stop and reconcile that partial state without overwriting it. Never bypass the write check. Complete when both files are present and the requested scan mode and boundaries are understood.
2. From the Workspace root run `python -B -m scripts.workspace.disk_scan_report_runtime` once for a scheduled scan. Use the same command for manual scans with one `--deep-scan "<absolute-directory>"` per target. Pass `--session <SESSION-ID>` when available. Otherwise the runtime prints a fallback UUID. The runtime serializes scans and manages the report TASK and scoped retention lease. The scanner checks the external audit policy against the reviewed template and runs its static audit before inventory or deep scanning. Stop on failure and report the error. For an approved audit policy update use `python scripts/init_config.py --sync-audit-policy --record-id <TASK-ID> --lease <LEASE-PATH>` from the skill directory.
3. Manual scans skip inventory and share 900 seconds and 500,000 files across all named directories, including review-only targets. Report partial results at that limit. Reports stay under the external `disk-scan-reporter/reports` directory. Verify the runtime receipt, lease revocation and report paths.
4. Read coverage, selection reasons, budgets, skips and errors before drawing conclusions. For automatic inventory, directory totals are lower bounds; for manual scans, state that inventory was not run. Use [coverage_schema.md](references/coverage_schema.md) and [report_schema.json](references/report_schema.json) for machine interpretation. Complete when every requested root is classified and conclusions distinguish observed evidence from unscanned scope.

For a follow-up such as “scan the three largest directories” referring to an inventory report, select the requested number of directory rows by observed bytes, and describe the ranking as observed lower bounds when coverage is partial. Resolve each `<inventory_LABEL>` against the unique matching `two_stage_plan.drives[].label` and its configured `root`, then append the reported relative suffix. A row for `Program Files` means that directory itself, not an unspecified child. Validate that each resolved target remains within its configured root and is not hard-protected; preserve all scan exclusions. If a label is missing or ambiguous, a path escapes its root, or the intended report or ranking is genuinely ambiguous, stop and explain the missing evidence. Otherwise treat the user's follow-up as authorization for those bounded read-only manual deep scans; do not ask the user to repeat resolvable paths. Report partial coverage and do not infer that unobserved directories are smaller.

## Receipt

Report `scan_status` and `retention.status` separately. For `successful_with_warnings`, deliver the scan summary and links, include the retention error and any deleted paths, and stop without retrying cleanup. Report retention uses a file-only unlink after authorization and fingerprint checks. The PowerShell helper handles manually approved cleanup.

State mode, scope, report paths, audit result, fingerprint, effective budgets, selection reasons, coverage and stop condition. Use `COMPLETE_WITHIN_CONFIG`, the reported partial state, or failure exactly as reported. Give useful conclusions within that coverage and actionable candidates; a candidate becomes executable only through the approved cleanup branch.

## Validate

Run from this directory:

```powershell
python -m unittest discover tests
python scripts/audit_guard.py
```

The tests use temporary fixtures; set TEMP/TMP to Workspace staging on this host.
The static audit covers scanner scripts, which contain no cleanup execution.
Validate the cleanup adapter with `python -m unittest scripts.tests.workspace.test_disk_scan_cleanup`
from the Workspace source root. For live scanning, use only the requested scope;
validation does not require a full C/D run or deletion of real candidates.
