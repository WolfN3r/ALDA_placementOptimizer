"""
Generic PCell abstraction over WorkDir/pdk/<name>/pdk.json (written by
WorkDir/pdk/characterize_pdk.py, a compact tree expanded by
WorkDir/pdk/pdk_tree.py on load). One code path for every device of every
PDK: the device's pdk.json entry says how netlist values become PCell
parameters and gives its footprint as linear terms of those parameters.
Nothing here knows a PDK.

set_pdk_roots(roots)                  -> search path = roots, then the shipped WorkDir/pdk
pdk_dirs(roots=PDK_ROOTS)             -> {name: folder} of every <root>/<name>/pdk.json, first root wins
load_pdk(name)                        -> dict
pcell_params(pdk, model, values)      -> {pcell parameter: value}
footprint(pdk, model, pcell_params)   -> (width, height) of one copy, µm
origin(pdk, model, pcell_params)      -> (x0, y0): lower-left corner of the copy in the PCell frame
pin_groups(pdk, model, pcell_params)  -> {pin group: layer}
pin_rects(pdk, model, params, group)  -> pin rects of one copy (PCell frame, on grid)

A PDK of the pCell model (WorkDir/pdk/<name>/devices_<name>.json, plan pce_model_devices.md phase
2b) is loaded by lib/pdk_model ("source": "pce"); its values come from lib/device_sizes and the
PDK's own pCell (exact per size, cached), not from fitted pdk.json terms.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

from spice_parser import eval_expr

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

_PDK_ROOT = Path(__file__).resolve().parents[2] / "pdk"
sys.path.insert(0, str(_PDK_ROOT))
import pdk_tree     # noqa: E402  (lives next to the PDK files, shared with the container scripts)
_ROUND = 6
_GRID_TOL = 1e-6        # in grid steps: float noise, not a real step

# Search path of the <name>/pdk.json folders (main.py --pdk-root). set_pdk_roots also puts the
# roots into ENV_ROOTS, so spawned worker processes (ILP warmups) import the same path.
ENV_ROOTS = "ALDA_PDK_ROOTS"
PDK_ROOTS: list = [Path(r) for r in os.environ.get(ENV_ROOTS, "").split(os.pathsep) if r] + [_PDK_ROOT]

# =============================================================================
# ALGORITHM
# =============================================================================

def set_pdk_roots(roots) -> None:
    PDK_ROOTS[:] = [Path(r).expanduser().resolve() for r in roots] + [_PDK_ROOT]
    os.environ[ENV_ROOTS] = os.pathsep.join(str(r) for r in PDK_ROOTS[:-1])


def pdk_dirs(roots=None) -> dict:
    found: dict = {}
    for root in PDK_ROOTS if roots is None else roots:
        for f in sorted(Path(root).glob("*/pdk.json")):
            found.setdefault(f.parent.name, f.parent)
    return found


def _pce(pdk: dict) -> bool:
    return pdk.get("source") == "pce"


def load_pdk(name: str) -> dict:
    if (_PDK_ROOT / name / f"devices_{name}.json").exists():
        import pdk_model            # pip klayout and the pCell model: only for such a PDK
        return pdk_model.load(name)
    folder = pdk_dirs().get(name)
    if folder is None:
        raise FileNotFoundError(f"load_pdk: no {name}/pdk.json in {', '.join(map(str, PDK_ROOTS))}"
                                " — run WorkDir/pdk/characterize_pdk.py")
    return pdk_tree.load(folder / "pdk.json")


def snap(value: float, grid: float) -> float:
    return round(round(value / grid) * grid, _ROUND)


def pcell_params(pdk: dict, model: str, values: dict) -> dict:
    """Netlist values (e.g. {"W", "L", "nf"}) -> PCell parameters, each
    snap_params entry rounded to the grid the PCell draws it on."""
    if _pce(pdk):
        import device_sizes
        return device_sizes.size(pdk["pdk"], model, values)["params"]
    d = pdk["devices"][model]
    env = {**pdk["netlist_defaults"], **values}
    p = {k: round(eval_expr(v, env), _ROUND) for k, v in d["map"].items()}
    for k, grid in d["snap_params"].items():
        p[k] = snap(p[k], grid)
    return p


def _linear(coefs: dict, env: dict) -> float:
    return sum(c * (1.0 if term == "1" else eval_expr(term, env)) for term, c in coefs.items())


def _geometry(pdk: dict, model: str, params: dict) -> tuple:
    import device_sizes
    return device_sizes._geometry(pdk["pdk"], model, tuple(sorted(params.items())))


def footprint(pdk: dict, model: str, params: dict) -> tuple[float, float]:
    if _pce(pdk):
        x0, y0, x1, y1 = _geometry(pdk, model, params)[0]
        return round(x1 - x0, _ROUND), round(y1 - y0, _ROUND)
    fp = pdk["devices"][model]["footprint"]
    return round(_linear(fp["w"], params), _ROUND), round(_linear(fp["h"], params), _ROUND)


def _snap_up(value: float, grid: float) -> float:
    return round(math.ceil(value / grid - _GRID_TOL) * grid, _ROUND)


def _snap_down(value: float, grid: float) -> float:
    return round(math.floor(value / grid + _GRID_TOL) * grid, _ROUND)


def origin(pdk: dict, model: str, params: dict) -> tuple[float, float]:
    if _pce(pdk):
        return _geometry(pdk, model, params)[0][:2]
    fp = pdk["devices"][model]["footprint"]
    return round(_linear(fp["x0"], params), _ROUND), round(_linear(fp["y0"], params), _ROUND)


def insets(pdk: dict, model: str, params: dict) -> tuple[float, float]:
    """(bottom, top) distance from the footprint to the channel layer (poly): row gaps are set poly to
    poly. pdk.json: the fitted inset_bottom / inset_top."""
    if _pce(pdk):
        (_, y0, _, y1), _, ch = _geometry(pdk, model, params)
        return (round(ch[0] - y0, _ROUND), round(y1 - ch[1], _ROUND)) if ch else (0.0, 0.0)
    fp = pdk["devices"][model]["footprint"]
    return round(_linear(fp["inset_bottom"], params), _ROUND), round(_linear(fp["inset_top"], params), _ROUND)


def _pce_pins(pdk: dict, model: str, params: dict, group: str) -> list:
    """(layer, rect) of the group's terminals, sorted along x then y."""
    d, pins = pdk["devices"][model], _geometry(pdk, model, params)[1]
    return sorted((p for t in d["pin_groups"][group] for p in pins.get(d["pdk_terminals"][t], [])),
                  key=lambda p: (p[1][0], p[1][1]))


def pin_groups(pdk: dict, model: str, params: dict) -> dict:
    if _pce(pdk):
        return {g: _pce_pins(pdk, model, params, g)[0][0] for g in pdk["devices"][model]["pin_groups"]
                if _pce_pins(pdk, model, params, g)}
    return {g: pg["layer"] for g, pg in pdk["devices"][model]["pins"].items()}


def layer_gds(pdk: dict, layer) -> list:
    """[layer, datatype] of a pin_groups layer: a pCell-model PDK names the conductor
    (pcell_<pdk>.toml connectivity), a pdk.json PDK gives the pair."""
    if not _pce(pdk):
        return layer
    import pdk_cells
    c = next(c for c in pdk_cells._toml(pdk["pdk"])["connectivity"]["conductors"] if c["name"] == layer)
    return list(pdk_cells._layermap(pdk["pdk"])[c["layer"]])


def pin_rects(pdk: dict, model: str, params: dict, group: str) -> list:
    """Pin rects (x0, y0, x1, y1) of one copy in the PCell frame, one per shape of
    the pins group in its order. Size = max(fitted size, <size>_min) (a lower bound
    where the fit is not exact); every edge snapped inward to the grid, so the
    rect is on grid and inside the real metal. A fixed cell stores its rects as is
    ("rects"); a ring group ("ring_w") gives the four bands of each fitted outer rect."""
    if _pce(pdk):
        return [tuple(r) for _, r in _pce_pins(pdk, model, params, group)]
    g, grid = pdk["devices"][model]["pins"][group], pdk["grid"]
    if "rects" in g:
        return [tuple(r) for r in g["rects"]]
    n = round(eval_expr(g["count"], params))
    out = []
    for k in range(n):
        env = {**params, "k": k, "first": float(k == 0), "last": float(k == n - 1)}
        cx, cy = _linear(g["cx"], env), _linear(g["cy"], env)
        w = max(_linear(g["w"], env), g.get("w_min", 0.0))
        h = max(_linear(g["h"], env), g.get("h_min", 0.0))
        r = (_snap_up(cx - w / 2, grid), _snap_up(cy - h / 2, grid), _snap_down(cx + w / 2, grid), _snap_down(cy + h / 2, grid))
        if "ring_w" in g:
            b = _snap_down(g["ring_w"], grid)
            out += [(r[0], r[1], r[2], r[1] + b), (r[0], r[3] - b, r[2], r[3]),
                    (r[0], r[1] + b, r[0] + b, r[3] - b), (r[2] - b, r[1] + b, r[2], r[3] - b)]
        else:
            out.append(r)
    return out
