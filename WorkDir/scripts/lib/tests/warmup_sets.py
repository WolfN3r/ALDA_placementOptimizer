"""Hand-built block sets for the warmup legality tests (sky130A spacing keys: nfet and poly resistor
in a p-ring, pfet in an n-ring)."""


def b(device_type, key, *sizes):
    return {"device_type": device_type, "spacing_key": key, "variants": [
        {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h}, "is_used": k == 0,
         "pin_positions": {"p": {"x": w / 2, "y": h / 4}}} for k, (w, h) in enumerate(sizes)]}


def n(*s): return b("sky130_fd_pr__nfet_01v8", "sky130A:p_ring", *s)
def p(*s): return b("sky130_fd_pr__pfet_01v8", "sky130A:n_ring", *s)
def r(*s): return b("sky130_fd_pr__res_high_po_0p69", "sky130A:p_ring", *s)


def _net(i, *bids, power=None):
    return {"net_id": power or f"n{i}", "net_type": "power" if power else "signal",
            "pins": [f"B{x}_p" for x in bids]}


# two pairs, two self nodes, three free blocks, one axis; nmos only
PAIRED = (
    {"1": n((2.0, 1.0), (1.0, 2.0)), "2": n((2.0, 1.0), (1.0, 2.0)), "3": n((1.0, 1.0)), "4": n((1.0, 1.0)),
     "5": n((3.0, 1.0), (1.0, 3.0)), "6": n((1.0, 2.0)), "7": n((2.0, 1.0), (1.0, 2.0)),
     "8": n((1.0, 1.0)), "9": n((1.0, 1.0))},
    [_net(1, "1", "2", "5"), _net(2, "3", "4", "6"), _net(3, "7", "8"), _net(4, "8", "9", "1"),
     _net(0, "1", "5", power="vdda"), _net(0, "6", "9", power="vssa")],
    [{"axis": "vertical", "pairs": [["1", "2"], ["3", "4"]], "self_symmetric": ["5", "6"],
      "enforce_matching_variants": True}],
)
# no pairs, no self nodes, no rails: both anchors apply; mixed types
FREE = (
    {"1": n((4.0, 2.0), (2.0, 4.0)), "2": p((2.0, 1.0), (1.0, 2.0)), "3": r((1.0, 4.0), (4.0, 1.0)),
     "4": p((1.5, 1.5)), "5": n((1.0, 1.0)), "6": r((2.0, 2.0), (1.0, 4.0), (4.0, 1.0))},
    [_net(1, "1", "2"), _net(2, "2", "3", "4"), _net(3, "4", "5"), _net(4, "5", "6", "1")],
    [],
)
# two axes (one group each) with pairs and self nodes, mixed types
TWO_AXES = (
    {"1": n((2.0, 1.0), (1.0, 2.0)), "2": n((2.0, 1.0), (1.0, 2.0)), "3": n((3.0, 1.0), (1.0, 3.0)),
     "4": p((2.0, 1.5)), "5": p((2.0, 1.5)), "6": p((2.0, 2.0), (4.0, 1.0)), "7": p((1.0, 1.0)),
     "8": r((1.0, 4.0), (4.0, 1.0))},
    [_net(1, "1", "2", "3"), _net(2, "4", "5", "6"), _net(3, "3", "6"), _net(4, "7", "8"),
     _net(0, "4", "6", power="vdda"), _net(0, "1", "3", power="vssa")],
    [{"axis": "vertical", "pairs": [["1", "2"]], "self_symmetric": ["3"], "enforce_matching_variants": True},
     {"axis": "vertical", "pairs": [["4", "5"]], "self_symmetric": ["6"], "enforce_matching_variants": True}],
)
# self nodes only (forced column) plus free blocks: x anchor is a free block
COLUMN = (
    {"1": n((3.0, 1.0), (1.0, 3.0)), "2": p((2.0, 1.0), (1.0, 2.0)), "3": n((2.0, 2.0)),
     "4": r((1.0, 2.0), (2.0, 1.0)), "5": n((1.0, 1.0))},
    [_net(1, "1", "2", "3"), _net(2, "4", "5"), _net(0, "2", power="vdda"), _net(0, "1", power="vssa")],
    [{"axis": "vertical", "pairs": [], "self_symmetric": ["1", "2", "3"], "enforce_matching_variants": False}],
)
SETS = {"paired": PAIRED, "free": FREE, "two_axes": TWO_AXES, "column": COLUMN}
