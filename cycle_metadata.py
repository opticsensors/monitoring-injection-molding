"""Cycle metadata and wire format. No hardware, network, or automatic capture archive.

Operator preferences and pending metadata edits are persisted automatically.
Waveforms retain the explicit Save lifecycle.
"""
from copy import deepcopy
import csv
import json
import math
from pathlib import Path
import re
import time
from uuid import uuid4

SCHEMA_VERSION = 1
FUTABA_RANGE_C = (60.0, 430.0)
# Add pressure settings here; keys are stable identifiers, labels can change.
PRESSURE_SETTINGS = (("limit", "Limit pressure (bar)"),)
SETTINGS_FILE = Path(__file__).parent / "data" / "run_setup.json"
EDIT_FIELDS = ("material", "mold_temperature_c", "melt_temperature_c", "injection_speed_mm_s", "machine_id")
EDITS_FILE = Path(__file__).parent / "data" / "pending_edits.json"


def optional_number(value, label, minimum=0):
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number or blank.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number or blank.") from None
    if not math.isfinite(number) or number < minimum:
        raise ValueError(f"{label} must be finite and at least {minimum}.")
    return number


def operator_settings(machine_id, material=None, mold_temperature_c=None,
                      pressure_settings_bar=None, injection_speed_mm_s=None, melt_temperature_c=None):
    machine = str(machine_id).strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", machine):
        raise ValueError("Machine ID: use 1-64 letters, numbers, dots, underscores or hyphens.")
    material = str(material or "").strip() or None
    if material and (len(material) > 200 or any(ord(c) < 32 for c in material)):
        raise ValueError("Material must be at most 200 characters, on one line.")
    pressures = pressure_settings_bar or {}
    return {"machine_id": machine, "material": material,
            "mold_temperature_c": optional_number(mold_temperature_c, "Mold setpoint", -273.15),
            "melt_temperature_c": optional_number(melt_temperature_c, "Melt setpoint", -273.15),
            "injection_speed_mm_s": optional_number(injection_speed_mm_s, "Speed (mm/s)"),
            "pressure_settings_bar": {key: optional_number(pressures.get(key), label)
                                      for key, label in PRESSURE_SETTINGS}}


def load_preferences(default_machine, path=None):
    path = Path(path or SETTINGS_FILE)
    if not path.exists():
        return operator_settings(default_machine)
    value = json.loads(path.read_text(encoding="utf-8"))
    return operator_settings(**value)


def write_json(path, value):
    """Atomic replacement for preferences and explicitly requested exports."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def identity(capture):
    return (capture["machine_id"], capture["session_id"], int(capture["cycle_id"]))


def new_measurements():
    return {"revision": 0, "update_id": str(uuid4()), "weight_g": None,
            "length_mm": None, "updated_at_ns": str(time.time_ns())}


def edit_measurements(previous, weight, length):
    result = new_measurements()
    result.update(revision=previous["revision"] + 1,
                  weight_g=optional_number(weight, "Weight (g)"),
                  length_mm=optional_number(length, "Spiral length (mm)"))
    return result


def new_review():
    return {"revision": 0, "update_id": "initial", "updated_at_ns": None,
            "excluded": False, "settings": {}}


def validate_review(review):
    if not isinstance(review, dict) or type(review.get("revision")) is not int or not 0 <= review["revision"] <= 9007199254740991:
        raise ValueError("Invalid correction revision.")
    if not isinstance(review.get("update_id"), str) or not 1 <= len(review["update_id"]) <= 100:
        raise ValueError("Invalid correction ID.")
    if review["revision"]:
        stamp = review.get("updated_at_ns")
        if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{1,19}", stamp) or not 0 < int(stamp) <= 9223372036854775806:
            raise ValueError("Invalid correction timestamp.")
    if type(review.get("excluded")) is not bool or not isinstance(review.get("settings"), dict):
        raise ValueError("Invalid cycle correction.")
    settings = review["settings"]
    if set(settings) - set(EDIT_FIELDS):
        raise ValueError("Unknown correction field.")
    normalized = operator_settings(**{"machine_id": "validation", **settings})
    if any(normalized[field] != value for field, value in settings.items()):
        raise ValueError("Invalid corrected setting.")
    return deepcopy(review)


def edit_review(previous, settings=None, excluded=None):
    if settings and set(settings) - set(EDIT_FIELDS):
        raise ValueError("Unknown correction field.")
    result = deepcopy(previous)
    if settings:
        normalized = operator_settings(**{"machine_id": "validation", **settings})
        result["settings"].update({field: normalized[field] for field in settings})
    if excluded is not None:
        result["excluded"] = excluded
    result.update(revision=previous["revision"] + 1, update_id=str(uuid4()), updated_at_ns=str(time.time_ns()))
    return validate_review(result)


def effective_settings(entry):
    return {**entry["capture"], **entry.get("review", new_review())["settings"]}


def review_message(entry):
    machine, session, cycle = identity(entry["capture"])
    return deepcopy({"schema_version": SCHEMA_VERSION, "kind": "review",
                     "machine_id": machine, "session_id": session, "cycle_id": cycle,
                     "review": entry["review"]})


def save_pending_edits(entries, path=None):
    """Persist edited metadata only, before reporting success to the operator."""
    pending = [deepcopy(e) for e in entries if e.get("local_review_edit") or e.get("local_measurement_edit")]
    write_json(path or EDITS_FILE, {"schema_version": 1, "kind": "cycle_metadata_export", "cycles": pending})


def load_pending_edits(path=None):
    path = Path(path or EDITS_FILE)
    return read_metadata(path) if path.exists() else []


def samples_for(capture, xdata, rows):
    if len(xdata) != len(rows) or not xdata:
        raise ValueError("A capture needs matching, non-empty time and sample arrays.")
    config = capture["config_snapshot"]
    names, indices = config["field_names"], config["saved_indices"]
    if not names or len(names) != len(indices) or len(set(names)) != len(names):
        raise ValueError("Invalid frozen channel configuration.")
    result = []
    previous = None
    for index, (x, row) in enumerate(zip(xdata, rows)):
        if not math.isfinite(float(x)) or x < 0:
            raise ValueError("Invalid sample time.")
        stamp = int(capture["base_time_ns"]) + round(float(x) * 1_000_000_000)
        if previous is not None and stamp <= previous:
            raise ValueError("Sample timestamps must be distinct and increasing.")
        previous = stamp
        sample = {"timestamp_ns": str(stamp), "time_s": round(float(x), 6),
                  "sample_index": index}
        for name, source_index in zip(names, indices):
            if source_index >= len(row) or not math.isfinite(float(row[source_index])):
                raise ValueError(f"Missing or non-finite sample for {name}.")
            sample[name] = float(row[source_index])
        result.append(sample)
    return result


def finish_capture(snapshot, session_id, session_cycle, cycle_id, session_ns,
                   start_s, end_s, xdata, rows, status="complete", reason="trigger"):
    snapshot = deepcopy(snapshot)
    # Freeze the write policy with the capture so old queued uploads/retries keep
    # their original waveform hash. MQTT samples remain finite, unchanged numbers.
    snapshot["config_snapshot"]["futaba_range_c"] = list(FUTABA_RANGE_C)
    capture = {"machine_id": snapshot.pop("machine_id"), "session_id": session_id,
               "cycle_id": int(cycle_id), "session_cycle": int(session_cycle),
               "mode": "cycle" if cycle_id else "continuous", "status": status,
               "reason": reason, "base_time_ns": str(session_ns + round(start_s * 1e9)),
               "trigger_start_ns": str(session_ns + round(start_s * 1e9)) if cycle_id else None,
               "trigger_end_ns": str(session_ns + round(end_s * 1e9))
                   if cycle_id and end_s is not None and status == "complete" else None,
               "timing_source": "host_elapsed", **snapshot}
    samples = samples_for(capture, xdata, rows)
    capture.update(first_time_ns=samples[0]["timestamp_ns"],
                   last_time_ns=samples[-1]["timestamp_ns"], sample_count=len(samples))
    capture["signal_peaks"] = {name: max((s[name] for s in samples
                                        if not name.endswith("_T_futaba") or
                                        FUTABA_RANGE_C[0] <= s[name] <= FUTABA_RANGE_C[1]),
                                       default=None)
                               for name in capture["config_snapshot"]["field_names"]}
    capture["recorded_duration_s"] = (int(capture["last_time_ns"]) -
                                     int(capture["first_time_ns"])) / 1e9
    entry = {"capture": capture, "measurements": new_measurements(), "delivery": "Not sent"}
    return entry, capture_message(entry, samples)


def capture_message(entry, samples):
    return deepcopy({"schema_version": SCHEMA_VERSION, "kind": "capture",
                     "capture": entry["capture"], "measurements": entry["measurements"],
                     "samples": samples})


def measurement_message(entry):
    machine, session, cycle = identity(entry["capture"])
    return deepcopy({"schema_version": SCHEMA_VERSION, "kind": "measurements",
                     "machine_id": machine, "session_id": session, "cycle_id": cycle,
                     "measurements": entry["measurements"]})


def export_metadata(path, entries):
    write_json(path, {"schema_version": SCHEMA_VERSION, "kind": "cycle_metadata_export",
                      "cycles": list(entries)})


def export_cycle_summary(path, entries):
    """Write effective settings and measurements; preserve excluded rows with a flag.

    Called inside the session export's staging directory. Unknown values become
    empty CSV cells; zero remains a real measurement. Names match the SQL catalog.
    """
    pressure_keys = [key for key, _ in PRESSURE_SETTINGS]
    fields = ["machine_id", "session_id", "cycle_id", "session_cycle", "material",
              "mold_temperature_c", "melt_temperature_c", "injection_speed_mm_s", "recorded_duration_s",
              *[f"pressure_{key}_bar" for key in pressure_keys],
              "weight_g", "length_mm", "mode", "acquisition_status", "acquisition_reason",
              "sample_count", "first_time_ns", "last_time_ns", "metadata_revision", "excluded", "review_revision"]
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for entry in entries:
            capture, measurements = entry["capture"], entry["measurements"]
            effective = effective_settings(entry)
            row = {name: effective.get(name) for name in fields}
            row.update(weight_g=measurements.get("weight_g"),
                       excluded=entry.get("review", new_review())["excluded"],
                       review_revision=entry.get("review", new_review())["revision"],
                       length_mm=measurements.get("length_mm"),
                       metadata_revision=measurements["revision"],
                       acquisition_status=capture["status"],
                       acquisition_reason=capture.get("reason"))
            for key in pressure_keys:
                row[f"pressure_{key}_bar"] = capture["pressure_settings_bar"].get(key)
            writer.writerow(row)


def read_metadata(path, *, with_source=False):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION or data.get("kind") != "cycle_metadata_export":
        raise ValueError("This is not a supported cycle metadata export.")
    entries = data.get("cycles")
    if not isinstance(entries, list):
        raise ValueError("Missing cycles list.")
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("capture"), dict) or not isinstance(entry.get("measurements"), dict):
            raise ValueError("Invalid cycle metadata entry.")
        capture, measurements = entry["capture"], entry["measurements"]
        if type(capture.get("cycle_id")) is not int or not 0 <= capture["cycle_id"] <= 9007199254740991:
            raise ValueError("Invalid cycle number.")
        for name, limit in (("machine_id", 128), ("session_id", 200)):
            value = capture.get(name)
            if not isinstance(value, str) or not 1 <= len(value) <= limit or any(ord(ch) < 32 for ch in value):
                raise ValueError(f"Invalid {name}.")
        if capture.get("mode") not in ("cycle", "continuous") or capture.get("status") not in ("complete", "interrupted", "legacy"):
            raise ValueError("Invalid capture mode or outcome.")
        if not isinstance(capture.get("pressure_settings_bar"), dict):
            raise ValueError("Missing pressure settings.")
        for name in ("first_time_ns", "last_time_ns"):
            if not isinstance(capture.get(name), str) or not capture[name].isdigit():
                raise ValueError("Invalid capture bounds.")
        if not isinstance(measurements.get("update_id"), str) or not measurements["update_id"]:
            raise ValueError("Missing measurement update ID.")
        key = identity(capture)
        if not key[0] or not key[1] or key[2] < 0 or key in seen:
            raise ValueError("Invalid or duplicate cycle identity in export.")
        seen.add(key)
        if type(measurements["revision"]) is not int or not 0 <= measurements["revision"] <= 9007199254740991:
            raise ValueError("Invalid measurement revision.")
        for name in ("weight_g", "length_mm"):
            measurements[name] = optional_number(measurements.get(name), name)
        entry["review"] = validate_review(entry.get("review", new_review()))
        entry["delivery"] = "Imported; server state unconfirmed"
    return (entries, data.get('source', 'local')) if with_source else entries
