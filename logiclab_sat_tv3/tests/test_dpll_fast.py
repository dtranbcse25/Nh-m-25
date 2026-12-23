"""Bản tối ưu phải tương đương bản gốc (đúng đắn + cùng cây tìm kiếm)."""
import pytest
from hypothesis import given, settings, strategies as st

from logiclab_sat import brute_force_sat, evaluate, random_3sat, solve
from logiclab_sat.dpll_fast import FAST_HEURISTICS, solve_fast

N = 7
literal = st.integers(1, N).flatmap(lambda v: st.sampled_from([v, -v]))
cnf_st = st.lists(st.lists(literal, min_size=1, max_size=4), max_size=18)


@settings(max_examples=300, deadline=None)
@given(cnf_st, st.sampled_from(FAST_HEURISTICS))
def test_fast_matches_reference_and_brute_force(cnf, h):
    a, b = solve(cnf, N, heuristic=h), solve_fast(cnf, N, heuristic=h)
    assert a.status == b.status
    # Cùng cây tìm kiếm. (unit_props có thể lệch khi gặp mâu thuẫn vì thứ tự lấy
    # mệnh đề đơn vị khác nhau; điều đó không ảnh hưởng nút/quyết định.)
    assert (a.nodes, a.decisions) == (b.nodes, b.decisions)
    assert b.sat == (brute_force_sat(cnf, N) is not None)
    if b.sat:
        assert evaluate(cnf, b.model)


@pytest.mark.parametrize("seed", range(25))
def test_fast_random_3sat(seed):
    n = 25
    cnf = random_3sat(n, round(4.26 * n), seed)
    a, b = solve(cnf, n), solve_fast(cnf, n)
    assert a.status == b.status and a.nodes == b.nodes


def test_fast_edge_cases():
    assert solve_fast([]).status == "SAT"
    assert solve_fast([[]]).status == "UNSAT"
    assert solve_fast([[1], [-1]]).status == "UNSAT"
    assert solve_fast([[1, -1]]).sat and solve_fast([[1, 1, 2]]).sat
    assert solve_fast(random_3sat(30, 128, 1), max_nodes=1).status in ("UNKNOWN", "SAT")
    with pytest.raises(ValueError):
        solve_fast([[1]], heuristic="moms")
