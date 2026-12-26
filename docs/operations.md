# Operations

## Hosted workflows

`collect.yml` runs one finite acquisition hourly at minute 50 on a GitHub-hosted Linux runner. It also supports manual dispatch and explicit external watchdog intent. [The external watchdog runbook](scheduling-watchdog.md) describes deployment and prospective acceptance. Manual dispatch without intent uses the Actions creation-time window. Each NOAA product request uses the same explicit 30-second timeout as the deployed legacy heartbeat. `COLLECTION_ENABLED=true` enables acquisition and scheduled development evaluation; manual evaluation remains available while acquisition is paused. Collection requires the `COLLECTION_CONTROL_TOKEN` repository secret (Variables: read only) for a live `COLLECTION_ENABLED` recheck after obtaining writer concurrency. Missing control access denies acquisition. All write workflows require this repository's `main` ref; acquisition and reconciliation share one concurrency group and never cancel an active writer. Git commits use the job's short-lived `GITHUB_TOKEN` via `gh`, without embedding credentials in files or URLs.

`audit.yml` checks hourly at minute 25 and verifies the latest successful observation archive. The monthly first-day 08:17 UTC run verifies the full archive. It maintains one `Collection health` issue. `reconcile.yml` repairs missing catalog entries from existing Releases without NOAA requests. `restore.yml` accepts an exact data commit and verifies the full public archive and retained development reference. Operators can dispatch this read-only workflow on a candidate branch to verify Linux replay before merging.

Schedules can be delayed or dropped, and public-repository schedules can be disabled after 60 days without activity. Actual start/receipt clocks are authoritative. Missing minute-50 windows are scheduling/acquisition gaps, not proof of a NOAA outage. An audit cannot notify during a GitHub-wide outage; failed audit workflows are themselves actionable. Each minute-50 hourly window admits at most one acquisition attempt. A rerun using guarded collection code skips acquisition when that Actions run already has a durable start, including after an hour rollover. Never rerun a pre-guard Actions revision: GitHub retains its original code, which cannot enforce this protection. Recover its saved evidence instead. Partial, failed and interrupted attempts consume their slot. Reconcile saved bytes when recovering a failed publication; do not refetch to repair the slot.

## Missing scheduled runs

Check schedule events separately from manual runs:

```sh
gh run list --repo openwatersio/noaa-water-level-research --event schedule --limit 30 --json databaseId,workflowName,event,status,conclusion,createdAt,updatedAt,url
gh workflow list --repo openwatersio/noaa-water-level-research --all
gh variable list --repo openwatersio/noaa-water-level-research
```

If no scheduled run exists, investigate trigger delivery: the workflow's `on.schedule` must be on the repository's default branch, the workflow and Actions must be enabled, and the scheduling actor must be active. Check [GitHub's trigger troubleshooting](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows#troubleshooting-workflow-triggers) and [service status](https://www.githubstatus.com/). `COLLECTION_ENABLED=true` permits the collection job to execute; it cannot make GitHub deliver a missing schedule event. A created run with a skipped job, a queued run, and an absent run are different failures.

An operator can re-enable a workflow with `gh workflow enable collect.yml --repo openwatersio/noaa-water-level-research` (and similarly `audit.yml`). GitHub also documents committing a cron change with an active writer account to restore a schedule whose actor is unavailable. Preserve the hourly acquisition cadence and account for any changed slot definition in `pipeline/health.py`, `pipeline/scheduling.py` and `watchdog/core.mjs`; changing the scientific decision times is not a scheduler repair.

Verify recovery using an actual `schedule` run, its completed job, and a separately downloaded, hash-verified archive/catalog. A dispatch can preserve a new receipt only in an unconsumed current window, or diagnose job execution. Inspect the printed admission result: a skipped acquisition exits successfully without new receipt evidence. It cannot establish scheduled operation or fill an earlier acquisition gap. If schedules remain absent after enabled-state and actor recovery checks, retain the workflow paths, commit hashes, missed UTC slots and API results for GitHub Support. Keep local overlap collection running. Native recovery and the externally scheduled replacement have separate acceptance evidence; neither manual dispatch counts nor elapsed time start or pass either coverage review.

## Commands

Use Linux or macOS, Python 3.12+ and authenticated `gh` with access to this public repository. No Python dependencies are required. Use a fresh `--work` directory for each independent operation; it contains disposable branch checkouts and receipts. Preserve a failed work directory until recovered.

```sh
gh workflow run collect.yml --repo openwatersio/noaa-water-level-research
gh workflow run reconcile.yml --repo openwatersio/noaa-water-level-research
python -B -m pipeline --work /tmp/noaa-restore restore --data-sha FULL_DATA_COMMIT --output /tmp/restored
python -B -m pipeline.replay --root /tmp/restored
python -B -m pipeline --work /tmp/noaa-audit audit --full --notify
```

Operator imports require the repository variable `COLLECTION_ENABLED=false` and all queued or active collection/reconciliation jobs to finish. Do not dispatch reconciliation during an operator import. Schedule the final delta import between hourly slots, re-enable collection immediately afterward, and report any missed slot rather than hiding it. A draft import is recovered only when its operator explicitly names it in the recovery workflow's `stopped_import_tag` input, confirming the import has stopped. Hosted drafts require their original Actions run to have completed. A malformed orphan is reported without blocking independent recoveries. A completed run with no remaining Release evidence can be acknowledged as an unrecoverable gap; no receipt is reconstructed.

For saved failure artifacts, use `recover-artifact --source RECEIPTS_DIRECTORY --source-batch ORIGINAL_BATCH_ID` with a fresh work directory. It verifies the original completed Actions run against the durable start record and preserves GitHub origin, rather than relabeling these bytes as legacy.

The `import --source FROZEN_DIRECTORY` command accepts only original-layout `ticks`, `observations` and `forecasts` JSON/binary files. Snapshot the local archive first; compare the entire source inventory before and after import and after a clean remote restore. Imports preserve original metadata byte for byte, including public NOAA response headers (which may contain expired load-balancer cookies, network-location metadata and historical local error paths). No authentication tokens, correspondence or unrelated local files belong in this archive. A final delta import is required after cutover.

## Evaluation

A scheduled daily development refresh resolves and records an exact data commit. Automatic development refreshes stop after October 31, 2026. Operational collection and audits continue independently. Formal evaluation is explicit and remains subject to the unchanged scientific phase/date/width/truth-vintage gates in `tools/etss/report.py`.

Manual `evaluate.yml` requests are JSON, for example:

```json
{"data_sha":"FULL_DATA_COMMIT","phase":"development","first":"2026-10-14","last":"2026-10-16","truth_as_of":"2026-10-17T01:47:57.294377Z"}
```

For calibration use `phase: calibration` and the protocol's fixed November calendar. For a width freeze add `freeze_widths: true` within the preregistered December 3 13:00 to December 4 02:00 UTC window. For confirmation supply `widths_asset` (integer Release asset ID), `widths_sha256` (hash of original JSON), `calibration_asset` (gzipped report asset ID), and `calibration_sha256` (hash of uncompressed report JSON). The downloader verifies hashes before invoking the original phase gates. Formal requests require both `data_sha` and `truth_as_of`. Widths must belong to an immutable Release published inside the freeze window; its provenance must bind the exact calibration report. Local CLI confirmation additionally requires `--widths-release RELEASE_TAG`. Full CLI equivalents are available through `python -m pipeline evaluate --help`.

Reports publish `report.json.gz` and `provenance.json` to immutable `report-...` Releases; summaries and provenance go to `reports`. A report names its data commit, code commit, original science/input pin, truth snapshot, protocol hash, transition hash and catalog hashes. The frozen original source files remain unchanged. The replay comparison compares selected receipt identities, clocks, hashes, predictions, truth, labels, scores and verdict using the rules below.

Cross-platform replay requires exact receipt identities, hashes, truth, labels, counts, fallback flags and verdicts. Only finite prediction heights and score error metrics (MAE, RMSE, p95, maximum, paired differences and their leave-one-date-out ranges) allow an absolute difference of at most `1e-14` (no relative tolerance). Every such difference is listed, and the result is `equal_with_numeric_roundoff`, not `equal`. The first Linux replay differed from the retained macOS report in three prediction heights and 52 derived score fields, at most `2.7755575615628914e-17`; all other compared report fields matched. The historical input checksum also includes calculated prediction heights: replay checks those heights against their unique reference cases before using reference heights in a copy for that checksum. It reports the unmodified checksum and every input prediction difference too; receipt metadata remains exact. This is a verification tolerance, not a change to scientific calculations, thresholds or archived reference values.

## Migration and research dates

Until `protocols/collector-transition.json` publishes a future UTC boundary, GitHub receipts are shadow evidence and primary selection uses local-origin receipts. Maintain the old collector through at least 48 hours of verified hosted overlap covering the daily 02:00 UTC scientific decision cutoff and the 14:00 UTC operational coverage checkpoint. Audit all missing or late items; different acquisition times need not produce identical bodies.

The source-boundary document must include `publicationTag` and be uploaded byte for byte as `collector-transition.json` to an immutable Release before `boundaryAt`. Then commit that exact document to main. The hosted report verifies the Release publication clock and bytes; a retroactive boundary is rejected. Use the `pipeline` evaluation entry point for official reports: the preserved low-level scientific CLI does not apply hosted provenance rules.

The published boundary document is frozen, including whitespace. Record handoff completion in the tracking issue and status documentation, not by editing that asset's committed copy. The accepted boundary is November 4, 2026 at 03:00 UTC; [issue #1](https://github.com/openwatersio/noaa-water-level-research/issues/1#issuecomment-6618678849) records the external-mechanism review and remaining final import checks. A forecast manifest enters the primary view only when every product's original receipt time satisfies its source rule. A manifest spanning the boundary remains in the original archive as shadow evidence; products from different sources are not combined into a replacement receipt. After local acquisition stops, reverting to a null boundary would exclude subsequent hosted receipts and must not be used as an operational rollback.

Before handoff: verify the selected scheduling mechanism and an actual audit, immutable assets, interrupted-publication recovery, full legacy restoration and replay from the reviewed main commit. Native recovery requires an actual `schedule` event; external replacement requires the prospective acceptance review in [the watchdog runbook](scheduling-watchdog.md), with every acquisition still recorded as its actual event type. A candidate-branch run is pre-merge testing, not handoff acceptance; inspect the replay state and reported numeric differences as well as the workflow conclusion. Publish a future boundary after those checks. Local receipts before that boundary and hosted receipts at/after it are eligible; compare each member's receipt time. Keep all shadow evidence. After the boundary disable the old collector, let any in-flight attempt finish, import the final delta, and verify the next hosted run and final inventory before declaring migration complete.

Calibration remains November 1–30, widths freeze December 3–4, confirmation December 4–January 31. Migration does not imply forecast accuracy or production acceptance.

Published archive restoration uses unauthenticated public Release URLs, so full-archive downloads do not consume the workflow token's REST API budget. Draft checkpoints use authenticated read-back. Concurrency can coalesce pending scheduled runs; health reports preserve missing-window diagnostics.

Collection has a 20-minute step deadline inside a 30-minute job, reserving time for failure-artifact upload. Cancellation upload is best effort; a hard runner loss can still lose bytes after the last durable checkpoint. The durable start makes that incomplete attempt visible. Full restores download at most four bundles concurrently, with every hash checked. Synthetic `archive-test-*` and `receipts-test-*` Releases are excluded from research reconciliation.

The original `tools/etss/README.md` is retained with the frozen source; its heartbeat and default-timeout examples describe the predecessor. Use this document for hosted operations. Public-publication inspection is an operator prerequisite for imports, not a promise that filename checks detect secrets.

A full archive verification failure is saved and remains an actionable health problem until a later full verification succeeds. Public archive downloads retry transient network/5xx errors at most twice; missing assets and hash mismatches fail closed. The full audit has a 120-minute job budget. Import inventories are committed before upload, retained in the Release, and checked before publication and again during recovery. Unexpected files stay in their existing draft for inspection; they are never silently cataloged as the declared import.

Health audits remain enabled when collection is paused, subject to GitHub trigger delivery. The external watchdog independently marks a pause observed for more than 90 minutes as actionable; temporary import pauses remain visible without an immediate error. A failed per-product checkpoint stops further NOAA requests for that tick; this preserves the requirement to make each product durable before fetching the next. Reconcile saved bytes first. Pending manual reconciliation can also be replaced by a queued collection: check the dispatched run completed. The 48-hour overlap is an operator acceptance check with evidence recorded in issue #1; the boundary validator proves prior publication, not completion of that review.

### December 2026 ETSS export

The [December 26 collection](https://github.com/openwatersio/noaa-water-level-research/actions/runs/51963826045) preserved manifests for the 00 and 06 UTC cycles. Both [NOAA West SHEF exports](https://nomads.ncep.noaa.gov/pub/data/nccf/com/petss/prod/etss.20261226/) include hour +102 on continuation E9. The original reader expected 102 values ending at +101. Replaying the four products against their recorded SHA-256 hashes gave exact agreement with CSV at all 103 declared hours for each of the three selected gauges in both cycles. This checks consistency between NOAA exports only. The producer build and reason for the change are unconfirmed.

Hosted acquisition checks the additional endpoint and rejects mixed horizons. The frozen evaluation still rejects the new layout. Keep it separate under the [prospective protocol](../protocols/prospective-v1.1.md) pending review of the new clock relationship. A successful collection does not authorize pooling or scoring.
