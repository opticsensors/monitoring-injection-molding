"""
Herramienta TEMPORAL de pruebas: presión de máquina Engel -> DAQ.

Prototipo no oficial, aparte de la aplicación de monitorización (no importa ni
modifica nada de ella). Guía las pruebas del documento "Guia_pruebas_presion_
Engel_DAQ.docx" una a una, lee el DAQ en directo (solo voltios de los bornes
elegidos) y guarda lo que se anota en data/diagnostics/.

Uso:   py -3.11 prototypes/presion_engel/pruebas_presion.py
       py -3.11 prototypes/presion_engel/pruebas_presion.py --sim   (sin DAQ, señal simulada)

Cerrad antes la aplicación de monitorización: el puerto COM del DAQ solo lo
puede usar un programa a la vez.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PyQt5 import QtCore, QtGui, QtWidgets

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "diagnostics"

# Lectura del DAQ: los 8 analógicos a ±10 V + la palabra digital (el driver la
# necesita para alinear el flujo en el límite de cada scan, igual que la app).
CHANNELS = list(range(8))
SRATE, DEC, DECA = 6000, 100, 1
RANGE_V, FULL_SCALE = 10.0, 32768.0
WORDS_PER_SCAN = len(CHANNELS) + 1
BUFFER_S = 60.0

TOL_V = 0.05          # error máximo del DAQ (0,25 % del rango)
TOL_BAR = 10.0        # = TOL_V a 5 mV/bar
TOL_MM = 1.0
TOL_PEAK = 0.05       # 5 %: el pico depende del muestreo

ROW_STYLE = "font-size: 15px;"

LABELS = {
    "operador": "Realizado por",
    "p1_engel_a": "(a) Parada · pantalla Engel (V)", "p1_m1_a": "(a) Parada · M1 regleta Engel (V)",
    "p1_m2_a": "(a) Parada · M2 DAQ borne 6 (V)", "p1_daq_a": "(a) Parada · DAQ leído (V)",
    "p1_engel_b": "(b) Mantenimiento · pantalla Engel (V)",
    "p1_m1_b": "(b) Mantenimiento · M1 regleta Engel (V)",
    "p1_m2_b": "(b) Mantenimiento · M2 DAQ borne 6 (V)", "p1_daq_b": "(b) Mantenimiento · DAQ leído (V)",
    "p1_pico_daq": "Pico DAQ (bar)", "p1_pico_engel": "Pico panel Engel (bar)",
    "p2_dc": "M3 en V DC (V)", "p2_ac": "M3 en V AC (V)",
    "p3_mant_daq": "Presión mantenimiento · DAQ (bar)",
    "p3_mant_engel": "Presión mantenimiento · panel Engel (bar)",
    "p3_pico_daq": "Presión pico · DAQ (bar)", "p3_pico_engel": "Presión pico · panel Engel (bar)",
    "p3_pos_daq": "Posición final dosificación · DAQ (mm)",
    "p3_pos_engel": "Posición final dosificación · panel Engel (mm)",
    "p4_contactos": "A. Tras revisar contactos · DAQ (bar)", "p4_borne5": "B. Par en borne 5 · DAQ (bar)",
    "p4_engel": "Mantenimiento · panel Engel (bar)",
}
OK, BAD, INFO = "#1b7f3b", "#c0392b", "#555555"


# ------------------------------------------------------------------ utilidades
def num(text):
    """Número escrito con coma o punto; None si está vacío o no es número."""
    try:
        return float(str(text).strip().replace(",", "."))
    except ValueError:
        return None


def fmt(v, dec=3):
    return "—" if v is None else f"{v:.{dec}f}".replace(".", ",")


def borne_label(ch):
    return f"Borne {ch + 1}  (CH {ch})"


def colored(text, color):
    return f'<span style="color:{color}; font-weight:bold;">{text}</span>'


# ----------------------------------------------------------------------- DAQ
class DaqReader(QtCore.QThread):
    """Lee el DAQ en segundo plano y emite bloques de voltios (n_scans x 8)."""
    block = QtCore.pyqtSignal(object)
    status = QtCore.pyqtSignal(str, bool)

    def __init__(self, simulate=False):
        super().__init__()
        self.simulate = simulate
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        if self.simulate:
            self._run_simulation()
            return
        try:
            from daq_connectivity import Daq_serial
        except ImportError as exc:
            self.status.emit(f"Falta el driver daq_connectivity: {exc}", False)
            return

        class OneShotDaq(Daq_serial):
            def discovery(self):   # el driver original espera para siempre
                if not super().discovery():
                    raise RuntimeError("No se encuentra el DAQ. ¿Está conectado por USB?")
                return True

        dev = None
        try:
            dev = OneShotDaq(channels=CHANNELS, voltage_ranges=[int(RANGE_V)] * len(CHANNELS),
                             dec=DEC, deca=DECA, srate=SRATE, output_mode="binary",
                             read_digital=True)
            dev.config_daq()
        except Exception as exc:   # noqa: BLE001 - se muestra al usuario tal cual
            msg = str(exc)
            if "denied" in msg.lower() or "denegado" in msg.lower():
                msg = "Puerto ocupado: cerrad la aplicación de monitorización y volved a conectar."
            self.status.emit(f"No se pudo conectar: {msg}", False)
            self._close(dev)
            return

        self.status.emit("DAQ conectado", True)
        try:
            while not self._stop:
                values = dev.collect_data(2)
                if values:
                    arr = np.asarray(values, dtype=float)
                    n = len(arr) // WORDS_PER_SCAN
                    if n:
                        scans = arr[:n * WORDS_PER_SCAN].reshape(n, WORDS_PER_SCAN)
                        self.block.emit(scans[:, :len(CHANNELS)] * RANGE_V / FULL_SCALE)
                self.msleep(30)
        except Exception as exc:   # noqa: BLE001
            self.status.emit(f"Lectura interrumpida: {exc}", False)
        finally:
            self._close(dev)
        self.status.emit("DAQ desconectado", False)

    @staticmethod
    def _close(dev):
        if dev is None:
            return
        try:
            if dev.ser.is_open:
                dev.close_serial()
        except Exception:   # noqa: BLE001
            pass

    def _run_simulation(self):
        """Ciclo de 20 s parecido al real, con el fallo observado en el borne 6."""
        self.status.emit("SIMULACIÓN (sin DAQ)", True)
        rate, t0, rng = 100.0, time.perf_counter(), np.random.default_rng(1)
        sent = 0
        while not self._stop:
            now = time.perf_counter() - t0
            n = int(now * rate) - sent
            if n > 0:
                t = (sent + np.arange(n)) / rate
                ph = t % 20.0
                bar = np.full(n, 8.0)
                bar = np.where((ph > 4) & (ph < 4.6), 8 + (ph - 4) / 0.6 * 1192, bar)
                bar = np.where((ph >= 4.6) & (ph < 5.0), 1200 - (ph - 4.6) / 0.4 * 600, bar)
                bar = np.where((ph >= 5.0) & (ph < 11.0), 600.0, bar)
                good_v = bar * 0.005
                pos_mm = np.where(ph < 4, 50.0, np.where(ph < 4.6, 50 - (ph - 4) / 0.6 * 42, 8.0))
                volts = rng.normal(0, 0.003, (n, len(CHANNELS)))
                volts[:, 5] += good_v * 0.833 - 0.35 * (bar > 9)   # borne 6: "fallo"
                volts[:, 4] += good_v                               # borne 5: bien
                volts[:, 7] += pos_mm * 0.1                          # borne 8: posición
                self.block.emit(volts)
                sent += n
            self.msleep(50)
        self.status.emit("Simulación parada", False)


class Buffer:
    """Últimos BUFFER_S segundos de voltios de los 8 bornes."""

    def __init__(self):
        self.t = np.empty(0)
        self.v = np.empty((0, len(CHANNELS)))
        self._last = None

    def add(self, volts):
        now = time.perf_counter()
        start = self._last if self._last is not None and now - self._last < 1.0 else now - 0.05
        times = np.linspace(start, now, len(volts) + 1)[1:]
        self._last = now
        self.t = np.concatenate([self.t, times])
        self.v = np.vstack([self.v, volts])
        keep = self.t >= now - BUFFER_S
        self.t, self.v = self.t[keep], self.v[keep]


# ------------------------------------------------------------- panel en vivo
class LivePanel(QtWidgets.QGroupBox):
    """Lectura en directo de un borne: voltios, valor convertido, pico y gráfica."""

    def __init__(self, title, unit, channel, initial, resolution_mv, buffer):
        super().__init__(title)
        self.unit, self.buffer = unit, buffer
        self.peak_v = None
        self.min_v = None
        self._peak_since = time.perf_counter()

        self.channel = QtWidgets.QComboBox()
        for ch in CHANNELS:
            self.channel.addItem(borne_label(ch), ch)
        self.channel.setCurrentIndex(channel)
        self.initial = QtWidgets.QLineEdit(fmt(initial, 1))
        self.resolution = QtWidgets.QLineEdit(fmt(resolution_mv, 1))
        for w in (self.initial, self.resolution):
            w.setFixedWidth(70)
        self.channel.currentIndexChanged.connect(self.reset_peak)

        self.value = QtWidgets.QLabel("—")
        self.value.setStyleSheet("font-size: 24px; font-weight: bold;")
        self.peak = QtWidgets.QLabel("Pico: —     Mín.: —")
        self.peak.setStyleSheet(ROW_STYLE)
        self.peak.setWordWrap(True)
        reset = QtWidgets.QPushButton("Reiniciar pico/mín.")
        reset.clicked.connect(self.reset_peak)
        self.pause = QtWidgets.QPushButton("Pausar gráfica")
        self.pause.setCheckable(True)

        cfg = QtWidgets.QHBoxLayout()
        cfg.addWidget(QtWidgets.QLabel("Leer:"))
        cfg.addWidget(self.channel)
        cfg.addSpacing(12)
        cfg.addWidget(QtWidgets.QLabel("Valor inicial:"))
        cfg.addWidget(self.initial)
        cfg.addWidget(QtWidgets.QLabel(f"Resolución (mV/{unit}):"))
        cfg.addWidget(self.resolution)
        cfg.addStretch(1)

        readings = QtWidgets.QHBoxLayout()
        readings.addWidget(self.peak, 1)
        readings.addWidget(reset)
        readings.addWidget(self.pause)

        self.plot = pg.PlotWidget(background="w")
        self.plot.setFixedHeight(170)
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.setLabel("left", unit)
        self.plot.setLabel("bottom", "segundos (últimos 30 s)")
        self.curve = self.plot.plot(pen=pg.mkPen("#1f5fa8", width=2))
        self.hover = pg.TextItem(color="#222", anchor=(0, 1))
        self.plot.addItem(self.hover)
        self.plot.scene().sigMouseMoved.connect(self._on_mouse)
        self._xy = (np.empty(0), np.empty(0))

        lay = QtWidgets.QVBoxLayout(self)
        lay.addLayout(cfg)
        lay.addWidget(self.value)
        lay.addLayout(readings)
        lay.addWidget(self.plot)

    # conversión: valor = inicial + mV / resolución  (igual que la aplicación)
    def to_units(self, volts):
        res = num(self.resolution.text())
        ini = num(self.initial.text()) or 0.0
        if volts is None or not res:
            return None
        return ini + volts * 1000.0 / res

    def ch(self):
        return self.channel.currentData()

    def borne(self):
        return self.ch() + 1

    def reset_peak(self):
        self.peak_v = self.min_v = None
        self._peak_since = time.perf_counter()

    def ingest(self, volts_block):
        col = volts_block[:, self.ch()]
        hi, lo = float(col.max()), float(col.min())
        self.peak_v = hi if self.peak_v is None else max(self.peak_v, hi)
        self.min_v = lo if self.min_v is None else min(self.min_v, lo)

    def mean_last(self, seconds=0.5):
        b = self.buffer
        if not len(b.t):
            return None
        sel = b.t >= b.t[-1] - seconds
        return float(b.v[sel, self.ch()].mean())

    def refresh(self):
        v = self.mean_last(0.3)
        u = self.unit
        self.value.setText("sin datos" if v is None else
                           f"{fmt(v)} V   →   {fmt(self.to_units(v), 1)} {u}")
        if self.peak_v is not None:
            self.peak.setText(f"Pico: {fmt(self.peak_v)} V = {fmt(self.to_units(self.peak_v), 1)} {u}"
                              f"     Mín.: {fmt(self.min_v)} V = {fmt(self.to_units(self.min_v), 1)} {u}")
        if self.pause.isChecked() or not len(self.buffer.t):
            return
        b = self.buffer
        sel = b.t >= b.t[-1] - 30.0
        x = b.t[sel] - b.t[-1]
        res = num(self.resolution.text())
        y = (num(self.initial.text()) or 0.0) + b.v[sel, self.ch()] * 1000.0 / res if res else x * 0
        self._xy = (x, y)
        self.curve.setData(x, y)

    def _on_mouse(self, pos):
        x, y = self._xy
        if not len(x) or not self.plot.sceneBoundingRect().contains(pos):
            return
        mx = self.plot.getPlotItem().vb.mapSceneToView(pos).x()
        i = int(np.clip(np.searchsorted(x, mx), 0, len(x) - 1))
        self.hover.setText(f"{fmt(y[i], 1)} {self.unit}")
        self.hover.setPos(x[i], y[i])


# ------------------------------------------------------------------- páginas
class Page(QtWidgets.QWidget):
    """Una prueba. Guarda lo anotado en window.results[key]."""
    title = ""

    def __init__(self, window):
        super().__init__()
        self.w = window
        self.panels = []
        self.lay = QtWidgets.QVBoxLayout(self)
        head = QtWidgets.QLabel(self.title)
        head.setStyleSheet("font-size: 22px; font-weight: bold; color: #1f3a5f;")
        self.lay.addWidget(head)
        self.verdict = QtWidgets.QLabel()
        self.verdict.setWordWrap(True)
        self.verdict.setTextFormat(QtCore.Qt.RichText)
        self.verdict.setStyleSheet("font-size: 15px; background: #f3f6fa; padding: 8px;"
                                   " border: 1px solid #c9d4e3;")

    def text(self, html):
        lab = QtWidgets.QLabel(html)
        lab.setWordWrap(True)
        lab.setTextFormat(QtCore.Qt.RichText)
        lab.setStyleSheet(ROW_STYLE)
        self.lay.addWidget(lab)
        return lab

    def panel(self, *args):
        p = LivePanel(*args, self.w.buffer)
        self.panels.append(p)
        self.lay.addWidget(p)
        return p

    def field(self, key, placeholder=""):
        e = QtWidgets.QLineEdit(self.w.results.get(key, ""))
        e.setPlaceholderText(placeholder)
        e.setFixedWidth(150)
        e.setStyleSheet(ROW_STYLE)
        e.textChanged.connect(lambda t, k=key: self.w.set_result(k, t))
        e.textChanged.connect(self.evaluate)
        return e

    def capture_button(self, edit, panel, key, units=True, peak=False):
        b = QtWidgets.QPushButton("Tomar pico" if peak else "Capturar")
        b.setToolTip("Pico desde el último reinicio" if peak else "Media del último medio segundo")

        def grab():
            v = panel.peak_v if peak else panel.mean_last(0.5)
            if v is None:
                QtWidgets.QMessageBox.information(self, "Sin datos", "Conectad el DAQ primero.")
                return
            edit.setText(fmt(panel.to_units(v), 1) if units else fmt(v))
            self.w.set_result(key + "_borne", str(panel.borne()))
        b.clicked.connect(grab)
        return b

    def grid(self, header, rows):
        """rows: [(etiqueta, [widget o None, ...])]"""
        g = QtWidgets.QGridLayout()
        for c, h in enumerate(header):
            lab = QtWidgets.QLabel(f"<b>{h}</b>")
            lab.setStyleSheet(ROW_STYLE)
            g.addWidget(lab, 0, c)
        for r, (label, cells) in enumerate(rows, start=1):
            lab = QtWidgets.QLabel(label)
            lab.setStyleSheet(ROW_STYLE)
            g.addWidget(lab, r, 0)
            for c, cell in enumerate(cells, start=1):
                if cell is None:
                    continue
                if isinstance(cell, (list, tuple)):
                    box = QtWidgets.QHBoxLayout()
                    for w in cell:
                        box.addWidget(w)
                    box.addStretch(1)
                    g.addLayout(box, r, c)
                else:
                    g.addWidget(cell, r, c)
        g.setColumnStretch(len(header), 1)
        self.lay.addLayout(g)
        return g

    def finish(self):
        self.lay.addWidget(self.verdict)
        self.lay.addStretch(1)
        self.evaluate()

    def evaluate(self, *_):
        pass

    def r(self, key):
        return num(self.w.results.get(key, ""))


class PrepPage(Page):
    title = "Preparación"

    def __init__(self, w):
        super().__init__(w)
        self.text(
            "<ol>"
            "<li>Cerrad la <b>aplicación de monitorización</b> (el DAQ solo lo puede usar un "
            "programa a la vez) y pulsad <b>Conectar DAQ</b> arriba.</li>"
            "<li>En la Engel, salida de presión: <b>valor inicial 0</b> y <b>resolución "
            "5 mV/bar</b>.</li>"
            "<li>Multímetro en <b>V DC</b>, rango 20 V. Punta <b>negra al cable marrón</b>, "
            "<b>roja al blanco</b>. <b>No hace falta quitar cables</b>: se mide sobre los "
            "tornillos.</li>"
            "<li><b>Seguridad:</b> en la regleta de la máquina puede haber bornes de 230/400 V. "
            "Tocad solo los dos bornes de la salida analógica.</li>"
            "</ol>"
            "Todo lo que anotéis se guarda solo en <code>data/diagnostics/</code>.")
        self.grid(["", ""], [("Realizado por:", [self.field("operador")])])
        self.finish()


class Test1Page(Page):
    title = "Prueba 1 · Tensión a lo largo del camino (la más importante)"

    def __init__(self, w):
        super().__init__(w)
        self.text(
            "La señal pasa por: <b>pantalla Engel → salida de la Engel (M1) → cable → borne 6 "
            "del DAQ (M2) → DAQ</b>. Donde se pierden los voltios, ahí está el fallo.<br>"
            "<b>M1:</b> multímetro en los bornes de la salida de presión, en la regleta de la Engel. "
            "<b>M2:</b> multímetro en el borne 6 + y 6 − del DAQ.<br>"
            "Medid en <b>dos momentos</b>: <b>(a)</b> máquina <b>parada, sin inyectar</b>, y "
            "<b>(b)</b> <b>durante un ciclo</b>, en la <b>presión de mantenimiento</b> (la Engel "
            "marca 3,000 V). En (b) pulsad <i>Capturar</i> mientras dura el mantenimiento.")
        p = self.p = self.panel("DAQ en directo · presión", "bar", 5, 0.0, 5.0)
        rows = []
        for label, key, exp_a, exp_b in (
                ("Pantalla Engel (V)", "engel", "0,04", "3,000"),
                ("M1: regleta Engel (V)", "m1", "≈ 0,04", "≈ 3,00"),
                ("M2: DAQ, borne 6 (V)", "m2", "≈ 0,04", "≈ 3,00")):
            rows.append((label, [self.field(f"p1_{key}_a", f"esperado {exp_a}"),
                                 self.field(f"p1_{key}_b", f"esperado {exp_b}")]))
        da, db = self.field("p1_daq_a", "esperado ≈ 0,04"), self.field("p1_daq_b", "esperado ≈ 3,00")
        rows.append(("DAQ leído aquí (V)",
                     [[da, self.capture_button(da, p, "p1_daq_a", units=False)],
                      [db, self.capture_button(db, p, "p1_daq_b", units=False)]]))
        pk = self.field("p1_pico_daq", "esperado ≈ 1200")
        rows.append(("Pico (bar): DAQ / panel Engel",
                     [[pk, self.capture_button(pk, p, "p1_pico_daq", peak=True)],
                      self.field("p1_pico_engel", "p. ej. 1200")]))
        self.grid(["Lectura", "(a) Parada, sin inyectar", "(b) Ciclo: mantenimiento"], rows)
        self.finish()

    def evaluate(self, *_):
        segs = (("engel", "m1", "Pantalla Engel → M1", "la <b>salida de la Engel</b>",
                 "Prueba 3 y avisar a Engel."),
                ("m1", "m2", "M1 → M2", "el <b>cable o los contactos</b>",
                 "Prueba 4 (contactos)."),
                ("m2", "daq", "M2 → DAQ", "el <b>borne 6 o la entrada del DAQ</b>",
                 "Prueba 4 (borne 5) y Prueba 2 (masas)."))
        out = []
        for moment, name in (("a", "(a) Parada"), ("b", "(b) Mantenimiento")):
            parts, faults = [], []
            for x, y, label, where, nxt in segs:
                vx, vy = self.r(f"p1_{x}_{moment}"), self.r(f"p1_{y}_{moment}")
                if vx is None or vy is None:
                    parts.append(f"{label}: {colored('falta dato', INFO)}")
                    continue
                d = vy - vx
                if abs(d) <= TOL_V:
                    parts.append(f"{label}: {colored('coincide', OK)}")
                else:
                    parts.append(f"{label}: {colored(f'difiere {fmt(d, 2)} V', BAD)}")
                    faults.append(f"El fallo está en {where}. Siguiente: {nxt}")
            out.append(f"<b>{name}</b> · " + " · ".join(parts))
            out += [f"&nbsp;&nbsp;→ {f}" for f in faults]
        pk_d, pk_e = self.r("p1_pico_daq"), self.r("p1_pico_engel")
        if pk_d is not None and pk_e:
            ok = abs(pk_d - pk_e) <= TOL_PEAK * pk_e
            out.append(f"<b>Pico</b> · DAQ {fmt(pk_d, 0)} bar frente a Engel {fmt(pk_e, 0)} bar: "
                       + colored("coincide" if ok else "difiere", OK if ok else BAD))
        self.verdict.setText("<br>".join(out) + f"<br><small>Tolerancia: ±{fmt(TOL_V, 2)} V.</small>")


class Test2Page(Page):
    title = "Prueba 2 · Diferencia de masas (1 minuto, solo multímetro)"

    def __init__(self, w):
        super().__init__(w)
        self.text(
            "<b>Para qué:</b> comprobar que el 0 V de la máquina y la masa del DAQ (la del PC, "
            "por el USB) están a una tensión parecida. Si no, el DAQ puede leer desplazado.<br>"
            "<b>Cómo:</b> multímetro entre el <b>borne 6 −</b> (cable marrón) y el borne "
            "<b>GND</b> del DAQ, con la máquina encendida. Medid en <b>V DC</b> y después en "
            "<b>V AC</b>.<br><b>Esperado:</b> menos de 1 V en las dos.")
        self.grid(["", ""], [("M3 en V DC (V):", [self.field("p2_dc", "esperado < 1")]),
                             ("M3 en V AC (V):", [self.field("p2_ac", "esperado < 1")])])
        self.finish()

    def evaluate(self, *_):
        out = []
        for key, name in (("p2_dc", "V DC"), ("p2_ac", "V AC")):
            v = self.r(key)
            if v is None:
                out.append(f"{name}: {colored('falta dato', INFO)}")
            elif abs(v) < 1:
                out.append(f"{name}: {colored('normal', OK)}")
            elif abs(v) <= 20:
                out.append(f"{name}: {colored('alto: pista de diferencia de masas, anotadlo', BAD)}")
            else:
                out.append(f"{name}: {colored('más de 20 V: el DAQ no puede medir bien así', BAD)}")
        self.verdict.setText(" · ".join(out))


class Test3Page(Page):
    title = "Prueba 3 · Intercambiar salidas en la Engel (sin tocar cables)"

    def __init__(self, w):
        super().__init__(w)
        self.text(
            "<b>Para qué:</b> saber si falla solo la salida de presión o cómo la Engel genera la "
            "presión. La salida de posición funciona bien y sirve de referencia."
            "<ol><li><b>Foto</b> de la configuración de las dos salidas (para dejarla igual).</li>"
            "<li>En la Engel: la salida de <b>posición</b> (borne 8) pasa a sacar <b>presión</b> "
            "(0 y 5 mV/bar); la de <b>presión</b> (borne 6) pasa a sacar <b>posición</b> "
            "(0 y 100 mV/mm).</li>"
            "<li>Aquí ya está preparado: arriba borne 8 como presión, abajo borne 6 como "
            "posición. Haced un ciclo y anotad.</li>"
            "<li><b>Al terminar, restaurad la Engel</b> con la foto.</li></ol>")
        pp = self.panel("Borne 8 → presión", "bar", 7, 0.0, 5.0)
        pq = self.panel("Borne 6 → posición", "mm", 5, 0.0, 100.0)
        hold, peak, pos = (self.field("p3_mant_daq"), self.field("p3_pico_daq"),
                           self.field("p3_pos_daq"))
        self.grid(["", "DAQ (aquí)", "Panel Engel"], [
            ("Presión en mantenimiento (bar)",
             [[hold, self.capture_button(hold, pp, "p3_mant_daq")], self.field("p3_mant_engel", "p. ej. 600")]),
            ("Presión en el pico (bar)",
             [[peak, self.capture_button(peak, pp, "p3_pico_daq", peak=True)],
              self.field("p3_pico_engel", "p. ej. 1200")]),
            ("Posición al final de la dosificación (mm)",
             [[pos, self.capture_button(pos, pq, "p3_pos_daq")], self.field("p3_pos_engel")]),
        ])
        self.finish()

    def evaluate(self, *_):
        def ok(daq_key, ref_key, tol):
            d, e = self.r(daq_key), self.r(ref_key)
            return None if d is None or e is None else abs(d - e) <= tol

        pres = ok("p3_mant_daq", "p3_mant_engel", TOL_BAR)
        pos = ok("p3_pos_daq", "p3_pos_engel", TOL_MM)
        e_pk = self.r("p3_pico_engel")
        pk = ok("p3_pico_daq", "p3_pico_engel", TOL_PEAK * e_pk) if e_pk else None
        lines = []
        for name, v in (("Presión (mantenimiento)", pres), ("Presión (pico)", pk), ("Posición", pos)):
            txt = "falta dato" if v is None else ("bien" if v else "mal")
            lines.append(f"{name}: {colored(txt, INFO if v is None else (OK if v else BAD))}")
        if pres is not None and pos is not None:
            concl = {
                (True, False): "Falla la <b>salida de presión original</b> (o su cable); las "
                               "demás salidas están bien.",
                (False, True): "Falla <b>cómo la Engel genera la señal de presión</b> → "
                               "consultar a Engel.",
                (True, True): "Las dos bien: era un <b>contacto que se ha movido</b> → revisar "
                              "conexiones.",
                (False, False): "Las dos mal: revisar masas (Prueba 2) y cableado general.",
            }[(pres, pos)]
            lines.append("→ " + concl)
        lines.append("<b>Recordad restaurar la configuración de la Engel.</b>")
        self.verdict.setText("<br>".join(lines))


class Test4Page(Page):
    title = "Prueba 4 · Contactos y cambio de borne (solo si las pruebas 1 o 3 lo indican)"

    def __init__(self, w):
        super().__init__(w)
        self.text(
            "<b>A. Contactos:</b> apretad los tornillos de los dos extremos del par de presión "
            "(cobre o puntera bajo el tornillo, no el aislante). Elegid <b>Borne 6</b> abajo y "
            "capturad durante el mantenimiento.<br>"
            "<b>B. Cambiar de borne:</b> pasad el par de presión al <b>borne 5</b> del DAQ. "
            "Elegid <b>Borne 5</b> abajo y capturad durante el mantenimiento.")
        p = self.panel("DAQ en directo · presión", "bar", 5, 0.0, 5.0)
        a, b = self.field("p4_contactos"), self.field("p4_borne5")
        self.grid(["", "DAQ (bar)", ""], [
            ("A. Tras revisar contactos (borne 6)", [[a, self.capture_button(a, p, "p4_contactos")]]),
            ("B. Par movido al borne 5", [[b, self.capture_button(b, p, "p4_borne5")]]),
            ("Mantenimiento en el panel Engel (bar)", [self.field("p4_engel", "p. ej. 600")]),
        ])
        self.finish()

    def evaluate(self, *_):
        ref = self.r("p4_engel")
        if ref is None:
            self.verdict.setText(colored("Anotad el mantenimiento del panel Engel.", INFO))
            return
        out = []
        a, b = self.r("p4_contactos"), self.r("p4_borne5")
        a_ok = None if a is None else abs(a - ref) <= TOL_BAR
        b_ok = None if b is None else abs(b - ref) <= TOL_BAR
        if a_ok:
            out.append(colored("A: coincide → era el contacto.", OK))
        elif a_ok is False:
            out.append(colored("A: sigue sin coincidir.", BAD))
        if b_ok and a_ok is False:
            out.append(colored("B: en el borne 5 coincide → falla el borne 6 del DAQ.", OK))
        elif b_ok:
            out.append(colored("B: en el borne 5 coincide.", OK))
        elif b_ok is False:
            out.append(colored("B: tampoco coincide en el borne 5 → el fallo está antes del DAQ "
                               "(salida Engel o cable).", BAD))
        self.verdict.setText("<br>".join(out) or colored("Faltan capturas.", INFO))


class SummaryPage(Page):
    title = "Resumen"

    def __init__(self, w):
        super().__init__(w)
        self.text("Todo lo anotado se guarda solo en este archivo:")
        self.path = QtWidgets.QLabel(str(w.json_path))
        self.path.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        self.path.setStyleSheet(ROW_STYLE)
        self.lay.addWidget(self.path)
        self.box = QtWidgets.QPlainTextEdit()
        self.box.setReadOnly(True)
        self.box.setStyleSheet("font-family: Consolas; font-size: 13px;")
        self.lay.addWidget(self.box, 1)
        save = QtWidgets.QPushButton("Guardar también un resumen en texto (.txt)")
        save.clicked.connect(self.save_txt)
        self.lay.addWidget(save)

    def showEvent(self, event):
        super().showEvent(event)
        self.box.setPlainText(self.w.summary_text())

    def save_txt(self):
        path = self.w.json_path.with_suffix(".txt")
        path.write_text(self.w.summary_text(), encoding="utf-8")
        QtWidgets.QMessageBox.information(self, "Guardado", f"Resumen guardado en:\n{path}")


# --------------------------------------------------------------------- ventana
class Window(QtWidgets.QMainWindow):
    def __init__(self, simulate=False):
        super().__init__()
        self.simulate = simulate
        self.buffer = Buffer()
        self.reader = None
        self.started = datetime.now()
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        self.json_path = OUT_DIR / f"presion_engel_{self.started:%Y%m%d_%H%M%S}.json"
        self.results = {}
        self._save_timer = QtCore.QTimer(self, singleShot=True, interval=800)
        self._save_timer.timeout.connect(self.save_json)

        self.setWindowTitle("Pruebas presión Engel → DAQ  (herramienta temporal)"
                            + ("  ·  SIMULACIÓN" if simulate else ""))
        self.resize(1250, 900)

        top = QtWidgets.QHBoxLayout()
        self.connect_btn = QtWidgets.QPushButton("Conectar DAQ")
        self.connect_btn.setStyleSheet("font-size: 15px; padding: 6px 14px;")
        self.connect_btn.clicked.connect(self.toggle_daq)
        self.status = QtWidgets.QLabel("DAQ sin conectar")
        self.status.setStyleSheet("font-size: 15px;")
        top.addWidget(self.connect_btn)
        top.addWidget(self.status)
        top.addStretch(1)

        self.pages = [PrepPage(self), Test1Page(self), Test2Page(self), Test3Page(self),
                      Test4Page(self), SummaryPage(self)]
        self.steps = QtWidgets.QListWidget()
        self.steps.setFixedWidth(210)
        self.steps.setStyleSheet("font-size: 15px;")
        self.stack = QtWidgets.QStackedWidget()
        for page in self.pages:
            self.steps.addItem(page.title.split(" · ")[0])
            scroll = QtWidgets.QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        self.steps.currentRowChanged.connect(self.stack.setCurrentIndex)

        prev, nxt = QtWidgets.QPushButton("◀ Anterior"), QtWidgets.QPushButton("Siguiente ▶")
        for b in (prev, nxt):
            b.setStyleSheet("font-size: 15px; padding: 6px 18px;")
        prev.clicked.connect(lambda: self.steps.setCurrentRow(max(0, self.steps.currentRow() - 1)))
        nxt.clicked.connect(lambda: self.steps.setCurrentRow(
            min(len(self.pages) - 1, self.steps.currentRow() + 1)))
        nav = QtWidgets.QHBoxLayout()
        nav.addStretch(1)
        nav.addWidget(prev)
        nav.addWidget(nxt)

        body = QtWidgets.QHBoxLayout()
        body.addWidget(self.steps)
        right = QtWidgets.QVBoxLayout()
        right.addWidget(self.stack, 1)
        right.addLayout(nav)
        body.addLayout(right, 1)
        central = QtWidgets.QWidget()
        root = QtWidgets.QVBoxLayout(central)
        root.addLayout(top)
        root.addLayout(body, 1)
        self.setCentralWidget(central)
        self.steps.setCurrentRow(0)

        self.refresh_timer = QtCore.QTimer(self, interval=100)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start()

    # ---- DAQ
    def toggle_daq(self):
        if self.reader is not None and self.reader.isRunning():
            self.reader.stop()
            self.reader.wait(3000)
            return
        self.reader = DaqReader(self.simulate)
        self.reader.block.connect(self.on_block)
        self.reader.status.connect(self.on_status)
        self.status.setText("Conectando... (unos segundos)")
        self.connect_btn.setEnabled(False)
        self.reader.finished.connect(lambda: (self.connect_btn.setEnabled(True),
                                              self.connect_btn.setText("Conectar DAQ")))
        self.reader.start()

    def on_status(self, msg, connected):
        self.status.setText(msg)
        self.status.setStyleSheet(f"font-size: 15px; color: {OK if connected else BAD};")
        if connected:
            self.connect_btn.setEnabled(True)
            self.connect_btn.setText("Desconectar DAQ")

    def on_block(self, volts):
        self.buffer.add(volts)
        for page in self.pages:
            for p in page.panels:
                p.ingest(volts)

    def refresh(self):
        page = self.pages[self.stack.currentIndex()]
        for p in page.panels:
            p.refresh()

    # ---- resultados
    def set_result(self, key, value):
        self.results[key] = value
        self._save_timer.start()

    def save_json(self):
        data = {"inicio": self.started.isoformat(timespec="seconds"),
                "guardado": datetime.now().isoformat(timespec="seconds"),
                "simulacion": self.simulate, "valores": self.results}
        self.json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def summary_text(self):
        lines = [f"Pruebas presión Engel → DAQ · {self.started:%d/%m/%Y %H:%M}"
                 + ("  (SIMULACIÓN)" if self.simulate else ""), ""]
        for page in self.pages[:-1]:
            page.evaluate()
            doc = QtGui.QTextDocument()
            doc.setHtml(page.verdict.text())
            lines.append(page.title)
            keys = [k for k in self.results if k.split("_")[0] == {
                PrepPage: "operador", Test1Page: "p1", Test2Page: "p2",
                Test3Page: "p3", Test4Page: "p4"}[type(page)]]
            for k in sorted(keys, key=lambda k: list(LABELS).index(k) if k in LABELS else 99):
                if k.endswith("_borne"):
                    continue
                borne = self.results.get(k + "_borne")
                lines.append(f"   {LABELS.get(k, k)}: {self.results[k]}"
                             + (f"   (borne {borne})" if borne else ""))
            if doc.toPlainText().strip():
                lines.append("   → " + doc.toPlainText().replace("\n", "\n   → "))
            lines.append("")
        return "\n".join(lines)

    def closeEvent(self, event):
        if self.reader is not None and self.reader.isRunning():
            self.reader.stop()
            self.reader.wait(3000)
        if self.results:
            self.save_json()
        super().closeEvent(event)


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    win = Window(simulate="--sim" in sys.argv)
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
