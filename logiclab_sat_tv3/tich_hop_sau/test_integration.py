"""Kiểm thử tích hợp: parser (TV1) + bảng chân lý/phân loại (TV2) + SAT/DPLL/QM (TV3).

Dùng chính các module của nhóm ở thư mục gốc: parser.py, truth_table.py, classifier.py.
"""
import io
from contextlib import redirect_stdout
from itertools import product

import pytest
from hypothesis import given, settings, strategies as st

parser = pytest.importorskip("parser")
truth_table = pytest.importorskip("truth_table")
classifier = pytest.importorskip("classifier")

from logiclab_sat import (are_equivalent, check_sat, classify, dnf_to_ast, minimize_formula)  # noqa: E402
from logiclab_sat.formula import BINARY, evaluate as my_eval, truth_minterms, variables  # noqa: E402

NAMES = ["a", "b", "c", "d"]
leaf = st.one_of(st.sampled_from(NAMES).map(lambda v: ("var", v)),
                 st.booleans().map(lambda b: ("const", b)))
asts = st.recursive(leaf, lambda ch: st.one_of(
    st.tuples(st.just("not"), ch),
    st.tuples(st.sampled_from(BINARY), ch, ch)), max_leaves=7)
OPS = {"and": "AND", "or": "OR", "implies": "->", "iff": "<->"}


def to_text(n):
    """In AST thành chuỗi đầy đủ ngoặc để parser đọc lại đúng cấu trúc."""
    if n[0] == "var":
        return n[1]
    if n[0] == "const":
        return "TRUE" if n[1] else "FALSE"
    if n[0] == "not":
        return f"NOT ({to_text(n[1])})"
    return f"({to_text(n[1])} {OPS[n[0]]} {to_text(n[2])})"


SAMPLES = ["p AND q -> r", "NOT p OR q", "p <-> q <-> r", "(p -> q) -> p", "((p -> q) -> p) -> p",
           "p & ~p", "p | !p", "p ∧ q ∨ ¬r", "a -> b -> c", "NOT NOT p", "p -> (q -> p)",
           "(p AND q) OR (NOT p AND r) <-> (p -> q) AND (NOT p -> r)", "TRUE", "FALSE", "p OR TRUE",
           "p AND FALSE", "x1 AND x2_a OR NOT x1"]


@pytest.mark.parametrize("text", SAMPLES)
def test_samples_classification_matches_team_classifier(text):
    ast = parser.parse_expression(text)
    assert classify(ast) == classifier.classify_formula(ast)


@settings(max_examples=200, deadline=None)
@given(asts)
def test_parser_roundtrip_on_fully_parenthesised_text(ast):
    assert parser.parse_expression(to_text(ast)) == ast


@settings(max_examples=200, deadline=None)
@given(asts)
def test_my_classifier_equals_team_classifier(ast):
    assert classify(ast) == classifier.classify_formula(ast)


@settings(max_examples=100, deadline=None)
@given(asts)
def test_evaluate_agrees_with_team_evaluate(ast):
    names = variables(ast)
    for combo in product([False, True], repeat=len(names)):
        s = dict(zip(names, combo))
        assert my_eval(ast, s) == truth_table.evaluate(ast, s)
    assert names == sorted(truth_table.get_variables(ast))


@settings(max_examples=100, deadline=None)
@given(asts)
def test_sat_model_satisfies_team_evaluate(ast):
    ans = check_sat(ast)
    if ans.sat:
        assert truth_table.evaluate(ast, ans.model)
    else:
        names = variables(ast)
        assert not any(truth_table.evaluate(ast, dict(zip(names, c)))
                       for c in product([False, True], repeat=len(names)))


@pytest.mark.parametrize("style", ["unicode", "ascii"])
@settings(max_examples=60, deadline=None)
@given(asts)
def test_minimized_text_parses_back_to_equivalent_formula(style, ast):
    m = minimize_formula(ast, style=style)
    back = parser.parse_expression(m.expression)
    assert are_equivalent(ast, back)                       # tương đương (SAT)
    names = sorted(set(variables(ast)) | set(variables(back)))
    for combo in product([False, True], repeat=len(names)):  # và theo evaluate của nhóm
        s = dict(zip(names, combo))
        assert truth_table.evaluate(ast, s) == truth_table.evaluate(back, s)


@settings(max_examples=60, deadline=None)
@given(asts)
def test_minterm_indexing_matches_printed_truth_table(ast):
    buf = io.StringIO()
    with redirect_stdout(buf):
        truth_table.generate_truth_table(ast)
    rows = buf.getvalue().strip().splitlines()[1:]
    printed = [i for i, row in enumerate(rows) if row.split("|")[-1].strip() == "T"]
    assert printed == truth_minterms(ast)


def test_parse_errors_stay_syntax_errors():
    for bad in ["", "p AND", "(p", "p q", "p $ q", "-> p"]:
        with pytest.raises(SyntaxError):
            parser.parse_expression(bad)


def test_end_to_end_peirce_and_demorgan():
    peirce = parser.parse_expression("((p -> q) -> p) -> p")
    assert classify(peirce) == "HANG DUNG (TAUTOLOGY)"
    lhs = parser.parse_expression("NOT (p AND q)")
    rhs = parser.parse_expression("NOT p OR NOT q")
    assert are_equivalent(lhs, rhs)
    m = minimize_formula(parser.parse_expression("(p AND q) OR (p AND NOT q) OR (NOT p AND q)"))
    assert m.expression in ("p ∨ q", "q ∨ p") and m.result.certified_optimal


def test_true_false_constants_have_correct_values():
    assert parser.parse_expression("TRUE") == ("const", True)
    assert parser.parse_expression("FALSE") == ("const", False)
    assert classify(parser.parse_expression("p OR TRUE")) == "HANG DUNG (TAUTOLOGY)"
    assert classify(parser.parse_expression("p AND FALSE")) == "HANG SAI (CONTRADICTION)"
