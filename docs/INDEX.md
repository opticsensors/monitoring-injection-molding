# Engineering reference

**2026-12-04 review (commits since 2026-10-28):**

- **Futaba temperature filter** (`36f0f25`). New captures freeze
  `config_snapshot.futaba_range_c = [60, 430]`. Node-RED omits each `CH<n>_T_futaba`
  value outside that range from the Influx write. Peaks use only valid readings,
  or are null when none are valid. Local CSV, MQTT samples and other sensors are
  unchanged. **Server deployment is pending** per TODO.md. See
  [data-contracts.md](data-contracts.md#futaba-temperature-filter-2026-11-11) and
  [cloud-pipeline.md](cloud-pipeline.md#futaba-temperature-filter-2026-11-11).
- **README simplified** (`c4606ed`). README edits now need an explicit request;
  see CLAUDE.md.
- **New `prototypes/presion_engel/`** (`723d4b5`). This is a temporary,
  standalone bench tool for the Engel pressure → DAQ diagnosis. The app never
  imports it.
- **New `inspection_cell/` subproject** (`c9dffbc`, `fbadd4c`, `05e1bb0`). It is
  a planned spiral inspection cell with only research and design so far, and no
  runtime. It has its own README/AGENTS and docs. These notes do not cover it.
- **`docs/` is now versioned**, and `docs/datasheets/` holds the vendor PDFs.

**2026-10-28:** The approved Full inspector is now the production layout.
`desktop_widgets.py` and `desktop_controller.py` are shared with the isolated
preview. Part measurements autosave; Next prepares inputs, Start begins recording.
Server migration 005 adds corrected machine metadata; deployment remains pending.

**2026-10-27:** Melt, batch corrections, reversible exclusion, durable pending
metadata edits, session-locked settings and separate Part Save are implemented.
The shared .env moved outside this OneDrive checkout. Deployment through migration
004 is still pending; see TODO.md and the current sections of the topic notes.

Initially reviewed on **2026-10-13**. Cycle-metadata implementation reviewed
on **2026-10-14**; current working-tree files are fingerprinted in
[source_snapshot.json](source_snapshot.json). These are working notes for
future assistants and maintainers, not a new application component.

**Server evidence added 2026-10-14:** the user supplied host/container, SQL,
network, mount, Node-RED and retention command output. See the
[server inventory and current planning decisions](operations-and-maintenance.md#server-inventory-supplied-on-2026-10-14).
The subsequent repository implementation is summarized in [TODO.md](../TODO.md)
and [iot/SERVER_SETUP.md](../iot/SERVER_SETUP.md). User output on 2026-10-19 confirms
release.oqzIvlaQ completed all installer stages: isolated tests, backups, PostgreSQL
setup, 29 matching historical cycles, Node-RED/Grafana deployment, production
verification and scheduled maintenance. See TODO.md for remaining browser,
hardware and backup-restore checks.

**2026-10-20:** the user confirms the simple Grafana viewer works: one latest-
cycle count control combining 55t and 160t (100 total), numeric legends, no metadata filters/table or continuous
captures. The desktop GUI adds a compact scrollable parameter/part sidebar with one Apply,
embedded history, shared plot components, independent comparison tabs and an offline
demo. Read-only online history needs migration 003 and the new Node-RED endpoints;
these have not been deployed. See TODO.md and iot/SERVER_SETUP.md.

**2026-12-04: this directory is versioned.** It used to be Git-ignored and
local-only. The user decided that whoever clones the repo needs this context.
Every file here is now committed with the code, including the three generated
indexes. Vendor datasheets and manuals are in [datasheets/](datasheets/README.md).
Keep credentials and `.env` contents out of these notes.

**2026-10-26 readiness decisions:** use the tracked [machine-test guide](../MACHINE_TEST.md).
Machine mold position amplifier wiring is an accepted limitation with repair
deferred; other working triggers support the next supervised test. The app now
enforces ±10 V, and the sampling label identifies the unchanged srate divisor.
`scripts/validate_acquisition.py` launches the real GUI with process-local serial
scan accounting. No shared driver or server was changed. Backup restoration and
external alerts remain follow-ups, with manual exports/independent copies used
for the supervised trial.

## Start a future task here

1. Run `git status --short` and `py -3.11 docs/reference_index.py --check` from
   the repository root. The latter is read-only and reports files added,
   removed, or changed since the notes' source snapshot.
2. Read the relevant topic below and [review findings](review-findings.md).
   Search `symbols.tsv` to jump to the actual implementation when editing.
3. Treat executable code as authoritative when it differs from a comment or
   note. Review only the changed/affected paths rather than rereading everything.
4. After reviewing changes, update the affected prose, then run
   `py -3.11 docs/reference_index.py --refresh`. Refresh updates the mechanical
   indexes and fingerprints; it does **not** review code or update this prose.

Search it like any other tracked directory:

```powershell
rg -n 'debounce|unfinished|spool|counter' docs
rg -n 'GraphThread.run|save_Session|_pressure_drop_at' docs/symbols.tsv
py -3.11 docs/reference_index.py --check
```

No vector database, embeddings, binary index, external service, or additional
dependency is needed.

## Reading map

| Need | Read |
| --- | --- |
| Current metadata feature, deployment, local checks | [Server guide](../iot/SERVER_SETUP.md), [status](../TODO.md) |
| First orientation, module responsibilities, threads, signals | [architecture.md](architecture.md) |
| Start / Stop / Next, cycle state machine, timing, buffers | [acquisition-and-sessions.md](acquisition-and-sessions.md) |
| Channels, defaults, calibration, trigger wiring and polarity | [configuration-and-hardware.md](configuration-and-hardware.md) |
| Kistler 5159A Range I (20000 pC, current) vs Range II (5000 pC): effect, pins 22/23, Qmax | [configuration-and-hardware.md](configuration-and-hardware.md#kistler-charge-amplifier-range-range-i-current-vs-range-ii-documented-option) |
| Vendor datasheets/manuals (DI-4108, Futaba EPT-001/EPSS-ZL, Kistler 6182D/5159A, M12 proxy trigger) and their relevant pages | [datasheets/README.md](datasheets/README.md) |
| CSV/MQTT/Influx fields, identity and timestamps | [data-contracts.md](data-contracts.md) |
| Plot layouts, cursors, viscosity, ghost curves, Qt layout fixes | [plotting-and-rheology.md](plotting-and-rheology.md) |
| Publisher, offline spool, Node-RED, dashboard generation | [cloud-pipeline.md](cloud-pipeline.md) |
| Setup, scripts, logs, symptom-to-code lookup, future checks | [operations-and-maintenance.md](operations-and-maintenance.md) |
| Confirmed server versions, services, ports, mounts, shared network and planning constraints | [Server inventory supplied 2026-10-14](operations-and-maintenance.md#server-inventory-supplied-on-2026-10-14) |
| Current server data: collect a diagnostic before architecture changes | [Standalone diagnostic script](../scripts/diagnose_influxdb.py) (`--help`) |
| Supplied database evidence and historical proposals (see superseding notice) | [2026-10-13 database assessment](database-assessment-2026-10-13.md) |
| Planned spiral inspection cell (research/design only, separate scope) | [inspection_cell/README.md](../inspection_cell/README.md) |
| Temporary Engel pressure → DAQ bench tool (standalone, deletable) | [prototypes/presion_engel/README.md](../prototypes/presion_engel/README.md) |
| Confirmed limitations, stale comments, concerns to investigate | [review-findings.md](review-findings.md) |
| Scope and results of this review | [review-log.md](review-log.md) |
| File inventory with sizes, line counts and exact source hashes | [source_snapshot.json](source_snapshot.json) |
| Every Python class/function/method with line span and docstring summary | [symbols.tsv](symbols.tsv) |
| Python import edges and source locations | [imports.tsv](imports.tsv) |

## Essential facts to keep in context

- This is a flat Python/PyQt5 desktop application. `main.py` is both entry point
  and controller; `MainWindow.py` is the separate UI construction module.
- Hardware is reached through the **external editable package**
  `../daq_connectivity`. Its installed implementation was also checked where
  it defines this application's serial contract.
- Source order matters: `daq_channels[i]`, `channel_types[i]`, raw sample `i`,
  converted sample `i`, plot item `i`, and export field `i` must agree.
- Trigger is one digital input, D0–D6, represented by bit `8+n` of a scan's
  final digital word. All non-`None` modes use that same mapped input.
- Current JSON defaults: machine `55t`, D4 inductive trigger, minimum cycle
  2 s, inter-cycle gap 0.5 s, seven analog channels at ±10 V.
- Hiding a plot channel does not remove it from acquisition, CSV or MQTT.
- The server already runs PostgreSQL 17.5 alongside InfluxDB, Node-RED and
  Grafana. PostgreSQL has persistent storage; those four containers share
  `iotstack_default`. Metadata ingestion was deployed October 19; only the new
  desktop-history read endpoints remain to deploy.
- Latest user decisions preserve sampling settings, all trigger modes, and
  current local Save/MQTT retry behavior. Earlier rate-conversion and durable
  journal/database-ACK proposals are deferred; see the server inventory.
- `session_id` is created on Start/Next. Stop and Save do not reset it.
  Relative `session_cycle` derives from the persistent `cycle_id` counter.
- The counter is one file per checkout, **not partitioned by machine ID**.
- Triggered mode stores active-cycle samples; continuous mode stores all
  samples. Finishing a cycle and stopping a session are different code paths.
- DAQ configuration is in memory; Run setup preferences are remembered in
  ignored `data/run_setup.json`. Cycle history stays in RAM until explicitly saved. JSON is hand-maintained; Grafana must
  be regenerated and imported when its channel layout changes.
- The initial review changed documentation and ignore/discovery pointers only.
  A subsequent user request added a standalone read-only database diagnostic.
  No application limitations were fixed, hardware run,
  MQTT data published, or server changes deployed.

## Confidence and scope

The initial review read all 16 then-existing repository Python files and the
Node-RED JavaScript in full. The subsequently added diagnostic was reviewed
and exercised separately; see [review-log.md](review-log.md).
All three application/configuration JSON files were parsed; the entire Grafana
document was compared with freshly generated output in a temporary directory.
README, CLAUDE, TODO, requirements, launcher, and ignore rules were reviewed.
Figures were inventoried as assets, not reinterpreted as electrical evidence.
`.env`, personal `.claude` settings, saved measurements, spool batches, and
runtime logs were not copied into these notes. There are no credentials here.

Statements labeled **code-confirmed** are established by source inspection;
**offline checked** adds a local synthetic check; **inferred concern** requires
reproduction; **project hardware note** is inherited from repository context,
not independently measured on the machine.
