"""
Pair-gap table (plan native_sa_kernel phase 1, P03): one lookup per block pair in the placers'
hot loops. compute_block_spacing + is_wpe_pair stay the specification; the table must return
exactly their values for every ordered block pair.
"""
from spacing import compute_block_spacing, gap_table, is_wpe_pair, spacing_key
from warmup_sets import SETS

# a34 left out: OPEN-062, 013 does not finish it on sky130A
NETLISTS = [("a11", "balanced"), ("m01", "mirrored"),
            ("sky01", "balanced"), ("sky03", "balanced"), ("sky21", "balanced")]

# hierarchy composites carry "+"-joined keys (spacing: worst case over the members)
MIXED = {"g0": {"block_id": "g0", "spacing_key": "sky130A:p_ring+sky130A:n_ring"},
         "g1": {"block_id": "g1", "spacing_key": "sky130A:cap+sky130A:p_ring"},
         "m0": {"block_id": "m0", "spacing_key": "sky130A:n_ring"}}


def _corpus(nodes):
    yield from ((name, SETS[name][0]) for name in SETS)
    yield "mixed", MIXED
    yield from ((f"{net}/{mode}", nodes(net, mode)[0]) for net, mode in NETLISTS)


def test_table_equals_compute_block_spacing(nodes):
    for name, blocks in _corpus(nodes):
        table = gap_table(blocks.values())
        for ia, a in blocks.items():
            for ib, b in blocks.items():
                sp = compute_block_spacing(a, b)
                want = (sp.x_spacing, sp.y_spacing, is_wpe_pair(a, b))
                assert table[spacing_key(a), spacing_key(b)] == want, f"{name}: {ia}, {ib}"
