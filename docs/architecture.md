# Architecture and code map

## Approved desktop integration (2026-10-28)

Setup channel tables now use compact content widths and exact header/row/frame
heights, without reserved scrollbar space. Numeric machine conversion fields are
centered. The shared layout applies this to both the main app and preview.

The main application now uses the shared Full inspector layout in
`desktop_widgets.py` / `desktop_controller.py`, with Setup/Monitor/History and
closable Plot tabs. Setup embeds the configuration controls; Monitor owns the
acquisition toolbar and 250 px inspector. History cells are editable, with one
load action. Part Weight/Spiral autosave; the File menu offers Save/Send/Close.
Machine corrections use the same revisioned review model as other settings.
Migration 005 and matching Node-RED validation are prepared, not deployed.
This section supersedes the earlier GUI workflow descriptions below.

## Current implementation (2026-10-27)

Session settings (Machine/Material/Mold/Melt/Speed) apply on Start/Next and lock
while recording. Part Weight/Spiral has its own Save. The File menu is removed.
`edit_controller.py` handles atomic pending metadata proposals and MQTT sending;
`connection_settings.py` supplies the shared local .env outside OneDrive.
History supports batch setting correction, Exclude/Restore, Show excluded and
Send edits. Captures stay immutable; UI/export reads effective settings.
Reloading History refreshes already-loaded identities before fetching its newest
10-row page. This includes excluded records so other-PC changes update old rows.
Migration 004 and the matching runtime/dashboard are implemented, not deployed.
The dated sections below describe earlier iterations; this section supersedes
the shared Apply, File menu, and in-memory-only credential descriptions.

## GUI/history update (2026-10-20)

The user confirms the deployed Grafana viewer works. The desktop now nests Live,
History and closable comparison tabs beside a collapsible right sidebar. The current
iteration uses one scrollable frame with 72 px inputs and a shared Apply: future
settings and edited measurements are validated first; captured settings stay frozen.
Live follows the latest completed part unless a measurement edit is unfinished.
History uses Load server/Load more/Plot actions; idle helper text is hidden.
`metadata_widgets.py` provides RunSetup/PartEditor/HistoryPanel;
`history_controller.py` handles selection, merges, a 128 MB RAM waveform cache and
view lifetime. `history_client.py` reads one page of at most 10 summaries per click
on a QThread. Load server starts at latest; Load more uses the returned cursor.
Only a successfully merged page advances pagination. Errors/cancellation preserve
rows and cursor; reload retains already loaded rows/edits. Waveforms load only for
selected cycles and reuse the RAM cache. Database credentials stay server-side;
HTTP requires a separate key.
`plot_view.py` shares plot construction/tools with `cycle_review.py`, which uses
recorded converted fields/units and per-view cursor state. Plot state and readout
values belong to each view; the single top toolbar routes to the active view and
ignores callbacks from inactive plots. The compact comparison selector chooses one
cycle's samples and recorded geometry for calculations; the eye hides other curves.
No live DAQ is created
by a review tab. `scripts/preview_gui.py` uses isolated temporary settings and
simulated cycles, with DAQ/network actions disabled. Its `--history-demo` option
exercises the same loading flow against a simulated 25-cycle server.

This supersedes the single-row setup and separate history-dialog descriptions below.
The main manual Save is unchanged; metadata import/export are under File.
Online history requires migration 003 and the new Node-RED runtime/routes.

## Metadata implementation update (2026-10-14)

The cycle-metadata feature is now implemented in this working tree. Read
[the current user workflow](../README.md#iot),
[implementation status](../TODO.md), and
[the server deployment guide](../iot/SERVER_SETUP.md) before relying on the
original review below. The server inventory remains user-supplied evidence;
no live deployment or DAQ verification has been performed.

Current changes include immutable settings captured at cycle start, UUID session
identity, separate revisioned part measurements, manual CSV plus metadata export,
legacy/new MQTT handling, a PostgreSQL catalog, and metadata-first bounded Influx
queries. Save/Next wait for final data; partial cycles are labeled interrupted;
queue notifications no longer gate processing and session duration uses elapsed
time. Sampling parameters/commands and the external DAQ driver remain unchanged.
The existing failed-publish spool remains broker-acknowledged; there is no new
recording journal, automatic archive or client database-ACK protocol.

The operator settings and selected-part editor share a collapsible right sidebar.
`RunSetup` applies settings on Start/Next and locks them during a recording session;
each detected cycle freezes its own snapshot at the trigger boundary. Part
measurements have a separate Save action. History is an integrated workspace tab,
with independent comparison tabs for selected cycles. The toolbar history icon
switches between Live and History. Connection state transitions and session
messages appear in the bottom message log; there are no separate status-bar
labels. Repeated connection polls do not append duplicate messages.

The original review text below is retained as historical detail where it differs
from this update. Current code and the linked implementation/deployment documents
are authoritative for the changed paths.


Source anchors: [main.py](../main.py), [MainWindow.py](../MainWindow.py),
[sensor_types.py](../sensor_types.py). Use [symbols.tsv](symbols.tsv) for exact
definition locations after checking snapshot freshness.

## End-to-end flow

```text
config/daq_config_defaults.json -> config.CONFIG_DEFAULTS
                                  |              |
                           DaqConfigWindow   MainWindow defaults
                                  | configSignal(dict)
                                  v
                           MainWindow.cnfg_Sig_Received
                                  |
Find Device -> DaqThread -> external Daq_serial -> serial DATAQ DI-4108
                                  |
                 queue: [analog raw counts..., digital word, elapsed seconds]
                                  |
                             GraphThread
                     conversion / trigger / cycle state
                         /                        \
               signals to GUI                full-session arrays
               plots / cycle hooks                |
                    |                        graphEndSig on Stop
             completed cycle data            /              \
                    |                    CSV Save      continuous upload
                    +-- completed-cycle upload / manual Send
                                  |
                           MqttPublisher queue
                         /                    \
                 QoS 1 publish            data/pending/*.json
                         \                    /
                          <machine_id>/sensors
                                  |
                       Node-RED -> InfluxDB -> Grafana
```

## Module responsibilities

| File | Responsibility / useful entry points |
| --- | --- |
| `main.py` | `MainWindow` application controller; `DaqThread` serial reader; `GraphThread` conversion/cycle/storage/plot preparation; `MqttSelfTestThread`; counter persistence; executable entry point. |
| `MainWindow.py` | `Ui_MainWindow.setupUi` builds widgets, toolbar, two plot tabs and messages. `retranslateUi` supplies labels/tooltips. Has an old UI-generator header but no `.ui` source is tracked. |
| `graphswidget.py` | `GraphsWidget` wraps a `pyqtgraph.GraphicsLayoutWidget` in a Qt layout. |
| `config.py` | Loads JSON at import, shallow-merges onto built-ins, exposes `CONFIG_DEFAULTS`. |
| `config_window.py` | Three-tab modal `DaqConfigWindow`; validates and emits config dict, never saves JSON. |
| `sensor_types.py` | Registry of types/categories/units, type orders, trigger normalization, digital bit helper. No Qt or I/O. |
| `rheology.py` | Pure `cross_section_mm2` and `apparent_viscosity`; returns `Rheology(Q, tau, gamma_dot, eta)`. |
| `plot_tools.py` | `ToolViewBox` modal mouse tools and fractional Y mapping; mouse-transparent `PassThroughViewBox` for side axes. |
| `plot_icons.py` | Runtime QPainter icons: Home, Zoom, Pan, Cursors, Eye, Cloud, Save. No image dependency for these buttons. |
| `mqtt_publisher.py` | `.env` reader, topic helpers, connectivity self-test, threaded publisher with disk retry. Imports no Qt/DAQ. |
| `app_logging.py` | Idempotent root logging setup, rotating file and console, uncaught exception hook. |
| `scripts/debug_trigger.py` | Per-input edge/timing diagnostics using current defaults and driver. |
| `scripts/test_hardware.py` | Standalone fixed eight-channel raw readout, D4/D5 highlighted. |
| `scripts/daq_diagnose.py` | Five raw-stream scan-layout variants and edge statistics. |
| `scripts/plot_csv_raw.py` | Editable offline pandas/matplotlib script; despite its name plots already converted CSV values. |
| `scripts/generate_grafana_dashboard.py` | Regenerates panels and default machine from JSON, preserving existing dashboard identity/configuration. |
| `iot/nodered/nodered_function.js` | Converts a batch of app records into Influx batch points, discovers fields dynamically. |
| `iot/nodered_flows.json` | Deployable Node-RED export containing a duplicate of that function plus MQTT/Influx nodes. |
| `iot/grafana_dashboard.json` | Generated static dashboard, seven channel charts and collapsed export row at this snapshot. |
| `config/daq_config_defaults.json` | Hand-maintained operational defaults. |
| `run.bat` | Changes to repo directory, launches Python from a hardcoded LABPCP user's Python311 path, then pauses. |
| `requirements.txt` | Unpinned runtime and offline plotting dependencies; driver installation is a separate command. |
| `README.md` | Hardware/setup photos, conversion overview, short software/IoT summary (simplified 2026-11-12; edit only on explicit request). |
| `CLAUDE.md` | Compact agent context and conventions; points to this versioned reference. |
| `TODO.md` | Task record; holds the pending Futaba-filter deployment checklist (2026-11-11). |
| `figures/` | README diagrams, photographs, demo GIF and `software.png` screenshot; not runtime plot assets. |
| `docs/` | This reference (versioned since 2026-12-04) and `datasheets/` vendor PDFs. |
| `prototypes/presion_engel/` | Temporary standalone Engel pressure → DAQ bench tool; never imported by the app; deletable. |
| `inspection_cell/` | Planned spiral inspection cell: research, hardware and validation docs, simulator; no runtime; outside these notes' scope. |

## Thread and signal ownership

`MainWindow` owns the actual widgets and plot objects. Worker `run()` methods
perform acquisition/processing. Qt signals deliver GUI updates to the GUI
thread. QThread objects themselves are constructed in the GUI thread: their
connected slots are not automatically executed inside their worker `run()`.
Most such slots simply set boolean flags.

| Sender | Signal | Consumer / effect |
| --- | --- | --- |
| Config dialog | `configSignal(dict)` | Apply config, enable Find Device, optionally start cloud self-test. |
| MainWindow | `startSig` | `DaqThread.startSignalRec`: record `perf_counter()` start and enable reads. |
| MainWindow | `stopSig` | Both DAQ and graph workers receive stop flags. |
| MainWindow | `disconnectSig`, `stopThreadSig` | Close device / terminate DAQ loop. |
| DaqThread | `ConnectSig(bool)` | Update device state and buttons. |
| DaqThread | `readQueueSig()` | Set GraphThread's `readQSigRec`; queue contains the actual sample. |
| DaqThread | `readErrorSig()` | Stop, disable export controls, remove device, show error dialog. |
| GraphThread | `graphUpdateSig(list,list)` | `ploter`: X list and per-channel Y lists to curves on both tabs. |
| GraphThread | `updateYAxisSig(list,list)` | Set grouped axes from historical channel extrema. |
| GraphThread | `updateArrowsSig`, `updateXAxisRangeSig` | Trigger-arrow and X-range hooks; current production paths rarely/never use some of these, see findings. |
| GraphThread | `cycleWaitingSig`, `cycleStartedSig` | Readout/messages, lock interaction when active. |
| GraphThread | `cycleEndedSig(id,x,y,start)` | Persist counter, retain cycle, create ghosts, unlock tools, optionally queue upload. Y is transposed to per-channel lists. |
| GraphThread | `cycleDiscardedSig(id,duration)` | Noise message; restore still-plot interactions. |
| GraphThread | `monitTimeEndSig()` | Stop session and display completion message. |
| GraphThread | `graphEndSig(x,y,raw,ids)` | Transfer final full-session row-oriented arrays to GUI; continuous upload happens here. |
| MqttSelfTestThread | `progressSig`, `doneSig` | Broker-check messages; network I/O stays off the GUI thread. |

`GraphThread` calls the window's conversion and trigger helpers directly and
mutates its trigger transition lists; it is not a completely isolated model.
`MqttPublisher` uses standard Python threads (worker plus paho network loop),
not QThread. Plot updates are refresh-limited, but Y-axis signals on new extrema
and per-sample queue notifications are separate paths.

## Import and path conventions

Root modules use **flat imports**. Keep them together on `sys.path`; do not move
only a subset into a package. Scripts that import root app modules insert their
resolved repository root explicitly. `main.py` imports `daq_connectivity` at
module import time, even if no DAQ is opened. MQTT imports in `main.py` are lazy.

| Path | Anchor / meaning |
| --- | --- |
| `config/daq_config_defaults.json` | `config.py` directory; import-time load. |
| `.env` | `mqtt_publisher.py` directory; read when constructing/checking publisher. |
| `data/cycle_id.txt` / `.tmp` | `main.py` directory; persistent local counter. |
| `data/logs/monitoring.log` | `app_logging.py` directory. |
| `data/pending/batch_<time_ns>.json` | `mqtt_publisher.py` directory; retry batches. |
| CSV export | User's Save dialog destination, **not automatically `data/results/`**. |
| Offline plot input | Working-directory-relative hardcoded `./results/5mms.csv`. |
| Dashboard generator paths | Resolved repo root, independent of launch directory. |

`data/results/` is described as a convention in older notes; no app writer
selects it automatically. `.env`, runtime data and legacy output paths are
ignored. `docs/` was ignored for a while; since 2026-12-04 it is versioned.

## Startup and shutdown

The executable block runs `setup_logging`, creates QApplication and one
MainWindow, maximizes it, and enters the event loop. Constructing the window
does not connect to hardware, read credentials, or start the publisher.
At import, `main.py` also sets global pyqtgraph white background/black foreground.

Close asks the operator to confirm unsaved data loss. On confirmation it stops
MQTT, then `_shutdown_daq` stops/waits for graph (1 s) and DAQ (2 s), closes the
serial driver, then calls module-global `app.quit()`. Embedding/testing should
avoid calling this close path without the executable block's global `app`.
The publisher is stopped **before** the acquisition workers; see the shutdown
concern in the findings before changing or relying on that order.
