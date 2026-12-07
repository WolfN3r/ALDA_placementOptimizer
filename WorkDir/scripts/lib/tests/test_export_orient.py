"""
export_gds.block_trans: a placed block's cell drawn in its 101 orientation (R0, MY, MX, R180),
with and without the 90° variant rotation. Written before the R180/MX fix (03b97a1 let 101
place child subckts as R180 / MX; export_gds only knew R0 / MY).

Sources of expected values (never the code under test), all by hand:
  [LEF]  lib/hier_placer.py docstring (LEF/DEF): MX y -> H - y, MY x -> W - x, R180 both,
         in the block's footprint W x H, lower-left corner at main_bbox (x_min, y_min)
  [ROT]  export_gds.build comment: 90° CW maps the unrotated cell frame (0..W0, 0..H0) to
         (0..H0, 0..W0) by (x, y) -> (y, W0 - x); W0 = the rotated variant's height
"""
import importlib.util
from pathlib import Path

import pya
import pytest

_WORKDIR = Path(__file__).resolve().parents[3]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export_gds = _load("export_gds_orient", _WORKDIR / "pdk" / "export_gds.py")
TOL = 1e-9

# Cell 4 x 2 (unrotated), placed with its lower-left corner at (10, 20); marker point (1, 0.5)
# near the cell's lower-left corner, so every flip moves it somewhere else.
FLAT = {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": 4.0, "y_max": 2.0}}
FLAT_MB = {"x_min": 10.0, "y_min": 20.0, "x_max": 14.0, "y_max": 22.0}
# [LEF] W = 4, H = 2: R0 (1, 0.5); MY (4-1, 0.5); MX (1, 2-0.5); R180 (4-1, 2-0.5); + (10, 20)
FLAT_POINT = {"R0": (11.0, 20.5), "MY": (13.0, 20.5), "MX": (11.0, 21.5), "R180": (13.0, 21.5)}

# Same cell as a 90° variant: footprint 2 x 4 (W0 = 4), placed at (10, 20)
ROT = {"rotation_deg": 90, "main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": 2.0, "y_max": 4.0}}
ROT_MB = {"x_min": 10.0, "y_min": 20.0, "x_max": 12.0, "y_max": 24.0}
# [ROT] (1, 0.5) -> (0.5, 4-1) = (0.5, 3); then [LEF] with W = 2, H = 4:
# R0 (0.5, 3); MY (2-0.5, 3); MX (0.5, 4-3); R180 (2-0.5, 4-3); + (10, 20)
ROT_POINT = {"R0": (10.5, 23.0), "MY": (11.5, 23.0), "MX": (10.5, 21.0), "R180": (11.5, 21.0)}


def _close(p: pya.DPoint, xy: tuple) -> bool:
    return abs(p.x - xy[0]) < TOL and abs(p.y - xy[1]) < TOL


def _box(mb: dict) -> pya.DBox:
    return pya.DBox(mb["x_min"], mb["y_min"], mb["x_max"], mb["y_max"])


@pytest.mark.parametrize("orient", ["R0", "MY", "MX", "R180"])
def test_flat_block_point(orient):
    """[LEF] the marker lands where the flip formula puts it."""
    t = export_gds.block_trans(FLAT, FLAT_MB, orient)
    assert _close(t * pya.DPoint(1.0, 0.5), FLAT_POINT[orient])


@pytest.mark.parametrize("orient", ["R0", "MY", "MX", "R180"])
def test_flat_block_fills_main_bbox(orient):
    """[LEF] a flip stays inside the footprint: the cell box maps onto main_bbox exactly."""
    t = export_gds.block_trans(FLAT, FLAT_MB, orient)
    assert t * pya.DBox(0.0, 0.0, 4.0, 2.0) == _box(FLAT_MB)


@pytest.mark.parametrize("orient", ["R0", "MY", "MX", "R180"])
def test_rotated_block_point(orient):
    """[ROT] then [LEF]: the 90° variant rotation comes first, the orientation after it."""
    t = export_gds.block_trans(ROT, ROT_MB, orient)
    assert _close(t * pya.DPoint(1.0, 0.5), ROT_POINT[orient])


@pytest.mark.parametrize("orient", ["R0", "MY", "MX", "R180"])
def test_rotated_block_fills_main_bbox(orient):
    """[ROT] the unrotated cell box (4 x 2) maps onto the 2 x 4 main_bbox exactly."""
    t = export_gds.block_trans(ROT, ROT_MB, orient)
    assert t * pya.DBox(0.0, 0.0, 4.0, 2.0) == _box(ROT_MB)


def test_unknown_orientation_still_rejected():
    """An orientation outside 101's MACRO_ORIENTS (e.g. a 90° turn of a macro) stays an error."""
    with pytest.raises(ValueError):
        export_gds.block_trans(FLAT, FLAT_MB, "R90")
