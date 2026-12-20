"""
Small MILP layer: build a linear model once, solve it with HiGHS (highspy, MIT) or Gurobi
(gurobipy, licence needed). Plan .claude/plans/klayout_plugin/P01_solver_layer.md.

    m = Model("name")
    x = m.add_var(lb, ub, kind="C" | "I" | "B", name)
    m.add_constr(2 * x + y <= 5, name)          # <=, >=, == on Var / LinExpr / numbers
    m.minimize(quicksum(...))
    m.set_start(x, 1.0)                         # partial MIP start
    res = m.solve(resolve_backend("auto"), time_limit=5, mip_gap=0.03)
    res.status ("optimal" | "feasible" | "infeasible"), res.objective, res.value(x)

"optimal" = proven within mip_gap; "feasible" = a solution, gap not proven (time limit);
"infeasible" = no solution found (also on a time limit without one).

Backend "auto": Gurobi when gurobipy imports and has a full licence (LicenseID > 0; pip's
size-limited trial licence has 0; checked once per process), else HiGHS. "gurobi" is used as
asked; without a licence it fails with Gurobi's error, it never falls back to HiGHS.
"""
from __future__ import annotations

# =============================================================================
# 1. IMPORTS
# =============================================================================
import functools
import math
import sys
from pathlib import Path
from typing import Callable, Iterable

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

BACKENDS = ("auto", "highs", "gurobi")

_highs_started = False    # a HiGHS solve ran in this process: its thread scheduler is fixed

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)


# =============================================================================
# 4. ALGORITHM
# =============================================================================

class LinExpr:
    """Linear expression: {var index: coefficient} + constant."""
    __slots__ = ("terms", "const")
    __hash__ = None

    def __init__(self, terms: dict[int, float] | None = None, const: float = 0.0) -> None:
        self.terms = terms if terms is not None else {}
        self.const = const

    def copy(self) -> LinExpr:
        return LinExpr(dict(self.terms), self.const)

    def _add(self, other, sign: float) -> LinExpr:
        if isinstance(other, Var):
            self.terms[other.index] = self.terms.get(other.index, 0.0) + sign
        elif isinstance(other, LinExpr):
            for i, c in other.terms.items():
                self.terms[i] = self.terms.get(i, 0.0) + sign * c
            self.const += sign * other.const
        else:
            self.const += sign * other
        return self

    def __iadd__(self, other):
        return self._add(other, 1.0)

    def __isub__(self, other):
        return self._add(other, -1.0)

    def __add__(self, other):
        return self.copy()._add(other, 1.0)

    __radd__ = __add__

    def __sub__(self, other):
        return self.copy()._add(other, -1.0)

    def __rsub__(self, other):
        return (-self)._add(other, 1.0)

    def __mul__(self, k: float) -> LinExpr:
        return LinExpr({i: k * c for i, c in self.terms.items()}, k * self.const)

    __rmul__ = __mul__

    def __neg__(self) -> LinExpr:
        return self * -1.0

    def __le__(self, other):
        return Constr(self - other, "<")

    def __ge__(self, other):
        return Constr(self - other, ">")

    def __eq__(self, other):
        return Constr(self - other, "=")


class Var:
    __slots__ = ("index", "name", "kind", "lb", "ub")

    def __init__(self, index: int, name: str, kind: str, lb: float, ub: float) -> None:
        self.index, self.name, self.kind, self.lb, self.ub = index, name, kind, lb, ub

    def _expr(self) -> LinExpr:
        return LinExpr({self.index: 1.0})

    __hash__ = object.__hash__

    def __add__(self, o):  return self._expr() + o
    def __radd__(self, o): return self._expr() + o
    def __sub__(self, o):  return self._expr() - o
    def __rsub__(self, o): return o - self._expr() if not isinstance(o, (int, float)) else self._expr().__rsub__(o)
    def __mul__(self, k):  return self._expr() * k
    __rmul__ = __mul__
    def __neg__(self):     return -self._expr()
    def __le__(self, o):   return self._expr() <= o
    def __ge__(self, o):   return self._expr() >= o
    def __eq__(self, o):   return self._expr() == o


class Constr:
    """expr <sense> 0, sense in "<", ">", "="."""
    __slots__ = ("expr", "sense")

    def __init__(self, expr: LinExpr, sense: str) -> None:
        self.expr, self.sense = expr, sense


def quicksum(items: Iterable) -> LinExpr:
    e = LinExpr()
    for t in items:
        e += t
    return e


class Result:
    def __init__(self, status: str, objective: float | None, values: list[float] | None,
                 bound: float | None = None) -> None:
        self.status, self.objective, self.values = status, objective, values
        self.bound = bound     # best proven lower bound (None without a solution)

    def value(self, v: Var) -> float:
        return self.values[v.index]


class Model:
    def __init__(self, name: str = "") -> None:
        self.name = name
        self.vars: list[Var] = []
        self.constrs: list[tuple[Constr, str]] = []
        self.objective = LinExpr()
        self.start: dict[Var, float] = {}
        self._by_name: dict[str, Var] = {}

    def add_var(self, lb: float = 0.0, ub: float = math.inf, kind: str = "C", name: str = "") -> Var:
        if kind == "B":
            lb, ub = max(lb, 0.0), min(ub, 1.0)
        v = Var(len(self.vars), name or f"v{len(self.vars)}", kind, lb, ub)
        self.vars.append(v)
        self._by_name[v.name] = v
        return v

    def var_by_name(self, name: str) -> Var:
        return self._by_name[name]

    def add_constr(self, c: Constr, name: str = "") -> None:
        self.constrs.append((c, name))

    def minimize(self, expr) -> None:
        self.objective = LinExpr() + expr

    def set_start(self, v: Var, value: float) -> None:
        self.start[v] = value

    def solve(
        self,
        backend:     str,
        time_limit:  float,
        mip_gap:     float,
        threads:     int | None = None,
        verbose:     bool = False,
        log_file:    str = "",
        gurobi:      dict | None = None,
        on_solution: Callable[[float, list[float]], None] | None = None,
        on_poll:     Callable[[], None] | None = None,
        seed:        int | None = None,
    ) -> Result:
        """
        backend "highs" | "gurobi" (resolve "auto" first). gurobi: extra Gurobi parameters
        {name: value}, ignored by HiGHS. on_solution(objective, values) per new incumbent;
        on_poll() on the solver's periodic progress calls. seed: the solver's random seed.
        """
        solve_fn = _solve_gurobi if backend == "gurobi" else _solve_highs
        return solve_fn(self, time_limit, mip_gap, threads, verbose, log_file,
                        gurobi or {}, on_solution, on_poll, seed)


# ── HiGHS ─────────────────────────────────────────────────────────────────────

def _solve_highs(m: Model, time_limit, mip_gap, threads, verbose, log_file, _gurobi,
                 on_solution, on_poll, seed) -> Result:
    import numpy as np
    import highspy

    h = highspy.Highs()
    h.setOptionValue("output_flag", bool(verbose or log_file))
    # Never to the console: HiGHS (C++) writes it to fd 1, past sys.stdout, and that corrupts
    # the JSON result on stdout (n8n; lib/run_log.protect_stdout). The log goes to log_file.
    h.setOptionValue("log_to_console", False)
    if log_file:
        h.setOptionValue("log_file", log_file)
    h.setOptionValue("time_limit", float(time_limit))
    h.setOptionValue("mip_rel_gap", float(mip_gap))
    global _highs_started
    if threads and not _highs_started:
        # HiGHS fixes its thread scheduler at the first solve of a process; a later solve that sets
        # another value fails with kError (OPEN-073), one that leaves it unset uses the scheduler.
        h.setOptionValue("threads", int(threads))
    _highs_started = True
    if seed is not None:
        h.setOptionValue("random_seed", int(seed))

    inf = highspy.kHighsInf
    n = len(m.vars)
    h.addVars(n,
              np.array([v.lb if v.lb > -math.inf else -inf for v in m.vars], dtype=np.float64),
              np.array([v.ub if v.ub < math.inf else inf for v in m.vars], dtype=np.float64))
    ints = [v.index for v in m.vars if v.kind != "C"]
    if ints:
        h.changeColsIntegrality(len(ints), np.array(ints, dtype=np.int32),
                                np.array([highspy.HighsVarType.kInteger] * len(ints)))
    obj = m.objective
    if obj.terms:
        idx = np.array(list(obj.terms), dtype=np.int32)
        h.changeColsCost(len(idx), idx, np.array(list(obj.terms.values()), dtype=np.float64))
    h.changeObjectiveOffset(obj.const)

    if m.constrs:
        lower, upper, starts, index, value = [], [], [], [], []
        for c, _name in m.constrs:
            rhs = -c.expr.const
            lower.append(rhs if c.sense in ">=" else -inf)
            upper.append(rhs if c.sense in "<=" else inf)
            starts.append(len(index))
            index.extend(c.expr.terms)
            value.extend(c.expr.terms.values())
        h.addRows(len(lower), np.array(lower, dtype=np.float64), np.array(upper, dtype=np.float64),
                  len(index), np.array(starts, dtype=np.int32), np.array(index, dtype=np.int32),
                  np.array(value, dtype=np.float64))

    if m.start:
        # Sparse start: HiGHS keeps the given values and completes the rest. A full vector
        # with placeholders for unknown variables would be infeasible and silently dropped.
        idx = np.array([v.index for v in m.start], dtype=np.int32)
        h.setSolution(len(idx), idx, np.array(list(m.start.values()), dtype=np.float64))

    if on_solution is not None or on_poll is not None:
        cbt = highspy.cb.HighsCallbackType

        def _cb(cb_type, _msg, data_out, _data_in, _user):
            if cb_type == cbt.kCallbackMipImprovingSolution and on_solution is not None:
                on_solution(data_out.objective_function_value, list(data_out.mip_solution))
            elif cb_type == cbt.kCallbackMipInterrupt and on_poll is not None:
                on_poll()

        h.setCallback(_cb, None)
        if on_solution is not None:
            h.startCallback(cbt.kCallbackMipImprovingSolution)
        if on_poll is not None:
            h.startCallback(cbt.kCallbackMipInterrupt)

    if h.run() == highspy.HighsStatus.kError:
        raise RuntimeError(f"HiGHS run failed (kError), model status {h.getModelStatus()}")
    info = h.getInfo()
    if info.primal_solution_status != 2:          # 2 = kSolutionStatusFeasible
        return Result("infeasible", None, None)
    optimal = h.getModelStatus() == highspy.HighsModelStatus.kOptimal
    return Result("optimal" if optimal else "feasible", info.objective_function_value,
                  list(h.getSolution().col_value), info.mip_dual_bound)


# ── Gurobi ────────────────────────────────────────────────────────────────────

def _solve_gurobi(m: Model, time_limit, mip_gap, threads, verbose, log_file, gurobi,
                  on_solution, on_poll, seed) -> Result:
    import gurobipy as gp
    from gurobipy import GRB

    g = gp.Model(m.name)
    g.Params.OutputFlag = 1 if (verbose or log_file) else 0
    g.Params.LogToConsole = 0           # fd 1, like HiGHS above: the log goes to log_file only
    if log_file:
        g.Params.LogFile = log_file
    if threads:
        g.Params.Threads = threads
    g.Params.TimeLimit = time_limit
    g.Params.MIPGap = mip_gap
    if seed is not None:
        g.Params.Seed = seed
    for name, value in gurobi.items():
        g.setParam(name, value)

    vtype = {"C": GRB.CONTINUOUS, "I": GRB.INTEGER, "B": GRB.BINARY}
    gv = [g.addVar(lb=v.lb, ub=v.ub, vtype=vtype[v.kind], name=v.name) for v in m.vars]
    sense = {"<": GRB.LESS_EQUAL, ">": GRB.GREATER_EQUAL, "=": GRB.EQUAL}
    for c, name in m.constrs:
        e = c.expr
        g.addLConstr(gp.LinExpr(list(e.terms.values()), [gv[i] for i in e.terms]),
                     sense[c.sense], -e.const, name=name)
    obj = m.objective
    g.setObjective(gp.LinExpr(list(obj.terms.values()), [gv[i] for i in obj.terms]) + obj.const,
                   GRB.MINIMIZE)
    for v, value in m.start.items():
        gv[v.index].Start = value

    if on_solution is not None or on_poll is not None:
        def _cb(model, where):
            if where == GRB.Callback.MIPSOL and on_solution is not None:
                on_solution(model.cbGet(GRB.Callback.MIPSOL_OBJ), model.cbGetSolution(gv))
            elif where in (GRB.Callback.MIP, GRB.Callback.MIPNODE) and on_poll is not None:
                on_poll()
        g.optimize(_cb)
    else:
        g.optimize()

    logger.debug("gurobi status=%d SolCount=%d", g.Status, g.SolCount)
    if g.SolCount == 0:
        return Result("infeasible", None, None)
    return Result("optimal" if g.Status == GRB.OPTIMAL else "feasible", g.ObjVal,
                  g.getAttr("X", gv), g.ObjBound)


# ── backend choice ────────────────────────────────────────────────────────────

@functools.lru_cache(maxsize=None)
def gurobi_licensed() -> bool:
    """True when gurobipy imports and its environment has a full licence (LicenseID > 0)."""
    try:
        import gurobipy as gp
    except ImportError:
        return False
    try:
        env = gp.Env(params={"OutputFlag": 0})
    except gp.GurobiError as exc:
        logger.info("Gurobi not usable (%s)", exc)
        return False
    licence_id = env.getParam("LicenseID")
    env.dispose()
    return licence_id > 0


def resolve_backend(name: str) -> str:
    """'auto' -> 'gurobi' with a full licence, else 'highs'. An explicit 'gurobi' is never
    switched to HiGHS: without a licence its solve fails with Gurobi's own error."""
    if name not in BACKENDS:
        raise ValueError(f"resolve_backend: unknown solver '{name}' (use {', '.join(BACKENDS)})")
    if name != "auto":
        return name
    chosen = "gurobi" if gurobi_licensed() else "highs"
    logger.info("MILP solver auto -> %s", chosen)
    return chosen
