"""sky130A DRC deck in Python (klayout.db), written from the SkyWater periphery rules:
https://skywater-pdk.readthedocs.io/en/main/rules/periphery.html (tables 29-78).

Every rule of that page is either checked here (rule id = the page's id) or listed in
NOT_CHECKED with the reason. Assumptions:
- Al back end (sky130A): CU-only rules are not checked, AL rules are.
- Periphery only: "P" rules are applied everywhere; areaid.ce (core) is not handled.
- capm / cap2m: the page documents the old met2/via2 MiM flow with N/A values; sky130A puts
  capm on met3/via3 and cap2m on met4/via4, values from the PDK deck sky130A_mr.drc.
- Huge metal (m1.3, m2.3, m3.3, m4.5) = metal wider than 3.0 um (sky130A_mr.drc definition).

Input:  a GDS/OASIS file, top cell (default: the single top cell). Checks run flat.
Output: KLayout report database (.lyrdb, open in KLayout's marker browser) and/or JSON
        {"top", "violations": {rule: {"desc", "count", "boxes"}}, "not_checked"}.

Usage (pip package `klayout` in .venv, or the KLayout app's own Python):
  .venv/bin/python WorkDir/pdk/sky130_drc.py <in.gds> [--top CELL] [--report out.lyrdb] [--json out.json]
  klayout -b -r WorkDir/pdk/sky130_drc.py -rd input=<in.gds> [-rd top=CELL] [-rd report=..] [-rd json_out=..]
"""
from __future__ import annotations

# ===========================================================================
# Imports
# ===========================================================================
import argparse
import json
import logging
import sys

import klayout.db as db
import klayout.rdb as rdb

# ===========================================================================
# Constants
# ===========================================================================
DEBUG = False
RULES_URL = "https://skywater-pdk.readthedocs.io/en/main/rules/periphery.html"

LAYERS = {
    "nwell": (64, 20), "dnwell": (64, 18), "pwbm": (19, 44), "diff": (65, 20), "tap": (65, 44),
    "poly": (66, 20), "licon": (66, 44), "li": (67, 20), "mcon": (67, 44),
    "m1": (68, 20), "via": (68, 44), "m2": (69, 20), "via2": (69, 44), "m3": (70, 20),
    "via3": (70, 44), "m4": (71, 20), "via4": (71, 44), "m5": (72, 20), "pad": (76, 20),
    "capm": (89, 44), "cap2m": (97, 44), "npc": (95, 20), "nsdm": (93, 44), "psdm": (94, 20),
    "lvtn": (125, 44), "hvtp": (78, 44), "hvtr": (18, 20), "hvi": (75, 20), "hvntm": (125, 20),
    "rpm": (86, 20), "urpm": (79, 20), "ncm": (92, 44), "tunm": (80, 20),
    "poly_rs": (66, 13), "diff_rs": (65, 13), "li_rs": (67, 13), "uhvi": (74, 22),
    "areaid_ce": (81, 2), "areaid_sc": (81, 4),
}
GRID_UM = 0.005                       # x.1b
HUGE_METAL_UM = 3.0
XHRPOLY_WIDTHS_UM = (0.35, 0.69, 1.41, 2.85, 5.73)   # rpm.1b-f
MANHATTAN_LAYERS = ("diff", "tap", "poly", "li", "licon", "capm", "cap2m", "mcon",
                    "via", "via2", "via3", "via4")      # x.2: n x 90 deg

NOT_CHECKED = {
    "x.1a": "OPC/mask-data grid (0.001), mask layers not drawn",
    "x.2a, x.2c, x.3": "analog / UHVI angle exceptions, seal ring",
    "x.4, x.7, x.8": "NC (guideline)",
    "x.5, x.17, x.20": "pin/label placement, not geometry",
    "x.9, x.11-x.16, x.19, x.21, x.23-x.28": "frame, seal ring, areaid.sl/mt/ft, fuses, cell-name rules",
    "x.18": "RR (redundant vias)",
    "x.22": "floating features need connectivity (RC)",
    "x.29": "switch nfet_in_dnwell",
    "dnwell.3a-3d, nwell.5a, nwell.5b, pwbm.*, pwdem.*, uhvi.*, ulvt-.*": "UHVI only (N/A values)",
    "dnwell.4, dnwell.6, dnwell.7": "pnp / RF FET / substrate-cut markers",
    "nwell.2b, npc.3, n/psd.3, hvi.2b, ncm.2b": "manual merge note",
    "nwell.7": "approximated: every nwell not touching dnwell counts as a separate net",
    "lvtn.12, ncm.X.2, ncm.X.3, tunm.8, hvntm.9, hvntm.X.1": "areaid.ce (core) not handled",
    "ncm.4": "areaid.ed / areaid.de",
    "difftap.2a, licon.11b-11d, li.1a, li.3a, m1.4a": "named cells only",
    "difftap.4, difftap.5, difftap.6, difftap.7": "butted tap geometry (diff/tap abutment) not coded",
    "difftap.12, difftap.13, poly.16": "NC / RF FET tables",
    "poly.X.1, poly.X.1a": "W/L per device spec 001-02735",
    "rpm.1g-1k": "licon count per resistor terminal needs device recognition",
    "rpm.10, rpm.11": "pwbm (N/A)",
    "varac.1, varac.2, varac.6, varac.8": "varactor channel dimensions not coded",
    "photo.*": "photodiode (areaid.po) not used",
    "npc.5": "slotted licon npc max enclosure",
    "licon.3, ct.3, via.3, via2.3, via3.3, via4.3": "seal-ring exception of the square-only rule; square size checked by .1",
    "licon.12, li.2": "NC (guideline)",
    "licon.16 (diff part)": "source vs drain needs device recognition; taps are checked",
    "licon.19": "HV varactor",
    "ct.irdrop.*, via*.irdrop.*, m*.11-m*.15, via.11-14a, via2.11-14, via3.11-14, m3.7, m4.7, m4.16": "CU flow",
    "via.1b, via.4b, via.4c, via.5b, via.5c, via2.1b-1f, via2.4a, via3.1a": "areaid.mt (test structures)",
    "m1.-, m2.-, m3.-, m4.-, m*.pd.*": "chip-level density (RC / RR)",
    "m2.3c": "RR, floating met2",
    "m3.3a, m3.3b, m3.5, m3.5a, m4.4": "N/A on the page",
    "capm.6, capm.8, capm.12": "N/A on the page and not in the sky130A decks",
    "vpp.*": "vpp capacitors are fixed PDK cells",
    "nsm.*, indm.*, rdl.*, mf.*, pad.3": "chip finishing (nsm, inductor, RDL, fuses, huge pads)",
    "hvnwell.8, hvnwell.10, hvnwell.11": "net-based (different nets / latchup power nets)",
    "hvdifftap.16, hvdifftap.25, hvdifftap.26": "butted HV tap / NC / pwbm",
    "hvntm.6b, hvntm.7": "butting edge / ESD nwell tap",
    "denmos.*, depmos.*, extd.*, hv.*, vhvi.*": "drain-extended / HV-tagged devices need markers and nets",
    "pwres.*, rfdiode.*": "pwell resistor / RF diode not used",
}

logging.basicConfig(level=logging.DEBUG if DEBUG else logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("sky130_drc")


# ===========================================================================
# Algorithm
# ===========================================================================
class Deck:
    """Rule helpers in um on flat merged regions; results are collected per rule id."""

    def __init__(self, layout: db.Layout, top: db.Cell):
        self.ly, self.top, self.dbu = layout, top, layout.dbu
        self.results: dict = {}           # rule -> (desc, list of EdgePairs/Edges/Region)
        self.L = {name: self._load(*ld) for name, ld in LAYERS.items()}

    def _load(self, layer: int, datatype: int) -> db.Region:
        idx = self.ly.find_layer(layer, datatype)
        if idx is None:
            return db.Region()
        r = db.Region(self.top.begin_shapes_rec(idx))
        r.merge()
        return r

    def d(self, um: float) -> int:
        return int(round(um / self.dbu))

    def a(self, um2: float) -> int:
        return int(round(um2 / self.dbu / self.dbu))

    def out(self, rule: str, desc: str, *items) -> None:
        self.results.setdefault(rule, (desc, []))[1].extend(i for i in items if not i.is_empty())

    # ---- primitive checks -------------------------------------------------
    def width(self, r, v, **kw):
        return r.width_check(self.d(v), **kw)

    def space(self, r, v, **kw):
        return r.space_check(self.d(v), **kw)

    def sep(self, a, b, v, **kw):
        kw.setdefault("zero_distance_mode", db.ZeroDistanceMode.NeverIncludeZeroDistance)
        return a.separation_check(b, self.d(v), **kw)

    def enc(self, outer, inner, v, **kw):
        """Places where `inner` is enclosed by `outer` by less than v (inner inside outer)."""
        return outer.enclosing_check(inner, self.d(v), **kw)

    def area(self, r, v):
        return r.with_area(0, self.a(v), False)

    def holes_area(self, r, v):
        return r.holes().with_area(0, self.a(v), False)

    def square(self, r, v):
        """Cuts that are not exactly v x v squares."""
        rects = r.rectangles()
        return r.non_rectangles() + rects.with_bbox_width(self.d(v), True) + rects.with_bbox_height(self.d(v), True)

    def adjacent_enc(self, outer, cuts, v):
        """Rectangular cuts violating "enclosed by v on one of two adjacent sides", i.e. neither the
        left+right nor the top+bottom enclosure is >= v. A side passes when the v-wide band outside
        it lies inside `outer` (projection, as magic's directional surround); edge-pair checks
        misreport partial and corner distances on jogged metal."""
        dd = self.d(v)
        boxes = [p.bbox() for p in cuts.rectangles().each()]
        bands = {"l": lambda b: db.Box(b.left - dd, b.bottom, b.left, b.top),
                 "r": lambda b: db.Box(b.right, b.bottom, b.right + dd, b.top),
                 "b": lambda b: db.Box(b.left, b.bottom - dd, b.right, b.bottom),
                 "t": lambda b: db.Box(b.left, b.top, b.right, b.top + dd)}
        ok = {}
        for side, band in bands.items():
            reg = db.Region()
            reg.merged_semantics = False
            for b in boxes:
                reg.insert(band(b))
            ok[side] = {(p.bbox().left, p.bbox().bottom, p.bbox().right, p.bbox().top)
                        for p in reg.inside(outer).each()}
        bad = db.Region()
        for b in boxes:
            k = {s: (lambda x: (x.left, x.bottom, x.right, x.top))(f(b)) in ok[s] for s, f in bands.items()}
            if not ((k["l"] and k["r"]) or (k["b"] and k["t"])):
                bad.insert(b)
        return bad

    @staticmethod
    def straddle(boundary, shapes):
        """Shapes that are partly inside and partly outside `boundary`."""
        return shapes.overlapping(boundary).not_inside(boundary)

    @staticmethod
    def outside(inner, outer):
        """Shapes of inner not fully inside outer (a required enclosure is missing)."""
        return inner.not_inside(outer)

    def huge_space(self, m, v):
        """Spacing to / within huge metal (wider than HUGE_METAL_UM)."""
        h = self.d(HUGE_METAL_UM / 2)
        huge = m.sized(-h).sized(h) & m
        return self.space(m, v).polygons(1).interacting(huge)

    # ---- rule sections ----------------------------------------------------
    def run(self) -> None:
        L = self.L
        diff, tap, poly, licon, li, nwell = L["diff"], L["tap"], L["poly"], L["licon"], L["li"], L["nwell"]
        nsdm, psdm, npc, hvi, uhvi = L["nsdm"], L["psdm"], L["npc"], L["hvi"], L["uhvi"]
        rpm_all = L["rpm"] + L["urpm"]
        difftap = diff + tap
        gate = diff & poly
        ndiff, pdiff, ntap, ptap = diff & nsdm, diff & psdm, tap & nsdm, tap & psdm
        pgate, ngate = gate & psdm, gate & nsdm
        sd = diff - poly
        poly_licon = licon.interacting(poly)
        diff_licon = licon.interacting(diff)
        tap_licon = licon.interacting(tap)
        difftap_licon = licon.interacting(difftap)
        polyres = poly & L["poly_rs"]
        prec_res = poly.interacting(L["poly_rs"]) & rpm_all & psdm
        varac = (poly & tap & (nwell - hvi)) - L["areaid_ce"]
        if not L["areaid_ce"].is_empty():
            logger.warning("areaid.ce present: core rules are not handled, P rules applied everywhere")

        # x: general
        for name, r in L.items():
            self.out("x.1b", f"vertices on the {GRID_UM} um grid", r.grid_check(self.d(GRID_UM), self.d(GRID_UM)))
            ortho = db.Edges.OrthoEdges if name in MANHATTAN_LAYERS else db.Edges.OrthoDiagonalEdges
            self.out("x.2" if name in MANHATTAN_LAYERS else "x.3a",
                     "angles n x 90 deg (diff/tap/poly/li/contacts/vias/capm), else n x 45 deg",
                     r.edges().with_angle(ortho, True))
        self.out("x.10", "res purpose layer (diff, poly) must not overlap licon",
                 (L["poly_rs"] + L["diff_rs"]) & licon)

        # dnwell, nwell
        dnw = L["dnwell"]
        self.out("dnwell.2", "dnwell width >= 3.0", self.width(dnw, 3.0))
        self.out("dnwell.3", "dnwell spacing >= 6.3", self.space(dnw, 6.3))
        self.out("dnwell.5", "p+ diff must not straddle dnwell", self.straddle(dnw, pdiff))
        self.out("nwell.1", "nwell width >= 0.84", self.width(nwell, 0.84))
        self.out("nwell.2a", "nwell spacing >= 1.27", self.space(nwell, 1.27))
        self.out("nwell.4", "every nwell must contain a licon-contacted n+ tap",
                 (nwell - uhvi).not_interacting(ntap.interacting(licon)))
        nw_dnw = nwell.interacting(dnw)
        self.out("nwell.5", "dnwell enclosed by nwell >= 0.4", self.enc(nw_dnw, dnw, 0.4))
        self.out("nwell.6", "nwell hole enclosed by dnwell >= 1.03", self.enc(dnw, nw_dnw.holes(), 1.03))
        self.out("nwell.7", "nwell (separate net) to dnwell spacing >= 4.5",
                 self.sep(nwell.not_interacting(dnw), dnw, 4.5))

        # implants hvtp, hvtr, lvtn, ncm, tunm
        hvtp, hvtr, lvtn, ncm, tunm = L["hvtp"], L["hvtr"], L["lvtn"], L["ncm"], L["tunm"]
        self.out("hvtp.1", "hvtp width >= 0.38", self.width(hvtp, 0.38))
        self.out("hvtp.2", "hvtp spacing >= 0.38", self.space(hvtp, 0.38))
        self.out("hvtp.3", "pfet enclosed by hvtp >= 0.18", self.enc(hvtp, pgate.interacting(hvtp), 0.18),
                 self.straddle(hvtp, pgate))
        self.out("hvtp.4", "pfet to hvtp spacing >= 0.18", self.sep(pgate.not_interacting(hvtp), hvtp, 0.18))
        self.out("hvtp.5", "hvtp area >= 0.265", self.area(hvtp, 0.265))
        self.out("hvtp.6", "hvtp hole area >= 0.265", self.holes_area(hvtp, 0.265))
        self.out("hvtr.1", "hvtr width >= 0.38", self.width(hvtr, 0.38))
        self.out("hvtr.2", "hvtp to hvtr spacing >= 0.38", self.sep(hvtp, hvtr, 0.38), hvtp & hvtr)
        self.out("hvtr.3", "pfet enclosed by hvtr >= 0.18", self.enc(hvtr, pgate.interacting(hvtr), 0.18))
        self.out("lvtn.1a", "lvtn width >= 0.38", self.width(lvtn, 0.38))
        self.out("lvtn.2", "lvtn spacing >= 0.38", self.space(lvtn, 0.38))
        self.out("lvtn.3a", "lvtn to gate spacing >= 0.18",
                 self.sep(lvtn, (gate - uhvi).not_interacting(lvtn), 0.18))
        self.out("lvtn.3b", "lvtn to pfet S/D spacing (S/D direction) >= 0.235",
                 self.sep(lvtn, (pdiff - poly).not_interacting(lvtn), 0.235, metrics=db.Metrics.Projection))
        self.out("lvtn.4b", "gate enclosed by lvtn >= 0.18", self.enc(lvtn, (gate - uhvi).interacting(lvtn), 0.18),
                 self.straddle(lvtn, gate - uhvi))
        self.out("lvtn.9", "lvtn to hvtp spacing >= 0.38, no overlap", self.sep(lvtn, hvtp, 0.38), lvtn & hvtp)
        self.out("lvtn.10", "lvtn enclosed by nwell >= 0.38 (coincident edges excluded)",
                 self.enc(nwell - varac, lvtn.overlapping(nwell), 0.38))
        self.out("lvtn.13", "lvtn area >= 0.265", self.area(lvtn, 0.265))
        self.out("lvtn.14", "lvtn hole area >= 0.265", self.holes_area(lvtn, 0.265))
        self.out("ncm.1", "ncm width >= 0.38", self.width(ncm, 0.38))
        self.out("ncm.2a", "ncm spacing >= 0.38", self.space(ncm, 0.38))
        self.out("ncm.3", "p+ diff enclosed by ncm >= 0.18", self.enc(ncm, pdiff.interacting(ncm), 0.18))
        self.out("ncm.5", "ncm to lvtn gate / lvtn diff spacing >= 0.23, no overlap",
                 self.sep(ncm, (diff & lvtn), 0.23), ncm & lvtn & diff)
        self.out("ncm.6", "ncm to nfet spacing >= 0.2, no overlap", self.sep(ncm, ngate, 0.2), ncm & ngate)
        self.out("ncm.7", "ncm area >= 0.265", self.area(ncm, 0.265))
        self.out("ncm.8", "ncm hole area >= 0.265", self.holes_area(ncm, 0.265))
        self.out("tunm.1", "tunm width >= 0.41", self.width(tunm, 0.41))
        self.out("tunm.2", "tunm spacing >= 0.5", self.space(tunm, 0.5))
        self.out("tunm.3", "tunm extension beyond gate >= 0.095", self.enc(tunm, gate.interacting(tunm), 0.095))
        self.out("tunm.4", "tunm to gate outside tunm spacing >= 0.095",
                 self.sep(tunm, gate.not_interacting(tunm), 0.095))
        self.out("tunm.5", "gate must not straddle tunm", self.straddle(tunm, gate))
        self.out("tunm.6a", "tunm outside dnwell not allowed", tunm - dnw)
        self.out("tunm.7", "tunm area >= 0.672", self.area(tunm, 0.672))

        # difftap
        sc = L["areaid_sc"]
        w_edges = (diff - poly).edges() & gate.edges()       # gate S/D edges, length = channel width
        self.out("difftap.1", "diff / tap width >= 0.15", self.width(diff, 0.15), self.width(tap, 0.15))
        self.out("difftap.2", "channel width >= 0.42 (outside areaid.sc)",
                 w_edges.outside_part(sc).with_length(0, self.d(0.42), False))
        self.out("difftap.2b", "channel width >= 0.36 (inside areaid.sc)",
                 w_edges.inside_part(sc).with_length(0, self.d(0.36), False))
        self.out("difftap.3", "diff-diff, tap-tap, non-abutting diff-tap spacing >= 0.27",
                 self.space(diff, 0.27), self.space(tap, 0.27), self.sep(diff, tap, 0.27))
        self.out("difftap.8", "p+ diff enclosed by nwell >= 0.18",
                 self.enc(nwell, pdiff - uhvi, 0.18), self.outside(pdiff - uhvi, nwell))
        self.out("difftap.9", "n+ diff to nwell spacing >= 0.34", self.sep(ndiff - uhvi, nwell, 0.34))
        self.out("difftap.10", "n+ tap enclosed by nwell >= 0.18",
                 self.enc(nwell, ntap - uhvi, 0.18), self.outside(ntap - uhvi, nwell))
        self.out("difftap.11", "p+ tap to nwell spacing >= 0.13", self.sep(ptap - uhvi, nwell, 0.13))

        # poly
        lv_pgate = pgate & lvtn
        self.out("poly.1a", "poly width >= 0.15", self.width(poly, 0.15))
        self.out("poly.1b", "lvtn pfet channel length >= 0.35",
                 self.width(lv_pgate, 0.35, metrics=db.Metrics.Projection))
        self.out("poly.2", "poly spacing >= 0.21", self.space(poly, 0.21))
        self.out("poly.3", "poly resistor width >= 0.33", self.width(polyres, 0.33))
        field_poly = poly - diff
        self.out("poly.4", "poly on field to diff spacing (parallel edges) >= 0.075",
                 self.sep(field_poly, diff, 0.075, metrics=db.Metrics.Projection))
        self.out("poly.5", "poly on field to tap spacing >= 0.055", self.sep(field_poly, tap, 0.055))
        self.out("poly.6", "gate to abutting tap spacing >= 0.3",
                 self.sep(gate, tap.interacting(diff), 0.3, metrics=db.Metrics.Projection))
        # gate edges lie on diff edges (gate ends) and poly edges (S/D sides) by construction:
        # zero distances are not violations here, a gate edge on both is (no drain / no endcap)
        never = db.ZeroDistanceMode.NeverIncludeZeroDistance
        self.out("poly.7", "diff extension beyond poly (drain) >= 0.25",
                 self.enc(diff, gate, 0.25, metrics=db.Metrics.Projection, zero_distance_mode=never),
                 gate.edges() & diff.edges() & poly.edges())
        self.out("poly.8", "poly extension beyond diff (endcap) >= 0.13",
                 self.enc(poly, gate, 0.13, metrics=db.Metrics.Projection, zero_distance_mode=never))
        self.out("poly.9", "poly resistor to poly / diff / tap spacing >= 0.48, no overlap",
                 self.space(polyres, 0.48), self.sep(polyres, poly.not_interacting(polyres), 0.48),
                 self.sep(polyres, difftap, 0.48), polyres & difftap)
        self.out("poly.10", "poly must not overlap inner corners of diff", diff.corners(90.0, 90.0).interacting(poly))
        self.out("poly.11", "no 90-degree poly turns on diff", gate.non_rectangles())
        self.out("poly.12", "poly over tap only inside (nwell not hvi)", (poly & tap) - (nwell - hvi) - uhvi)
        self.out("poly.15", "poly must not overlap diff resistor", poly & L["diff_rs"])

        # rpm (urpm with the same values, as in sky130A_mr.drc)
        for name in ("rpm", "urpm"):
            r = L[name]
            self.out(f"{name}.1a", f"{name} width >= 1.27", self.width(r, 1.27))
            self.out(f"{name}.2", f"{name} spacing >= 0.84", self.space(r, 0.84))
        bad_w = db.Region()
        allowed = {self.d(w) for w in XHRPOLY_WIDTHS_UM}
        for p in (poly & L["poly_rs"] & rpm_all).each():
            bb = p.bbox()
            if min(bb.width(), bb.height()) not in allowed:
                bad_w.insert(p)
        self.out("rpm.1b-f", "precision resistor width in {0.35, 0.69, 1.41, 2.85, 5.73}", bad_w)
        self.out("rpm.3", "rpm enclosure of precision resistor >= 0.2", self.enc(rpm_all, prec_res, 0.2))
        self.out("rpm.4", "psdm enclosure of precision resistor >= 0.11",
                 self.enc(psdm, poly.interacting(L["poly_rs"]) & rpm_all, 0.11))
        self.out("rpm.5", "npc enclosure of precision resistor >= 0.095",
                 self.enc(npc, poly.interacting(L["poly_rs"]) & rpm_all, 0.095))
        self.out("rpm.6", "rpm to nsdm spacing >= 0.2, no overlap", self.sep(rpm_all, nsdm, 0.2), rpm_all & nsdm)
        self.out("rpm.7", "rpm to poly spacing >= 0.2", self.sep(rpm_all, poly.not_interacting(rpm_all), 0.2))
        self.out("rpm.8", "poly must not straddle rpm", self.straddle(rpm_all, poly))
        self.out("rpm.9", "precision resistor to hvntm spacing >= 0.185, no overlap",
                 self.sep(prec_res, L["hvntm"], 0.185), prec_res & L["hvntm"])

        # varac
        self.out("varac.3", "varactor channel to hvtp spacing >= 0.18", self.sep(varac, hvtp, 0.18))
        self.out("varac.4", "licon on tap to varactor channel spacing >= 0.25", self.sep(tap_licon, varac, 0.25))
        self.out("varac.5", "poly over varactor channel enclosed by nwell >= 0.15",
                 self.enc(nwell, poly.interacting(varac), 0.15))
        self.out("varac.7", "nwell over varactor channel must not overlap p+ diff", nwell.interacting(varac) & pdiff)

        # npc, n/psdm
        self.out("npc.1", "npc width >= 0.27", self.width(npc, 0.27))
        self.out("npc.2", "npc spacing >= 0.27", self.space(npc, 0.27))
        self.out("npc.4", "npc to gate spacing >= 0.09, no overlap", self.sep(npc, gate, 0.09), npc & gate)
        implant = nsdm + psdm
        for name in ("nsdm", "psdm"):
            self.out("n/psd.1", "nsdm / psdm width >= 0.38", self.width(L[name], 0.38))
            self.out("n/psd.2", "nsdm / psdm spacing >= 0.38", self.space(L[name], 0.38))
        self.out("n/psd.5a", "diff enclosed by nsdm/psdm >= 0.125 (except butting edge)",
                 self.enc(implant, diff, 0.125).polygons(1) - tap.sized(self.d(0.125)))
        self.out("n/psd.5b", "tap enclosed by nsdm/psdm >= 0.125 (except butting edge)",
                 self.enc(implant, tap, 0.125).polygons(1) - diff.sized(self.d(0.125)))
        self.out("n/psd.6", "diff/tap butting edge covered by nsdm/psdm",
                 (tap.edges() & diff.edges()).outside_part(implant))
        self.out("n/psd.7", "nsdm/psdm to opposite-implant diff/tap spacing >= 0.13",
                 self.sep(nsdm, difftap & psdm, 0.13), self.sep(psdm, difftap & nsdm, 0.13))
        self.out("n/psd.8", "nsdm and psdm must not both cover diff/tap", difftap & nsdm & psdm)
        self.out("n/psd.9", "diff and tap enclosed by an implant", difftap - implant)
        self.out("n/psd.10a", "nsdm area >= 0.265", self.area(nsdm, 0.265))
        self.out("n/psd.10b", "psdm area >= 0.255", self.area(psdm, 0.255))
        self.out("n/psd.11", "nsdm/psdm hole area >= 0.265", self.holes_area(nsdm, 0.265),
                 self.holes_area(psdm, 0.265))

        # licon
        slotted = licon.interacting(prec_res)
        square_licon = licon - slotted
        slot_bad = slotted.non_rectangles()
        for p in slotted.rectangles().each():
            dims = sorted((p.bbox().width(), p.bbox().height()))
            if dims != [self.d(0.19), self.d(2.0)]:
                slot_bad.insert(p)
        self.out("licon.1", "licon exactly 0.17 x 0.17 (outside precision resistor)", self.square(square_licon, 0.17))
        self.out("licon.1b-c", "licon in precision resistor exactly 0.19 x 2.0", slot_bad)
        self.out("licon.2", "licon spacing >= 0.17", self.space(square_licon, 0.17))
        self.out("licon.2b", "slotted licon spacing (0.19 edges facing) >= 0.35", self.space(slotted, 0.35))
        self.out("licon.2c", "slotted licon spacing >= 0.51",
                 self.space(slotted, 0.51, min_projection=self.d(0.19) + 1))
        self.out("licon.2d", "slotted licon to square licon spacing >= 0.51", self.sep(slotted, square_licon, 0.51))
        self.out("licon.4", "licon must overlap li and (poly or diff or tap)",
                 licon.not_interacting(li), licon.not_interacting(poly + difftap))
        self.out("licon.5a", "licon enclosed by diff >= 0.04", self.enc(diff, diff_licon, 0.04))
        self.out("licon.5b", "tap licon to diff-abutting tap edge >= 0.06",
                 tap_licon.edges().separation_check(tap.edges() & diff.edges(), self.d(0.06)))
        self.out("licon.5c", "licon enclosed by diff >= 0.06 on one of two adjacent sides",
                 self.adjacent_enc(diff, diff_licon, 0.06))
        self.out("licon.6", "licon must not straddle tap", self.straddle(tap, licon))
        iso_tap = tap.not_interacting(diff)
        self.out("licon.7", "licon enclosed by isolated tap >= 0.12 on one of two adjacent sides",
                 self.adjacent_enc(iso_tap, licon.interacting(iso_tap), 0.12))
        self.out("licon.8", "poly licon enclosed by poly >= 0.05", self.enc(poly, poly_licon, 0.05))
        self.out("licon.8a", "poly licon enclosed by poly >= 0.08 on one of two adjacent sides",
                 self.adjacent_enc(poly, poly_licon, 0.08))
        pl_out = poly_licon - rpm_all
        self.out("licon.9", "poly licon to psdm spacing >= 0.11, no overlap (outside rpm)",
                 self.sep(pl_out, psdm, 0.11), pl_out & psdm)
        self.out("licon.10", "licon on tap in (nwell not hvi) to varactor channel >= 0.25",
                 self.sep(licon & tap & (nwell - hvi), varac, 0.25))
        self.out("licon.11", "diff/tap licon to gate spacing >= 0.055 (outside areaid.sc)",
                 self.sep(difftap_licon - sc, gate - sc, 0.055))
        self.out("licon.11a", "diff/tap licon to gate spacing >= 0.05 (inside areaid.sc)",
                 self.sep(difftap_licon & sc, gate & sc, 0.05))
        self.out("licon.13", "npc to diff/tap licon spacing >= 0.09, no overlap",
                 self.sep(npc, difftap_licon, 0.09), npc & difftap_licon)
        self.out("licon.14", "poly licon to diff/tap spacing >= 0.19", self.sep(poly_licon, difftap, 0.19))
        self.out("licon.15", "poly licon enclosed by npc >= 0.1", self.enc(npc, poly_licon - prec_res, 0.1))
        self.out("licon.16", "every tap must contain a licon", (tap - uhvi).not_interacting(licon))
        self.out("licon.17", "licon must not overlap both poly and diff/tap", poly_licon.interacting(difftap))
        self.out("licon.18", "npc must enclose poly licon", self.outside(poly_licon - prec_res, npc))

        # li, mcon
        self.out("li.1", "li width >= 0.17", self.width(li, 0.17))
        self.out("li.3", "li spacing >= 0.17", self.space(li, 0.17))
        self.out("li.5", "licon enclosed by li >= 0.08 on one of two adjacent sides", self.adjacent_enc(li, licon, 0.08))
        self.out("li.6", "li area >= 0.0561", self.area(li, 0.0561))
        self.out("li.7", "li resistor width >= 0.29", self.width(li & L["li_rs"], 0.29))
        mcon = L["mcon"]
        self.out("ct.1", "mcon exactly 0.17 x 0.17", self.square(mcon, 0.17))
        self.out("ct.2", "mcon spacing >= 0.19", self.space(mcon, 0.19))
        self.out("ct.4", "mcon enclosed by li", self.outside(mcon, li))

        # metals and vias: (metal, width, space, huge-space rule, area, hole area)
        metals = (("m1", 0.14, 0.14, ("m1.3ab", 0.28), ("m1.6", 0.083), ("m1.7", 0.14)),
                  ("m2", 0.14, 0.14, ("m2.3ab", 0.28), ("m2.6", 0.0676), ("m2.7", 0.14)),
                  ("m3", 0.30, 0.30, ("m3.3cd", 0.40), ("m3.6", 0.24), None),
                  ("m4", 0.30, 0.30, ("m4.5ab", 0.40), ("m4.4a", 0.24), None),
                  ("m5", 1.60, 1.60, None, ("m5.4", 4.0), None))
        for name, w, s, huge, ar, hole in metals:
            m = L[name]
            self.out(f"{name}.1", f"{name} width >= {w}", self.width(m, w))
            self.out(f"{name}.2", f"{name} spacing >= {s}", self.space(m, s))
            if huge:
                self.out(huge[0], f"spacing to huge {name} (> {HUGE_METAL_UM} um) >= {huge[1]}",
                         self.huge_space(m, huge[1]))
            self.out(ar[0], f"{name} area >= {ar[1]}", self.area(m, ar[1]))
            if hole:
                self.out(hole[0], f"{name} hole area >= {hole[1]}", self.holes_area(m, hole[1]))
        # (cut, size rule, size, space rule, space, lower metal, enc rule, enc, adjacent rule, adj enc,
        #  upper metal, enc rule, enc, adjacent rule, adj enc)
        cuts = (("via", "via.1a", 0.15, "via.2", 0.17, "m1", "via.4a", 0.055, "via.5a", 0.085, "m2", "m2.4", 0.055, "m2.5", 0.085),
                ("via2", "via2.1a", 0.20, "via2.2", 0.20, "m2", "via2.4", 0.04, "via2.5", 0.085, "m3", "m3.4", 0.065, None, None),
                ("via3", "via3.1", 0.20, "via3.2", 0.20, "m3", "via3.4", 0.06, "via3.5", 0.09, "m4", "m4.3", 0.065, None, None),
                ("via4", "via4.1", 0.80, "via4.2", 0.80, "m4", "via4.4", 0.19, None, None, "m5", "m5.3", 0.31, None, None))
        for c in cuts:
            cut, r_size, size, r_sp, sp, lo, r_lo, e_lo, r_lo_a, a_lo, up, r_up, e_up, r_up_a, a_up = c
            v = L[cut]
            self.out(r_size, f"{cut} exactly {size} x {size}", self.square(v, size))
            self.out(r_sp, f"{cut} spacing >= {sp}", self.space(v, sp))
            self.out(r_lo, f"{cut} enclosed by {lo} >= {e_lo}", self.enc(L[lo], v, e_lo), self.outside(v, L[lo]))
            if r_lo_a:
                self.out(r_lo_a, f"{cut} enclosed by {lo} >= {a_lo} on one of two adjacent sides",
                         self.adjacent_enc(L[lo], v, a_lo))
            self.out(r_up, f"{cut} enclosed by {up} >= {e_up}", self.enc(L[up], v, e_up), self.outside(v, L[up]))
            if r_up_a:
                self.out(r_up_a, f"{cut} enclosed by {up} >= {a_up} on one of two adjacent sides",
                         self.adjacent_enc(L[up], v, a_up))
        self.out("m1.4", "mcon enclosed by m1 >= 0.03", self.enc(L["m1"], mcon, 0.03), self.outside(mcon, L["m1"]))
        self.out("m1.5", "mcon enclosed by m1 >= 0.06 on one of two adjacent sides",
                 self.adjacent_enc(L["m1"], mcon, 0.06))
        self.out("pad.2", "pad spacing >= 1.27", self.space(L["pad"], 1.27))

        # MiM: capm on m3/via3, cap2m on m4/via4 (values from sky130A_mr.drc)
        for cap, bot, cut, cut_enc in (("capm", "m3", "via3", 0.14), ("cap2m", "m4", "via4", 0.2)):
            c, mb, v = L[cap], L[bot], L[cut]
            self.out(f"{cap}.1", f"{cap} width >= 1.0", self.width(c, 1.0))
            self.out(f"{cap}.2a", f"{cap} spacing >= 0.84", self.space(c, 0.84))
            self.out(f"{cap}.2b", f"bottom plate ({bot} under {cap}) spacing >= 1.2",
                     self.space(mb.interacting(c), 1.2))
            self.out(f"{cap}.3", f"{cap} enclosed by {bot} >= 0.14", self.enc(mb, c, 0.14), self.outside(c, mb))
            self.out(f"{cap}.4", f"{cut} on {cap} enclosed by {cap} >= {cut_enc}", self.enc(c, v.interacting(c), cut_enc))
            self.out(f"{cap}.5", f"{cap} to {cut} spacing >= {cut_enc}", self.sep(c, v.not_interacting(c), cut_enc))
            self.out(f"{cap}.7", f"{cap} must be rectangular", c.non_rectangles())
            if cap == "capm":
                for name in ("nwell", "diff", "tap", "poly", "li", "m1"):
                    self.out("capm.10", "capm must not straddle nwell, diff, tap, poly, li, m1",
                             self.straddle(c, L[name]))
            self.out(f"{cap}.11", f"{cap} to {bot} not under {cap} spacing >= 0.5",
                     self.sep(c, mb.not_interacting(c), 0.5))

        # hvi and HV devices
        hvntm = L["hvntm"]
        nd_hv, pd_hv, nt_hv, pt_hv = ndiff & hvi, pdiff & hvi, ntap & hvi, ptap & hvi
        self.out("hvi.1", "hvi width >= 0.6", self.width(hvi, 0.6))
        self.out("hvi.2a", "hvi spacing >= 0.7", self.space(hvi, 0.7))
        self.out("hvi.4", "hvi must not overlap tunm", hvi & tunm)
        self.out("hvi.5", "hvi to nwell spacing >= 0.7", self.sep(hvi, nwell.not_interacting(hvi), 0.7))
        self.out("hvnwell.9", "nwell overlapping hvi must be enclosed by hvi", self.straddle(hvi, nwell))
        self.out("hvdifftap.14", "diff inside hvi width >= 0.29", self.width(diff & hvi, 0.29))
        self.out("hvdifftap.15a", "diff inside hvi spacing >= 0.3", self.space(diff & hvi, 0.3))
        self.out("hvdifftap.15b", "n+ diff to non-abutting p+ tap inside hvi >= 0.37", self.sep(nd_hv, pt_hv, 0.37))
        self.out("hvdifftap.17", "p+ diff inside hvi enclosed by nwell >= 0.33", self.enc(nwell, pd_hv - uhvi, 0.33))
        self.out("hvdifftap.18", "n+ diff inside hvi to nwell spacing >= 0.43", self.sep(nd_hv - uhvi, nwell, 0.43))
        self.out("hvdifftap.19", "n+ tap inside hvi enclosed by nwell >= 0.33", self.enc(nwell, nt_hv - uhvi, 0.33))
        self.out("hvdifftap.20", "p+ tap inside hvi to nwell spacing >= 0.43", self.sep(pt_hv - uhvi, nwell, 0.43))
        self.out("hvdifftap.21", "diff/tap must not straddle hvi", self.straddle(hvi, difftap))
        self.out("hvdifftap.22", "diff/tap inside hvi enclosed by hvi >= 0.18",
                 self.enc(hvi, difftap.inside(hvi) - uhvi, 0.18))
        self.out("hvdifftap.23", "diff/tap outside hvi to hvi spacing >= 0.18", self.sep(difftap.outside(hvi), hvi, 0.18))
        self.out("hvdifftap.24", "nwell to n+ diff inside hvi spacing >= 0.43", self.sep(nwell, nd_hv - uhvi, 0.43))
        self.out("hvpoly.13", "gate inside hvi length >= 0.5",
                 self.width(gate & hvi, 0.5, metrics=db.Metrics.Projection))
        self.out("hvpoly.14", "gate must not straddle hvi", self.straddle(hvi, gate))
        self.out("hvntm.1", "hvntm width >= 0.7", self.width(hvntm, 0.7))
        self.out("hvntm.2", "hvntm spacing >= 0.7", self.space(hvntm, 0.7))
        self.out("hvntm.3", "n+ diff inside hvi enclosed by hvntm >= 0.185", self.enc(hvntm, nd_hv, 0.185))
        self.out("hvntm.4", "n+ diff outside hvi to hvntm spacing >= 0.185, no overlap",
                 self.sep(ndiff - hvi, hvntm, 0.185), (ndiff - hvi) & hvntm)
        self.out("hvntm.5", "p+ diff to hvntm spacing >= 0.185, no overlap", self.sep(pdiff, hvntm, 0.185), pdiff & hvntm)
        self.out("hvntm.6a", "p+ tap to hvntm spacing >= 0.185, no overlap", self.sep(ptap, hvntm, 0.185), ptap & hvntm)
        self.out("hvntm.10", "hvntm must overlap hvi", hvntm.not_interacting(hvi))


def write_rdb(deck: Deck, path: str) -> None:
    db_ = rdb.ReportDatabase("sky130A DRC")
    db_.description = f"sky130_drc.py, rules from {RULES_URL}"
    cell = db_.create_cell(deck.top.name)
    trans = db.CplxTrans(deck.dbu)
    for rule, (desc, items) in sorted(deck.results.items()):
        if not items:
            continue
        cat = db_.create_category(rule)
        cat.description = desc
        for it in items:
            db_.create_items(cell.rdb_id(), cat.rdb_id(), trans, it)
    db_.save(path)


def summary(deck: Deck) -> dict:
    viol = {}
    for rule, (desc, items) in sorted(deck.results.items()):
        boxes = []
        for it in items:
            shapes = it.each() if not isinstance(it, db.EdgePairs) else (ep.bbox() for ep in it.each())
            boxes += [[round(c * deck.dbu, 4) for c in (b.left, b.bottom, b.right, b.top)]
                      for b in (s.bbox() if not isinstance(s, db.Box) else s for s in shapes)]
        if boxes:
            viol[rule] = {"desc": desc, "count": len(boxes), "boxes": boxes}
    return {"top": deck.top.name, "rules_url": RULES_URL, "violations": viol, "not_checked": NOT_CHECKED}


# ===========================================================================
# Entry point
# ===========================================================================
def run(gds: str, top_name: str | None = None) -> Deck:
    ly = db.Layout()
    ly.read(gds)
    top = ly.cell(top_name) if top_name else ly.top_cell()
    if top is None:
        raise KeyError(f"run: top cell {top_name!r} not in {gds}")
    deck = Deck(ly, top)
    deck.run()
    return deck


def main(gds: str, top_name: str | None, report: str | None, json_path: str | None) -> None:
    deck = run(gds, top_name)
    rep = summary(deck)
    for rule, v in rep["violations"].items():
        logger.info("%-16s %5d  %s", rule, v["count"], v["desc"])
    logger.info("%s: %d violations in %d rules", deck.top.name,
                sum(v["count"] for v in rep["violations"].values()), len(rep["violations"]))
    if report:
        write_rdb(deck, report)
    if json_path:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=1)


if "input" in globals() and isinstance(globals()["input"], str):      # klayout -b -r ... -rd input=..
    g = globals()
    main(g["input"], g.get("top"), g.get("report"), g.get("json_out"))
elif __name__ == "__main__":
    ap = argparse.ArgumentParser(description="sky130A DRC (klayout.db)")
    ap.add_argument("gds")
    ap.add_argument("--top")
    ap.add_argument("--report", help="KLayout report database (.lyrdb)")
    ap.add_argument("--json")
    a = ap.parse_args()
    main(a.gds, a.top, a.report, a.json)
    sys.exit(0)
