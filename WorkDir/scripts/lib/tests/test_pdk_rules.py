"""
gpdk090 values G3-G6 of .claude/plans/pdk_rules_per_pdk.md (Phases 1 and 3), written before
the implementation. User 2026-12-02: G5 option (a), G6 option (A).

Sources of expected values (never the code under test):
  [FAKE]  the fake pdk.json below: block_gap a|a 1.0, a|b 2.5; structure_gap c|c 0.7
          -> worst gap of the PDK = max(1.0, 2.5, 0.7) = 2.5 (plan D1)
  [SPC]   spacing.py constants _DEFAULT_X_SPACING 2.0, _DEFAULT_Y_SPACING 3.0
  [SKY]   pdk/sky130/pdk.json: grid 0.005, tracks pitch 0.28
  [GPDK]  myPDK/gpdk090_tech_simple.json: name gpdk090_simple_tech, manufacturing_grid 0.005
  [PIN]   pin_optimizer.py: _PIN_HALF 0.12; slot offset = pitch / 2 (user 2026-12-02, option A);
          chip power rail width 1.0 (_CHIP_RAIL_W, not in pdk.json)
  Hand calc of the slots: bbox y 0..1, pins 0.12..0.88, offset 0.14, pitch 0.28
          -> 0.14, 0.42, 0.70 (0.98 > 0.88)
"""
from pathlib import Path

import pytest

import pdk_fallback
import pin_optimizer
import spacing

_MISSING = Path("/nonexistent/gpdk090_file.json")

FAKE_PDK = {"block_gap": {"a|a": {"min": 1.0}, "a|b": {"min": 2.5}},
            "structure_gap": {"c|c": {"min": 0.7}}}


@pytest.fixture
def fresh(monkeypatch):
    """Empty fallback list and spacing caches; any gpdk090 spacing read raises."""
    monkeypatch.setattr(pdk_fallback, "fallbacks", [])
    monkeypatch.setattr(spacing, "_lut_cache", None)
    monkeypatch.setattr(spacing, "_pdk_cache", {"fake": FAKE_PDK})

    def no_gpdk():
        raise AssertionError("gpdk090 rules read for PDK spacing keys")
    monkeypatch.setattr(spacing, "_load_rules", no_gpdk)


# G4: a pair missing from block_gap/structure_gap -> worst gap of that PDK + one warning, no crash
def test_g4_missing_pair_uses_worst_gap_of_pdk(fresh):
    a, b = {"block_id": 1, "spacing_key": "fake:b"}, {"block_id": 2, "spacing_key": "fake:c"}
    assert spacing.compute_block_spacing(a, b) == (2.5, 2.5)                # [FAKE]
    assert spacing.compute_block_spacing(a, b) == (2.5, 2.5)
    assert [(f["kind"], f["item"], f["value"]) for f in pdk_fallback.fallbacks] == [
        ("block_gap", "fake:b|c", 2.5)]


# G3: PDK keys never build the gpdk090 table
def test_g3_pdk_keys_do_not_read_gpdk090(fresh):
    assert spacing.compute_block_spacing({"spacing_key": "fake:a"},
                                         {"spacing_key": "fake:a"}) == (1.0, 1.0)   # [FAKE]
    assert pdk_fallback.fallbacks == []


# G3: a gap category without values is reported, not silent
def test_g3_unknown_category_is_reported(monkeypatch):
    monkeypatch.setattr(pdk_fallback, "fallbacks", [])
    assert spacing._resolve("no_such_category", {}) == (2.0, 3.0)          # [SPC]
    assert [(f["kind"], f["item"]) for f in pdk_fallback.fallbacks] == [
        ("between_topologies", "no_such_category")]


# G5 (a): the grid of a pdk.json PDK comes from its pdk.json, without the gpdk090 tech file
def test_g5_grid_from_pdk_json(monkeypatch):
    monkeypatch.setattr(spacing, "_GPDK_TECH_PATH", _MISSING)
    assert spacing.pdk_grid("sky130A") == 0.005                             # [SKY] "pdk": "sky130A"


def test_g5_gpdk090_grid_unchanged():
    assert spacing.pdk_grid("gpdk090_simple_tech") == 0.005                 # [GPDK]


# G6 (A): blocks with a sky130 spacing_key take their pin slots from sky130 tracks
def test_g6_pin_slots_from_pdk_tracks(monkeypatch):
    monkeypatch.setattr(pin_optimizer, "_DEFAULT_PDK_PATH", _MISSING)
    monkeypatch.setattr(pdk_fallback, "fallbacks", [])
    placed = {"0": {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": 2.0, "y_max": 1.0},
                    "pins": {"P1": {"x": 0.0, "y": 0.5}}}}
    blocks = {"0": {"spacing_key": "sky130A:n_ring"}}
    out = pin_optimizer.optimize_pin_positions(placed, [], blocks)
    r = out["0"]["pins"]["P1"]
    assert round((r["y_min"] + r["y_max"]) / 2, 6) in (0.14, 0.42, 0.70)    # [SKY] [PIN] hand calc
    assert [(f["kind"], f["item"], f["value"]) for f in pdk_fallback.fallbacks] == [
        ("routing", "power rail width", 1.0)]                               # [PIN]
