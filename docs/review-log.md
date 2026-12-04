# Review scope and verification record

## 2026-12-04: notes brought up to date and versioned

Earlier, `reference_index.py --check` had reported source changes since the
2026-10-28 snapshot. These were reviewed from the commit diffs:

- `36f0f25` Futaba 60–430 °C filter. Reviewed `cycle_metadata.py`, the Node-RED
  function, the generated flow, `SERVER_SETUP.md` and the tests. Documented in
  data-contracts and cloud-pipeline.
- `c4606ed` README simplification and `software.png`.
- `723d4b5` `prototypes/presion_engel/`.
- `inspection_cell/`: inventoried only. It is a separate, self-documented scope.

`docs/` became versioned and `docs/datasheets/` was added. The Kistler Range I/II
note in configuration-and-hardware was written from the 5159A/6182D datasheets
and `figures/circuit3.png`. No application code, server or hardware was touched,
and nothing was deployed. Indexes refreshed after this prose update.

## 2026-10-28: approved layout promoted to main

Reviewed the shared desktop layout/controller, production DAQ Start/rearm and
configuration staging, durable live part drafts, inline history commits and
machine review validation. Main and offline preview share appearance and widgets;
the old preview launcher delegates to the isolated one. Documentation updated.
Checks passed: main fake-device lifecycle, preview interactions, metadata GUI,
history GUI/loading, cycle edits, metadata/review unit tests, acquisition audit,
PGlite review/migration checks and deployment unit tests (one platform skip).
Main and demo screenshots inspected. No physical DAQ, live server deployment or
full Docker stack test was performed here. Migrations 004/005 remain pending.


Date: **2026-10-13**. Application HEAD at review:
`f2f724f22dfc627d72b091ca43b120c7fc2e9c8c` (working tree initially clean).
Sibling driver HEAD: `c5287a87969f0969c609c78e6290ee8ccf34021b`, initially clean.
Exact source bytes and generated symbol/import inventories are recorded beside
these notes; the refresh script's timestamp is mechanical, not a new review date.

## Read coverage

- Fully read every repository Python module/script: **16 Python files**.
- Fully read the standalone Node-RED JavaScript and flow export, including
  embedded function and broker/Influx settings.
- Parsed all configuration/IoT JSON, inspected dashboard metadata, variables,
  queries, panel structure and representative shared style/options, then
  compared **every field** against a full temporary regeneration.
- Read README, CLAUDE, TODO, requirements, batch launcher and `.gitignore`.
- Read external driver `daq_serial.py`, package `__init__.py`, and
  `pyproject.toml` to establish the actual installed dependency boundary.
- Inventoried image/GIF assets with hashes; did not claim to visually verify
  wiring or derive new measurements from them.
- Checked for applicable AGENTS.md in this repository and its ancestors;
  none found. No sub-agents were used.
- Left `.env` contents, personal `.claude` settings, historical data and logs
  out of this knowledge base. These are runtime/private context, not code.

## Offline checks completed

| Check | Result / practical boundary |
| --- | --- |
| Python syntax | All 16 source files parsed and compiled in memory under Python 3.11, without running hardware scripts. |
| JSON validity | All three app/config JSON documents parsed successfully. |
| Node-RED duplicate function | Standalone and embedded copies identical after trimming outer whitespace. |
| Dashboard reproducibility | Generator ran against temporary dashboard copy; full parsed JSON equal to checked-in dashboard. Tracked artifact was not rewritten. |
| Headless window construction | One MainWindow constructed with QT_QPA_PLATFORM=offscreen, no DaqThread or publisher created. Process exited successfully. |
| Default conversion values | Synthetic half-scale counts matched 500/500 °C, Kistler 4000 and 10000/2.508 bar, machine 250 bar, 50 cm³/s, 50 mm. This checks software formulas, not sensor calibration. |
| Trigger behavior | D4 high active in Inductive; low active in Machine mold position; None suppresses trigger reads. |
| Rheology | dt=1 s, dp=100 bar, L=100 mm, Rc=1.5 mm yielded 281.25 Pa·s; zero dt rejected. |
| Synthetic cycle state | Accepted cycle, short rejected cycle with reused ID, skipped boundary samples, retained partial cycle on worker stop, and cycle-relative rather than session-elapsed time limit confirmed. |
| Counter helper isolation | Temporary counter file used for save/load; real data/cycle_id.txt was not changed. GraphThread alone did not persist IDs (GUI hook owns persistence). |
| CSV and payload | Save dialog replaced with temporary filename; correct 11-column rows and session-relative IDs verified. Fake in-memory publisher checked field set, no session_cycle in MQTT, six-decimal time_s rounding. |
| Node-RED executable transform | Node.js executed function with synthetic in-memory records; checked tags/field discovery, rejected empty batch, invalid numeric field omission and legacy timestamp delta. No services used. |

These were focused one-off checks supporting the notes, not a newly installed
test suite. No physical DAQ capture, MQTT connection/self-test/publication,
SSH session, database query, dashboard import or deployment was run. GUI visual
appearance, long-session performance, network outages, power failures and
hardware electrical behavior remain unverified by this task.

## Documentation maintenance checks

Completed before delivery:

- Freshness check passed for **45 fingerprints**: 42 repository files/assets
  and three external driver boundary files.
- **214 Python symbols** were indexed and their source line spans verified;
  **110 import entries** were generated.
- All local links in **10 Markdown pages** resolved, with valid UTF-8 text.
- All **14 files under docs/** were confirmed ignored; `git ls-files -- docs`
  returned nothing.
- The index helper was exercised in an isolated temporary Git repository:
  detected changed, added and removed source files, excluded an ignored `.env`,
  and left generated indexes byte-for-byte unchanged in `--check` mode.
- `git diff --check` passed. The tracked diff was exactly **nine added lines**:
  one `.gitignore` rule and eight lines for the CLAUDE pointer.

Application code, calibration/config JSON and deployment artifacts are
unchanged. Nothing was committed or pushed.

## Follow-up: database diagnostic (2026-10-13)

The user requested a script to run manually on the Eurecat Docker host and
share the output before making database/schema architecture changes.
`scripts/diagnose_influxdb.py` is standalone Python 3.8+ / standard library;
it defaults to the user's `influxdb` container and `sensor_data` database.
It is an informal context-gathering/debug script, not an official application
component. At the user's request, its separate Markdown guide and test module
were removed, along with their discovery references. Usage stays in the script's
`--help` and interpretation limits in its generated report. It does not implement
any proposed database/schema migration.

The script inventories all measurement/policy pairs and field/tag types,
streams SELECT JSON chunks, and uses temporary SQLite timing/index tables to
sort/group all returned points. Reports include schema and bounded examples,
per-cycle field-presence/sample counts/timing distributions, sessions, daily
volume, tag/series cardinality, reused IDs, best-effort disk/container statistics,
query audits and explicit completeness/interpretation limits. A ZIP is generated
under ignored `data/diagnostics/` by default. Raw samples are opt-in.

Before their removal, focused checks passed for grouping across machines/sessions/policies,
empty history, exact ns differences, legacy tags and field/tag collisions,
continuous and missing identity groups, duplicates, timing resets, field types
and missing values, bounded percentiles, extreme/nonfinite numeric values,
interrupted queries, CLI stderr/exit handling, secret-name-only forwarding,
ZIP creation, overwrite refusal and fatal-error reports. These use synthetic
responses only. **The actual Eurecat database has not been contacted or scanned.**
The user's five-row example informed timing/field expectations but is not enough
to infer whole-database workload or choose a replacement database.

Future reports belong under ignored `data/` or `docs/`, not tracked source.
When a real report is supplied, record its collection interval, script hash,
completeness and file location with any conclusions. Existing database size/rate
evidence must not be mistaken for expected future scale or a write benchmark.

## Supplied database report reviewed (2026-10-13)

The user subsequently ran the diagnostic and placed seven report files under
`data/diagnostics/`. These were reviewed and reconciled against the unchanged
source snapshot. Findings and proposed priorities are recorded in
[database-assessment-2026-10-13.md](database-assessment-2026-10-13.md), including
the newly confirmed DATAQ srate-divisor/UI-label mismatch. Only ignored local
notes changed during this assessment; no server access or implementation change.

## Supplied server inventory recorded (2026-10-14)

The user ran the requested read-only host, Docker, PostgreSQL, Node-RED and
Influx retention commands and pasted their output in chat. The consolidated
[server inventory](operations-and-maintenance.md#server-inventory-supplied-on-2026-10-14)
records host capacity, all seven reported containers/ports, the four inspected
containers' shared network and bind mounts, PostgreSQL 17.5 and database owners,
Node-RED 4.0.9 / Node.js 20.19.0, the limited `/data` dependency listing, and
unlimited Influx `autogen` retention. Unknown versions, backup/restore status,
module locations and live integration checks remain explicitly unverified.

The index and cloud notes now link to that inventory. The earlier database
assessment has a superseding notice so future work does not revive its full
waveform migration, rate-conversion, or automatic recovery/database-ACK
proposals against the user's later decisions. The user confirmed August-only
test history, indefinite server retention, one recording PC and no DAQ
available now; metadata meanings and preservation constraints are recorded in
the inventory as planning requirements, not implemented features.

Only ignored documentation was edited in this update. No credentials were
recorded; no direct server access, source/configuration changes, deployment,
installation, database write or hardware test was performed. The pre-existing
tracked TODO modification was left unchanged. Source fingerprints/indexes were
not refreshed: this records supplied runtime evidence, not a new source review.

## Cycle metadata implemented locally (2026-10-14)

The user subsequently authorized implementation in this repository and requested
tracked Markdown server instructions in iot. Implemented the Run setup panel,
cycle measurement workflow, immutable capture snapshots, independent revisions,
manual CSV/metadata export, compatible MQTT envelopes, PostgreSQL schema/catalog,
Node-RED flow/generator, historical catalog builder and Grafana metadata selection.
Preserved sampling parameters/commands, the external driver and existing local
recording/MQTT spool policies. Reusable operator preferences alone are automatically
saved. See [TODO.md](../TODO.md) for the precise remaining scope.

Validation used synthetic scans in one offscreen Qt process across all four
trigger modes; unit checks include nullable inputs, exact timestamps, snapshots,
exports and existing spool behavior. SQL/functions and generated dashboard queries
were exercised with isolated PGlite PostgreSQL 17.5 under ignored data/validation,
including replay/conflict, out-of-order edits, failure gating and reader rights.
The supplied diagnostic builds 29 catalog rows and 45,447 samples without moving
waveforms. No physical DAQ, production MQTT publishing or live server writes.
The standalone Docker CLI has no running local Linux engine; no server container
was started or stopped. Source fingerprints refreshed after this review.

## Compact metadata GUI (2026-10-14)

At the user's request, replaced the verbose Run setup group with a single row
matching the existing native Qt frames. Applied-settings confirmation is temporary
status-bar text; descriptions and blank-value guidance are tooltips. Added a
monochrome history icon beside Save/Send in the top toolbar and a compact check
mark for applying settings. Cycle history now has shorter labels, Load/Save
beside its filter, a spaced alternating-row table and a compact measurement row.
No-selection editors/actions are disabled and cleared, including after filtering.
Updated user-facing instructions and the historical-import guide to match.

Visually inspected offscreen captures of the main window and history dialog.
Synthetic checks passed for all four trigger modes and manual exports. Additional
offline interaction checks exercised the actual history/apply buttons, measurement
editing/clearing and zero values, immutable capture settings, and empty filter
selection. No physical hardware, network publishing or server operations used.

## Paired manual CSV exports (2026-10-19)

At the user's request, manual session Save now writes a waveform CSV and a
one-row-per-cycle `.cycles.csv`, retaining `.metadata.json` for full captured
configuration and history import. Waveforms omit machine ID and sample index;
the summary supplies machine ID and frozen cycle settings, latest part
measurements, mode/status/reason, counts/bounds and revision. Both CSVs join on
session/cycle identity. All outputs are staged before replacing destination
files; the individual replacements are not a transaction across the file set.
MQTT/Influx/PostgreSQL contracts, acquisition and history Save/Load are unchanged.

The existing plot script change (file picker, all-cycle selection and separate
cycle curves) was reviewed; only its header comments and picker title were
adjusted for the paired files. Eight unit checks pass. The offscreen GUI check
now verifies four trigger modes, interrupted and continuous exports, joins and
counts across reused cycle IDs in different sessions, captured settings despite
later setup edits, CSV quoting, zero/unknown values, measurement clearing and
revision updates on re-Save, exact timestamp bounds, full JSON round trips and
preservation of existing files after a staged-write failure. No DAQ, network
publishing or server writes were used for this change.

## Ingestion recovery implementation (2026-10-19)

Implemented the reviewed dashboard, queue/chunking, conflict isolation, backfill and desktop consistency fixes. Added migration 002, non-login ownership, conflict audit and server-source export/import reconciliation. Added persistent queue replay/quarantine/archive, failure probes, isolated Compose validation and executable backup/health/migration helpers. Tests exercise original function bodies with real PGlite SQL and disk queues; HTTP responses are simulated in local recovery checks. Full Docker and Grafana/browser validation is tracked separately in SERVER_SETUP.md; no production connections or changes.

## Deployment simplification (2026-10-19)

Added a stdlib server installer and a curated PowerShell transfer/launch command. It backs up before application changes, retains broker credentials and unrelated tabs, applies migrations and validated backfill, configures Grafana through APIs, and checks deployed connections/queue health. Private credentials and backup records stay outside the checkout. Supporting IoT runtime/SQL files moved into subfolders; the long manual is now maintenance/MANUAL_SETUP.md, leaving SERVER_SETUP.md as a short entry point. Local tests cover credential reuse, API contracts, preservation and failure boundaries; no production deployment was performed.

The installer also runs the existing isolated Docker integration suite automatically on each new release before production mutations, caches success by content hash, and tears down only its named test containers afterward. Prepared bind mounts use explicit readable permissions for test-container UIDs despite the private installer umask. This orchestration is locally mocked/tested; the actual Docker test remains unrun on this workstation.

The user's first upload stopped at tar extraction. Inspected the actual Windows
archive and confirmed read-only 0555 directory modes and SCHILY.fflags=rdonly.
Changed deploy.ps1 to USTAR plus fresh release directories, delayed permission
restoration and owner-only write repair; existing upload files stay untouched.
Added real Windows-packager/local-Ubuntu extraction regression checks, including
repeat uploads, corrupt archives and a harmless interactive installer stub.
Those checks passed without SSH or Docker access. Updated the short guide's
UploadOnly instructions to use the printed release path.

The next user-run attempt passed upload but failed at the initial Influx count
check: the CLI emits a {results:[...]} object, whereas the installer and isolated
test expected a list. Both consumers now share the existing diagnostic row
parser. Added envelope/type checks and regressions for counts, empty results,
server errors, malformed output, chunked diagnostics and stopping before any
deployment on a read error. Verified the response envelope against the official
InfluxDB v1.8.10 CLI source. No live server commands were executed locally.

The third user-run attempt passed isolated Docker integration, backups, schema
setup and 29-cycle catalog import, then stopped during Node-RED setup with errno
104. ConnectionResetError bypassed the API's old exception normalization and
could escape readiness retries. Added APIConnectionError, deadline-bounded GET
retries and clearer Node-RED progress; authentication errors stop immediately
and write requests are not repeated. Local tests use actual HTTP connections
closed during readiness and flow/module checks, plus exact reset, truncated
response, timeout and pending-restart recovery cases. All 44 unit tests pass.
Production Node-RED completion and Grafana deployment are still unconfirmed.

Later user output confirms Node-RED and Grafana applied twice, then the same
stage-7 Docker probe failed. Inspected the actual connector 0.16.2 tarball and
reproduced bare require.resolve failure with its package manifest (no main or
index.js). Fixed lookup to package.json, added safe phase/code reporting and
individual verification progress. The exact probe now also runs in isolated
integration and participates in its cache hash. Real Node tests cover missing
main, nested/hoisted pg dependencies and secret-safe authentication/network
errors using a stub client; no production connection was made. Local suite:
50 tests passed. Final production verification and maintenance still pending.

Latest user run passed isolated integration with the fixed PG probe but hit
Grafana datasource HTTP 409 on another repeat deployment. Verified Grafana 12
source: the list DTO omits version, detail includes it, stale PUT returns 409.
Replaced the default version=1 with a fresh UID-detail read, retained concurrency
checks and ownership/readOnly guards, and distinguished conflict diagnostics
from authentication errors. Tests cover repeated updates and refusing unknown
versions/concurrent changes; isolated integration now uses the same helper.
Downloaded and ran official Grafana 12.0.0 in a temporary local Ubuntu directory
on a loopback-only random port. Actual HTTP tests reproduced the old 409 and
passed create plus four updated versions [1,2,3,4,5]. Process/data cleaned up.
All 53 local unit tests passed. No production API calls were made by the assistant.

Two subsequent user attempts stopped during isolated validation. No underlying
log has yet been supplied, so diagnosis is pending rather than another claimed
fix. Updated failure reporting to show the test exception alongside the log path
and removed repetitive acquisition-pause advice (the user is not recording).
The reporting regression and 39 deployment tests pass. No production calls or
validation bypass were performed.

The user then supplied validation.log: PostgreSQL schema, MQTT subscription and
the real Node-RED PostgreSQL probe passed; test Grafana at localhost:13000 never
answered within 90 seconds. Found its internal-only network/host-port mismatch;
Moby discussion #53256 reproduces the same behavior, and v28.5.1 endpoint.go skips
external-connectivity programming for internal networks. Added a separate
project-owned bridge for test Grafana only; other test services remain internal.
No production networking changes. The old log lacks Grafana startup output, so
a separate startup failure is not ruled out. Validation now collects fixed-test-
project status and service logs before teardown and preserves the original test
error if diagnostics or cleanup fail. All 54 local unit tests and Compose config
validation pass. Docker Desktop reports running but its engine pipe is absent;
no full local container run was possible. Full corrected server test is pending.

User output for release.oqzIvlaQ on 2026-10-19 subsequently confirms the corrected
isolated integration passed and all eight installer stages completed. Backup:
20261019T142821Z-bc4f36. Historical reconciliation matched all 29 cycles; production
database access, queue/metadata status and unchanged waveform counts passed.
Node-RED/Grafana applied; daily 02:00 backups and five-minute health logs scheduled.
Updated tracked status and local notes accordingly. Browser appearance, a real
new acquisition and backup restore verification remain unverified. No production
commands or new tests were run by the assistant for this documentation update.

2026-10-20: User requested Grafana return to a quick viewer. Removed visible
machine/session/material/outcome/measurement/capture-mode/cycle selectors and the
metadata table. Latest cycles (max 100), default 10, is the only visible variable;
machine is a hidden constant and selection spans recording dates, with continuous
captures excluded. Preserved full identity/time scoping, seven plots and the
collapsed raw Export row. Stored metadata and desktop/backend modes are unchanged.
The XY transformations remove identity labels only after partitioning, using the
cycle number as the real sensor-field name so Grafana 12 does not reattach tags.
Checked official Grafana 12 transformation/XY code with actual @grafana/data
12.0.0 in an ignored one-off harness: single [22], multiple [22,23], and separate
reused-ID frames [22,22,23] retain values and numeric legends. Grafana's all-identical
name edge case remains documented in cloud-pipeline.md. Generated SQL passed
PGlite cases for 105 gapped IDs, the 100 cap, malformed/huge inputs, exclusions and
empty history. Python suite: 53 passed, one WSL extraction check skipped because
Ubuntu was unavailable. Isolated-stack provisioning was prepared successfully;
the PostgreSQL datasource is now discovered in the hidden query variable too.
Installer updates preserve a live relative clock for hidden-time dashboards.
These changes are local; import the JSON into the existing dashboard to apply.
No production API access or database/Node-RED change was performed.

2026-10-20 follow-up: User clarified that latest cycles must combine 55t and
160t with no machine distinction in the UI. Removed the hidden machine variable
and applied one chronological selection/count limit across both machine IDs.
Regenerated the dashboard and updated the isolated integration fixtures to use
both machines. Eight metadata unit tests and the PGlite ingestion suite passed;
105 alternating-machine captures produce exactly 100 total and latest 1 selects
the newest 160t cycle. The actual Grafana 12 transformation/XY harness preserves
separate curves and numeric legends for reused session/cycle IDs across machines.
Isolated-stack configuration preparation and Python compilation passed. No live
container/browser test or production update was performed in this follow-up.

2026-10-20 README cleanup: shortened IoT to deploy/SSH commands, service links,
dashboard import and Influx query/export commands. Replaced the long GUI/export
explanation with three Software bullets. Detailed implementation and recovery
notes remain in the existing guides. Documentation only; no runtime changes.

2026-10-20 first GUI iteration: equal-sized right-side Machine/Material/Mold/Speed
inputs, sidebar toggle, embedded history and per-part editor, background online
history, checkbox selection and independent comparison tabs. Plot construction
was moved into PlotViewMixin; AST comparison confirms only per-view tool ownership
and missing-pressure handling change the moved functions. Added manual speed and
per-channel peaks to native captures, preserving waveform identity/calibration.
Read-only API/migration 003 and installer support are prepared, not deployed.
58 unit tests pass (one platform skip), both offscreen GUI checks pass, PGlite
ingestion/history and queue recovery checks pass. Preview screenshots inspected,
including hidden-panel and comparison views. Package-only deployment succeeds.
Docker engine is unavailable locally; no physical DAQ or production checks run.
The user independently confirmed the previously deployed Grafana works.

2026-10-20 second GUI iteration: replaced the Parameters label with a right-sidebar
icon; merged setup/part forms into one scrollable frame with 116 px fields and one
Apply. Removed Latest/part Send, kept cycle identity in a small context label, and
made Live follow completed parts without discarding dirty edits. Shared Apply
validates both sets of inputs before saving and does not revise unchanged measurements.
History now uses flat Refresh/Plot icon/text actions, balanced data-column widths,
and no idle helper text. Native QPainter icons match the existing toolbar.
Design references: [VS Code sidebar layout controls](https://code.visualstudio.com/docs/configure/custom-layout#_secondary-side-bar)
and [Microsoft command-bar guidance](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/command-bar).
Both offscreen GUI suites pass, including common-Apply validation/immutable capture
checks, short-panel scrolling, acquisition selection and export regression coverage.
Rendered Live/History/Compare views inspected; preview stays simulated/offline.
No server, acquisition driver or database changes made for this iteration.

2026-10-20 History alignment: centered all table text horizontally/vertically.
Rendered History inspected and the existing metadata GUI suite passed. Confirmed
cycleEndedSig → onCycleEnded → capture_finished → refresh_measurements updates
local rows automatically; Refresh invokes the separate background server loader.
The offline preview simulates that action. No server deployment performed.

2026-10-20 History toolbar toggle: button stays checked only on History; a second
click returns to Live. Direct tab changes and comparison views synchronize its
state. Explicit show_measurements callers still always open History. Existing
history GUI suite passed; offscreen button/tab interactions and selected appearance
verified with simulated cycles.

2026-10-20 third GUI iteration: comparison tabs use the existing fixed top toolbar
and readout; removed duplicate buttons/labels and moved the alignment note into the
GUI log. PlotViewMixin owns tool/readout state independently of widgets. The main
window routes actions to the active view and ignores notifications from inactive
Live/comparison views. Selected-cycle geometry and signals drive calculations;
the eye hides non-selected comparison cycles. Cycle selector is 170 px with short
labels/full-identity tooltips; sidebar inputs are 58 px in a 202 px panel.
Metadata GUI regression passed. Expanded history GUI regression passed: toolbar
position/routing, recorded-geometry changes, cursor restoration during acquisition,
Live events while comparing, Home/eye behavior, and separate comparison states.
Rendered Live/comparison layouts inspected. No server changes.

2026-10-20 bounded history loading: desktop no longer follows every cursor
automatically. Load server requests the latest 50 summaries; Load more requests
one subsequent page. Successful merge commits the cursor; failure/cancellation
retains it. Controls disable while busy and Load more disables after the last page.
Local/new rows and unsent edits survive reload; full curves still load only on
Plot and reuse the cache. Persisted cancellation state fixes the completion message
after QThread clears its interruption flag. Added --history-demo with 105 simulated
server records using the real desktop request/merge flow, without network access.
History GUI, focused paging/retry/cancel/cache regression, and PGlite API tests pass.
Rendered the 50/100/105-row states. Existing server API already pages at 50; no new
backend change was needed. Migration 003/history endpoints still require deployment.

2026-10-20 history page size reduced to 10 at the user's request: server query,
desktop validation/tooltips, simulated preview and docs updated together.
Paging GUI regression passes for 10/20/25 summaries; API pagination regression
passes for 10+3 records across machines. No server deployment performed.

2026-10-26 supervised-test preparation: fixed this app's analog input ranges to
±10 V in the dialog, startup defaults and applied configuration. The shared
driver remains unchanged. Corrected the sampling-divisor label/log wording while
preserving values, legacy config keys and hardware commands. Added a process-local
diagnostic launcher that counts acquisition serial bytes/scans, distinguishes
the first buffered batch, records host read intervals and writes periodic/final
JSON counters. It preserves driver return values and does not fix scan loss.
Tracked MACHINE_TEST.md covers manual saves, independent copies, server comparison
and separate desktop-history rollout. Machine mold position wiring is an accepted
limitation with repair deferred; restore/alerting work can follow a supervised
trial. Updated README, CLAUDE, TODO, server guide and affected local notes.

Validation: all 65 Python unit tests passed. New tests use the installed driver
with synthetic serial bytes, without opening a device, and verify dropped-scan
accounting, exceptions, short/unsupported reads, session separation, wrapper
restoration and config normalization. Existing metadata GUI regression passed.
Offscreen config check verified read-only fields resist typing, selected-channel
changes and stale ranges normalize correctly, snapshots retain ±10 V, and srate/
decimation remain 6000/100. Configuration screenshot inspected with an explicitly
loaded font. Full launcher smoke check used the real DaqThread processing method
with synthetic bytes and verified its final JSON report. No hardware run, live
server contact, shared-driver edit or deployment was performed.


## 2026-10-27 implementation

Implemented the agreed TODO scope, retaining original capture JSON and only the
latest review correction. Verified offline/disabled sending, journal restoration,
conflict preservation, two-PC identity refresh, flagged exports, Melt and independent
Part Save in offscreen tests. PGlite checks cover migration 004 upgrade/rerun, role
permissions, stale/conflicting messages, readback and exclusion/restore. Existing
acquisition tests remain synthetic; no DAQ/server contact or live deployment.
The updated installer includes 004, API/flow/dashboard changes and isolated checks.
The existing .env was relocated to LocalAppData with unchanged contents.
