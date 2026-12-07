"""
pdk_tree: expand / compress of the compact PDK JSON trees (WorkDir/pdk/pdk_tree.py).

Expected values follow the format rules in the module docstring: a "@name" string is
that ref's value; a family member's @set is deep-merged over the family body (dicts
recursively, anything else replaced).
"""
import importlib.util
from pathlib import Path

_PDK = Path(__file__).resolve().parents[3] / "pdk"
_spec = importlib.util.spec_from_file_location("pdk_tree_t", _PDK / "pdk_tree.py")
pdk_tree = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pdk_tree)

LIMITED = {"left": {"limited_by": ["klayout:difftap.3"]}, "top": {"limited_by": ["klayout:licon.14"]}}
PASSES = {"left": {"pass_intervals": [[0.145, 2.0]]}, "top": {"pass_intervals": [[0.09, 2.0]]}}
MERGED = {"left": {"limited_by": ["klayout:difftap.3"], "pass_intervals": [[0.145, 2.0]]},
          "top": {"limited_by": ["klayout:licon.14"], "pass_intervals": [[0.09, 2.0]]}}


def test_merge_ref_over_ref_is_deep():
    """Regression OPEN-058: compress failed "tree does not expand back" on the KLayout-only
    sky130 run; cause: merge() resolved a "@ref" only when the other side was a dict, so a
    ref over a ref replaced the base and its keys (limited_by) were lost."""
    refs = {"a": LIMITED, "b": PASSES}
    assert pdk_tree.merge("@a", "@b", refs) == MERGED


def test_family_member_ref_over_body_ref():
    """Regression OPEN-058: the same through expand(): body and member @set both hold a ref."""
    tree = {"@refs": {"a": LIMITED, "b": PASSES},
            "devices": {"nmos": {"@members": {"nfet": {"@set": {"scans": {"clearance": "@b"}}}},
                                 "scans": {"clearance": "@a"}}}}
    assert pdk_tree.expand(tree)["devices"]["nfet"]["scans"]["clearance"] == MERGED
