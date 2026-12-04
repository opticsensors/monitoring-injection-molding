# Operations and maintenance guide

## October 27 rollout

Use scripts/deploy.ps1 for migrations through 004, updated Node-RED History/review
handling and Grafana exclusion filtering together. The installer fingerprints the
migration runner, applies missing versions, verifies schema 004, and runs the actual
runner twice against its isolated test container. New local tests pass; production
and full Docker verification remain separate. No live deployment was performed.
The shared .env defaults to %LOCALAPPDATA%/InjectionMonitoring/.env for this synced
checkout; its existing contents were moved there unchanged. Add HISTORY_URL and the
installer-generated HISTORY_TOKEN once. MONITORING_ENV_FILE overrides both services.
History replaces File/Import for server reconciliation. Exclude/Restore is reversible;
Save retains flagged samples. Pending edits survive restart in data/pending_edits.json,
but normal offline waveform preservation still requires Save and an independent copy.

## Desktop GUI update (2026-10-20)

The user confirms simplified Grafana works. Try the first new desktop layout
with `py -3.11 scripts/preview_gui.py` (simulated data, no DAQ/network calls).
GUI and local database/API checks pass. Only online desktop history needs the
new server deployment (migration 003, reader API, access key); use the existing
PowerShell installer and the short Desktop history section in iot/SERVER_SETUP.md.
The new isolated Docker integration cannot run locally without its Docker engine.
No production commands were run during GUI development.

## Recovery update (2026-10-19)

The rewritten tracked iot/SERVER_SETUP.md supersedes older deployment instructions: migration helper, persistent server queue installation, 002 schema, coordinated legacy cutover, repeatable backfill, isolated Compose stack, backup/health and recovery commands. User-run deployment completed all stages on 2026-10-19, including production verification and scheduled maintenance. The 2026-10-20 dashboard simplification is local and awaits import; browser/hardware and backup-restore checks remain open.

The update above supersedes conflicting historical details below.

Repository metadata implementation followed this inventory on 2026-10-14.
See [iot/SERVER_SETUP.md](../iot/SERVER_SETUP.md) for the tracked deployment
guide and [TODO.md](../TODO.md) for implemented versus outstanding checks.
The inventory below is historical; the 2026-10-19 rollout evidence supersedes it.

Read [review-findings.md](review-findings.md) before treating old comments or
TODO entries as specifications. Commands below are for PowerShell at repo root
unless indicated. They are recipes, not evidence that hardware/server checks
have been performed.

## Server inventory supplied on 2026-10-14

**Evidence:** the user ran read-only commands on the server and pasted their
output in chat. The assistant did not connect to the server, install packages,
change databases, deploy flows, or verify hardware. This is a dated inventory,
not a continuous health check. The database sample audit is recorded separately
in [the 2026-10-13 assessment](database-assessment-2026-10-13.md).

### Host and capacity

| Item | Observed / source |
| --- | --- |
| Hostname | `EUREPAISIKEI`, from the user's shell prompt |
| SSH account | `eduard.almar@local.eurecat.org` |
| Server address | `172.20.48.28`, from the existing README connection instructions |
| OS | Ubuntu 22.04.5 LTS; the first pasted OS output was truncated |
| Architecture / kernel | x86_64 / `5.15.0-177-generic`, from PostgreSQL and Node-RED version output |
| Docker Compose | `v5.1.3`; Docker Engine version was not supplied |
| RAM | 3.8 GiB total, 845 MiB used, 436 MiB free, 2.5 GiB buff/cache, 2.7 GiB available |
| Swap | 4.0 GiB total, 126 MiB used, 3.9 GiB free |
| Root filesystem | `/dev/sda2`, mounted at `/`: 43G total, 14G used, 28G available, 34% used (units as printed by `df -h`) |

Capacity figures are one observation, not a sustained-load benchmark or a
prediction of how much waveform history will fit.

Connect from the workstation using the existing account (the username itself
contains an `@`):

```powershell
ssh -l 'eduard.almar@local.eurecat.org' 172.20.48.28
```

### Containers and published TCP ports

All seven listed containers reported **Up 5 months** in `docker ps -a`.
Published ports below were bound on all IPv4 and IPv6 interfaces according to
that output. Image strings are the reported names/tags, not immutable digests.

| Container | Reported image | Host -> container ports | Reported health |
| --- | --- | --- | --- |
| `grafana` | `grafana/grafana` | `3000 -> 3000` | healthy |
| `nodered` | `iotstack-nodered` | `1880 -> 1880` | healthy |
| `portainer-ce` | `portainer/portainer-ce` | `8000 -> 8000`, `9000 -> 9000`, `9443 -> 9443` | no health result shown |
| `postgres` | `postgres` | `5432 -> 5432` | no health result shown; SQL query succeeded |
| `influxdb` | `influxdb:1.8` | `8086 -> 8086` | healthy |
| `mosquitto` | `iotstack-mosquitto` | `1883 -> 1883` | healthy |
| `influxdb2` | `influxdb:latest` | `8087 -> 8086` | healthy |

The application flow export targets **`influxdb:8086`, database `sensor_data`**.
Do not switch to the separately listed `influxdb2` container when adding cycle
metadata. Its running version and role were not checked; its container name and
the `latest` image tag do not establish its actual server version. Live Grafana,
Mosquitto and Portainer versions were not supplied either.

### Network and persistent mounts

`docker inspect` confirmed that **`postgres`, `nodered`, `grafana`, and
`influxdb` share `iotstack_default`**. Networks for the other three containers
were not included in this inspection. The planned internal PostgreSQL endpoint
is `postgres:5432`; a Node-RED/Grafana database connection was not exercised.

All mounts below are **bind mounts**. Host paths are relative to the observed
IOTstack root:
`/home/eduard.almar@local.eurecat.org/IOTstack`.

| Container | Host path below IOTstack root | Container destination |
| --- | --- | --- |
| `postgres` | `volumes/postgres/data` | `/var/lib/postgresql/data` |
| `postgres` | `volumes/postgres/db_backup` | `/backup` |
| `nodered` | `volumes/nodered/data` | `/data` |
| `nodered` | `volumes/nodered/ssh` | `/root/.ssh` |
| `grafana` | `volumes/grafana/data` | `/var/lib/grafana` |
| `grafana` | `volumes/grafana/log` | `/var/log/grafana` |
| `influxdb` | `volumes/influxdb/data` | `/var/lib/influxdb` |
| `influxdb` | `backups/influxdb/db` | `/var/lib/influxdb/backup` |

These establish persistent storage locations. Backup mounts do not establish
that a backup schedule exists, that backups are current, or that restore has
been tested. No SSH keys, credentials, `.env` contents, or full container
environment dumps were requested or copied into these notes.

### PostgreSQL

- Server query returned **PostgreSQL 17.5**, Debian build
  `17.5-1.pgdg120+1`, x86_64, 64-bit.
- `SHOW data_directory` returned `/var/lib/postgresql/data`, matching the
  explicit data bind mount above.
- Existing databases: **`postdb`, `postgres`, `template0`, `template1`**, all
  owned by **`postuser`**. All reported UTF8, libc locale provider, and
  `en_US.utf8` collation/ctype. Tables and application use of `postdb` were not
  inspected; do not assume it is empty or disposable.
- The host has no `psql` on PATH and no `postgresql*` systemd unit files. This
  does **not** mean PostgreSQL is absent: it is running in Docker and its
  in-container client successfully queried the server.
- Plan: reuse this instance with a dedicated application database and scoped
  application/Grafana access. Those database/role/schema changes have **not**
  been created or deployed. No second PostgreSQL installation is needed for
  this proposed architecture.

The successful read-only inspection used the container's configured username
and database without displaying passwords (run in the server's Linux shell):

```bash
docker exec postgres sh -c 'psql -X -w -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-${POSTGRES_USER:-postgres}}" -P pager=off -c "SELECT version()" -c "\l" -c "SHOW data_directory"'
```

### Node-RED and Influx retention

- **Node-RED v4.0.9**, **Node.js v20.19.0**, custom image
  `iotstack-nodered`; `/data` is persisted as shown above.
- `npm --prefix /data ls --depth=0` reported
  `node-red-project@0.0.1 /data` with **`(empty)`** dependencies. This is only
  the `/data` project's top-level dependency list. It does not inventory
  globally installed modules or modules bundled elsewhere in the custom image,
  and does not prove that InfluxDB/PostgreSQL connector nodes are absent.
  Connector availability/version still needs checking before deployment.
- `SHOW RETENTION POLICIES ON "sensor_data"` in `influxdb` returned the default
  **`autogen`** policy: **duration `0s` (unlimited)**, shard group duration
  **`168h0m0s`**, **replicaN `1`**. This confirms no automatic time-based expiry
  under that policy and agrees with the user's requested indefinite server
  retention. It does not verify backup/restore or available future disk capacity.
- The earlier diagnostic identified this Influx server as **1.8.10**; the new
  command batch reconfirmed its policy, not its exact server version.

### Current planning decisions and verification boundary

The user clarified the following during this investigation. These override
conflicting proposals in the older assessment and TODO; they are requirements,
not claims of implemented functionality:

- Keep InfluxDB for waveforms; use PostgreSQL for the cycle metadata catalog.
  Preserve machine/session/cycle identity; map logical `cycle_id` to the existing
  numeric Influx `cycle_num` field. No waveform migration or field rename now.
- GUI inputs: machine ID, material, manually entered mold-temperature setpoint
  in degrees C, and one limit-pressure setting in bar. Pressure settings should
  be easy to extend later. One part per cycle, with manual weight in g and
  spiral length in mm. Missing historical descriptive metadata stays null;
  preserve existing machine/session/cycle identifiers from Influx.
- **Leave current acquisition-rate settings/commands untouched.** Keep all
  selectable trigger modes. One recording PC is used, with no simultaneous
  machine recordings.
- **Preserve current local storage, Save, MQTT toggle/manual Send and failed-
  upload retry behavior.** The proposed automatic recovery journal, new
  database-acknowledgement delivery workflow and local retention redesign are
  deferred. This decision does not turn the existing broker ACK into proof of
  database storage; see [cloud-pipeline.md](cloud-pipeline.md).
- Keep uploaded server data indefinitely. August 4, 2026 is the only test run
  so far; August-only history is expected, not evidence of missing newer data.
- Server is available through commands run by the user; **no DAQ is available
  for hardware verification now**. Implementation was still awaiting the end
  of planning when this inventory was recorded.

Not yet verified: Node-RED connector modules outside `/data`, live flow and
Grafana datasource parity with repo exports, database role privileges and
existing `postdb` contents, cross-container database authentication, Compose
file definitions, backup jobs/restore, or hardware behavior. No deployment,
database migration, image upgrade, or end-to-end ingestion test was performed
as part of recording this inventory.

## Python environment and launching

```powershell
py -0p
py -3.11 -m pip install -r requirements.txt
py -3.11 -m pip install -e ../daq_connectivity
py -3.11 main.py
```

Install commands change the chosen Python environment; they were not needed or
run for this review. Python 3.11 is the project's documented working choice;
requirements are unpinned, with no lockfile or packaging/test configuration in
this application repo. Driver metadata advertises Python >=3.7, but that does
not establish the application's minimum tested version.

On this workstation the default `py` interpreter was 3.12, with 3.11 available.
Python 3.11's installed versions at review: PyQt5 5.15.11, pyqtgraph 0.13.7,
numpy 1.26.4, paho-mqtt 2.1.0, python-dotenv 1.2.2, pyserial 3.5, pandas 2.3.2,
matplotlib 3.10.6, editable daq_connectivity 0.0.1. These are observed versions,
not a dependency lock or upgrade recommendation.

`run.bat` hardcodes another lab user's Python path. Use the explicit `py -3.11`
command here unless that launcher has been adapted. Root modules import each
other flatly; run from root or otherwise preserve the root on sys.path.

For offline Qt experiments, in a dedicated shell/process:

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONIOENCODING = 'utf-8'
```

An offscreen MainWindow constructor is hardware-free, but calling Find/Start
or accepting config with MQTT enabled is not. Use one MainWindow per process:
CLAUDE records prior multiple-window segfaults, and ToolViewBox also shares
class-level callbacks. Do not call the production close event in an embedded
test: it asks for confirmation and expects module-global `app`.

## Diagnostic scripts

| Script | How to use / important limitation |
| --- | --- |
| `py -3.11 scripts/test_hardware.py` | DAQ required, indefinite until Ctrl+C. Fixed CH0–CH7 + digital, srate=6000, dec=100, ±10 V. Prints every 0.25 s. It is a bench tool, **not a pytest test**. Brief pulses can occur between printed lines. |
| `py -3.11 scripts/validate_acquisition.py` | Launches the normal GUI with process-local accounting of acquisition serial reads. Writes periodic/final JSON counters under data/diagnostics; normal Save still required. Excludes configuration and pre-start reads, includes inter-cycle waiting, separates the initial buffered batch. No driver file or acquisition-setting change. Follow ../MACHINE_TEST.md. |
| `py -3.11 scripts/debug_trigger.py` | DAQ required, current JSON defaults, 0.5 s readout, per-bit rising/falling counts and widths, min/max analog values, Ctrl+C summary. Inspect configured active bit and polarity. Tracks every driver-returned scan, not every physical scan when driver drops backlog. No-scan summary can fail formatting None analog bounds. |
| `py -3.11 scripts/daq_diagnose.py` | DAQ required; prompts for unplug/replug first. Five variants, each 4 s plus configuration/retries (~40 s advertised). Compares 8 versus 7 channels, no digital, dec=1, repeated baseline. Reads raw serial packets directly after config, bypassing `collect_data`. |
| `py -3.11 scripts/plot_csv_raw.py` | Offline interactive plot, **no CLI argument parser**. A blank `csv_file` opens a file picker; select the waveform CSV, not `.cycles.csv`. Defaults to all session cycles; edit field/cycle/time options in the script. |
| `py -3.11 scripts/generate_grafana_dashboard.py` | Offline generator that **rewrites tracked dashboard JSON**. Requires existing dashboard template and config. Import result into Grafana separately. |
| `python3 scripts/diagnose_influxdb.py` | Informal diagnostic for context gathering. Run on InfluxDB 1.x Docker host, no app/DAQ dependencies. Full read-only database scan; saves a ZIP with schema, cycle timing/presence, session/day totals, anomalies and disk/container probes. Defaults `influxdb` / `sensor_data`; use `--help` for options. |

Run hardware diagnostics with the GUI/other serial owners stopped. Do not run
the hardware scripts as generic import-based tests. The CSV plotting script
also performs CSV I/O and opens matplotlib at import time (no main guard).
Selected cycles are grouped into separate curves so relative-time resets do
not connect one cycle to the next. Columns are selected by name; old waveform
CSVs and the paired-export waveform layout are both supported.

Raw-stream heuristics are clues: `looks_digital` tests low byte zero and word
>=0x1000. Real analog values can match; input patterns with all low bits may
not. Diagnostic claims such as "software cannot fake edges" require a correctly
aligned stream first. Timing is host-observed, not hardware-certified pulse width.

## Logs and retained state

`setup_logging()` creates `data/logs/monitoring.log`, rotates at 2 MiB with five
backups, adds console output, sets root level INFO, and installs sys.excepthook.
It uses an internal `_configured` attribute to avoid duplicate setup calls.
Importing the module alone does not initialize logging. Importing config prints
its path/default status directly, outside logging.

Useful log milestones: configuration values, DAQ connection, cycle start/end/
discard, session sample totals, CSV save, queued/uploaded records, spill/drain,
reconnect, and uncaught exceptions. GraphThread heartbeat is every **900 s**,
so silence over a shorter wait need not mean it stopped. Debug sample-progress
messages are normally hidden at INFO.

`data/cycle_id.txt` is persistent counter state, not measurement storage.
`data/pending` holds failed upload batches. Inspect these separately from saved
CSV paths. Do not delete pending files or reset the counter as a routine cleanup:
that changes recoverability/identity. There is no automatic persistence of all
measurements when cloud is disabled.

## Symptom-to-code map

| Symptom | First useful checks / source |
| --- | --- |
| Find Device unavailable | Accept Configuration first; `cnfg_Sig_Received` enables it. |
| Device connection never finishes | Driver discovery polls indefinitely; check installed driver path, USB/COM ownership and HWID selection. |
| Next gives Access Denied | `rearmDaq` should reuse open handle; verify sibling driver `discovery()` reuse rather than reintroducing immediate close/open. |
| 28416/0x6F00 in an analog trace | Check scan slot/packet size/alignment in external driver; use diagnostics before changing calibration. |
| Trigger never starts | `trigger_mode`, `digital_map`, bit `8+n`, physical relay contact, initial-active guard, chosen polarity; use debug_trigger. |
| Cycles inverted | Compare Machine signal versus Machine mold position and hardware amp gating; software inversion is only in `read_trigger_high`. |
| Start of next cycle delayed | Gap since last inactive edge, skipped start sample, driver read rate, and queue backlog; inspect `GraphThread.run`. |
| Long captures lag | Open TODO concern: whole-cycle display, all ghosts, full arrays, per-sample notifications and Y-range signals. Measure rather than assuming refresh setting alone fixes it. |
| Stop produced CSV rows but no final cloud cycle | Partial active cycle is not finalized; inspect end signal versus `graphEndSig`. |
| Session never times out over many cycles | Limit is tested against current cycle-relative X, not total session wall clock. |
| Tiny machine plot / collapsed axes after Next | `_relayout_canvas` followed by `_resync_side_axes`, especially with Machine tab active. |
| Curves disappear after rebuilding | Dead item at `plotDataItem_lst[i][0]` or stale ViewBoxes; check reset teardown. |
| Wrong units after range/channel edits | `raw_to_volts` hardcoded 10 V, Kistler sensitivity order, aligned arrays, machine resolutions, dashboard regeneration. |
| Cursor result missing | Cursors checked, both lines, Mold tab, >=2 plotted pressure channels, later cursor within emitted live data. |
| Cursor result does not match last ghost tail | Last graph frame may lag end; interpolation uses `_last_plot_*`, ghost uses completed cycle. |
| Eye does not reduce memory use | It only changes visibility; ghost data remains allocated. |
| Settings revert after reopening dialog | Fresh dialog reads import-time defaults; no runtime-to-dialog load or file persistence. |
| CSV script ignores supplied command-line filename | It has no argument parser; select a waveform CSV in its dialog or edit `csv_file`. |
| Cloud self-test green but no charts | Status-topic ACK only; inspect publisher/spool, sensor subscription, flow, Influx fields and dashboard query separately. |
| Old pending machine data on new topic | Shared spool replay uses current publisher topic; inspect record machine_id versus topic. |
| Fields changed locally but Grafana stale | Runtime dialog does not write config; update intended JSON, regenerate dashboard, import it. |

## Scope future checks to the change

No dedicated automated test suite or CI config is tracked.
Do not use broad `test_*.py` discovery: `test_hardware.py` is a bench tool.
The original documentation checks are in [review-log.md](review-log.md).
For future code changes, useful targeted checks are:

- **Schema/conversion:** synthetic known counts; s0/s1 ordering; hide a channel
  and verify its export remains; round-trip a temporary CSV and in-memory MQTT
  batch; compare channel names and expected rounding.
- **Cycle lifecycle:** inactive start, initial active, boundary samples,
  exactly-at-minimum duration, short rejection/ID reuse, gap equality, Stop
  mid-cycle, two sessions, inverted mode, and time limit semantics.
- **Qt plots:** one offscreen window per process; shared/separate and empty
  selections; Next while Machine tab active; side-axis geometry; cursor hide/
  restore and ΔP refresh. GUI behavior still needs visual/manual observation.
- **Cloud transform:** run JS function on synthetic objects; validate two
  copies match; missing/invalid fields; legacy time fallback; no cycle_id tag.
- **Dashboard:** redirect generator `DASHBOARD_FILE` to a temporary copy and
  compare parsed JSON when checking consistency without modifying tracked data.
- **Hardware/network:** separate explicitly scoped bench/deployment checks.
  Avoid production machine test records. A throwaway topic still matches
  `+/sensors`, so it may reach the shared production database; mock publisher
  or use isolated infrastructure for offline tests.

When a source contract changes, update the relevant local note and refresh
fingerprints after review. Preserve these notes' distinction between evidence,
inference and inherited hardware context.

## Automated deployment entry point (2026-10-19)

The first user-run upload failed during extraction, before the installer ran.
Windows tar stored OneDrive directories with mode 0555 and SCHILY.fflags=rdonly;
the existing server upload tree then rejected writes. The PowerShell wrapper
now creates USTAR archives and extracts each upload into a new directory under
~/injection-monitoring-releases, delays directory permission restoration, and
grants owner write/search access in that new tree only. UploadOnly prints its
exact launch command. Bootstrap code is base64 transported to preserve shell
quoting, and the installer restores stdin from /dev/tty for login prompts.
Local Ubuntu regression checks cover real archive extraction, repeated uploads,
unchanged old directories, corrupt-archive failure and interactive input. No
production installer has yet run successfully based on the supplied evidence.

The second user-run upload extracted successfully and reached the read-only
preflight. It failed because Installer.influx_count treated the Influx 1.8 CLI
JSON object as a bare results list. Both that method and tests/check_stack.py
now use diagnose_influxdb.response_rows, with explicit malformed-envelope and
error handling. Regression checks cover count preservation/changes, empty
measurements, top-level/statement errors, chunk rows and preflight failure
gating. The diagnostic parser is included in the isolated validation hash.
This attempt did not reach backups, container tests or production mutations.

The third attempt (release.ANojD8zG) passed isolated Docker integration, completed
backups in ~/.local/state/injection-monitoring/backups/20261019T132548Z-5a2b4a,
applied PostgreSQL setup and cataloged 29 legacy cycles. Stage 5 stopped on
ConnectionResetError(104). API.request did not normalize that exception, so it
could escape the Node-RED restart wait. The exact failing request was not logged.
Fixed API transport error handling and bounded read-only retries for startup,
flow/module reads and post-deploy verification; POST requests remain single-attempt.
Tests exercise the actual localhost HTTP client with dropped connections at
each read and verify a single flow POST, saved credentials and pending restart
recovery. Persistent failures retain the pending marker. No direct production
access was performed by the assistant; the latest evidence is user-provided.

Subsequent successful SSH sessions (release.zy8jWGBO and release.oRZNu5Mm) deployed
Node-RED and Grafana, then failed at the stage-7 Node-RED/PostgreSQL probe. Latest
backup: 20261019T134326Z-95792d. Repeated backfill matched all 29 existing cycles.
Both Grafana datasource health checks returned OK before the Docker probe failed.
The installed connector package 0.16.2 has no main/index.js. The probe used bare
require.resolve(connector), which was locally reproduced as MODULE_NOT_FOUND;
it now resolves connector/package.json and loads pg relative to that manifest.
Probe errors report only fixed phase labels and safe codes, never passwords.
The same probe is now included in isolated integration and its validation hash.
Several separate SCP attempts failed SSH authentication before running anything;
these do not roll back earlier server changes. Do not infer SSH timeout settings
or a PostgreSQL network failure from the generic PowerShell error wrapper.

Latest user run (release.19uv2uVm, backup 20261019T135227Z-bf5b2a) passed isolated
integration including the corrected PostgreSQL probe, then stopped at stage 6:
HTTP 409 updating cycle-metadata. Grafana 12's list DTO omits version, while the
installer defaulted it to 1. configure_postgres_datasource now fetches the UID
detail immediately before PUT, checks ownership/readOnly/version, and preserves
optimistic concurrency. Real conflicts stop without forced writes. API errors
now distinguish conflicts from authentication failures. The shared helper is
also exercised by three repeated updates in isolated integration; its source is
included in the validation hash. Locally, a temporary Grafana 12.0.0 instance
reproduced stale-version HTTP 409 and accepted corrected versions 1 through 5.
That temporary process and all its data were removed; production was not touched
by the assistant. Final production verification and maintenance remain pending.

Following that fix, release.f2L1IEe5 and release.Z4E4rYLl both stopped in the
isolated integration step before touching production. The user supplied the log:
schema, MQTT and real Node-RED/PG probe passed, then test Grafana's host port
13000 timed out. Found an internal-only Docker network with a published port,
matching Moby discussion #53256 and the engine's internal-network handling.
Test Grafana now joins a second project-owned bridge for host publishing; other
test services stay internal. The old log lacked Grafana startup output, so this
fix needs confirmation on the server. Status and service logs are now collected
before test teardown, and diagnostics/cleanup cannot mask the original failure.
Compose config and 54 unit tests pass; the local Docker engine is unavailable.
The user explicitly confirmed no recording is happening. Removed the repetitive
pause/retry text from installer failures and exposed the underlying validation
exception directly, retaining the full log and failure gate. The full test stack
is a deployment design choice, not an application runtime dependency.

Latest user evidence, 2026-10-19: release.oqzIvlaQ printed "Deployment complete"
after all eight stages. Corrected isolated integration passed on the Linux host.
Backup 20261019T142821Z-bc4f36 completed; all 29 historical cycles matched. Node-RED
and Grafana applied, database access and queue/metadata health passed, waveform
counts were unchanged, and daily 02:00 backups plus five-minute health logs were
scheduled. No additional deployment run is needed. Browser checks, one real new
cycle and backup restore verification remain open. This records user-supplied
output; the assistant has not accessed production directly.

Prefer scripts/deploy.ps1 from Windows or bash iot/deploy.sh on the existing server. The short tracked guide is iot/SERVER_SETUP.md; manual procedures moved to iot/maintenance/MANUAL_SETUP.md. The installer stores private passwords/backups under ~/.local/state/injection-monitoring, preserves other Node-RED tabs and existing MQTT broker identity, and refuses ambiguous mappings rather than replacing the whole deployment. It briefly stops Grafana for a consistent SQLite backup and restarts Node-RED only for runtime setup changes. Repeated application reuses passwords and safely reconciles catalog entries.
