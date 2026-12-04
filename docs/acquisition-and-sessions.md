# Acquisition, cycles and session lifecycle

## Desktop integration (2026-10-28)

Connection follow-up: `main.DaqDevice.discovery()` raises when a single driver
discovery finds no DATAQ device. This prevents the shared driver's existing
five-second infinite retry loop from keeping the GUI busy forever. Failure exits
the worker, records its reason in the bottom log and re-enables Connect. Failed
configuration closes partial serial connections even before IsConnected is set.
The external driver package is unchanged; see tests/check_daq_connection.py.

Next only focuses the Monitor session inputs. Start creates a new session and
rearms the existing serial handle, after the DAQ worker acknowledges idle. Saved
Setup changes are staged; Connect uses their scan parameters and Start applies
them to the controller and device before checking the trigger. Existing stopped
buffers use their frozen configuration for export until Start replaces them.
Weight/Spiral autosave to active_part_measurements.json while a cycle is active,
then become ordinary revisioned measurements at completion. Focused edits keep
their original identity across trigger starts. Discarded noise/restarts retain
recovery measurements separately; reused cycle numbers never inherit them.
Checks use a fake serial device and controlled worker signals; real hardware
validation remains pending. This supersedes older Start/Next/Part Save behavior.

## Recovery update (2026-10-19)

Manual Send now uses _session_cycle_mode frozen at session creation. start_acquisition_clock pairs time.time_ns with the midpoint of two perf_counter readings after plot setup; DaqThread.startSignalRec retains this baseline. Sampling commands, triggers and the external driver are unchanged.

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


Source: [main.py](../main.py), especially `DaqThread`, `GraphThread.run`,
`start_monitoring`, `next_Session`, `stopReading`, and `onCycleEnded`.
External serial behavior: [configuration-and-hardware.md](configuration-and-hardware.md).

## Operator lifecycle

| Action | What actually happens |
| --- | --- |
| Configure | New dialog loads import-time defaults, validates, emits in-memory config. Find Device becomes enabled. Does not persist settings. |
| Find Device | Attempts to remove old device, creates an unbounded sample queue and DaqThread, connects signals, starts worker. Driver configuration starts the physical scan before the user presses Start. |
| Start | Requires `daq_connected`; samples trigger once and rejects an active reading. Resets data/plots, mints session ID and epoch, optionally starts MQTT, builds plots and GraphThread, captures `cycle_base`, starts graph worker and emits `startSig`. |
| Stop | Emits stop to both workers, marks GUI not monitoring, unlocks tools, sleeps 0.2 s, enables Save/Next and possibly Send. Worker final data arrives through `graphEndSig`; this is not a blocking worker join. |
| Save | Writes current GUI session arrays to chosen CSV. Optional, repeatable, no session reset. |
| Send | Lazily starts MQTT even when automatic upload is off; sends completed cycles or continuous arrays unless `_session_streamed` is already true. |
| Next | Re-arms the existing driver connection, checks trigger, then resets/mints/starts a new session directly; no separate Start click. |
| Remove Devices | Signals disconnect and worker stop, sleeps 0.2 s, disconnects some signal connections, re-enables Configuration. |
| Close | Confirmation, publisher stop, worker shutdown and driver close. |

`Start` and `Next` duplicate much of the signal wiring and setup. If changing
session behavior, audit both. Disabling Start after Stop funnels normal reuse
through Next. Next retires unsaved in-memory session data.

The pre-start trigger check fails open: no data, no digital word, or an exception
allows startup. The graph worker then starts at the first observed active
sample; it does not require a prior observed inactive sample. UI messages saying
HIGH mean logical activity and can be misleading for the inverted mode.

## Serial acquisition and queue format

`DaqThread.ConnectDaq` constructs `daq.Daq_serial` with configured channels,
ranges, `dec`, `deca=1`, `srate`, binary output, and digital reading. The app
always requests the digital word even in continuous mode.

`Read_and_Process_DaqData` calls `collect_data(binary_method=1)`, converts each
configured analog entry to float, appends the digital word as float, and pads
missing entries with `0.0`. `run` appends host elapsed time:

```text
[raw_ch_at_index_0, ..., raw_ch_at_index_N_minus_1, digital_word,
 perf_counter() - acquisition_start]
```

These are raw **ADC counts**, despite names/comments mentioning voltage. The
digital word is not an analog channel and must be removed before conversion.
Samples are timestamped after a host read; there is no DAQ sample counter or
hardware timestamp. The driver may discard intermediate buffered scans.

No-data reads increment the failure count, sleep 1 ms; exceptions use 10 ms.
Around 100 consecutive failed/no-data iterations leads to `readErrorSig` and
worker termination. This threshold is loop-based, not a fixed timeout. A real
slow configuration can therefore need different treatment.

When a session stops normally, the worker calls `daq_device.stop_scan()`,
leaving the serial handle open. `rearmDaq` calls `config_daq()` on that handle;
only when reuse fails does it close, wait 1 s, and reconnect. Comments claiming
Stop leaves the hardware streaming are stale.

## Graph worker and array shapes

GraphThread's constructor drains any existing sample queue, allocates lists,
sets refresh interval, copies cycle settings and loads the counter if triggered.
`readQSigRec` gates work: each pass consumes at most 20 queue entries, then
clears the flag. The loop sleeps 1 ms. Plot emissions occur after the configured
refresh interval only when `_plot_dirty` and a nonempty display buffer exist.
The flag/queue arrangement is not a robust queue-draining protocol under every
race/backlog; see findings.

| Storage | Shape / lifetime |
| --- | --- |
| `xdata` | One relative time per saved sample, full session. In cycle mode time restarts per cycle. |
| `ydata` | Full-session rows: `samples × analog channels`, converted physical values. |
| `ydata_raw` | Same shape, ADC counts; retained in RAM but not exported by Save. |
| `cycle_numbers` | One absolute ID per cycle-mode stored sample; empty in continuous mode. GUI receives as `cycle_numbers_data`. |
| `cycle_xdata`, `cycle_ydata` | Current cycle full-resolution lists; Y is row-oriented internally. |
| `xdata_plts`, `ydata_plts` | Display X and per-channel Y lists. Continuous window or whole current cycle. |
| `completed_cycles_data` | GUI list of `(cycle_id, start_offset_s, x_list, y_per_channel)`; supports manual Send. |
| `completed_cycles_plots` | Lists of ghost PlotDataItems; one new set per accepted cycle. |

All session samples stay in memory. Continuous display retention uses `<=`
before append, so effective capacity is `display_points + 1`. Cycle display has
no point cap. Ghosts and completed-cycle copies have no retention cap either.

## Triggered cycle state machine

`trigger_mode != 'None'` selects cycle mode. `read_trigger_high` converts the
configured raw bit to logical active/inactive, including polarity inversion.
The same cycle boundaries apply to every analog channel.

```text
WAIT_FIRST -- first active observation --> ACTIVE (id = loaded counter + 1)
ACTIVE -- active sample --> append relative-time sample to all storage
ACTIVE -- inactive observation --> duration check
  accepted: emit completed cycle, retain ID
  too short: delete cycle's saved rows, decrement ID so it can be reused
then WAIT_NEXT
WAIT_NEXT -- active and elapsed since end > gap --> ACTIVE (increment ID)
any state -- Stop/time limit --> emit full session arrays, exit
```

Important exact semantics:

- The sample which starts a cycle is **not stored**. The next active sample is
  the first saved one, generally at `time_s > 0`.
- The inactive sample which ends it is **not stored**. Acceptance duration is
  `inactive_time - start_time`; the end message displays last saved active X,
  which is usually smaller.
- A cycle is rejected when duration **`< min_cycle_s`**; equality is accepted.
- After any end (accepted or discarded), next start requires
  **`x_time - last_cycle_end_time > inter_cycle_gap_s`**, strict inequality.
- The gap is measured since the end edge. It does not prove the input stayed
  inactive for the entire gap. An already active input can start late after the
  gap expires; no fresh rising edge is required then.
- Short-cycle removal deletes overall X/Y/raw/ID rows and clears display data,
  but historical Y extrema and accumulated trigger transitions are not rolled
  back. The cycle number is reused and is not persisted for a rejection.
- Accepted cycles emit copied X and transposed Y to the GUI. `onCycleEnded`
  persists the ID, stores the cycle, draws ghosts, unlocks tools, and queues
  upload if enabled.
- Stopping an **active unfinished cycle does not run the acceptance/end path**.
  Its collected rows remain in final local arrays, but no completed-cycle
  entry, ghost, counter save or cycle upload is produced for that partial cycle.

## Time limit and identities

The limit condition is `xdata[-1] > read_period`, only after the first cycle
has started and at least one sample exists. In continuous mode this means
host elapsed session time. In cycle mode `xdata[-1]` is **current cycle relative
time**, so many shorter cycles can continue indefinitely; it is not a cap on
the total wall-clock session or total waiting time. A long cycle hitting the
limit is left partial as above.

`session_id = datetime.now().strftime('%Y%m%d_%H%M%S')`, with local wall-clock
epoch recorded separately. IDs have second resolution and no random suffix.
`cycle_base` loads `data/cycle_id.txt` at worker construction.
`session_cycle = cycle_id - session_cycle_base`, with zero preserved for
continuous mode. Only Start/Next sets a new base; Stop and Save keep the count.

`save_cycle_id` writes `.tmp` then `os.replace`; read failure/invalid integer
falls back to zero. This is one file shared by both `55t` and `160t` in this
checkout. Separate installations do not coordinate counters. The rename avoids
a partially written target but there is no fsync/lock/transaction with CSV or
MQTT. Keep that distinction when interpreting comments about power-loss safety.

## Changes that deserve a joint audit

- Timing/sampling changes: external driver, DaqThread timestamping, trigger
  start/end exclusions, gap semantics, queue pressure and GraphThread limit.
- Stop/Next changes: final-array delivery, partial-cycle policy, counter save,
  publisher shutdown order and stale signal connections.
- Storage changes: keep full samples independent of display downsampling,
  preserve row/channel transpose boundaries and discard rollback.
