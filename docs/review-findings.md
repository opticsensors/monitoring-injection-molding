# Review findings and stale assumptions

## Readiness follow-up (2026-10-26)

See [MACHINE_TEST.md](../MACHINE_TEST.md) for the next supervised test. Range
selection is now fixed at ±10 V throughout the app; the shared driver is unchanged.
UI/log sampling wording now identifies the existing srate divisor, with no rate
conversion or command change. A new GUI diagnostic observes consumed versus
returned scans during acquisition; it measures the known reader limitation and
does not fix it or prove end-to-end delivery. The Machine mold position amplifier
issue is accepted and deferred; working alternative triggers remain available.
Restore validation and monitored health/disk alerts are operational follow-ups,
not prerequisites for a supervised test with independently copied manual exports.
The historical findings below describe earlier snapshots where they differ.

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


These describe the reviewed snapshot, **not changes made to the application**.
Use them to decide what to inspect for a future task. A source-level concern is
not a claim that a field failure has already occurred.

## Code-confirmed behavior worth checking before a change

| Finding | Evidence and consequence |
| --- | --- |
| Sample-rate UI exposes a protocol divisor as Hz | Code sends `sample_rate_hz` unchanged as DATAQ `srate`. Manufacturer protocol p.47 gives DI-4108 rate = 60,000,000 / (srate × dec × deca); current 6000/100/1 means nominal 100 Hz per channel. Correct the contract and record actual settings; see [database assessment](database-assessment-2026-10-13.md). |
| Counter is checkout-wide, not per-machine | `CYCLE_ID_FILE` has no machine key; GraphThread loads the same file for either ID. Separate computers can independently reuse IDs. |
| Stop does not finalize an active cycle | `GraphThread.run` exits with only `graphEndSig`; end/accept logic is inside inactive-trigger branch. Partial rows export locally but do not enter completed-cycle/cloud/counter path. Offline checked. |
| Duration limit differs by acquisition mode | Stop condition compares last stored X with read_period. X is cycle-relative in cycle mode, so many short cycles can exceed total monitoring duration. Offline checked. |
| Boundary samples are excluded | Start branch initializes/continues without saving; end branch processes inactivity without appending. Offline checked. |
| Gap is an elapsed-time gate, not a continuous-low debounce | Waiting branch starts on active level once time since last end is strictly greater than gap. No fresh-edge requirement. |
| Voltage-range UI exceeds conversion implementation | Driver accepts configured ranges; app's raw-to-volts always uses 10 and Kistler uses fixed full-scale counts. Non-10-V ranges need calibration review. |
| GUI edits are transient and not reloaded into next dialog | New DaqConfigWindow always loads CONFIG_DEFAULTS; accept does not save JSON. JSON itself loads once per process. |
| JSON merge is shallow and validation limited | `defaults.update`; no comprehensive array, positivity, finite-number or type schema checks. GUI validates only a subset. |
| CSV and cloud time values can differ slightly | CSV writes stored float, MQTT rounds time_s to six decimals. Names match, not necessarily serialized values. Offline checked. |
| No automatic local measurement save | Save is an explicit dialog; no writer automatically targets data/results. Raw counts only remain in memory. |
| Local CSV lacks enough metadata for exact cloud reconstruction | No machine_id, absolute time/cycle start epoch, conversion config or geometry snapshot. |
| Spool is shared across machine IDs | `_drain_pending` calls `_publish` using current publisher topic, irrespective of record machine_id. No topic is stored outside records. |
| Queued is not delivered | `_session_streamed` set after enqueue; no GUI broker/database completion callback. Manual resend is blocked even while disk retry is pending. |
| Offline durability is best effort | RAM queue first, direct spool writes, finite join timeout, no chunking/queue cap. README's no-loss promise is stronger than implementation. |
| Health check is broker/status only | PUBACK on status does not verify sensor-topic ACL, Node-RED, database or charts. |
| Session/epoch identity has limits | Session IDs have second resolution; float-based epoch and JS numeric timestamp precision; wall epoch and DAQ elapsed origin captured at different moments. |
| Grafana last-N assumes usable counter history | Numeric range filter, partition only by cycle_num, no session or time filter. Gaps yield fewer traces; reuse can merge sessions. |
| Active trigger guard can allow uncertain start | Missing scan/digital word or exception returns proceed; first active observation can begin cycle without earlier low. |
| Stale discarded live curve possible | Discard empties display lists but emission requires nonempty X; `ploter` also returns for empty X, so existing line is not explicitly cleared. |
| Rejected extremes remain in Y history | Discard deletes samples but never resets historical min/max; subsequent ranges can include trigger-noise extremes. |
| Final live frame not explicitly flushed | End emits full cycle for ghost but does not force `graphUpdateSig`; last emitted live curve/cursor data can trail the completed ghost. |
| Trigger arrows have unreachable normal combination | Emitted only when not cycle_mode; trigger_mode None suppresses input read. Existing helpers/docstrings overstate current observable arrows. |
| Data and plot histories are unbounded | Full rows, raw rows, cycle copies and ghosts accumulate; cycle display ignores point cap. Continuous window is cap+1. |
| External reader remains lossy | binary1 drains all buffered whole scans and returns newest only; binary2 returns a flat multi-scan tuple incompatible with app assumptions. |
| No-device discovery is not cancellable through app flags | Driver config loop sleeps/polls forever until a device appears. `_shutdown_daq` waits are finite. |

## Inferred concerns to reproduce before fixing

| Concern | Why it deserves a targeted check |
| --- | --- |
| Queue data left behind under notification races/backlog | GraphThread processes <=20 then resets readQSigRec; an arriving notification can race the reset. Queue not empty alone does not wake processing. |
| Worker exceptions can silently look like empty queue | Inner `except:` catches all exceptions, not just queue.Empty, including conversion/processing errors. Logs cannot distinguish these failures. |
| Qt signal payloads can outlive the intended frame | Plot lists are emitted without explicit copies while worker keeps mutating them; verify stable snapshots before optimizing/thread changes. |
| Save/Next can race final worker delivery | Stop enables controls after fixed 0.2 s sleep, without a graph-thread join or completion gating. Typical behavior is not a guarantee. |
| Repeated session/device signals may accumulate | Next wires readQueueSig/stopSig again; rem_devs disconnects some but not all connections. Check object lifetime and callbacks over many sessions. |
| Shutdown upload loss | Close stops MQTT before workers; late completed-data signals may enqueue after publisher stops. `stop()` also waits only five seconds. |
| Long captures can lag | Whole-cycle redraw payloads, unbounded ghosts/lists, and unthrottled extrema/queue signals are plausible contributors. TODO's >100 s lag concern remains unbenchmarked. |
| Synthetic zero-padding masks malformed reads | Short driver scans become zero analog/digital values, possibly false inactive edges; verify failure policy if changing the driver. |
| Reconfiguring before exporting can reinterpret prior session metadata | Runtime config can be changed after device removal while arrays may remain; export names/conversions/base identity are not an immutable session snapshot. |
| Scan verifier has false-positive/negative patterns | Digital-looking analog words and digital input patterns below 0x1000 undermine marker heuristics. Requires representative bench signals. |

## Historical notes that should not be treated as current implementation

- **CLAUDE CSV plot command:** documents a `<file.csv>` argument, but
  `scripts/plot_csv_raw.py` has no argument parsing and hardcodes its input.
- **CLAUDE counter wording:** "per-machine" describes intent, not current file
  layout. Both machine choices use one local counter.
- **CLAUDE/README schema wording:** channel names match between local/cloud;
  `time_s` values may differ by MQTT rounding, and CSV has fewer identity fields.
- **README/publisher module claims:** no-loss language is not a durable-send
  guarantee. See RAM queue, disk write and shutdown boundaries.
- **TODO driver description:** says binary1 keeps the oldest scan. The inspected
  installed sibling version keeps newest; intermediate loss still applies.
- **TODO DONE region:** contains requests, partial old instructions, stale units
  and troubleshooting history. Its heading alone does not prove each request
  is implemented. Example: isolated old-cycle navigation is absent; Eye exists.
- **Old `I`/analog-trigger docstrings:** application trigger is digital-only.
  Several parameters, state fields and comments retain names from that design.
- **DaqThread.rearmDaq docstring:** says Stop leaves device scanning; the current
  run loop calls stop_scan after a normal session stop.
- **`ydata_raw` / conversion parameter names:** contain ADC counts, not volts.
  `plot_csv_raw.py` displays converted physical values, not saved ADC counts.
- **"Every scan" diagnostic wording:** debug_trigger inspects all scans returned
  by the newest-only driver API, not every scan generated by the hardware.
- **`modules=1`, `nsensors_m1=4` comments:** historical residue; actual default
  analog channel count is seven, selected from CH0–CH7.
- **Legacy icon reference:** MainWindow.py references `:/icons/eurecat.png`, but
  no corresponding resource module/qrc is tracked. Toolbar icons are generated
  independently; application icon availability was not visually verified.
- **Trigger hardware polarity issue:** inherited CLAUDE notes flag Kistler
  reset during injection with mold-open coil logic. Software inversion does
  not resolve that hardware issue; this review did not inspect the actual rig.

Original files were kept intact apart from the small local-notes pointer in
CLAUDE and ignore rule. Future fixes should be scoped, reproduced where useful,
and accompanied by updating the relevant note rather than silently rewriting
this review as if the problem never existed.
