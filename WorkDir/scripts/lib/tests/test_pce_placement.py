"""
101 places the structures of the pCell-model PDKs legally (plan pce_model_devices.md phase 4b,
tests H1–H2 approved 2026-12-15).

Expected values:
  H1 the manufacturing grid of pce_tech_<pdk>.json (szaboga1's technology files): 0.005 µm for
     sky130A and gf180mcuD.
  H2 as test_sky_rings_spacing.py T11 (OPEN-006): every block and composite placed; the Euclidean
     gap of every block pair at least the block gap of their spacing keys (the scanned block_gap /
     structure_gap of gaps_<pdk>.json); every edge on the 0.005 grid.
"""
import copy
import importlib.util
import math
import random
from pathlib import Path

import pytest

import milp
from hierarchy_builder import build_composite_blocks
from spacing import compute_block_spacing, pdk_grid

_SCRIPTS = Path(__file__).resolve().parents[2]
_WORKDIR = _SCRIPTS.parent
GRID = 0.005


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g013 = _load("g013_pce_place", _SCRIPTS / "013_deviceGenerator.py")
_CACHE = {}


# --- H1 grid ------------------------------------------------------------------------------------

@pytest.mark.parametrize("pdk", ["sky130A", "gf180mcuD"])
def test_h1_pdk_grid(pdk):
    assert pdk_grid(pdk) == pytest.approx(GRID)


# --- H2 legal placement -------------------------------------------------------------------------

def _o101():
    if "o101" not in _CACHE:
        o = _load("o101_pce_place", _SCRIPTS / "101_placementOptimizer.py")
        o.WARMUP_N_RUNS, o.USE_CONTOUR_BASELINE, o.SA_MAX_ITER, o.RUN_MODE = 0, False, 3000, ""
        _CACHE["o101"] = o
    return _CACHE["o101"]


def _dist(a, b):
    dx, dy = max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0)
    return math.hypot(dx, dy)


NETLISTS = [("sky130A", "sky01_ota1.sp"), ("sky130A", "sky17_ex_nmos_sf_bulk_src.sp"),
            ("gf180mcuD", "gf180/gf01_opc.sp"), ("gf180mcuD", "gf180/gf02_vbgen_ota.sp")]


@pytest.mark.parametrize("pair", [("SequencePairTopology", "SimulatedAnnealingOptimizer", ""),
                                  ("BStarTopology", "SimulatedAnnealingOptimizer", ""),
                                  ("ILPTopology", "ILPOptimizer", "highs"),
                                  ("ILPTopology", "ILPOptimizer", "gurobi")],
                         ids=["SP", "BStar", "ILP-highs", "ILP-gurobi"])
@pytest.mark.parametrize("pdk,netlist", NETLISTS, ids=[n.split("/")[-1] for _, n in NETLISTS])
def test_h2_placement_is_legal(pdk, netlist, pair):
    if pair[2] == "gurobi" and not milp.gurobi_licensed():
        pytest.skip("no gurobipy or no full Gurobi licence")
    if netlist not in _CACHE:
        _CACHE[netlist] = g013.run(str(_WORKDIR / "#Netlists" / netlist), 1, pdk=pdk)
    data, o101 = _CACHE[netlist], _o101()
    o101.TOPOLOGY, o101.OPTIMIZER, backend = pair
    if backend:
        o101.ILP_SOLVER_PARAMS.backend = backend
    random.seed(0)
    out = o101.run(copy.deepcopy(data))
    rects = {b: tuple(p["main_bbox"][k] for k in ("x_min", "y_min", "x_max", "y_max"))
             for b, p in out["placement"]["placed_blocks"].items() if not b.startswith("__")}
    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    key = {str(i): b["spacing_key"] for i, b in by_id.items()}
    comps, inside = build_composite_blocks([g for g in data["groups"] if g.get("matching_variants")], by_id)
    key.update({str(c["block_id"]): c["spacing_key"] for c in comps})
    assert set(rects) == {str(c["block_id"]) for c in comps} | {str(b) for b in by_id if b not in inside}
    bids = sorted(rects)
    for i, a in enumerate(bids):
        for b in bids[i + 1:]:
            need = compute_block_spacing({"spacing_key": key[a]}, {"spacing_key": key[b]}).x_spacing
            assert _dist(rects[a], rects[b]) >= need - 2e-6, (a, key[a], b, key[b], need)
    for b, r in rects.items():
        assert all(abs(v / GRID - round(v / GRID)) < 1e-6 for v in r), (b, r)
