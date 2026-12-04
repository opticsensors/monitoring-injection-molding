# Database snapshot assessment and priorities — 2026-10-13

Private working notes. Recommendations only; no application, database, driver,
Node-RED or Grafana changes were made for this assessment.

## Superseding decisions and server evidence (2026-10-14)

The diagnostic findings below remain useful historical evidence, but **the
original full-PostgreSQL migration recommendation is superseded**. Current
planning keeps InfluxDB waveforms and adds PostgreSQL cycle metadata, preserving
the Influx `cycle_num` field and existing machine/session identity. No raw
waveform migration is planned. The user also explicitly deferred the proposed
sampling-setting conversion, automatic local recovery journal and new
database-acknowledgement workflow: preserve the current sampling and local
Save/MQTT retry behavior.

The user confirmed that August 4 is the only test so far, so August-only history
is expected. PostgreSQL **17.5 already exists** in the server's `postgres`
container with persistent storage, alongside the current Influx/Node-RED/Grafana
stack. For the complete inventory, metadata definitions, retention decision and
remaining verification boundaries, read
[operations-and-maintenance.md](operations-and-maintenance.md#server-inventory-supplied-on-2026-10-14).
The recommendations below are retained as the original dated assessment, **not
as authorization to implement superseded changes**. No code or server changes
were made when recording this update.

## Evidence and scope

The user ran the diagnostic on Eurecat and supplied seven extracted files in
[`data/diagnostics/`](../data/diagnostics/): `report.json`, `summary.txt`,
`cycles.csv`, `sessions.csv`, `fields.csv`, `daily.csv`, `reused_cycle_ids.csv`.
No complete raw waveform export was supplied. Do not treat this report as a
backup or as enough data to inspect pressure/temperature curve shapes.

- Collection interval: 2026-10-13 13:36:25.724752–13:36:38.477376 UTC.
- Report status COMPLETE; all five audited queries complete, no warnings.
- Database/container: `sensor_data` / `influxdb`, server InfluxDB 1.8.10,
  image `influxdb:1.8`.
- Reported script SHA-256:
  `f7f6c32724cf8da839626108051c69a92ac423594ef2af32f6302a7828bb9890`.
- Supplied `report.json` SHA-256:
  `a1f9a8c75c9487522b0fdf5ab4d132d7e69a55fdc786af0303c7b893bdb5a823`.
- Current local script hash differs; comments and/or transfer line endings can
  affect this. Record the report's hash rather than claiming exact source identity.
- Report and CSV totals, cycle membership, field presence and completion flags
  were independently cross-checked in memory. This verifies internal consistency,
  not the absence of data missing before storage.
- Existing 46 source/asset fingerprints matched before this follow-up. Revisited
  acquisition/cycle/Stop paths, sibling DAQ reader, conversions/configuration,
  publication/spool, Node-RED and Grafana queries plus the local reference notes.
- No server connection, MQTT message, hardware experiment, migration or deployment
  was performed by the assistant. This assessment uses the user-supplied snapshot.

## Observed database

| Item | Observed |
| --- | --- |
| Scope | One measurement, `autogen.sensor_data`; only one retention policy |
| Retention | `duration=0s` (unlimited), shard groups 168 h, replicaN 1 |
| Stored points | 45,447 timestamped rows; 318,129 sensor values across seven channels |
| Machines/sessions/series | `55t` only; three sessions; three series |
| Cycles | 29, numbered 3–31 inclusive; no reused IDs across supplied sessions |
| Date range | 2026-08-04 10:22:49.691369500–13:06:51.233424000 UTC |
| Fields | Seven current CH fields, `cycle_num`, `t_ms`; all declared float |
| Tags | `machine_id`, `session_id`; no cycle tag or field/tag collision |
| Coverage | Every field/tag present on all rows; no nonfinite values |
| Timing identity checks | No duplicate timestamps, backwards `t_ms`, missing identities or multi-series cycle groups |
| Data/WAL disk probes | 2,128 KiB / 24 KiB (~2.08 MiB data) |
| Container observation | 77.5 MiB memory, 0.10% CPU before scan; not a workload benchmark |

The snapshot is from October but all stored samples are from August 4. If later
uploads were expected, finding that ingestion/history discrepancy becomes the
first task. Absence of cycles 1–2 does not prove a loss: counter history and
earlier deletion/import activity are unknown. The report covers this database,
not every database or service on the server.

Per-session counts: `20260804_122240` = 8,978 rows / cycles 3–6;
`20260804_130752` = 23,918 / cycles 7–23;
`20260804_142025` = 12,551 / cycles 24–31.
Session labels reflect local naming; UTC timestamp differences alone do not
establish clock errors.

## Timing evidence

- Per-cycle samples: median 1,174; min 200; max 7,176.
- Observed spans: median 5.843 s; min 1.991 s; max 122.740 s.
- Per-cycle stored effective rates: median 219.947 Hz; min 58.457; max 244.457.
- Positive adjacent intervals: 45,418; min 0.0442 ms; mean 6.82081 ms;
  max 119.0024 ms. Aggregate median ~4.600 ms and p95 ~16.648 ms are sampled
  estimates, unlike exact counts/extrema and the 29-cycle median.
- 3,879 intervals under 1 ms (8.541%); none above one second.
- Maximum mismatch between absolute timestamp differences and `t_ms`
  differences: ~1.4 microseconds. Millisecond-scale gaps are present in both
  time representations; changing timestamp precision alone will not address them.
- Cycle 5 is the largest concern: 122.740 s, 7,176 rows, 58.457 Hz, maximum gap
  119.0024 ms. Adjacent cycles 3, 4, 6 are all ~100 Hz. This is consistent with
  host delays/backlog and the existing >100 s lag concern, but does not establish
  the exact cause or historical lost-sample count.

These are rates of stored samples, not independent measurements of hardware
clock rate or MQTT arrival throughput. No settings, raw scan sequence numbers,
historical source revision or queue counters were recorded for these captures.

## New protocol finding: the Hz setting is a divisor

`config_window.py:159` labels the entry "Sample Rate (Hz)"; the config stores
`sample_rate_hz=6000`. `main.py` passes it unchanged into `Daq_serial.srate`;
the sibling driver sends `srate 6000` directly (`daq_serial.py:289`).

DATAQ's [instrument protocol, p.47](https://www.dataq.com/resources/pdfs/misc/Dataq-Instruments-Protocol.pdf)
defines the DI-4108 nominal per-channel rate as
`60,000,000 / (srate * dec * deca)`.
Current defaults therefore request `60,000,000 / (6000 * 100 * 1) = 100 Hz`
per channel. The UI currently exposes a protocol divisor under a Hz label.
This is a code/protocol finding, not a physical rate measurement.

Correct the setting contract: accept actual desired Hz, calculate and validate
supported device parameters, display the achieved nominal rate, and record both
the requested rate and actual protocol parameters in metadata. Preserve the
existing nominal hardware behavior when migrating old settings. Do not simply
replace the current value with 100 while leaving the driver call unchanged.
Do not apply today's defaults retroactively to the August sessions.

## Recommended storage direction

For the stated goal of filtering/comparing waveforms by material, batch, mold,
settings and quality, use PostgreSQL as the target model for the next feature
stage. The observed data volume gives no reason for an emergency performance
migration. Keep the running Influx path until the replacement is checked.

- One `cycles` row per cycle: identity, frozen settings/context, observed and
  trigger lifecycle times distinguished, sample count, acquisition status.
- Many `cycle_samples` rows linked to that cycle, with sample index, original
  timestamp/relative time and the measured channels. Avoid one table per cycle.
- Core searchable metadata as typed columns; optional evolving settings as a
  structured snapshot. Preserve channel names/units/calibration provenance when
  channel configurations vary; this is still a design choice to finalize.
- Use relational joins for category-filtered curves and foreign keys for sample
  ownership. PostgreSQL's [joins](https://www.postgresql.org/docs/current/tutorial-join.html),
  [foreign keys](https://www.postgresql.org/docs/current/tutorial-fk.html), and
  [JSON types](https://www.postgresql.org/docs/current/datatype-json.html) support
  this combination.
- Plain PostgreSQL is a reasonable starting point at the observed scale.
  Reassess Timescale/partitioning using actual planned throughput and retention;
  [hypertables](https://www.tigerdata.com/docs/learn/hypertables/understand-hypertables)
  add time partitioning but are not required to perform these joins.
- Avoid permanent split ownership where metadata is in PostgreSQL but raw samples
  remain only in Influx unless workload evidence justifies the integration cost.
- Current InfluxQL lacks joins ([reference](https://docs.influxdata.com/influxdb/v1/query_language/spec/)).
  A second measurement is useful storage but does not itself enable relational
  metadata-to-waveform filtering. Flux can join, so do not say all InfluxDB
  versions/query languages are incapable of it. Switching query languages is a
  separate engineering change, not a free feature of the current dashboards.
- Keep Grafana for completed-cycle plots; its [PostgreSQL data source](https://grafana.com/docs/grafana/latest/datasources/postgres/)
  supports SQL/table/time-series queries. Rewrite data-source queries and retain
  relative-time XY plotting. A custom analysis application can wait until the
  interaction requirements exceed dashboard functionality.

Decision relies on the user's cross-linking requirement. Future production
scale/retention and whether August-only history was expected were asked but had
not been answered when drafting this note; do not treat unknown future scale as
measured by this small lab snapshot.

## The two proposed changes

**Rename `cycle_num` to `cycle_id`: yes, bundle with the schema change.**
Current Python/CSV already use that name; no historical cycle tags/types need
untangling in this snapshot. All observed values are integral although stored
as floats. A numeric PostgreSQL integer column is appropriate. If retaining
Influx, keep the field's numeric role, coordinate writer/dashboard changes and
an explicit history migration or compatibility path; do not silently strand old
rows. Never infer global uniqueness from the name: the current counter is one
file per checkout, and session IDs have second resolution. Use a scoped key
including machine/session/cycle, with collision-resistant new session identity,
or an explicit unique acquisition key. `session_cycle` remains the human-relative
number and should be transmitted explicitly if exact continuity matters.

**Per-cycle metadata: yes, highest feature value.** Capture immutable settings
at start: material grade/batch, mold, setpoints, machine, actual DAQ parameters,
channel definitions/units, conversion calibration, trigger mode and relevant
rheology geometry/software version. Separate measured temperatures from their
setpoints. Add completion/abort state and separately assessed part quality;
allow unknown and absent-part cases. Later outcomes can be appended/updated
without rewriting historical settings. Reuse operator inputs until they change.

Metadata must travel with offline storage/retries and CSV exports too. Current
Node-RED coerces every non-META property to a numeric field; adding strings to
the existing sample object will not preserve the proposed metadata correctly.
Define a versioned cycle envelope with metadata, samples and expected count,
then update ingestion intentionally.

## Engineering priorities

1. **Capture fidelity and timing.** Correct the rate/divisor contract. The sibling
   driver's `collect_data_binary1` drains all full scans but returns only the
   last; change the acquisition contract to preserve all scans in batches, with
   explicit accounting and timing. `binary2` is not a drop-in fix: it returns a
   flat multi-scan tuple. The app currently timestamps host reads. Keep display
   downsampling separate from stored acquisition; bound ghosts/plot history,
   inspect queue backlog and replace broad exception swallowing. Validate with
   representative short and >100 s captures. Existing data cannot prove which
   historical software/config produced each timing pattern.
2. **Local durability and cycle lifecycle.** Completed cycles first enter RAM;
   publisher writes disk only after failure and removes retries after broker
   ACK, not database commit. Save is manual. Persist a recoverable local record
   before delivery, preserve destination/identity in retries, make ingestion
   idempotent, distinguish queued/broker-acked/database-stored, and stop/finalize
   acquisition before publisher shutdown. Capture stopped/aborted cycles with a
   separate status instead of silently excluding them from the cloud; trigger
   blips may remain discarded under a deliberate policy. The time limit currently
   tests cycle-relative X, so it does not enforce overall session duration.
3. **Reproducibility and calibration.** Freeze config per acquisition. The dialog
   reloads defaults and edits are transient. Input ranges are configurable but
   conversion still assumes 10 V full scale (`main.py:121`, `raw_to_volts`). Fix
   range-aware conversion or restrict unsupported ranges until it exists; the
   present checked-in 10 V configuration is not evidence of bad historical
   calibration. Small temperature values/negative pressures alone cannot prove
   sensor failure; snapshot lacks validity/calibration/machine-state metadata.
4. **Relational schema + coordinated migration.** Implement metadata/identity
   together with the PostgreSQL target if cross-linking is confirmed. Keep the
   ingestion path simple; Node-RED can remain if it writes validated cycle batches
   transactionally, or a small ingestion component can own that responsibility.
5. **Dashboard cycle selection.** Current max-minus-N numeric filter is not a
   query for the N latest actual cycles and partitions only by cycle number.
   Use explicit scoped cycle selection/order by recorded time with bounded
   queries. The checked-in dashboard polls every 5 s; deployed settings and
   variable refresh behavior were not inspected. Periodic queries follow the
   completed-cycle upload, not per-sample streaming to Grafana.

Conditional hardware priority: if `Machine mold position` is in use, resolve the
existing project note about amplifier reset/operate being inverted relative to
injection before trusting pressure curves. Software polarity inversion cannot
verify amplifier state. No wiring inspection was done here; default is Inductive.

## Migration implications and verification boundary

A later implementation needs a full raw export/backup (the supplied diagnostic
is insufficient), schema constraints/indexes, metadata capture, publisher and
local export changes, transactional/idempotent ingestion, and Grafana SQL/data
source changes. Import existing rows preserving original timestamps/values and
scoped identities. Create 29 legacy cycle records with unknown metadata; never
populate historical material/settings from today's defaults. Distinguish observed
sample range from true trigger start/end. Preserve original integer ns separately
if using a time type with lower precision, and use sample index for identity.

Compare 45,447 samples, 318,129 sensor values, 29 cycles, each cycle's counts,
timestamps and values against the source before cutover. Exercise duplicate
delivery, outage/retry, settings changes and aborted cycles on isolated data.
Keep original Influx history until verified. No need to build a full recipe/ERP
system or replace the GUI before implementing this small model.
