"""
characterize_pdk.baseline under the in-process rule checker (--checker auto / rules).

Regression (no OPEN id, found in the A3 check 2026-12-08): sky01 placed from a netlist-only
pdk.json exported with 4 licon.7 DRC violations that the shipped pdk.json files as intrinsic;
cause: the baseline checked the cells with the rule table, which skips rules it cannot express
(licon.7, off-grid, universal .drc rules), so those rules were missing from
intrinsic_violations (and the real-deck verify would then report them as failures).

Source of the expected value (never the code under test), by hand:
  [KL] KLayout DRC reference: layer.drc(width < 0.5) flags every polygon edge pair closer than
       0.5 µm, so a 0.3 µm box breaks the rule on its own. drc_rules skips the universal .drc
       form (test_drc_rules: unsupported rows are listed as skipped).
"""
import importlib.util
import shutil
import sys
from pathlib import Path

import pya
import pytest

_PDK_DIR = Path(__file__).resolve().parents[3] / "pdk"
sys.path.insert(0, str(_PDK_DIR))
_spec = importlib.util.spec_from_file_location("characterize_pdk_baseline", _PDK_DIR / "characterize_pdk.py")
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)

needs_klayout = pytest.mark.skipif(shutil.which("klayout") is None, reason="klayout binary not on PATH")

_DECK = """source($input, $top_cell) if $input
report('t', $report) if $report
a = polygons(1, 0)
a.drc(width < 0.5).output('r.skip', 'r.skip : min. width 0.5um')
"""


class _Lab:
    """What baseline needs of characterize_pdk.Lab: one ringless model, a bare 0.3 µm box."""

    def __init__(self, deck: str):
        self.ly = pya.Layout()
        self.ly.dbu = 0.001
        self.spec = {"devices": {"m": {}}, "container": {"drc": [{"tool": "klayout", "deck": deck, "vars": {}}]}}
        self.scope = {"models": {"m"}}
        self.intrinsic, self.models_in, self._n = {}, {}, 0
        self.box = self.ly.create_cell("BOX")
        self.box.shapes(self.ly.layer(1, 0)).insert(pya.DBox(0, 0, 0.3, 0.3))

    def ring_of(self, model):
        return None

    def new_cell(self, prefix="F"):
        self._n += 1
        return self.ly.create_cell(f"{prefix}{self._n}")

    def device(self, model):
        self.models_in.setdefault(self.box.cell_index(), set()).add(model)
        return self.box.cell_index()


@needs_klayout
def test_baseline_keeps_rules_the_table_skips(tmp_path, monkeypatch):
    """The rule the table skips (r.skip) is still intrinsic to model m under the rules checker."""
    deck = tmp_path / "t.drc"
    deck.write_text(_DECK)
    lab = _Lab(str(deck))
    rules, decks = cp.record_rules(lab.spec["container"]["drc"], required=True)
    assert rules == [] and decks == []              # recorded; its only rule is skipped
    monkeypatch.setattr(cp, "_RULES", rules)
    monkeypatch.setattr(cp, "_DECKS", decks)
    monkeypatch.setattr(cp, "_WORK_DIR", str(tmp_path))
    assert cp.baseline(lab) == {"m": ["klayout:r.skip"]}
