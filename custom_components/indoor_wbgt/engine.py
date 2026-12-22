"""Pure calculation: no Home Assistant dependency. Internal trial."""
from dataclasses import dataclass
from datetime import timedelta
from math import isfinite, ceil
from decimal import Decimal, ROUND_HALF_UP

# HydraVision code is MIT licensed. The 340 values in TABLE are excluded.
# Source: Japanese Society of Biometeorology, Ver. 4 (2022), p. 15, Fig. 3.
# See TABLE_TERMS.md for attribution, ordinary use and reuse permissions.
TABLE = (
(14,14,15,15,16,16,17,17,18,18,19,19,19,20,20,21,21),
(15,15,16,16,17,17,18,18,19,19,20,20,20,21,21,22,22),
(15,16,16,17,18,18,19,19,20,20,20,21,21,22,22,23,23),
(16,17,17,18,18,19,19,20,20,21,21,22,22,23,23,24,24),
(17,17,18,19,19,20,20,21,21,22,22,23,23,24,24,25,25),
(18,18,19,20,20,21,21,22,22,23,23,24,24,25,25,26,26),
(18,19,20,20,21,22,22,23,23,24,24,25,25,26,26,27,27),
(19,20,21,21,22,22,23,24,24,25,25,26,26,27,27,28,28),
(20,21,21,22,23,23,24,24,25,26,26,27,27,28,28,29,29),
(21,21,22,23,23,24,25,25,26,26,27,28,28,29,29,30,30),
(21,22,23,24,24,25,26,26,27,27,28,29,29,30,30,31,31),
(22,23,24,24,25,26,26,27,28,28,29,29,30,31,31,32,32),
(23,24,25,25,26,27,27,28,29,29,30,30,31,31,32,33,33),
(24,25,25,26,27,28,28,29,30,30,31,31,32,32,33,34,34),
(24,25,26,27,28,28,29,30,30,31,32,32,33,33,34,34,35),
(25,26,27,28,29,29,30,31,31,32,33,33,34,34,35,35,36),
(26,27,28,29,29,30,31,32,32,33,34,34,35,35,36,36,37),
(27,28,29,29,30,31,32,33,33,34,35,35,36,36,37,37,38),
(27,28,29,30,31,32,33,33,34,35,35,36,37,37,38,38,39),
(28,29,30,31,32,33,34,34,35,36,36,37,38,38,39,39,40),
)
STATUS = ("valid","waiting","input_unavailable","invalid_input","invalid_unit","stale","outside_range","above_range","not_applicable")
LEVELS = ("caution","warning","severe_warning","danger","not_assessed")
DEFAULTS = {"timeout": 900}
@dataclass(frozen=True)
class Reading:
    value: object
    unit: str | None
    age: float | None
@dataclass(frozen=True)
class Result:
    wbgt: int | None
    status: str
    guideline: str
    di: float | None = None


def discomfort_index(celsius, humidity):
    """Japanese DI, before WBGT table rounding."""
    t, h = Decimal(str(celsius)), Decimal(str(humidity))
    di = Decimal("0.81") * t + h / 100 * (Decimal("0.99") * t - Decimal("14.3")) + Decimal("46.3")
    return float(di.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def numeric(value):
    try:
        if isinstance(value,bool): return None
        x=float(value)
        return x if isfinite(x) else None
    except (TypeError,ValueError,OverflowError): return None
def missing(v):
    return v is None or v in ("unknown","unavailable","")
def valid_age(a,timeout):
    x=numeric(a)
    return x is not None and 0<=x<timeout
def settings_valid(cfg):
    try:
        timeout=numeric(cfg["timeout"])
        return timeout is not None and timeout.is_integer() and 60<=timeout<=86400
    except (KeyError,TypeError): return False

class StartupCheck:
    """Per-entry gate. Repeated polls of the same HA state are not reports."""

    def __init__(self, started):
        self.started = started
        self.baselines = {}
        self.ready = False
        self.confirmed = set()

    def _advanced(self, key, reading, now, timeout):
        if not valid_age(reading.age, timeout) or numeric(reading.value) is None:
            return False
        if key == "temperature":
            if reading.unit not in ("°C", "°F"):
                return False
        elif reading.unit != "%" or not 0 <= numeric(reading.value) <= 100:
            return False
        reported = now - timedelta(seconds=float(reading.age))
        # A pre-existing reading must be followed by a report after setup.
        baseline = self.baselines.setdefault(key, max(self.started, reported))
        return reported > baseline

    def evaluate(self, now, t, h, cfg, connected=True, applicable=True):
        timeout = cfg["timeout"]
        if not self.ready and connected:
            # Capture both baselines even if the other input is still missing.
            temp_ok = self._advanced("temperature", t, now, timeout)
            rh_ok = self._advanced("humidity", h, now, timeout)
            self.confirmed = {key for key, ok in (
                ("temperature", temp_ok), ("humidity", rh_ok)
            ) if ok}
            self.ready = temp_ok and rh_ok
        result = evaluate(t, h, cfg, connected, applicable)
        # Range status is useful immediately, but restored readings cannot supply DI.
        if not self.ready and result.status == "outside_range":
            return Result(None, result.status, result.guideline)
        if self.ready or result.status != "valid":
            return result
        status = "stale" if (now - self.started).total_seconds() >= timeout else "waiting"
        return Result(None, status, "not_assessed")


def evaluate(t,h,cfg,connected=True,applicable=True):
    tv,hv=numeric(t.value),numeric(h.value)
    if tv is not None and t.unit=="°F":
        tv=float((Decimal(str(tv))-32)*5/9)
    status="valid"
    if not connected or missing(t.value) or missing(h.value): status="input_unavailable"
    elif tv is None or hv is None or not 0<=hv<=100: status="invalid_input"
    elif t.unit not in ("°C","°F") or h.unit!="%": status="invalid_unit"
    elif not valid_age(t.age,cfg["timeout"]) or not valid_age(h.age,cfg["timeout"]): status="stale"
    elif not applicable: status="not_applicable"
    elif tv>40: status="above_range"
    elif tv<21 or hv<20: status="outside_range"
    w=TABLE[ceil(tv)-21][ceil((hv-20)/5)] if status=="valid" else None
    guideline="not_assessed" if w is None else "danger" if w>=31 else "severe_warning" if w>=28 else "warning" if w>=25 else "caution"
    di = None
    if status in ("valid", "outside_range") and tv >= -273.15:
        di = discomfort_index(tv, hv)
    return Result(w, status, guideline, di)


def input_health(key, reading, timeout, confirmed):
    """Classify one input independently, never extending its validity."""
    if missing(reading.value):
        return "input_unavailable"
    value = numeric(reading.value)
    if value is None or (key == "humidity" and not 0 <= value <= 100):
        return "invalid_input"
    units = ("°C", "°F") if key == "temperature" else ("%",)
    if reading.unit not in units:
        return "invalid_unit"
    age = numeric(reading.age)
    if age is None or age < 0:
        return "unconfirmed"
    if age >= max(7200, 2 * timeout):
        return "overdue"
    if age >= timeout:
        return "stale"
    return "fresh" if confirmed else "waiting"


def diagnostics(now, temperature, humidity, timeout, connected, device_ids, confirmed):
    """Report HA activity separately from WBGT eligibility. No device IDs exported."""
    attrs = {}
    for key, reading in (("temperature", temperature), ("humidity", humidity)):
        health = input_health(key, reading, timeout, key in confirmed)
        if not connected:
            health = "disconnected"
        attrs[key + "_health"] = health
        age = numeric(reading.age)
        if age is not None and age >= 0 and not missing(reading.value):
            try:
                attrs[key + "_reported"] = (now - timedelta(seconds=age)).isoformat()
            except OverflowError:
                attrs[key + "_health"] = "unconfirmed" if connected else "disconnected"

    t_id, h_id = device_ids
    if not connected:
        activity = "disconnected"
    elif not t_id or not h_id:
        activity = "unknown"
    elif t_id != h_id:
        activity = "separate"
    elif "fresh" in (attrs["temperature_health"], attrs["humidity_health"]):
        activity = "active"
    else:
        activity = "unconfirmed"
    attrs["device_activity"] = activity
    return attrs
