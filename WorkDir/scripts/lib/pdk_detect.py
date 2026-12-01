"""
Pick the PDK of a netlist from its device model names
(.claude/plans/pdk_auto_detect.md).

models_in(path)                      -> {model: [(subckt, inst), ...]}
detect(models, pdk_root, pdk="")     -> (pdk name, report), ValueError if no single PDK fits
check_blocks(data, models, drop)     -> ValueError on `error` blocks, or (drop) a warning
                                        and data["dropped_devices"]

A PDK is every WorkDir/pdk/<name>/pdk.json (its `devices`) plus gpdk090, the default,
matched by 011's model tables. Models are read as 011 reads them: an M line's model is
its 6th token, other lines take the last positional token, a token naming a .subckt
of the file is a call; an R/C line that is no call is a gpdk090 passive.
"""
from __future__ import annotations

import functools
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger
from pcell import pdk_tree
from spice_parser import _logical_lines, _read_subckts

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

GPDK090 = "gpdk090"
_R_LINE, _C_LINE = "<R line>", "<C line>"     # 011 places any R/C line as res_poly / cap_mom
_GEN011 = Path(__file__).parents[1] / "011_netlisBlocksGenerator.py"

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

@functools.cache
def _gpdk090_models() -> frozenset:
    spec = importlib.util.spec_from_file_location("gen011", _GEN011)
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    return frozenset(gen._MODEL_MAP) | gen._RESISTOR_MODELS | gen._CAPACITOR_MODELS | {_R_LINE, _C_LINE}


def models_in(path) -> dict:
    subckts, _ = _read_subckts(_logical_lines(Path(path)))
    models: dict = {}
    for name, (_, _, _, body) in subckts.items():
        for tok in body:
            pos = [t for t in tok[1:] if "=" not in t]
            last = pos[-1].lower() if pos else ""
            if last in subckts:
                continue
            letter = tok[0][0].lower()
            if letter == "m" and len(tok) > 5:
                model = tok[5].lower()
            elif letter in "rc":
                model = _R_LINE if letter == "r" else _C_LINE
            else:
                model = last
            models.setdefault(model, []).append((name, tok[0]))
    return models


def detect(models: dict, pdk_root: Path, pdk: str = "") -> tuple:
    known = {GPDK090: _gpdk090_models()}
    for f in sorted(Path(pdk_root).glob("*/pdk.json")):
        known[f.parent.name] = {m.lower() for m in pdk_tree.load(f)["devices"]}
    if pdk and pdk not in known:
        raise ValueError(f"--pdk {pdk}: no folder {Path(pdk_root) / pdk}; PDKs: {', '.join(known)}")

    if pdk:
        fits = [pdk]
    elif not models:
        fits = [GPDK090]
    else:
        fits = [n for n, k in known.items() if set(models) <= k]
    if len(fits) == 1 and set(models) <= known[fits[0]]:
        report = f"{'given' if pdk else 'auto'}, {len(models)}/{len(models)} models"
        logger.info("PDK: %s (%s)", fits[0], report)
        return fits[0], report

    bad = [m for m in sorted(models) if m not in known[pdk]] if pdk else sorted(models)
    lines = [f"{m} ({', '.join(f'{i} in {s}' for s, i in models[m])}): "
             f"{', '.join(n for n, k in known.items() if m in k) or 'no PDK'}" for m in bad]
    head = f"models missing from {pdk}" if pdk else f"no single PDK knows all models (fits: {fits or 'none'})"
    msg = f"{head} — model (instances): PDKs that know it\n  " + "\n  ".join(lines)
    logger.error(msg)
    raise ValueError(msg)


def check_blocks(data: dict, models: dict, drop_unknown: bool) -> None:
    where = {(s, i.lower()): m for m, insts in models.items() for s, i in insts}
    bad = []
    for b in data["blocks"]:
        if "error" in b:
            prefix, _, local = b["inst"].rpartition(".")
            bad.append({"inst": b["inst"], "model": where.get((data["instances"].get(prefix), local), ""),
                        "error": b["error"]})
    if not bad:
        return
    msg = f"{len(bad)} device(s) without a valid block:\n  " + "\n  ".join(
        f"{d['inst']} ({d['model']}): {d['error']}" for d in bad)
    if not drop_unknown:
        logger.error(msg)
        raise ValueError(msg + "\n(--drop-unknown drops them)")
    logger.warning("Dropped %s", msg)
    data["dropped_devices"] = bad
