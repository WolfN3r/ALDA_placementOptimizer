"""
Several TOP runs on one netlist (plan top_setups.md, step 1): the `--top-runs` text form
(parse), the one-group form shared with --weights (parse_group), the expansion into runs
(expand: groups concatenated, list values of one group as a product — scikit-learn
ParameterGrid semantics; ranges start:step:stop as in ADE / MATLAB), validation against the
parameter dictionary, merging of runs that resolve to the same settings, and run labels.

A run is {scope: {key: value}}: plain keys belong to "TOP" (D12), a subckt name holds that
subckt's keys (D9); scopes without keys are left out, so the nominal run is {}.
Expected values are hand counts / hand calculations from the plan's CLI section.
"""
import pytest

import top_runs
from top_runs import expand, label, parse, parse_group


# --- parse: text → list of groups -------------------------------------------------------------

@pytest.mark.parametrize("text, groups", [
    ("[{wl=10},{area=30}]", [{"wl": 10}, {"area": 30}]),
    ("{wl=10}", [{"wl": 10}]),                                         # outer [] optional
    ("[ { wl = 10 , area = 3.5 } ]", [{"wl": 10, "area": 3.5}]),        # blanks ignored
    ("{}", [{}]),
    ("[{},{wl=10}]", [{}, {"wl": 10}]),
    ("{target_ar=[0.5,1,2]}", [{"target_ar": [0.5, 1, 2]}]),
    ("{topology=SequencePairTopology}", [{"topology": "SequencePairTopology"}]),
    ("{wl=10,comp_core={ar=0.2}}", [{"wl": 10, "comp_core": {"ar": 0.2}}]),
    ("{TOP={wl=10}}", [{"TOP": {"wl": 10}}]),
    ("{wl=1e3}", [{"wl": 1000.0}]),                                     # YAML reads "1e3" as a string
    ('[{"wl": 10}, {"target_ar": [0.5, 1]}]', [{"wl": 10}, {"target_ar": [0.5, 1]}]),   # JSON text
])
def test_parse(text, groups):
    assert parse(text) == groups


@pytest.mark.parametrize("text, values", [
    ("{target_ar=[0.5:0.5:2]}", [0.5, 1.0, 1.5, 2.0]),     # end inclusive
    ("{seed=[1:1:3]}", [1, 2, 3]),
    ("{wl=[1:2:6]}", [1, 3, 5]),                          # 7 > 6: the end is not reached
    ("{target_ar=[0.1:0.1:0.3]}", [0.1, 0.2, 0.3]),        # 0.1 + 2·0.1 = 0.30000000000000004 still counts
    ("{wl=[1,5:5:15]}", [1, 5, 10, 15]),                   # a range mixed with plain values
])
def test_parse_range(text, values):
    (key, got), = parse(text)[0].items()
    assert got == pytest.approx(values, abs=1e-12)


def test_parse_range_is_start_step_stop():
    # ADE / MATLAB order: 1:0.5:2 = 1, 1.5, 2 (Python slice order would read step = 2)
    assert parse("{target_ar=[1:0.5:2]}") == [{"target_ar": [1.0, 1.5, 2.0]}]


@pytest.mark.parametrize("bad", [
    "",                      # nothing
    "{wl=10",                # unclosed group
    "[{wl=10}",              # unclosed list
    "{wl}",                  # no value
    "{wl=}",
    "{=10}",                 # no key
    "{wl=10,}",              # trailing comma
    "{wl=10}{area=3}",       # two groups without the list brackets
    "[{wl=10}]x",            # text after the end
    "{wl=10,wl=20}",         # the same key twice in one group
    "{wl=[]}",               # empty list
    "{wl=[1:0:3]}",          # step 0
    "{wl=[3:-1:1]}",         # step < 0
    "{wl=[1:2]}",            # range needs start:step:stop
    "{comp_core={x={wl=1}}}",  # a subckt inside a subckt
])
def test_parse_rejects(bad):
    with pytest.raises(ValueError):
        parse(bad)


# --- parse_group: one {…} for --weights (D10) ----------------------------------------------------

@pytest.mark.parametrize("text", ['{"area": 3, "wl": 1}', "{area=3,wl=1}", "{ area = 3 , wl = 1 }"])
def test_parse_group_json_and_short_form_agree(text):
    assert parse_group(text) == {"area": 3, "wl": 1}


@pytest.mark.parametrize("bad", ["[{area=3}]", "[]", "{area=3", '"area"', "{area=[1,2]}"])
def test_parse_group_rejects(bad):
    # one group only, no list of runs, no swept values
    with pytest.raises(ValueError):
        parse_group(bad)


# --- expand: run counts (plan, CLI examples) --------------------------------------------------

@pytest.mark.parametrize("text, n", [
    ("[{wl=10},{area=30}]", 2),
    ("[{},{wl=10},{area=30}]", 3),
    ("[{target_ar=[0.5,1,2]},{wl=[1,10]}]", 5),          # one factor at a time: 3 + 2
    ("{target_ar=[0.5:0.5:2],wl=[1,10]}", 8),            # product: 4 × 2
    ("[{wl=10,comp_core={ar=0.2}},{seed=[1,2,3]}]", 4),  # 1 + 3
    ("{wl=[1,10],comp_core={ar=[0.2,1]}}", 4),           # lists inside a subckt join the product: 2 × 2
])
def test_run_count(text, n):
    assert len(expand(parse(text), subckts={"comp_core"})) == n


def test_groups_are_concatenated_and_do_not_inherit():
    # N1: run 2 does not keep wl = 10 from run 1
    assert expand(parse("[{wl=10},{area=30}]")) == [{"TOP": {"wl": 10}}, {"TOP": {"area": 30}}]


def test_product_order_first_key_outermost():
    # hand-written product of target_ar ∈ {0.5, 2} and wl ∈ {1, 10}, first key varying slowest
    assert expand(parse("{target_ar=[0.5,2],wl=[1,10]}")) == [
        {"TOP": {"target_ar": 0.5, "wl": 1}}, {"TOP": {"target_ar": 0.5, "wl": 10}},
        {"TOP": {"target_ar": 2, "wl": 1}}, {"TOP": {"target_ar": 2, "wl": 10}}]


def test_plain_keys_are_top_and_subckt_keys_are_scoped():
    assert expand(parse("{wl=10,comp_core={ar=0.2}}"), subckts={"comp_core"}) == [
        {"TOP": {"wl": 10}, "comp_core": {"ar": 0.2}}]


def test_explicit_top_equals_plain_keys():
    assert expand(parse("{TOP={wl=10}}")) == expand(parse("{wl=10}"))


def test_empty_group_is_the_nominal_run():
    assert expand(parse("{}")) == [{}]


def test_topology_implies_user_run_mode():
    # main.py:124-125 drops topology / optimizer unless run_mode == "user"
    runs = expand(parse("{topology=SequencePairTopology,optimizer=SimulatedAnnealingOptimizer}"))
    assert runs == [{"TOP": {"topology": "SequencePairTopology",
                             "optimizer": "SimulatedAnnealingOptimizer", "run_mode": "user"}}]


def test_structured_job_form_equals_text_form():
    # job file "top_runs": the plugin writes the structured JSON, the CLI the text
    assert expand([{"wl": 10, "comp_core": {"ar": 0.2}}, {"target_ar": [0.5, 1]}], subckts={"comp_core"}) == \
        expand(parse("[{wl=10,comp_core={ar=0.2}},{target_ar=[0.5,1]}]"), subckts={"comp_core"})


# --- expand: validation against the parameter dictionary --------------------------------------

@pytest.mark.parametrize("text", [
    "{areaa=1}",                        # unknown key
    "{comp_cor={ar=1}}",                # unknown subckt
    "{wl=1,TOP={wl=2}}",                # the same TOP key twice
    "{sym_mode=matched}",               # generation option: shared by all runs (D8)
    "{netlist=x}",
    "{pdk=sky130}",
    "{area=-1}",                        # weight < 0
    "{target_ar=0}",                    # ratio must be > 0
    "{ar_tol=0.5}",                     # tolerance must be ≥ 1
    "{wl=abc}",                         # not a number
    "{seed=1.5}",                       # seed is an integer
    "{topology=FooTopology}",           # not a placer
    "{solver=cplex}",                   # not a choice
    "{solver_preset=ultra}",
    "{warmup_strategy=magic}",
])
def test_expand_rejects(text):
    with pytest.raises(ValueError):
        expand(parse(text), subckts={"comp_core"})


def test_every_run_key_is_in_the_dictionary():
    # D8: the keys a run may set
    assert {"area", "wl", "ar", "target_ar", "ar_tol", "seed", "run_mode", "topology", "optimizer",
            "solver", "solver_preset", "warmup_strategy", "warmup_n_runs"} <= set(top_runs.PARAMS)


# --- expand: runs that resolve to the same settings run once ------------------------------------

_NOMINAL = {"TOP": {"wl": 1, "target_ar": 1, "area": 1}}


def test_duplicates_after_resolving_globals_merge():
    # target_ar = 1 and wl = 1 both equal the globals → the same run; first occurrence kept
    runs = expand(parse("[{target_ar=[0.5,1,2]},{wl=[1,10]}]"), nominal=_NOMINAL)
    assert runs == [{"TOP": {"target_ar": 0.5}}, {"TOP": {"target_ar": 1}},
                    {"TOP": {"target_ar": 2}}, {"TOP": {"wl": 10}}]


def test_nominal_and_a_no_op_run_merge():
    assert expand(parse("[{},{wl=1}]"), nominal=_NOMINAL) == [{}]


def test_identical_runs_merge_without_nominal():
    assert expand(parse("[{wl=10},{wl=10},{area=3}]")) == [{"TOP": {"wl": 10}}, {"TOP": {"area": 3}}]


def test_int_and_float_of_the_same_value_merge():
    assert expand(parse("[{wl=2},{wl=2.0}]")) == [{"TOP": {"wl": 2}}]


# --- label: scope always written (D12) -----------------------------------------------------------

@pytest.mark.parametrize("run, text", [
    ({}, "nominal"),
    ({"TOP": {"wl": 10}}, "TOP.wl=10"),
    ({"TOP": {"target_ar": 2.0}}, "TOP.target_ar=2"),
    ({"TOP": {"target_ar": 0.5, "wl": 10}}, "TOP.target_ar=0.5, TOP.wl=10"),
    ({"TOP": {"wl": 10}, "comp_core": {"ar": 0.2}}, "TOP.wl=10, comp_core.ar=0.2"),
    ({"comp_core": {"seed": 3}}, "comp_core.seed=3"),
])
def test_label(run, text):
    assert label(run) == text
