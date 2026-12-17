"""
Generic PCell abstraction over the PDKs of the pCell model (WorkDir/pdk/<name>/devices_<name>.json,
plan pce_model_devices.md phase 2b), loaded by lib/pdk_model; values come from lib/device_sizes and
the PDK's own pCell (exact per size, cached). One code path for every device of every PDK.
Nothing here knows a PDK.

load_pdk(name)                        -> dict
pcell_params(pdk, model, values)      -> {pcell parameter: value}
footprint(pdk, model, pcell_params)   -> (width, height) of one copy, µm
origin(pdk, model, pcell_params)      -> (x0, y0): lower-left corner of the copy in the PCell frame
pin_groups(pdk, model, pcell_params)  -> {pin group: layer}
pin_rects(pdk, model, params, group)  -> pin rects of one copy (PCell frame, on grid)
"""
from __future__ import annotations

from pathlib import Path

from spice_parser import eval_expr

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

_PDK_ROOT = Path(__file__).resolve().parents[2] / "pdk"
_ROUND = 6

# =============================================================================
# ALGORITHM
# =============================================================================

def load_pdk(name: str) -> dict:
    if not (_PDK_ROOT / name / f"devices_{name}.json").exists():
        raise FileNotFoundError(f"load_pdk: no {name}/devices_{name}.json in {_PDK_ROOT}")
    import pdk_model            # pip klayout and the pCell model: imported on first use
    return pdk_model.load(name)


def snap(value: float, grid: float) -> float:
    return round(round(value / grid) * grid, _ROUND)


def pcell_params(pdk: dict, model: str, values: dict) -> dict:
    """Netlist values (e.g. {"W", "L", "nf"}) -> PCell parameters."""
    import device_sizes
    return device_sizes.size(pdk["pdk"], model, values)["params"]


def _linear(coefs: dict, env: dict) -> float:
    return sum(c * (1.0 if term == "1" else eval_expr(term, env)) for term, c in coefs.items())


def _geometry(pdk: dict, model: str, params: dict) -> tuple:
    import device_sizes
    return device_sizes._geometry(pdk["pdk"], model, tuple(sorted(params.items())))


def footprint(pdk: dict, model: str, params: dict) -> tuple[float, float]:
    x0, y0, x1, y1 = _geometry(pdk, model, params)[0]
    return round(x1 - x0, _ROUND), round(y1 - y0, _ROUND)


def origin(pdk: dict, model: str, params: dict) -> tuple[float, float]:
    return _geometry(pdk, model, params)[0][:2]


def insets(pdk: dict, model: str, params: dict) -> tuple[float, float]:
    """(bottom, top) distance from the footprint to the channel layer (poly): row gaps are set poly to
    poly."""
    (_, y0, _, y1), _, ch = _geometry(pdk, model, params)
    return (round(ch[0] - y0, _ROUND), round(y1 - ch[1], _ROUND)) if ch else (0.0, 0.0)


def _pce_pins(pdk: dict, model: str, params: dict, group: str) -> list:
    """(layer, rect) of the group's terminals, sorted along x then y."""
    d, pins = pdk["devices"][model], _geometry(pdk, model, params)[1]
    return sorted((p for t in d["pin_groups"][group] for p in pins.get(d["pdk_terminals"][t], [])),
                  key=lambda p: (p[1][0], p[1][1]))


def pin_groups(pdk: dict, model: str, params: dict) -> dict:
    return {g: _pce_pins(pdk, model, params, g)[0][0] for g in pdk["devices"][model]["pin_groups"]
            if _pce_pins(pdk, model, params, g)}


def layer_gds(pdk: dict, layer) -> list:
    """[layer, datatype] of a pin_groups layer: the conductor it names (pcell_<pdk>.toml connectivity)."""
    import pdk_cells
    c = next(c for c in pdk_cells._toml(pdk["pdk"])["connectivity"]["conductors"] if c["name"] == layer)
    return list(pdk_cells._layermap(pdk["pdk"])[c["layer"]])


def pin_rects(pdk: dict, model: str, params: dict, group: str) -> list:
    """Pin rects (x0, y0, x1, y1) of one copy in the PCell frame, sorted along x then y."""
    return [tuple(r) for _, r in _pce_pins(pdk, model, params, group)]
