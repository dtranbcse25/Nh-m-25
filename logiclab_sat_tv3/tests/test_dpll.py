"""Kiểm thử DPLL: ca tay, đối chứng vét cạn, property-based cho bất biến M2."""
import pytest
from hypothesis import given, settings, strategies as st

from logiclab_sat import (HEURISTICS, brute_force_sat, evaluate, parse_dimacs,
                          random_3sat, solve, to_dimacs)
from logiclab_sat.dpll import assign_literal, find_pure_literals

N = 7
literal = st.integers(1, N).flatmap(lambda v: st.sampled_from([v, -v]))
clause = st.lists(literal, min_size=1, max_size=4)
cnf_st = st.lists(clause, min_size=0, max_size=18)


def sat_bf(cnf, n=N):
    return brute_force_sat(cnf, n) is not None


def test_edge_cases():
    assert solve([]).status == "SAT"
    assert solve([[]]).status == "UNSAT"
    assert solve([[1], [-1]]).status == "UNSAT"
    r = solve([[1], [-1, 2], [-2, 3]])
    assert r.sat and r.model == {1: True, 2: True, 3: True} and r.nodes == 1
    assert solve([[1, -1]]).sat                       # mệnh đề hằng đúng
    assert solve([[1, 1, 2]]).sat                      # literal trùng


def test_pure_literal_rule_used():
    r = solve([[1, 2], [1, -2], [3, 4], [-3, 4]])
    assert r.sat and r.pure_lits >= 1


def test_unknown_on_node_limit():
    assert solve(random_3sat(30, 128, 1), max_nodes=1).status in ("UNKNOWN", "SAT")


@settings(max_examples=300, deadline=None)
@given(cnf_st, st.sampled_from(HEURISTICS))
def test_agrees_with_brute_force(cnf, h):
    r = solve(cnf, num_vars=N, heuristic=h)
    assert r.sat == sat_bf(cnf)
    if r.sat:
        assert evaluate(cnf, r.model)               # mô hình hợp lệ


@settings(max_examples=300, deadline=None)
@given(cnf_st, literal)
def test_unit_propagation_preserves_sat(cnf, l):    # Bổ đề 1 (U)
    f = cnf + [[l]]
    g = assign_literal(f, l)
    assert (g is not None and sat_bf(g)) == sat_bf(f)


@settings(max_examples=300, deadline=None)
@given(cnf_st)
def test_pure_literal_preserves_sat(cnf):           # Bổ đề 2 (P)
    for l in find_pure_literals(cnf):
        g = assign_literal(cnf, l)
        assert g is not None and sat_bf(g) == sat_bf(cnf)


@settings(max_examples=300, deadline=None)
@given(cnf_st, st.integers(1, N))
def test_branching_lemma(cnf, x):                   # Bổ đề 3 (B)
    a, b = assign_literal(cnf, x), assign_literal(cnf, -x)
    left = a is not None and sat_bf(a)
    right = b is not None and sat_bf(b)
    assert (left or right) == sat_bf(cnf)


@pytest.mark.parametrize("seed", range(40))
def test_random_3sat_near_threshold(seed):
    n = 12
    cnf = random_3sat(n, round(4.26 * n), seed)
    for h in HEURISTICS:
        assert solve(cnf, n, heuristic=h).sat == sat_bf(cnf, n)


def test_trace_matches_node_count():
    cnf = random_3sat(15, 64, 3)
    r = solve(cnf, 15, record_trace=True)

    def count(node):
        return 1 + sum(count(c) for c in node["children"])
    assert count(r.trace) == r.nodes
    assert r.trace["result"] in ("SAT", "UNSAT", "CONFLICT")


def test_dimacs_roundtrip():
    cnf = random_3sat(10, 30, 7)
    back, n = parse_dimacs(to_dimacs(cnf, 10))
    assert back == cnf and n == 10


def test_dimacs_errors():
    with pytest.raises(ValueError):
        parse_dimacs("p cnf 2 1\n1 2")
    with pytest.raises(ValueError):
        solve([[1]], heuristic="nope")
