"""
The device generators' output is the contract of the single-pass rework
(plan single_pass_device_generation.md, Phase 0). Proposed 2026-12-02, for approval.

  [GOLD]  data/golden_single_pass/<netlist>.json.gz: the full run() output of 011 (gpdk090,
          a*/m* netlists) and 012 (sky130, sky* netlists) at hier-placement 3d8d8ee, seed 42,
          sym_mode balanced, netlist sizes. Every key must stay equal, except the values the
          plan names as wrong today (012 runs only):
          - every group's intra_spacing (gpdk090 -0.24 µm on MOS groups; checked by
            test_pdk_leaks.py [OUT]),
          - matching_variants of the passive pairs (the groups whose variants have no slots:
            gpdk090 summary variants, OPEN-008 / OPEN-054).

  [PAIR]  the 11 passive pairs of sky03 / sky22 get a sky130 structure (plan Phase 2; fails
          until then). Approved 2026-12-02: four checks per pair, sizes by hand from
          WorkDir/pdk/sky130/pdk.json (not exact sizes: the arrangement is Phase 2's choice and
          routing may grow a variant):
          1. every variant has slots;
          2. the non-dummy slots hold exactly the pair's blocks;
          3. each member slot is the member's footprint (devices.<model>.footprint, swapped for
             R90/R270);
          4. each variant is at least the two footprints side by side or stacked, plus
             clearance and ring (either way, either rotation).

Not covered: --random-sizes (D5 changes it on purpose), --params files, sym_mode other than
balanced, sky16 (012 raises ValueError today), a22 (978 blocks).
"""
import functools
import gzip
import importlib.util
import json
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"
_GOLDEN = Path(__file__).resolve().parent / "data" / "golden_single_pass"
_MAX_DIFFS = 20


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g011 = _load("g011_golden", "011_netlisBlocksGenerator.py")
g012 = _load("g012_golden", "012_pdkDeviceGenerator.py")


@functools.lru_cache(maxsize=None)
def _generate(netlist: Path) -> dict:
    """The only place that names the generators: Phase 4 changes this function and nothing else."""
    if netlist.stem.startswith("sky"):
        return g012.run(str(netlist), 42, pdk_name="sky130")
    return g011.run(str(netlist), 42)


def _contract(data: dict, passive_pairs: set) -> dict:
    """data without the values the plan names as wrong today (012 runs only)."""
    if data["generation_params"]["source_netlist"].startswith("sky"):
        for g in data["groups"]:
            g.pop("intra_spacing", None)
            if g["group_id"] in passive_pairs:
                g.pop("matching_variants", None)
    return data


def _diff(a, b, path: str, out: list) -> None:
    if len(out) >= _MAX_DIFFS:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(a.keys() | b.keys(), key=str):
            if k not in a or k not in b:
                out.append(f"{path}.{k}: {'missing' if k not in b else 'new'}")
            else:
                _diff(a[k], b[k], f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            _diff(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(f"{path}: golden {json.dumps(a)[:80]} / now {json.dumps(b)[:80]}")


@pytest.mark.parametrize("golden", sorted(_GOLDEN.glob("*.json.gz")), ids=lambda p: p.name.split(".")[0])
def test_output_equals_golden(golden):
    gold = json.loads(gzip.decompress(golden.read_bytes()))
    passive_pairs = {g["group_id"] for g in gold["groups"]
                     if any("slots" not in v for v in g.get("matching_variants", []))}
    now = json.loads(json.dumps(_generate(_NETLISTS / f"{golden.name.split('.')[0]}.sp")))
    diffs: list = []
    _diff(_contract(gold, passive_pairs), _contract(now, passive_pairs), "", diffs)
    assert not diffs, "\n".join(diffs)


# --- [PAIR] passive pairs get a sky130 structure -----------------------------------------
# pdk.json, sky130_fd_pr__<model>:
#   res_xhigh_po_0p69: footprint w 1.27, h len + 4.72; clearance l/r 0.325, b/t 0.415; gap x -0.37, y 0.84
#   res_xhigh_po_0p35: footprint w 1.27, h len + 4.72; clearance l/r 0.155, b/t 0.415; gap x -0.71, y 0.84
#   cap_mim_m3_1:      footprint w w + 1.86, h l + 0.40; no ring; structure_gap cap|cap allows 0.0
#   p_ring:            footprint IW + 0.25 + 2 GRW, IL + 0.25 + 2 GRW; grw_min 0.23
# res side by side: IW = cl + w + gap.x + w + cr, IL = cb + h + ct
# res stacked:      IW = cl + w + cr,            IL = cb + h + gap.y + h + ct
# e.g. 0p35, len 12.38: side IW = 0.155 + 1.27 - 0.71 + 1.27 + 0.155 = 2.14 -> 2.85;
#      IL = 0.415 + 17.10 + 0.415 = 17.93 -> 18.64
PAIRS = [
    # netlist, members, member footprint (w, h), min (W, H) side by side, min (W, H) stacked
    ("sky03_ota2", ("xr12", "xr5"), (1.27, 7.97), (3.53, 9.51), (2.63, 18.32)),      # 0p69, len 3.25
    ("sky03_ota2", ("xc1", "xc0"), (10.86, 9.40), (21.72, 9.40), (10.86, 18.80)),    # mim 9 x 9
    ("sky03_ota2", ("xc2", "xc3"), (29.71, 28.25), (59.42, 28.25), (29.71, 56.50)),  # mim 27.85 x 27.85
    ("sky03_ota2", ("xr0", "xr13"), (1.27, 39.60), (2.85, 41.14), (2.29, 81.58)),    # 0p35, len 34.88
    ("sky22_biquad_tt", ("x1.x2.xr1", "x1.x2.xr2"), (1.27, 22.10), (2.85, 23.64), (2.29, 46.58)),  # 0p35, 17.38
    ("sky22_biquad_tt", ("x2.x2.xr1", "x2.x2.xr2"), (1.27, 22.10), (2.85, 23.64), (2.29, 46.58)),
    ("sky22_biquad_tt", ("xc1a", "xc1b"), (26.86, 25.40), (53.72, 25.40), (26.86, 50.80)),         # mim 25 x 25
    ("sky22_biquad_tt", ("xr2a", "xr2b"), (1.27, 17.10), (2.85, 18.64), (2.29, 36.58)),            # 0p35, 12.38
    ("sky22_biquad_tt", ("xr3a", "xr3b"), (1.27, 22.10), (2.85, 23.64), (2.29, 46.58)),
    ("sky22_biquad_tt", ("xc2a", "xc2b"), (26.86, 25.40), (53.72, 25.40), (26.86, 50.80)),
    ("sky22_biquad_tt", ("xr4a", "xr4b"), (1.27, 22.10), (2.85, 23.64), (2.29, 46.58)),
]
_TOL = 1e-6


@pytest.mark.parametrize("netlist, members, fp, side, stacked", PAIRS, ids=[f"{p[0][:5]}-{p[1][0]}" for p in PAIRS])
def test_passive_pair_has_sky130_structure(netlist, members, fp, side, stacked):
    data = _generate(_NETLISTS / f"{netlist}.sp")
    bid = {b["inst"]: b["block_id"] for b in data["blocks"]}
    want = {bid[m] for m in members}
    group = next((g for g in data["groups"] if set(g["block_ids"]) == want), None)
    assert group is not None, f"no group holds exactly {members}"
    variants = group.get("matching_variants", [])
    assert variants, "no variants"
    for v in variants:
        assert "slots" in v, f"variant without slots: {v}"                                   # 1
        real = [s for s in v["slots"] if not s["dummy"]]
        assert {s["block_id"] for s in real} == want                                         # 2
        for s in real:                                                                       # 3
            wh = (s["h"], s["w"]) if s["orient"] in ("R90", "R270") else (s["w"], s["h"])
            assert wh == pytest.approx(fp), f"slot {s['block_id']}: {wh} != footprint {fp}"
        w, h = v["width_um"], v["height_um"]                                                 # 4
        assert any(w >= a - _TOL and h >= b - _TOL for a, b in (side, stacked, side[::-1], stacked[::-1])), \
            f"variant {w} x {h} smaller than side by side {side} and stacked {stacked}"
