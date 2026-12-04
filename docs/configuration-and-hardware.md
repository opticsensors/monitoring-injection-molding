# Configuration, conversion and hardware boundary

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


Sources: [config.py](../config.py), [JSON defaults](../config/daq_config_defaults.json),
[config_window.py](../config_window.py), [sensor_types.py](../sensor_types.py),
`MainWindow.convert_voltage_to_units`, `read_trigger_high`, and external
`../daq_connectivity/daq_connectivity/daq_serial.py`. Vendor documents for the
DAQ, Futaba and Kistler chains, with the pages that back each conversion
constant, are indexed in [datasheets/README.md](datasheets/README.md).

## Configuration precedence and persistence

`CONFIG_DEFAULTS` loads once when `config` is imported. Built-ins are overlaid
with `defaults.update(loaded)`: this is a **shallow merge**. A JSON `conversion`
object replaces the entire built-in conversion object; consumers then use
their own per-key fallbacks. Parse/read failure prints an error and retains
built-ins. There is no schema validation of the loaded JSON itself.

Window construction copies defaults. Every Configuration click creates a fresh
dialog from `CONFIG_DEFAULTS`, not from the window's last accepted edits.
Accept emits a dict; `cnfg_Sig_Received` updates runtime state. It does not write
JSON or mutate `CONFIG_DEFAULTS`. Editing the file while the process is running
does not reload it. Restart for file edits to take effect.

## Current defaults versus fallbacks

| Setting | Checked-in JSON | Behavior / fallback |
| --- | --- | --- |
| `monitoring_time_s` | 400 | Built-in 300; cycle-mode limit is relative to a cycle, see acquisition notes. |
| `channels` | `[0,1,2,3,5,6,7]` | CH4 omitted. Arrays align by position, not by channel number. |
| `channel_types` | T, T, P, P, machine P, flow, position (full codes below) | Registry supplies labels/categories/units. |
| `voltage_ranges` | Seven `10` values | App enforces ±10 V for each selected channel; other configured values are normalized with a warning. Shared driver still supports other ranges. |
| `sample_rate_hz` | 6000 | Misnamed: passed unchanged as DATAQ `srate` divisor, not Hz. Nominal rate with current dec/deca is 100 Hz per channel; see protocol finding below. |
| `decimation` | 100 | Driver `dec`; `deca=1` is fixed in app. Measure actual delivered scan rate. |
| `display_points` | 1600 | Continuous display only; current implementation retains 1601. |
| `plot_refresh_rate_ms` | 50 | Plot data refresh target ~20 Hz, not an acquisition rate. |
| `separate_plots` | false | Mold shared dual-axis layout; true means per-channel grid. |
| `machine_layout` | `shared` | Three axes; `separate` makes per-channel grid. |
| `plot_channels` | All configured analog channels | Plot selection only. |
| `mqtt_enabled` | false | Automatic upload off; manual Send can still initialize publisher. |
| `machine_id` | `55t` | Built-in `160t`; topic and payload ID use runtime selection. |
| `min_cycle_s` | 2.0 | Built-in 1.0; JSON only, not a dialog field. |
| `inter_cycle_gap_s` | 0.5 | Not in config.py's built-ins; MainWindow fallback 2.0; JSON only. |
| `trigger_mode` | `Inductive` | Other modes listed below. |
| `digital_map` | D4=`trigger`, others=`none` | Exactly one input for non-None mode. |
| `viscosity` | `L_mm=100.0`, `Rc_mm=1.5` | JSON only, per-key GUI fallback same; no stored area constant. |

The dialog's emitted dict omits `min_cycle_s`, `inter_cycle_gap_s`, `viscosity`,
and `deca`; existing window values remain in force when accepting it.

## Channel conversions and units

The registry is the naming/unit/category authority. Calibration is currently
per sensor **type**, except alternating Kistler sensitivities. The registry
does not itself execute the conversions.

Let `raw` be signed ADC counts, `V = raw * 10 / 32768`, and `mV = V * 1000`.

| Hardware channel | Type / category | Unit | Current formula |
| --- | --- | --- | --- |
| CH0, CH1 | `T_futaba` / `temp` | °C | `V * 100`, editable `deg_per_volt`. |
| CH2 | `P_kistler` / `moldP` | bar | `raw * (20000 / 2.500) / 32768`. |
| CH3 | `P_kistler` / `moldP` | bar | `raw * (20000 / 2.508) / 32768`. |
| CH5 | `P_machine` / `machine` | bar | `0 + mV / 20`. |
| CH6 | `vel_screw` / `machine` | cm³/s | `0 + mV / 100`; machine reports volumetric injection flow, not mm/s. |
| CH7 | `pos_screw` / `machine` | mm | `0 + mV / 100`. |

Kistler `s0`, `s1` alternate by position among pressure channels, independent
of hardware channel number. A third pressure channel uses `s0` again. A zero
sensitivity is silently replaced with 1.0 in conversion. Machine zero
resolution yields only `initial` in the runtime fallback, though the dialog
rejects zero resolution. Missing machine resolution falls back to 10, whereas
the JSON supplies 20/100/100. Unknown types fall through to raw counts.

As of 2026-10-26, this app enforces ±10 V in defaults, active configuration and
the read-only range cells in the GUI. `raw_to_volts` and the Kistler conversion
retain that calibration. Non-10-V file settings are normalized with a warning;
the original file is not rewritten. Other input ranges are outside this app's
scope, while the shared driver retains its multi-range support for other apps.
The sampling field/logs now say **Sampling divisor (srate)**; the legacy
`sample_rate_hz` key, numeric settings and DAQ commands remain unchanged.

`none` has category `None` and is excluded from acquisition by the dialog.
`trigger` has category `trigger`, is digital-only, and is absent from analog
dropdown choices. A hand-edited JSON bypasses some UI restrictions.

## Kistler charge-amplifier range: Range I (current) vs Range II (documented option)

**Status (2026-12-04): the user keeps Range I / `Qmax = 20000`. Readings have been
correct. Range II is documented as a future option only; nothing was changed.**

Sources: [5159A datasheet](datasheets/kistler_5159A_charge_amplifier_datasheet.pdf)
p2 (ranges, output noise, drift), p3 (control logic) and p7 (DB-25 pinout).
Also [6182D datasheet](datasheets/kistler_6182D_cavity_pressure_sensor_datasheet.pdf)
p1 (≈2.5 pC/bar, 0–2000 bar, 2500 bar overload). The wiring is from the user's
schematic [figures/circuit3.png](../figures/circuit3.png).

### Why the amplifier is in Range I today

The 5159A analog variant (`5159A...1...`, DB-25) has these pins wired:

| Pin | Function | Current wiring |
| --- | --- | --- |
| 1, 2 | Signal out Ch1, Ch2 (cavity pressure) | Ch1 → DAQ CH4 `P2_kistler`, Ch2 → DAQ CH3 `P1_kistler` (1-based labels in the schematic) |
| 6 | Supply +18…30 V | +24 V |
| 8 | Supply GND | 0 V |
| 14 | Signal GND (analog-output reference) | 0 V |
| 18 | **Common control**: reference for *all* control inputs | 0 V |
| 19 | Operate (High) / Reset (Low) | Main relay NO 14, 10 kΩ pull-down to 0 V |
| 22–25 | Range II for Ch1–Ch4 (High = 5000 pC, Low = 20000 pC) | **unconnected → Low → Range I** |

Pin 18 is at 0 V, so each control input is active when it receives 24 V. Pin 19
already works this way. Pins 22/23 are unconnected, so both pressure channels
are in Range I (20 000 pC). This matches `conversion.P_kistler.Qmax = 20000`.

### Effect of each range

Chain: `pC = bar × ≈2.5`, `V_out = 10 V × pC / Qmax`; the DAQ reads ±10 V at
16 bits (≈0.305 mV/count).

| | Range I, `Qmax = 20000` (current) | Range II, `Qmax = 5000` |
| --- | --- | --- |
| 10 V corresponds to | ≈ **8000 bar** | ≈ **2000 bar** (= sensor maximum) |
| Volts per bar | 1.25 mV/bar | 5 mV/bar (4×) |
| DAQ quantization step | ≈ 0.24 bar | ≈ 0.06 bar |
| Amplifier output noise (spec max 10 mVpp, 0.1 Hz–1 MHz) | ≈ 8 bar pp | ≈ 2 bar pp |
| Drift (< ±0.05 pC/s) and reset→operate jump (< ±2 pC) | ≈ 0.02 bar/s, < 0.8 bar | same: these are charge-referred, independent of range |
| Headroom | Very large: the sensor only reaches 2000 bar | None: anything above ≈ 2000 bar clips (~10.3 V overload) |

How to read the comparison:

- **Peaks and overall curve shape:** no practical difference. Sensor linearity
  (≤ ±1 % FSO = ±20 bar) and sensitivity tolerance (±3 %) are far larger than
  the quantization step in either range.
- **Low pressures:** Range II has better signal quality. Noise and EMI enter in
  volts between the amplifier and the DAQ, so in bar they are 4× smaller in
  Range II. This matters most when the signal is small: melt-front arrival at each
  sensor, curve tails, and so the **Δt used for the apparent viscosity**. The
  10 mVpp figure is a broadband maximum; in-band noise after DAQ filtering is
  lower.
- **Cost of Range II:** loss of headroom. Peaks above 2000 bar would clip.

### How to switch to Range II (if ever decided)

**Do not move any existing pin.** Only **add** two wires:

1. **+24 V (permanent, not via the relay) → pin 22** (Range II Ch1).
2. **+24 V (permanent, not via the relay) → pin 23** (Range II Ch2).
3. Leave pins 24/25 alone, and leave 6, 8, 14, 18 and 19 exactly as they are.
4. Set `conversion.P_kistler.Qmax = 5000` in the configuration. `s0`/`s1` stay
   unchanged. One `Qmax` covers both pressure channels, so both must change range.

Do not move pin 18 or pin 19:

- **Moving pin 18 (common) to 24 V** inverts the logic of every control input,
  so Operate/Reset on pin 19 would work backwards.
- **Moving pin 19 to 22/23** removes Operate/Reset control. The amplifier would
  no longer discharge between cycles and would accumulate drift.

Risks and checks:

- **Wiring and `Qmax` must change together.** If only one changes, every pressure
  comes out **4× wrong** with no error message. Stored history is unaffected: CSV
  and MQTT samples are saved already converted to bar.
- Confirm the type on the amplifier label is the analog DB-25 variant. The
  datasheet also allows customer-specific control potentials.
- Verify the switch in two steps. First add the wires but keep `Qmax = 20000`,
  then record one cycle. Pressures should read about **4× higher** than usual,
  which proves the amplifier changed range. Then set `Qmax = 5000`. If readings
  stay the same, the range did not change.
- Before deciding, check that the observed peak pressures in this mould stay well
  below 2000 bar. Also measure the baseline noise of `P_kistler` before injection
  in an existing CSV. If its standard deviation is about 1 bar or less, Range II
  gains little.

## Dialog layout and validation

DAQ tab: duration/sampling divisor/decimation; CH0–CH7 Type + fixed ±10 V range table; D0–D6
digital table. Display tab: point cap, refresh, mold/machine layouts and plot
checkboxes, trigger mode, MQTT toggle and Machine ID (`160t` or `55t`, plus an
existing custom default if present). Conversion tab: Futaba factor, Kistler
s0/s1/Qmax, machine initial/resolution rows in P/flow/position order.

Checks: numeric parsing; at least one analog channel; enforced ±10 V input range;
points 10–2000; refresh 10–1000 ms; no more than one
trigger input; one trigger required in any active mode; nonzero machine
resolutions. It does **not** validate positive duration/rate/decimation,
finite float values, positive sensitivities/Qmax, or consistency of manually
edited JSON arrays. The window is modal and hides the unused `?` title button.

Plot checklist state is retained by physical channel while changing types in
the dialog. Newly enabled channels default to plotted. Type `none` removes a
channel from acquisition; unticking its Display box merely hides its plot.

Legacy normalization: analog `T -> T_futaba`, `P -> P_kistler`, `I -> none` in
the dialog; digital `Inductive`, `Machine_signal`, `I -> trigger`; modes
`Machine` and `Machine_signal -> Machine signal`; unknown mode becomes `None`.
Not all analog normalization is applied on direct MainWindow construction.

## Trigger and relay model

Modes: `None`, `Inductive`, `Machine signal`, `Machine mold position`, `Manual`.
Every non-None mode reads the lowest D0–D6 entry normalized to `trigger`.
`digital_bit('Dn') = 8+n`, so D4 is bit 12, D5 bit 13. With `None`,
`trigger_bit_index` returns None even if D4 stays mapped.

`read_trigger_high` evaluates the selected bit and flips it only for
`Machine mold position`. Downstream True always means cycle active. Its old
`ypoints_raw` and `prev_high` arguments are unused compatibility surface.

Project hardware notes (not remeasured in this review): digital inputs idle
HIGH via pull-ups, and need a dry contact to GND. Main relay spare pole COM 21 /
NC 22 grounds the input when released and opens when energized. Manual switch,
inductive source via auxiliary relay, and machine source via SSR feed the same
24 V relay coil in parallel. The relay also controls the Kistler reset/operate
window. Do not treat selecting a trigger label as selecting independent wires.

The active-LOW mold-position mode was introduced to try a signal energized
during mold-open. Existing project notes flag an unresolved hardware issue:
if that same coil gates the amps, they can remain reset during injection.
Software polarity inversion cannot recover pressure lost at the amplifier;
the documented proposed hardware solution inverts ahead of the coil. Consult
the actual wiring/README diagrams before drawing electrical conclusions.

Useful raw reference words from the project: all D0–D6 high = `0x7F00`;
D4 grounded = `0x6F00` (28416); D5 grounded = `0x5F00`. A digital-looking word
appearing in an analog slot is a scan-alignment clue, not conclusive by itself.

## External driver implementation inspected

`daq_connectivity` version metadata `0.0.1`, editable from the sibling checkout,
commit `c5287a87969f0969c609c78e6290ee8ccf34021b`; it was clean at review time.
Its public import is `from daq_connectivity.daq_serial import Daq_serial`.

- Builds analog scan config words from physical channel plus range bits;
  appends digital scan config `8` when enabled. Scan length is `2 * word_count`
  bytes; default seven analog + digital = 16 bytes, eight + digital = 18.
- Discovers the first serial port whose HWID contains `VID:PID=0683`; there is
  no user choice between multiple DATAQ devices. Existing open handle is reused.
  Binary timeout is 0.5 s, configured baud rate 115200.
- `config_daq` polls discovery every 5 s indefinitely if no device appears.
  App stop flags cannot cancel that inner driver wait.
- Stops/drains, queries identity, sends echo-paced `encode`, sequential `slist`,
  `srate`, `dec`, `deca`, and packet size `ps`. Selects smallest `16 << ps` large
  enough for a full scan, up to ps 7. Echo receipt is waited for, not fully
  validated as an acknowledgement of the requested setting.
- Binary setup verifies the stream for 1.5 s (minimum 10 scans), permitting
  at most 10% digital-like analog scans and 5% bad digital slots; retries up
  to three times. These are heuristics based on high-byte-only values >=0x1000.
- `align_stream` uses the digital word as a marker, scores word-aligned offsets,
  consumes through a scan boundary. Analog-only streams have no alignment step.
  Marker heuristics can be affected by real analog values or many grounded bits.
- `collect_data_binary1` drains every whole buffered scan and returns **only
  the newest scan** as signed 16-bit words. Intermediate scans are lost under
  backlog. This fixes oldest-scan latency, not lossless capture.
- `collect_data_binary2` returns one flat tuple for **all words from all scans**.
  It is not a drop-in lossless alternative for the app's one-scan queue contract.
- `stop_scan` stops/drains without closing; `close_serial` stops/drains then
  closes. Never blindly close/reopen on Next: Windows handle release was a
  previously documented source of Access Denied errors.

The driver files' hashes are included in the local snapshot. This is a boundary
review, not a claim that its example scripts or hardware protocol were fully
audited. The 2026-10-13 database follow-up checked the manufacturer's protocol
rate formula: DI-4108 nominal rate per channel is
`60,000,000 / (srate * dec * deca)`, so current defaults request 100 Hz. This
resolves the parameter semantics but is not a hardware timing measurement.
See [the assessment and protocol source](database-assessment-2026-10-13.md).
