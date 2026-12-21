"""
Several TOP runs on one netlist (plan .claude/plans/top_setups.md): the `--top-runs` text
form, the one-group form shared with `--weights`, and the expansion into runs.

Text form: `{}` = the settings of one run, `[]` = the list of runs, `key=value` items, a
value is a number, a name, a list `[v1,v2,…]` with ranges `start:step:stop` (ADE / MATLAB
order, end inclusive), or for a subckt name a nested `{…}`. JSON text is accepted too.
Expansion (scikit-learn ParameterGrid semantics): groups are concatenated, the list values
of one group form a product (first key varying slowest).

A run is {scope: {key: value}}: plain keys belong to "TOP", a subckt name holds that
subckt's keys; scopes without keys are left out, so the nominal run is {}.
"""
from __future__ import annotations

import itertools
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
TOP = "TOP"
_RANGE_EPS = 1e-9       # (stop − start) / step within this of an integer still reaches stop
_RANGE_DIGITS = 12      # start + i·step rounded, so 0.1:0.1:0.3 ends at 0.3, not 0.30000000000000004
_SEPARATORS = "[]{},="


@dataclass(frozen=True)
class Param:
    kind: str                       # "float" | "int" | "name"
    low: float | None = None        # lower bound
    low_open: bool = False          # True: value must be > low, else ≥ low
    choices: tuple = ()             # allowed names (kind "name")
    label: str = ""                 # --describe-options run_options (the KLayout plugin's Runs table)
    unit: str = ""
    help: str = ""
    default: object = None          # the 101 constant when one applies; None: from the global job


PARAMS = {
    "area":            Param("float", 0.0, label="Area weight", default=1,
                             help="Weight of the bounding box W + H in the cost"),
    "wl":              Param("float", 0.0, label="Wire length weight", default=1,
                             help="Weight of the signal HPWL and power-rail pull in the cost"),
    "ar":              Param("float", 0.0, label="Aspect ratio weight", default=1,
                             help="Weight of the aspect-ratio penalty in the cost"),
    "target_ar":       Param("float", 0.0, low_open=True, label="Target W / H", default=1,
                             help="Target width / height of the placement (2 = wide, 0.5 = tall)"),
    "ar_tol":          Param("float", 1.0, label="AR tolerance", default=1,
                             help="No aspect-ratio penalty for W/H within target_ar / ar_tol … target_ar · ar_tol; "
                                  "1 = exact"),
    "seed":            Param("int", 0, label="Placement seed",
                             help="Seed of the placers and warmups (device generation keeps the global seed)"),
    "run_mode":        Param("name", choices=("random", "exhaustive", "user"), label="Run mode",
                             help="user: the topology and optimizer set; exhaustive: every pair, the best wins; "
                                  "random: one random pair"),
    "topology":        Param("name", choices=("BStarTopology", "SequencePairTopology", "ILPTopology", "PSOTopology"),
                             label="Topology", help="Placement representation (sets run_mode user)"),
    "optimizer":       Param("name", choices=("SimulatedAnnealingOptimizer", "ILPOptimizer", "PSOOptimizer"),
                             label="Optimizer", help="Search method for the topology (sets run_mode user)"),
    "solver":          Param("name", choices=("auto", "highs", "gurobi"), label="ILP solver",
                             help="auto = Gurobi with a full licence, else HiGHS"),
    "solver_preset":   Param("name", choices=("fast", "balanced", "precise"), label="Quality preset",
                             help="ILP time limit / gap and warmup runs / time"),
    "warmup_strategy": Param("name", choices=("corp", "contour", "spring", "spsa", "pso", "bstar"),
                             label="Warmup strategy", default="spsa", help="ILP warm-start strategy"),
    "warmup_n_runs":   Param("int", 0, label="Warmup runs",
                             help="Parallel warmup runs; 0 = ILP without a start (default: the quality preset)"),
}
# Generation / hierarchy options: one value for all runs (plan D8)
SHARED = {"netlist", "num_blocks", "pdk", "top", "sym_mode", "random_sizes", "params", "drop_unknown", "finger_split"}

_INT = re.compile(r"[+-]?\d+")
_FLOAT = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

# --- text → structure ------------------------------------------------------------------------

class _Parser:
    def __init__(self, text: str):
        self.s, self.i = text, 0

    def fail(self, what: str):
        raise ValueError(f"top runs: {what} at position {self.i} in {self.s!r}")

    def ws(self) -> None:
        while self.i < len(self.s) and self.s[self.i].isspace():
            self.i += 1

    def peek(self) -> str:
        self.ws()
        return self.s[self.i] if self.i < len(self.s) else ""

    def expect(self, ch: str) -> None:
        if self.peek() != ch:
            self.fail(f"expected {ch!r}")
        self.i += 1

    def document(self):
        out = self.runs() if self.peek() == "[" else self.group(0)
        if self.peek():
            self.fail("unexpected text after the end")
        return out

    def runs(self) -> list:
        self.expect("[")
        out = [self.group(0)]
        while self.peek() == ",":
            self.i += 1
            out.append(self.group(0))
        self.expect("]")
        return out

    def group(self, depth: int) -> dict:
        self.expect("{")
        out: dict = {}
        if self.peek() == "}":
            self.i += 1
            return out
        while True:
            key = self.token()
            if not _NAME.fullmatch(key):
                self.fail(f"bad key {key!r}")
            if key in out:
                self.fail(f"key {key!r} twice in one group")
            self.expect("=")
            out[key] = self.value(depth)
            if self.peek() != ",":
                break
            self.i += 1
        self.expect("}")
        return out

    def value(self, depth: int):
        ch = self.peek()
        if ch == "{":
            if depth > 0:
                self.fail("a subckt group inside a subckt group")
            return self.group(depth + 1)
        if ch == "[":
            self.i += 1
            items = self.element()
            while self.peek() == ",":
                self.i += 1
                items += self.element()
            self.expect("]")
            return items
        return self.atom(self.token())

    def element(self) -> list:
        tok = self.token()
        return _range(tok, self.fail) if ":" in tok else [self.atom(tok)]

    def token(self) -> str:
        self.ws()
        start = self.i
        while self.i < len(self.s) and self.s[self.i] not in _SEPARATORS and not self.s[self.i].isspace():
            self.i += 1
        if self.i == start:
            self.fail("expected a key or value")
        return self.s[start:self.i]

    def atom(self, tok: str):
        if _INT.fullmatch(tok):
            return int(tok)
        if _FLOAT.fullmatch(tok):
            return float(tok)
        if _NAME.fullmatch(tok):
            return tok
        self.fail(f"bad value {tok!r}")


def _number(tok: str, fail):
    if _INT.fullmatch(tok):
        return int(tok)
    if _FLOAT.fullmatch(tok):
        return float(tok)
    fail(f"range part {tok!r} is not a number")


def _range(tok: str, fail) -> list:
    """start:step:stop, end inclusive, values start + i·step."""
    parts = tok.split(":")
    if len(parts) != 3:
        fail(f"range {tok!r} needs start:step:stop")
    start, step, stop = (_number(p, fail) for p in parts)
    if step <= 0:
        fail(f"range {tok!r}: step must be > 0")
    n = math.floor((stop - start) / step + _RANGE_EPS) + 1
    if n < 1:
        fail(f"range {tok!r} is empty")
    if all(isinstance(x, int) for x in (start, step, stop)):
        return [start + i * step for i in range(n)]
    return [round(start + i * step, _RANGE_DIGITS) for i in range(n)]


def _no_dup_pairs(pairs: list) -> dict:
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ValueError(f"top runs: key(s) {dup} twice in one group")
    return dict(pairs)


def _check_json_group(group, depth: int) -> None:
    if not isinstance(group, dict):
        raise ValueError(f"top runs: a run must be an object, got {group!r}")
    for key, v in group.items():
        if isinstance(v, dict):
            if depth > 0:
                raise ValueError(f"top runs: subckt group {key!r} inside a subckt group")
            _check_json_group(v, depth + 1)
        elif isinstance(v, list):
            if not v or any(isinstance(x, (list, dict)) for x in v):
                raise ValueError(f"top runs: {key}: a list must hold one or more plain values")


def parse(text: str) -> list[dict]:
    """--top-runs text (or JSON text) → list of groups; a single group becomes a list of one."""
    try:
        data = json.loads(text, object_pairs_hook=_no_dup_pairs)
    except json.JSONDecodeError:
        data = _Parser(text).document()
    else:
        if isinstance(data, list) and not data:
            raise ValueError("top runs: empty list of runs")
        for g in data if isinstance(data, list) else [data]:
            _check_json_group(g, 0)
    groups = data if isinstance(data, list) else [data]
    for g in groups:
        for key, v in _items(g):
            if isinstance(v, list) and not v:
                raise ValueError(f"top runs: {key}: empty list")
    return groups


def parse_group(text: str) -> dict:
    """One {…} (JSON or key=value), plain values only: the --weights form."""
    groups = parse(text)
    if len(groups) != 1 or text.lstrip().startswith("["):
        raise ValueError(f"expected one {{…}} group, got {text!r}")
    bad = [k for k, v in groups[0].items() if isinstance(v, (list, dict))]
    if bad:
        raise ValueError(f"{bad}: one value each, no lists or groups")
    return groups[0]


def _items(group: dict):
    for key, v in group.items():
        if isinstance(v, dict):
            yield from ((f"{key}.{k}", x) for k, x in v.items())
        else:
            yield key, v


# --- structure → runs ------------------------------------------------------------------------

def _check_value(key: str, v) -> None:
    p = PARAMS[key]
    if p.kind == "name":
        if v not in p.choices:
            raise ValueError(f"top runs: {key}={v!r}: choose one of {list(p.choices)}")
        return
    ok = (isinstance(v, int) or (p.kind == "float" and isinstance(v, float))) and not isinstance(v, bool)
    if not ok:
        raise ValueError(f"top runs: {key}={v!r} is not {'an integer' if p.kind == 'int' else 'a number'}")
    if p.low is not None and (v <= p.low if p.low_open else v < p.low):
        raise ValueError(f"top runs: {key}={v!r} must be {'>' if p.low_open else '≥'} {p.low:g}")


def _check_key(key: str, subckts) -> None:
    if key in PARAMS:
        return
    if key in SHARED:
        raise ValueError(f"top runs: {key} is shared by all runs (device generation); set it outside --top-runs")
    known = sorted(subckts)
    raise ValueError(f"top runs: unknown key or subckt {key!r}; keys: {sorted(PARAMS)}"
                     + (f", subckts: {known}" if known else ""))


def _axes(group: dict, subckts) -> list[tuple[str, str, list]]:
    """(scope, key, values) of one group in written order, validated."""
    axes: list = []
    seen: set = set()
    for name, v in group.items():
        if isinstance(v, dict):
            if name != TOP and name not in subckts:
                _check_key(name, subckts)
            scope, items = name, v.items()
        else:
            scope, items = TOP, [(name, v)]
        for key, val in items:
            _check_key(key, ())
            if (scope, key) in seen:
                raise ValueError(f"top runs: {scope}.{key} set twice in one run")
            seen.add((scope, key))
            values = val if isinstance(val, list) else [val]
            for x in values:
                _check_value(key, x)
            axes.append((scope, key, values))
    return axes


def _build(axes: list, combo: tuple) -> dict:
    run: dict = {}
    scopes = [TOP] + [s for s in dict.fromkeys(a[0] for a in axes) if s != TOP]
    for scope in scopes:
        for (s, key, _), v in zip(axes, combo):
            if s == scope:
                run.setdefault(scope, {})[key] = v
    for settings in run.values():
        if "topology" in settings or "optimizer" in settings:
            if settings.setdefault("run_mode", "user") != "user":
                raise ValueError("top runs: topology / optimizer need run_mode=user")
    return run


def _resolved(run: dict, nominal: dict) -> frozenset:
    scopes = set(run) | set(nominal)
    merged = {s: {**nominal.get(s, {}), **run.get(s, {})} for s in scopes}
    return frozenset((s, frozenset(m.items())) for s, m in merged.items() if m)


def expand(spec, subckts=(), nominal: dict | None = None) -> list[dict]:
    """Groups (or one group) → runs; runs equal after resolving `nominal` (the global settings,
    {scope: {key: value}}) are merged, the first one kept."""
    groups = [spec] if isinstance(spec, dict) else spec
    runs = []
    for group in groups:
        axes = _axes(group, set(subckts))
        runs += [_build(axes, combo) for combo in itertools.product(*(a[2] for a in axes))]
    out, seen = [], {}
    for run in runs:
        key = _resolved(run, nominal or {})
        if key in seen:
            logger.info("Top runs: %s is the same run as %s — run once", label(run), label(seen[key]))
            continue
        seen[key] = run
        out.append(run)
    return out


def _fmt(v) -> str:
    return f"{v:g}" if isinstance(v, float) else str(v)


def label(run: dict) -> str:
    """Readable run name, scope always written: 'TOP.wl=10, comp_core.ar=0.2'; {} = 'nominal'."""
    return ", ".join(f"{s}.{k}={_fmt(v)}" for s, kv in run.items() for k, v in kv.items()) or "nominal"
