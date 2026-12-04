# Vendor datasheets and manuals

Original vendor documents for the hardware this app reads, supplied by the user
on 2026-12-04 and stored **unmodified** (only renamed to `vendor_model_kind.pdf`).
Page numbers below are PDF pages, not printed page numbers. Each row says what
the document fixes for *this* project; the code remains authoritative for what
the software does.

| File | Device | What it backs in this repo | Pages to read |
| --- | --- | --- | --- |
| [dataq_DI-4108_datasheet.pdf](dataq_DI-4108_datasheet.pdf) | DATAQ DI-4108 USB DAQ, 16 pp. | ±10 V range enforced on every analog channel; 12–16-bit resolution vs. sample rate; D0–D6 digital inputs used for the cycle trigger (D4 by default) | p1 features; p4 terminal map (D0 WinDaq events, D1 remote start/stop, D4–D5 general purpose, D6 external trigger); p5 scan list; p6 resolution vs. rate; p8–9 digital port wiring, internal pull-up, dry-contact use; p15 digital input specs |
| [futaba_EPT-001_amplifier_instruction_manual.pdf](futaba_EPT-001_amplifier_instruction_manual.pdf) | Futaba EPT-001 resin-temperature amplifier (voltage output) + EPT-JB001 pre-amplifier, 14 pp. | `T_futaba` conversion `deg_per_volt = 100` (1 V = 100 °C); valid range 60–430 °C, the `futaba_range_c = [60, 430]` filter applied to new captures | p3 measuring range; p5–6 voltage output (1 V per 100 °C); p7 pre-amp protection: outside 0–50 °C ambient the output is forced to **0 V**; p8–9 amplifier trigger input (mould-closing signal for per-shot correction); p10–11 sensitivity setting; p12 reading example; p13 specifications |
| [futaba_EPSS-ZL_sensor_precautions.pdf](futaba_EPSS-ZL_sensor_precautions.pdf) | Futaba EPSS-ZL infrared resin-temperature sensor, 2 pp. | Installation limits and the 60–430 °C measurable range | p1: 150 MPa max pressure, ≥ 50 mm cable bend radius, sensitivity must be set on the amplifier (EPT-001 p10) |
| [kistler_6182D_cavity_pressure_sensor_datasheet.pdf](kistler_6182D_cavity_pressure_sensor_datasheet.pdf) | Kistler 6182D cavity-pressure sensor (Ø 2.5 mm front), 7 pp. | `P_kistler` sensitivity `s0`/`s1` (nominal ≈ −2.5 pC/bar, unified ±3 %); 0–2000 bar range | p1 technical data (range, 2500 bar overload, sensitivity, temperatures); p2 compatible cables/amplifiers; p3 cable/connector variants |
| [kistler_5159A_charge_amplifier_datasheet.pdf](kistler_5159A_charge_amplifier_datasheet.pdf) | Kistler 5159A multichannel charge amplifier for injection moulding, 9 pp. | `P_kistler` `Qmax = 20000` pC (Range I); 0–10 V analog output into the DAQ; Operate/Reset input driven by the trigger relay | p1 variants (analog vs. EUROMAP 75); p2 measuring ranges, analog output, digital inputs; p3 control logic: **Operate = High, Reset = Low**, Range I 20 000 pC = Low, Range II 5 000 pC = High; p7 DB-25 pinout (1–4 signal out, 14 signal GND, 18 common control, **19 Operate**, 22–25 Range II per channel) |
| [kistler_M12_proxy_trigger_input.pdf](kistler_M12_proxy_trigger_input.pdf) | Kistler note "Use Proxy Trigger Input on M12" (5070A / 5080A / 8081A), 2 pp. | Reference for wiring the **inductive** (proximity) trigger sensor | p1 M12 pin map: pin 4 = proxy trigger (24 V input), pin 6 = GND out, pin 7 = 24 V out; p2 use pin 4 as input, power from 6/7 |

## How the code uses these numbers

- **Kistler:** `bar = raw × (Qmax / s) / 32768` (`config_window.py` tooltip,
  `config/daq_config_defaults.json` → `conversion.P_kistler`). `Qmax` is the
  5159A range in pC, and `s` is the sensor sensitivity in pC/bar. The configured
  `s0 = 2.500` and `s1 = 2.508` are per-sensor values. Individual Kistler calibration
  certificates are **not** in this folder.
- **Futaba:** `°C = volts × deg_per_volt`, with `deg_per_volt = 100` from EPT-001.
  An EPT-001 reading of 0 V can mean the pre-amplifier protection cut-out (p7),
  not a real temperature. The 60–430 °C filter therefore drops it.
- **Trigger relay:** per [CLAUDE.md](../../CLAUDE.md), one relay both takes
  the 5159A out of reset (pin 19 Operate) and closes the dry contact the DI-4108
  reads on a D pin. The DI-4108 inputs are pulled up internally and register a
  pull to GND.

## Notes and gaps found while indexing (2026-12-04)

- The DI-4108 datasheet (p15) gives TTL thresholds (2.4 V high / 0.8 V low).
  It lists a **25 V dc absolute maximum** for the digital ports. It lists the
  4.7 kΩ internal pull-up under count/rate inputs. CLAUDE.md says a 10 V machine
  signal "overdrives a 5 V pin". This datasheet does not support that wording. The
  opto/SSR is still needed because a sourcing output cannot pull the input to GND.
- With `Qmax = 20000` pC and ≈ 2.5 pC/bar, 10 V corresponds to about 8000 bar.
  The 6182D only measures up to 2000 bar. Range II (5000 pC) would put 2000 bar at
  full scale. The user keeps Range I. The effects, the wiring (add +24 V to pins
  22/23) and the verification steps are in
  [configuration-and-hardware.md](../configuration-and-hardware.md#kistler-charge-amplifier-range-range-i-current-vs-range-ii-documented-option).
- There is no Futaba sensor specification sheet beyond the precautions page.
  There are also no Kistler calibration certificates and no datasheet for the
  inductive sensor itself.

## Integrity (SHA-256 of the files as supplied)

```
ff4e65710a49ac97546220115b8ffefcdaa006d0b85fb41c87981be59ad04ffa  dataq_DI-4108_datasheet.pdf               (was di-4108-usb-data-acquisition.pdf)
e99970d086dabe994fb09fce72fa31927279b8a8d39c3862e449d34c5fe8cdef  futaba_EPT-001_amplifier_instruction_manual.pdf (was EPT001_Instruction_Manual_EN_S.pdf)
0d92880a189b0ec47c98d30eb88b2b0e62ff17f3fe84e6e0b35839a313a93d44  futaba_EPSS-ZL_sensor_precautions.pdf     (was EPSSZL_Precautions_on_using_the_sensor_EN_S.pdf)
49459709a5d41754f62e468a4e006bf3549a947a06b6a5758017e5a26d587113  kistler_6182D_cavity_pressure_sensor_datasheet.pdf (was sensor presion.pdf)
feafa29412bc086336433f7516806d31840a5462738c3a4c27da404edda3649e  kistler_5159A_charge_amplifier_datasheet.pdf (was charge amplifier.pdf)
7750fda489431de5515ff52321af10d9542f73f9557d752a6679aab926377383  kistler_M12_proxy_trigger_input.pdf       (was switch.pdf)
```
