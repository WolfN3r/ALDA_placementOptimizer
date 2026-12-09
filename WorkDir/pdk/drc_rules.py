"""
KLayout DRC decks as rule tables, checked in this Python (pya) instead of a klayout process
(characterize_pdk.py --checker rules).

record(deck, vars, patch): runs drc_record.drc in `klayout -b` on an empty layout; every output of
the deck becomes one row
  {"rule", "check", "layer": tree, "other": tree | None, "value": float | None, "metric": str | None}
A row whose output is a check straight away (width, space, separation, enclosing, isolated,
notch, ...) carries that check; any other output is check "output": the derived layer itself
is the violation when it is not empty (its tree may hold checks too).
tree: {"input": "65/20"} | {"op": name, "self": tree, "args": [...]} | {"check": name, ...}.
split(rows): (rules this module can evaluate, skipped rows); a skipped rule is never
reported clean, it is just not checked.
markers(rules, layout, cell): [(rule, x1, y1, x2, y2)] in µm, the same form as
drc_tools.klayout_markers; violations(...) = their rule names.
Numbers: a float is µm, an int database units (KLayout DRC convention).
"""
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pya

import drc_tools
import klayout_job

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

_RECORDER = Path(__file__).resolve().parent / "drc_record.drc"
_RECORD_TIMEOUT_S = 600
_ALIAS = {"|": "or", "&": "and", "-": "not", "+": "join", "^": "xor", "sep": "separation", "enc": "enclosing"}
_METRICS = {"euclidian": pya.Region.Euclidian, "projection": pya.Region.Projection, "square": pya.Region.Square}
_BOOL = {"or": "__or__", "and": "__and__", "not": "__sub__", "join": "__add__", "xor": "__xor__"}
_SELECT = ("interacting", "not_interacting", "inside", "not_inside", "outside", "not_outside",
           "overlapping", "not_overlapping", "covering", "not_covering")
_UNARY = {"merged": "merged", "merge": "merged", "holes": "holes", "hulls": "hulls", "extents": "extents",
          "rectangles": "rectangles", "non_rectangles": "non_rectangles", "squares": "squares",
          "non_squares": "non_squares", "edges": "edges", "polygons": "polygons"}
_REGION_CHECKS = ("width", "space", "isolated", "notch")
_PAIR_CHECKS = ("separation", "enclosing", "enclosed", "overlap")

# =============================================================================
# ALGORITHM
# =============================================================================

def _ruby_text(deck: str, patch) -> str:
    """The deck's Ruby (patched, drc_tools.deck_text): a .lydrc is a KLayout macro (XML) with the
    script in <text>."""
    text = drc_tools.deck_text({"deck": deck, "patch": patch})
    if deck.endswith(".lydrc"):
        return ET.fromstring(text).findtext("text")
    return text


def record(deck: str, vars: dict, patch=()) -> list:
    """Rule table of one deck (see module docstring)."""
    with tempfile.TemporaryDirectory(prefix="alda_drc_rec_") as tmp:
        ly = pya.Layout()
        ly.create_cell("TOP")
        ly.write(f"{tmp}/empty.gds")
        script = f"{tmp}/deck.drc"
        Path(script).write_text(_ruby_text(deck, patch), encoding="utf-8")
        cmd = [klayout_job.klayout_bin(), "-b", "-rd", f"input={tmp}/empty.gds", "-rd", "top_cell=TOP",
               "-rd", f"report={tmp}/report.xml", "-rd", f"deck={script}", "-rd", f"table={tmp}/table.json"]
        for k, v in vars.items():
            cmd += ["-rd", f"{k}={v}"]
        subprocess.run(cmd + ["-r", str(_RECORDER)], check=True, stdout=subprocess.DEVNULL,
                       timeout=_RECORD_TIMEOUT_S)
        raw = json.loads(Path(f"{tmp}/table.json").read_text(encoding="utf-8"))
    return [_row(r["rule"], _norm(r["tree"])) for r in raw]


def _norm(t):
    """Operator aliases to names (| -> or, sep -> separation), recursively."""
    if isinstance(t, dict):
        t = {k: _norm(v) for k, v in t.items()}
        for key in ("op", "check"):
            if key in t:
                t[key] = _ALIAS.get(t[key], t[key])
        return t
    if isinstance(t, list):
        return [_norm(v) for v in t]
    return t


def _row(rule: str, tree: dict) -> dict:
    if "check" not in tree:
        return {"rule": rule, "check": "output", "layer": tree, "other": None, "value": None, "metric": None}
    other = next((a for a in tree["args"] if isinstance(a, dict) and _is_tree(a)), None)
    value = next((a for a in tree["args"] if isinstance(a, (int, float)) and not isinstance(a, bool)), None)
    metric = next((a["metric"] for a in tree["args"] if isinstance(a, dict) and "metric" in a), None)
    known = sum(x is not None for x in (other, value, metric))
    row = {"rule": rule, "check": tree["check"], "layer": tree["self"], "other": other, "value": value,
           "metric": metric}
    if known != len(tree["args"]):        # options the row cannot carry: keep the whole tree
        row = {"rule": rule, "check": "output", "layer": tree, "other": None, "value": None, "metric": None}
    return row


def _is_tree(a: dict) -> bool:
    return any(k in a for k in ("input", "op", "check", "unknown"))


# --- which rows can be evaluated -----------------------------------------------

class _Unsupported(Exception):
    pass


def _check_tree(t) -> None:
    if not isinstance(t, dict) or not _is_tree(t) or "unknown" in t:
        raise _Unsupported(t)
    if "input" in t:
        _layer_spec(t["input"])
        return
    _check_tree(t["self"])
    name, args = t.get("op") or t.get("check"), t["args"]
    if "check" in t:
        _check_args(name, args)
        return
    if name in _BOOL or name in _SELECT:
        ok = len(args) == 1 and isinstance(args[0], dict) and _is_tree(args[0])
    elif name in _UNARY:
        ok = not args
    elif name in ("sized", "snap"):
        ok = len(args) == 1 and isinstance(args[0], (int, float))
    elif name in ("outside_part", "inside_part"):
        ok = len(args) == 1 and isinstance(args[0], dict) and _is_tree(args[0])
    elif name in ("with_area", "without_area"):
        ok = _area_bounds(args) is not None
    else:
        ok = False
    if not ok:
        raise _Unsupported(name)
    for a in args:
        if isinstance(a, dict) and _is_tree(a):
            _check_tree(a)


def _check_args(name: str, args: list) -> None:
    trees = [a for a in args if isinstance(a, dict) and _is_tree(a)]
    nums = [a for a in args if isinstance(a, (int, float)) and not isinstance(a, bool)]
    metrics = [a for a in args if isinstance(a, dict) and a.get("metric") in _METRICS]
    if (name not in _REGION_CHECKS + _PAIR_CHECKS or len(nums) != 1 or len(metrics) > 1
            or len(trees) != (name in _PAIR_CHECKS) or len(trees) + len(nums) + len(metrics) != len(args)):
        raise _Unsupported(name)
    for a in trees:
        _check_tree(a)


def _area_bounds(args: list):
    """(min, max) in µm² (None = open) of with_area / without_area, else None."""
    if len(args) == 1 and isinstance(args[0], dict) and "range" in args[0]:
        return tuple(args[0]["range"])
    if len(args) == 1 and isinstance(args[0], (int, float)):
        return args[0], args[0]
    if len(args) == 2 and all(a is None or isinstance(a, (int, float)) for a in args):
        return tuple(args)
    return None


def _layer_spec(spec: str) -> tuple:
    """'65/20' -> (65, [(20, 20)]); '69/0-4,6-43,45-*' -> (69, [(0, 4), (6, 43), (45, None)])."""
    try:
        layer, dts = spec.split("/")
        ranges = []
        for part in dts.split(","):
            lo, _, hi = part.partition("-")
            ranges.append((int(lo), None if hi == "*" else int(hi or lo)))
        return int(layer), ranges
    except ValueError:
        raise _Unsupported(spec)


def split(rows: list) -> tuple:
    """(rules: rows this module evaluates, skipped: the others)."""
    rules, skipped = [], []
    for r in rows:
        node = r["layer"] if r["check"] == "output" else {"check": r["check"], "self": r["layer"], "args":
               [a for a in (r["other"], r["value"], {"metric": r["metric"]} if r["metric"] else None) if a is not None]}
        try:
            _check_tree(node)
            rules.append({"rule": r["rule"], "node": node})
        except _Unsupported:
            skipped.append(r)
    return rules, skipped


# --- evaluation ----------------------------------------------------------------

class _Eval:
    def __init__(self, layout, cell):
        self.ly, self.cell, self.dbu = layout, cell, layout.dbu
        self.memo: dict = {}
        self.layers = [(info.layer, info.datatype, li) for li, info in
                       ((li, layout.get_info(li)) for li in layout.layer_indexes())]

    def d(self, v) -> int:
        return v if isinstance(v, int) else round(v / self.dbu)

    def input(self, spec: str):
        layer, ranges = _layer_spec(spec)
        r = pya.Region()
        for ln, dt, li in self.layers:
            if ln == layer and any(lo <= dt and (hi is None or dt <= hi) for lo, hi in ranges):
                r += pya.Region(self.cell.begin_shapes_rec(li))
        return r

    def __call__(self, t):
        key = json.dumps(t, sort_keys=True)
        if key not in self.memo:
            self.memo[key] = self._eval(t)
        return self.memo[key]

    def _eval(self, t):
        if "input" in t:
            return self.input(t["input"])
        a, name, args = self(t["self"]), t.get("op") or t.get("check"), t["args"]
        if "check" in t:
            other = next((self(x) for x in args if isinstance(x, dict) and _is_tree(x)), None)
            d = self.d(next(x for x in args if isinstance(x, (int, float)) and not isinstance(x, bool)))
            metric = _METRICS[next((x["metric"] for x in args if isinstance(x, dict) and "metric" in x),
                                   "euclidian")]
            if name in _PAIR_CHECKS:
                return getattr(a, f"{name}_check")(other, d, False, metric)
            return getattr(a, f"{name}_check")(d, False, metric)
        if name in _BOOL:
            return getattr(a, _BOOL[name])(self(args[0]))
        if name in _SELECT:
            return getattr(a, name)(self(args[0]))
        if name in _UNARY:
            return getattr(a, _UNARY[name])()
        if name == "sized":
            return a.sized(self.d(args[0]))
        if name == "snap":
            return a.snapped(self.d(args[0]), self.d(args[0]))
        if name in ("outside_part", "inside_part"):
            return getattr(a, name)(self(args[0]))
        lo, hi = _area_bounds(args)
        to_dbu2 = lambda v: None if v is None else round(v / self.dbu ** 2)
        if lo is not None and hi is not None and lo == hi:      # with_area(a): exactly a
            hi_dbu = to_dbu2(hi) + 1
        else:
            hi_dbu = to_dbu2(hi)
        return a.with_area(to_dbu2(lo), hi_dbu, name == "without_area")


def _boxes(result) -> list:
    if isinstance(result, pya.EdgePairs):
        return [ep.bbox() for ep in result.each()]
    return [s.bbox() for s in result.each()]


def markers(rules: list, layout, cell) -> list:
    """[(rule, x1, y1, x2, y2)] in µm of every evaluated rule on cell (flat)."""
    ev = _Eval(layout, cell)
    out = []
    for r in rules:
        for b in _boxes(ev(r["node"])):
            db = b.to_dtype(layout.dbu)
            out.append((r["rule"], db.left, db.bottom, db.right, db.top))
    return out


def violations(rules: list, layout, cell) -> set:
    return {m[0] for m in markers(rules, layout, cell)}
