# Cloud publication and dashboard maintenance

## Futaba temperature filter (2026-11-11)

`iot/nodered/nodered_function.js` validates `config_snapshot.futaba_range_c`.
It may be absent, or exactly `[60, 430]`; anything else is rejected. When the key
is present, out-of-range `*_T_futaba` fields are skipped per sample in the Influx
line protocol, and peaks are checked against in-range values only, with null
allowed. The generated `iot/nodered_flows.json` already contains this change.
After editing the JS, regenerate it with `py -3.11 scripts/generate_nodered_flow.py`.
The desktop publisher still sends the full, unfiltered samples. Server deployment
is **pending**; deploy the server first, then restart the desktops. Full contract:
[data-contracts.md](data-contracts.md#futaba-temperature-filter-2026-11-11).
Regression coverage was added in `tests/check_ingestion.mjs`, `check_stack.py`,
`check_history_api.mjs`, `check_history_gui.py` and `test_cycle_metadata.py`.

## Correction synchronization (2026-10-27)

Migration 004 and MQTT kind=review implement latest setting corrections and
reversible exclusion without changing capture/waveform identity. Grafana filters
excluded records. History identity refresh returns excluded rows even when normal
pages hide them, preventing stale loaded rows on another PC.
Pending edits are persisted before enqueue, respect automatic upload being off,
and require server readback for confirmation. Explicit Send edits/session Send can
send while auto upload is off. Delayed older revisions do not overwrite newer ones.
Typed metadata messages derive their MQTT topic from payload machine identity,
including when draining a spool from another machine; legacy lists still use the
publisher topic. A forced send with uploads off does not drain unrelated spools.
MQTT and History share a local .env via connection_settings.py. For synced checkouts
it defaults outside OneDrive; no File connection dialog or in-memory-only key.
This update still requires live deployment; it does not close the capture ACK gap.

## Desktop history update (2026-10-20)

Grafana's simple viewer works per the user. The new desktop history API is
implemented locally, not deployed: `iot/nodered/history_api.cjs`, HTTP GET
`/monitoring/history` and `/monitoring/waveform`, and migration 003.
These routes use `monitoring_reader`, never the ingestion queue; server-private
`/data/history-access.json` contains connection data and a bearer access key.
The installer preserves its key in private state, compares module/config digests,
marks required restarts before writes, and adds a separate managed settings block.
It checks history after deployment; isolated stack tests now exercise both routes.
PGlite checks cover permissions/auth, pagination across both machines, legacy
peak summaries and exact waveform bounds/counts. Local Docker engine is unavailable.

## Recovery update (2026-10-19)

Server ingestion persists originals with leases/retry/quarantine in iot/nodered/capture_queue.cjs. Influx writes use 5,000-point / 4 MB chunks; only the final database receipt removes a job. The MQTT-to-disk ACK gap remains. Legacy arrays are quarantined for explicit reconciliation. Migration 002 decouples measurement conflicts from waveforms. Grafana selects actual latest cycles behind one count control and uses one outer time interval. See iot/SERVER_SETUP.md for the current deployment contract.

The update above supersedes conflicting historical details below.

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

The original review text below is retained as historical detail where it differs
from this update. Current code and the linked implementation/deployment documents
are authoritative for the changed paths.


Sources: [mqtt_publisher.py](../mqtt_publisher.py), cloud helpers in
[main.py](../main.py), [Node-RED function](../iot/nodered/nodered_function.js),
[flow export](../iot/nodered_flows.json),
[dashboard generator](../scripts/generate_grafana_dashboard.py).
For record schemas, see [data-contracts.md](data-contracts.md).

## Supplied server evidence and scope (2026-10-14)

The user supplied read-only server command output. The complete
[server inventory](operations-and-maintenance.md#server-inventory-supplied-on-2026-10-14)
records versions, ports, persistent host mounts and limits of verification.
PostgreSQL 17.5 already runs in `postgres`; it shares `iotstack_default` with
`nodered`, `grafana` and `influxdb`. Node-RED is v4.0.9 on Node.js v20.19.0.
The `/data` npm project reports no top-level dependencies; connector modules
elsewhere in the custom image have not been inventoried.

Influx `sensor_data` still uses default `autogen` with unlimited retention
(`duration=0s`). The separate `influxdb2` container is not the target of the
repo's existing writer. Keep the Influx waveform path; PostgreSQL cycle
metadata is now implemented in the repository but has not been deployed.
See [the deployment guide](../iot/SERVER_SETUP.md) for the current contract and
complete flow, and [TODO.md](../TODO.md) for verification status.

The user explicitly chose to preserve current local storage, Save, automatic
MQTT toggle, manual Send and failed-upload retry behavior. Proposed automatic
capture journaling and a new database-ACK delivery workflow are deferred.
The behavior and limitations below remain a description of the current code;
broker acknowledgement still does not confirm database persistence.

## Activation and session policy

Automatic upload is optional and disabled in current defaults. Accepting a
config with MQTT enabled starts `MqttSelfTestThread`; starting acquisition
creates the actual publisher lazily. An accepted cycle is queued on its end;
a continuous session is queued after `graphEndSig`. There is no streaming of
each individual sample as it arrives.

Manual Send after Stop forces publisher creation even if the toggle is off.
In cycle mode it replays only `completed_cycles_data`; continuous mode uses
final `xdata/ydata`. `_session_streamed` blocks another send after any automatic
queueing or a successful manual enqueue, **not after broker or database ACK**.
Initialization failure clears publisher and disables automatic upload in the
window. Changing machine ID or disabling MQTT tears down an existing publisher
when a new config is accepted.

## Settings and connectivity test

`.env` keys are exactly `BROKER`, `PORT`, optional lowercase `user`, `password`.
Read directly with `dotenv_values(ENV_FILE)` or a minimal KEY=VALUE fallback;
code does not take broker settings directly from `os.environ`. This avoids
mistaking the Windows user variable for MQTT credentials. BROKER/PORT are
required, PORT is parsed as integer. No `TOPIC` key is read.

`data_topic(machine_id) -> '<machine_id>/sensors'`;
`status_topic(machine_id) -> '<machine_id>/status'`.
The suffix `sensors` is part of the Node-RED wildcard subscription contract.
The app config dropdown selects machine ID, not broker credentials.

`check_connectivity` checks TCP reachability, MQTT CONNACK and a QoS-1 health
publish on the status topic, with default 5 s waits. Returns `(connected_ok,
published_ok)`. Uses a separate client ID `daqmon-selftest-<machine>-<hostname>`.
This confirms a broker path and status-topic ACK, **not sensor-topic ACL,
Node-RED deployment, Influx writes, or Grafana visibility**. It really does
send a message, so it is not an offline verification command.

## Publisher lifecycle and durability

Client ID is `daqmon-<machine_id>-<hostname>`, `clean_session=False`, QoS 1,
keepalive 30 s, reconnect delays 1–60 s. Supports paho 2.x VERSION1 callback
API with fallback for 1.x. There is no TLS setup in this publisher.

`publish_records` puts an entire list into an unbounded `queue.Queue`. A daemon
worker consumes it; paho runs its own background network loop. `_publish`
serializes one whole batch and waits up to 5 s for broker publish ACK.

If not connected, not acknowledged, or an exception occurs, `_spill_to_disk`
writes `data/pending/batch_<time.time_ns()>.json`. After successful publication,
and at most every 10 s while idle, `_drain_pending` retries sorted pending
files. Each successfully acknowledged batch is unlinked. A bad JSON file is
logged and skipped; a publish failure stops that drain pass.

`stop(timeout=5)` sets the stop event, waits for the worker, then stops and
disconnects paho. Worker shutdown attempts each queued batch and spills failures.
The timeout does not prove the worker finished: many batches can take longer.

Do not inherit the old blanket claim that "no cycle is ever lost":

- Queueing is RAM-only until a publish fails; there is no durable journal
  before send and no recovery for an abrupt crash of unsaved queued work.
- Spool writes are direct `write_text`, not atomic temp+rename; disk failure
  logs an exception without another persistence path.
- The spool folder is shared by machines. Files contain records but no topic
  envelope; `_drain_pending` sends all files to the **current publisher's
  topic**, even when records have an earlier machine ID. Current Node-RED
  tags by record ID, so it can still store the earlier machine correctly, but
  topic/ACL/routing assumptions no longer match the payload.
- Stable MQTT client/session settings are not a durable local outgoing journal.
  ACK uncertainty permits duplicate publication; oversized batches and queue
  growth have no configured bounds or splitting.
- Close currently stops MQTT before stopping acquisition, so late completion
  signals may enqueue into an already stopped publisher (inferred shutdown
  concern, not reproduced against hardware).

## Node-RED export

Flow tab `batch` subscribes to `+/sensors` at QoS 1 with datatype JSON. It wires
to function node `3c42711ed5d08dad` (`function 1`), then an `influxdb batch`
node. Two debug nodes are exported inactive.

MQTT connection config uses Docker-network name `mosquitto`, port 1883,
client ID `nodered-daq-ingest`, persistent session, no TLS. Influx connection
config uses `influxdb:8086`, HTTP, version `1.x`, database `sensor_data`.
Batch precision for the 1.x path is `n` (nanoseconds). Placeholder fields for
other Influx versions also exist; do not assume those unused export fields
describe the live backend.

The function body is duplicated in `nodered_function.js` and the flow's `func`
string. They matched after stripping surrounding whitespace during this review.
Keep both synchronized. New channel fields are discovered without hardcoded
mapping. New metadata keys must be added to META if they should not be stored
as measurements. The function supplies explicit points/tags/timestamp per row.

Changing repo exports does not change the running service. README describes
deployment through the Node-RED editor (paste function or import flow, Deploy).
No Docker Compose, server provisioning, credential export or deployment script
is tracked here. The assistant has not contacted the server; the later inventory
above comes from commands the user ran and shared. Live flow parity with this
export has not been checked.

## Grafana generator and current dashboard

Run from repository root when a dashboard change is intended:

```powershell
py -3.11 scripts/generate_grafana_dashboard.py
git diff -- iot/grafana_dashboard.json
```

Then import the JSON into the existing Grafana dashboard. The generator preserves
its UID and datasource references and replaces panels/variables from the raw
channel defaults, not the desktop's current runtime settings.

The 2026-10-20 simplification has one visible textbox, Latest cycles (max 100),
default 10. The hidden PostgreSQL query selects the newest stored/legacy
cycle-mode captures from 55t and 160t together, across all dates. The count limit
is global, not per machine, and there is no machine variable or selector.
There are no session/material/outcome/measurement or capture-mode controls and
no metadata table. Continuous data remains stored but is excluded from this
viewer. The seven relative-time charts and collapsed raw Export row remain.

The SQL uses quoted variable interpolation, bounds the count to 1..100 before
integer casting, and falls back to 10 for invalid/blank input. It orders by actual
first_time_ns rather than assuming consecutive cycle IDs. Full scoped identity
predicates share one enclosing time interval for InfluxQL compatibility; empty
history produces a false predicate. Refresh remains 5 seconds with query-variable
refresh=2; hidden time controls use a relative live clock. The installer resets
that clock when updating this dashboard rather than retaining an old absolute
window. Live browser refresh still needs observation after import.

Charts first partition by machine/session/cycle. A label-free copy of t_ms is
made using a single-field row sum, then only that X and the sensor Y are retained.
Labels-to-fields uses cycle_num as the actual Y field name and removes all
identity labels. This is needed because Grafana 12 XY reattaches labels to simple
display-name overrides. Y axes retain sensor units; X remains milliseconds.
Different machines/sessions with reused numbers keep separate data frames. Grafana 12's
own automatic naming can strip identical names if every selected cycle has the
same reused number; normal persistent cycle numbering avoids this case.

Local verification exercised the generated SQL in PGlite with 105 gapped IDs
alternating between both machines, a global 100-cycle limit, the newest cycle
belonging to 160t, malformed input, mode/machine/storage exclusions and empty
history. A one-off check under ignored data/validation uses official Grafana 12
transformations and XY naming code for single, multiple and reused-ID frames,
including the same session/cycle number on different machines.
This checks data/legend preparation, not a rendered live browser. The production
server installation completed on 2026-10-19; this newer dashboard still needs
importing. No database or Node-RED update is required for the simplification.
