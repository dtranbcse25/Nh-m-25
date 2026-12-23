"""Kiểm thử lớp cầu nối AST <-> CNF/QM (không phụ thuộc parser của nhóm)."""
from itertools import product

import pytest
from hypothesis import given, settings, strategies as st

from logiclab_sat import (CNFTooLarge, are_equivalent, check_sat, classify, dnf_to_ast,
                          minimize_formula, naive_cnf, parse_dimacs, solve, tseitin)
from logiclab_sat.cnf import evaluate as cnf_eval
from logiclab_sat.formula import (BINARY, CONTRADICTION, SATISFIABLE, TAUTOLOGY, dnf_expression,
                                  evaluate, truth_minterms, validate, variables)
from logiclab_sat.qm import brute_force_min_dnf

NAMES = ["a", "b", "c", "d"]
leaf = st.one_of(st.sampled_from(NAMES).map(lambda v: ("var", v)),
                 st.booleans().map(lambda b: ("const", b)))
asts = st.recursive(leaf, lambda ch: st.one_of(
    st.tuples(st.just("not"), ch),
    st.tuples(st.sampled_from(BINARY), ch, ch)), max_leaves=8)


def assignments(node):
    names = variables(node)
    for combo in product([False, True], repeat=len(names)):
        yield dict(zip(names, combo))


def truth_class(node):
    vals = [evaluate(node, s) for s in assignments(node)]
    return TAUTOLOGY if all(vals) else CONTRADICTION if not any(vals) else SATISFIABLE


V = lambda x: ("var", x)  # noqa: E731


def test_basic_examples():
    p, q, r = V("p"), V("q"), V("r")
    f = ("implies", ("and", p, q), ("or", p, ("not", r)))
    assert classify(f) == TAUTOLOGY
    assert classify(("and", p, ("not", p))) == CONTRADICTION
    assert classify(("or", p, q)) == SATISFIABLE
    assert classify(("const", True)) == TAUTOLOGY and classify(("const", False)) == CONTRADICTION
    a = check_sat(("and", p, ("not", q)))
    assert a.sat and a.model == {"p": True, "q": False}


@settings(max_examples=250, deadline=None)
@given(asts)
def test_tseitin_equisatisfiable_per_assignment(f):
    enc = tseitin(f)
    for s in assignments(f):
        units = [[enc.var_map[n] if val else -enc.var_map[n]] for n, val in s.items()]
        assert solve(enc.cnf + units, enc.num_vars).sat == evaluate(f, s)


@settings(max_examples=250, deadline=None)
@given(asts)
def test_naive_cnf_is_equivalent(f):
    enc = naive_cnf(f)
    assert enc.num_vars == enc.num_primary == len(variables(f))
    for s in assignments(f):
        model = {enc.var_map[n]: v for n, v in s.items()}
        assert cnf_eval(enc.cnf, model) == evaluate(f, s)


@settings(max_examples=200, deadline=None)
@given(asts, st.sampled_from(["tseitin", "naive"]), st.sampled_from(["first", "jw", "moms"]),
       st.booleans())
def test_check_sat_matches_truth_table(f, method, h, fast):
    ans = check_sat(f, method=method, heuristic=h, fast=fast)
    assert ans.sat == any(evaluate(f, s) for s in assignments(f))
    if ans.sat:
        assert evaluate(f, ans.model)


@settings(max_examples=200, deadline=None)
@given(asts)
def test_classify_matches_truth_table(f):
    assert classify(f) == truth_class(f)


@settings(max_examples=150, deadline=None)
@given(asts, asts)
def test_equivalence_matches_truth_table(f, g):
    names = sorted(set(variables(f)) | set(variables(g)))
    expected = all(evaluate(f, dict(zip(names, c))) == evaluate(g, dict(zip(names, c)))
                   for c in product([False, True], repeat=len(names)))
    assert are_equivalent(f, g) == expected


@settings(max_examples=120, deadline=None)
@given(asts)
def test_minimize_preserves_function_and_is_optimal(f):
    m = minimize_formula(f)
    assert m.result.certified_optimal
    assert are_equivalent(f, dnf_to_ast(m.result.terms, m.names))        # chứng minh bằng SAT
    if len(m.names) <= 3:                                                # đối chứng vét cạn
        assert m.result.cost == brute_force_min_dnf(m.minterms, len(m.names))


def test_truth_minterms_order_matches_truth_table_convention():
    # biến đầu (sorted) là bit cao: a∧¬b có hàng 10 (nhị phân) = chỉ số 2
    assert truth_minterms(("and", V("a"), ("not", V("b")))) == [2]


def test_dnf_expression_styles():
    names = ["a", "b"]
    assert dnf_expression([], names) == "FALSE"
    assert dnf_expression([(0, 3)], names) == "TRUE"
    assert dnf_expression([(0b10, 0b00), (0b01, 0b10)], names, "ascii") == "(a & ~b) | b"
    assert dnf_expression([(0b10, 0b00)], names) == "a ∧ ¬b"
    with pytest.raises(ValueError):
        dnf_expression([], names, "latex")


def test_validate_rejects_bad_ast():
    for bad in [None, (), ("var",), ("var", ""), ("const", 1), ("not",), ("and", V("a")),
                ("xor", V("a"), V("b")), ("not", ("zzz",))]:
        with pytest.raises(ValueError):
            validate(bad)
    with pytest.raises(ValueError):
        check_sat(("xor", V("a"), V("b")))
    with pytest.raises(ValueError):
        check_sat(V("a"), method="magic")


def test_dimacs_roundtrip_and_encoding_shape():
    f = ("iff", V("a"), ("and", V("b"), ("not", V("a"))))
    enc = tseitin(f)
    back, n = parse_dimacs(enc.dimacs())
    assert back == enc.cnf and n == enc.num_vars
    assert enc.var_map == {"a": 1, "b": 2} and enc.num_primary == 2


def test_tseitin_shares_subformulas_and_is_linear():
    s = ("or", V("a"), V("b"))
    assert tseitin(("and", s, s)).num_vars == 4                # a, b, g(s), g(and)
    chain = V("x0")
    for i in range(1, 40):
        chain = ("iff", chain, V(f"x{i}"))
    enc = tseitin(chain)
    assert len(enc.cnf) <= 4 * 39 + 1 + 1 and enc.num_vars == 40 + 39


def test_naive_cnf_blows_up_but_tseitin_does_not():
    chain = V("x0")
    for i in range(1, 12):
        chain = ("iff", chain, V(f"x{i}"))
    with pytest.raises(CNFTooLarge):
        naive_cnf(chain, max_clauses=500)
    assert check_sat(chain).sat


def test_minimize_limit_and_trace_path():
    with pytest.raises(ValueError):
        minimize_formula(tuple_chain(14), max_vars=12)
    ans = check_sat(("or", V("a"), V("b")), record_trace=True)
    assert ans.result.trace is not None and ans.sat


def tuple_chain(k):
    chain = V("y0")
    for i in range(1, k):
        chain = ("and", chain, V(f"y{i}"))
    return chain


def test_large_formula_equivalence_without_truth_table():
    # 40 biến: bảng chân lý không khả thi nhưng SAT vẫn kiểm tra được (De Morgan)
    big = tuple_chain(40)
    dem = ("not", ("not", big))
    assert are_equivalent(big, dem)
    other = ("and", tuple_chain(39), ("not", V("y39")))
    assert not are_equivalent(big, other)
