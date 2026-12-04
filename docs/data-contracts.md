# Data contracts and identity

## Futaba temperature filter (2026-11-11)

The EPT-001 amplifier is only valid between **60 and 430 °C** (see
[datasheet](datasheets/futaba_EPT-001_amplifier_instruction_manual.pdf) p3/p13).
Outside that range it outputs meaningless values, including 0 V when its
protection trips. The filter therefore applies only to the cloud write:

- `cycle_metadata.FUTABA_RANGE_C = (60.0, 430.0)`. `finish_capture()` copies it
  into `capture.config_snapshot.futaba_range_c` as `[60, 430]`. This freezes the
  policy with each capture, so retries keep their original waveform hash.
- `signal_peaks` for `*_T_futaba` fields uses only in-range samples. It is
  **null** if a channel has none; other channels are unchanged.
- Node-RED (`iot/nodered/nodered_function.js`) rejects any other range value.
  For captures carrying the key, it **omits** each out-of-range `CH<n>_T_futaba`
  field from that sample's Influx point. It writes no NaN, null or 0 instead.
  `t_ms`, `sample_index`, `cycle_num` and other sensors stay. It recomputes peaks
  the same way and rejects a mismatch.
- Captures without the key, from older desktops, are written exactly as before.
  Existing Influx history is not cleaned.
- **Unchanged:** local raw acquisition, waveform CSV, MQTT `samples` and the
  desktop live plots all keep the original readings. The History API returns
  omitted readings as null at their sample position, and comparison plots show
  gaps.
- **Deployment:** the server must be updated before desktops record with this
  version, because the old validator rejects null peaks. Then restart each
  desktop. It is pending per [TODO.md](../TODO.md) and
  [SERVER_SETUP.md](../iot/SERVER_SETUP.md). No migration or new column is needed.

## Correction/exclusion contract (2026-10-27)

Captures add nullable `melt_temperature_c`, a manual setpoint. A separate MQTT v1
`kind=review` envelope identifies a cycle and carries `review` with revision,
update_id, updated_at_ns, excluded and settings overrides. A missing override
inherits the original; explicit null clears it. Only the latest accepted review
is stored, with rejected competing proposals retained for diagnosis.
Migration 004 adds the generated raw melt column, review JSON and exclusion flag.
Catalog/history/server export expose effective settings; the capture JSON remains
exactly as recorded. Summary CSV uses corrected values, melt, excluded and review
revision. Waveform CSV now also carries excluded; it retains all original samples.
Pending review/measurement entries survive restart in data/pending_edits.json;
there is no automatic waveform archive. History readback, not broker ACK, confirms
an edit. Normal pages contain at most 10 non-excluded rows; optional include_excluded
and up to 20 targeted identities support restore and refresh of already-loaded rows.
These rules supersede the historical File import/unchanged CSV descriptions below.

## GUI/history update (2026-10-20)

New manifests add nullable `injection_speed_mm_s`, per-channel `signal_peaks`, and
`recorded_duration_s` (last minus first sample). Speed is manual, not measured CH6
flow, which remains cm³/s. Existing pressure settings are preserved, not converted.
Cycle-summary CSV adds speed/duration; waveform CSV/Influx identity is unchanged.
Migration 003 exposes immutable capture JSON and current measurements through the
reader-only `monitoring.history_records` view. History HTTP pages have at most 10 records,
scoped by full identity; waveforms use exact ns bounds and their catalog sample count.
Old manifests are not rewritten to add missing settings or peaks; missing peaks
are calculated from Influx on read. T/P table maxima mean mold T/cavity P only.

## Recovery update (2026-10-19)

Migration 002 adds measurement_conflicts and client edit timestamp provenance. Server metadata exports identify source=server; desktop import can reconcile divergent revisions after confirmation. Backfill accepts --catalog and verifies counts/bounds, resets and native sample_index presence. The cycle_catalog.influx_predicate now contains identity only; consumers must add an outer time range. MQTT envelope and manual paired CSV columns stay unchanged.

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


Sources: `MainWindow._saved_indices`, `_saved_values`, `_channel_field_names`,
`save_Session`, `_publish_records`, and
[Node-RED function](../iot/nodered/nodered_function.js).

## Channel naming contract

Field names are `CH<physical_channel>_<type_code>`, with **no units in keys**.
`_channel_field_names()` is shared by CSV and MQTT. `_saved_indices()` excludes
only registry category `trigger`; it does not filter `plot_channels` and does
not exclude a manually configured `none`/unknown analog type. `_saved_values`
selects the corresponding row entries, skipping out-of-range indices.

The dialog normally keeps rows rectangular. A malformed configuration or short
row can still yield fewer values than field names: the helper cannot guarantee
rectangular data for arbitrary inputs. Preserve channel index order throughout.

Current ordered channel fields:

```text
CH0_T_futaba, CH1_T_futaba, CH2_P_kistler, CH3_P_kistler,
CH5_P_machine, CH6_vel_screw, CH7_pos_screw
```

All carry converted values; raw counts and the digital scan word are absent.
The two pressure fields use different sensitivity defaults. Units are obtained
from `sensor_types.py`, especially `vel_screw = cm³/s`.

## Local CSVs (updated 2026-10-19)

Manual Save writes a waveform CSV, a `.cycles.csv` summary and the full
`.metadata.json` for the current session. Keep these files together.

```csv
session_id,cycle_id,session_cycle,timestamp_ns,time_s,CH0_T_futaba,CH1_T_futaba,CH2_P_kistler,CH3_P_kistler,CH5_P_machine,CH6_vel_screw,CH7_pos_screw
```

| Column | Meaning |
| --- | --- |
| `session_id` | Start/Next's timestamp plus UUID; retained in both CSVs. |
| `cycle_id` | Local persistent counter in cycle mode; zero in continuous mode. |
| `session_cycle` | `cycle_id - session_cycle_base`; zero stays zero. No independent counter. |
| `timestamp_ns` | Exact decimal integer calculated from the capture's base time plus relative time; preserves cloud timestamp identity, not nanosecond physical accuracy. |
| `time_s` | Cycle-relative or continuous-session-relative float seconds; no explicit CSV rounding. |
| `CH...` | Converted sample values, independent of plot visibility. |

The cycle summary contains `machine_id, session_id, cycle_id, session_cycle,
material, mold_temperature_c, pressure_limit_bar, weight_g, length_mm, mode,
acquisition_status, acquisition_reason, sample_count, first_time_ns, last_time_ns,
metadata_revision`. Pressure columns follow the pressure-settings registry.
There is one summary row per capture, including interrupted/continuous captures;
only the selected session is exported, even when history contains older sessions.

Join both CSVs on `(session_id, cycle_id)`. Machine ID is supplied by the summary;
the complete server identity remains `(machine_id, session_id, cycle_id)`.
Sample index is omitted from the waveform CSV but remains in the MQTT contract.
Unknown summary values are empty cells, not zeros. Settings come from the frozen
capture; measurements/revision are the latest local values at Save time. Save
again to refresh companions after edits. Export does not change the recording.

The JSON companion retains full calibration, channel units, geometry and other
configuration, and remains the supported history Load format. The flat summary
is for analysis; it does not replace the complete JSON or add a CSV importer.
All three files are written in a temporary directory next to the destination
before any final paths are replaced. Individual replacement is atomic; the
three-file set is not a transactional filesystem operation.

## Legacy MQTT payload (historical; current v1 contract is in CLAUDE.md)

One message is a JSON **array of record objects**, one accepted cycle or one
whole continuous session. Example shape (illustrative values):

```json
[
  {
    "timestamp_ns": 1791842400123456768,
    "time_s": 0.123457,
    "machine_id": "55t",
    "session_id": "20261013_000000",
    "cycle_id": 42,
    "CH0_T_futaba": 210.0,
    "CH1_T_futaba": 208.0,
    "CH2_P_kistler": 450.0,
    "CH3_P_kistler": 430.0,
    "CH5_P_machine": 300.0,
    "CH6_vel_screw": 50.0,
    "CH7_pos_screw": 20.0
  }
]
```

In this legacy format, `session_cycle` was CSV-only and `timestamp_ns` and
`machine_id` were MQTT-only. The current paired CSV format above supersedes that.
`session_id`, `cycle_id`, `time_s`, and channel names are shared. Field **names**
match exactly, but MQTT rounds `time_s` to six decimals whereas CSV writes the
stored float; do not promise byte-identical time values.

`timestamp_ns = int((base_epoch + x) * 1e9)`. For a cycle,
`base_epoch = session_start_epoch + cycle_start_s`; continuous base is the
session start epoch. Replaying a completed cycle uses its stored start offset.
Session epoch is captured before plot/worker setup, while sample elapsed time
starts at `startSignalRec`: some host setup offset exists. Epoch is a Python
float; JavaScript numbers further limit integer precision. These are
nanosecond-denominated host timestamps, not nanosecond-accurate measurements.

Channel values are selected row-wise in `_publish_records`; cycle-end data must
be transposed back with `list(zip(*ydata))` first. If there is no matching row,
the generated record may contain metadata only. JSON serialization uses default
`json.dumps` behavior; there is no explicit finite-number validation in Python.

## InfluxDB via Node-RED

Node-RED produces:

```text
measurement: sensor_data
tags:        machine_id (string), session_id (string)
fields:      cycle_num (Number(cycle_id)), t_ms, numeric channel fields
timestamp:   incoming timestamp_ns
```

`t_ms = time_s * 1000` when `time_s` is a JS number; for legacy records it uses
`(timestamp_ns - first_record_timestamp_ns) / 1e6`. The META list excludes the
five metadata keys from dynamic channel discovery. Non-META values are coerced
with `Number` and retained if finite; this means numeric strings, null, and
booleans can become numbers, not just proper measurement fields. `cycle_num`
and `t_ms` do not get the same finiteness check. Only the top-level nonempty
array is validated; malformed individual records are not robustly rejected.

`cycle_id` is deliberately **not a tag**; its number becomes `cycle_num` field.
This bounds series growth to machine/session combinations rather than cycles.
Do not remove `cycle_id` from META or it becomes an extra numeric field too.
Point identity is measurement + tags + timestamp; cycle number is not part of
that identity. Duplicate publication is possible with QoS 1 or uncertain ACKs;
an identical identity can overwrite rather than create a separate point.

The cloud has enough information to derive a relative cycle order within a
session, but it does not store `session_cycle_base`. Exact matching to local
relative numbers assumes earlier accepted cycles are available; missing early
uploads can defeat a simple `min(cycle_num)` derivation.

## Counter and session limitations

The nominal absolute ID is monotonic within one local installation while its
counter file is intact. Switching machine IDs shares that counter; different
computers or deleted counters can reuse IDs. Session IDs have second resolution.
Do not treat `(machine_id, cycle_id)` or `session_id` alone as globally unique.

Grafana partitions only by `cycle_num`, not session. Counter reuse across
sessions/installations can therefore mix traces. Its last-N filter is a numeric
range below MAX, not a query for N distinct existing cycles; gaps can reduce
the displayed count. Continuous ID 0 is generally filtered out once numbered
cycles exist for a machine.
