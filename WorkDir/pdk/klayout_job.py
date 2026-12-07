"""
KLayout on this machine — the same on a host with a local PDK and inside the
iic-osic-tools container. PCells run in this Python (the pip `klayout` module)
after load_pcells has run the PDK's PCell macro; only the DRC decks need the
KLayout program: $KLAYOUT, else `klayout` on PATH. The PDK is found through
$PDK_ROOT/$PDK (the paths in characterize.json / convert.json use them). Used
by export_gds.py, characterize_pdk.py, pdk_convert.py and drc_tools.py.
"""
import os
import shutil
import xml.etree.ElementTree as ET

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

KLAYOUT_ENV = "KLAYOUT"

# =============================================================================
# ALGORITHM
# =============================================================================

def klayout_bin() -> str:
    exe = os.environ.get(KLAYOUT_ENV) or shutil.which("klayout")
    if not exe:
        raise FileNotFoundError(f"klayout not found: put it on PATH or set ${KLAYOUT_ENV} to the binary")
    return exe


def pdk_env(pdk: str) -> None:
    """$PDK_ROOT must name the folder that holds <pdk>/libs.tech/klayout; $PDK defaults to `pdk`."""
    if not os.environ.get("PDK_ROOT"):
        raise EnvironmentError("$PDK_ROOT not set: the folder that contains <pdk>/libs.tech/klayout")
    os.environ.setdefault("PDK", pdk)


def load_pcells(macro: str) -> None:
    """Run the PDK's Python PCell macro (.lym) in this process, so the pip `klayout`
    module (pya) has the PCell library registered as KLayout's autorun would."""
    path = os.path.expandvars(macro)
    root = ET.parse(path).getroot()
    if root.findtext("interpreter") != "python":
        raise ValueError(f"{path}: not a Python macro, only KLayout itself can run it")
    try:
        exec(compile(root.findtext("text"), path, "exec"), {"__file__": path, "__name__": "__pcell_macro__"})
    except SystemExit:                  # the sky130 macro exits quietly when gdsfactory is missing
        raise ImportError(f"{path}: the PCell macro stopped (a missing package such as gdsfactory?)") from None
