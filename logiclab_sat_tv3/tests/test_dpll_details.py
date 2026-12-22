"""Kiểm thử chi tiết (giá trị tính tay) cho thống kê, trace, heuristic và giới hạn nút.

Mục đích: bắt các đột biến mà test đúng/sai (SAT/UNSAT) không thấy được, ví dụ sai bộ đếm,
sai nội dung cây tìm kiếm hay sai thứ tự chọn biến.
"""
import pytest

from logiclab_sat import random_3sat, solve
from logiclab_sat.dpll import choose_literal, find_pure_literals


def test_unit_chain_stats_and_trace():
    r = solve([[1], [-1, 2], [-2, 3]], record_trace=True)
    assert (r.status, r.nodes, r.decisions, r.unit_props, r.pure_lits) == ("SAT", 1, 0, 3, 0)
    assert r.trace == {"decision": None, "children": [], "units": [1, 2, 3],
                       "pures": [], "result": "SAT"}
    assert r.model == {1: True, 2: True, 3: True}


def test_unit_conflict_trace():
    r = solve([[1], [-1]], record_trace=True)
    assert (r.status, r.nodes, r.unit_props) == ("UNSAT", 1, 1)
    assert r.trace["result"] == "CONFLICT" and r.trace["units"] == [1]


def test_empty_clause_trace():
    r = solve([[]], record_trace=True)
    assert r.status == "UNSAT" and r.nodes == 1
    assert r.trace["result"] == "CONFLICT" and r.trace["units"] == [] and r.trace["pures"] == []


def test_default_has_no_trace():
    assert solve([[1]]).trace is None
    assert solve([[1]], record_trace=True).trace["decision"] is None


@pytest.mark.parametrize("cnf,pure,val", [([[1, 2], [1, -2]], [1], True),
                                          ([[-1, 2], [-1, -2]], [-1], False)])
def test_pure_literal_stats_and_sign(cnf, pure, val):
    r = solve(cnf, record_trace=True)
    assert r.sat and r.pure_lits == 1 and r.trace["pures"] == pure and r.model[1] is val


def test_find_pure_literals_sorted_by_variable():
    assert find_pure_literals([[-3, 1]]) == [1, -3]
    assert find_pure_literals([[1, 2], [-1, 3]]) == [2, 3]


@pytest.mark.parametrize("h", ["first", "jw"])
def test_branching_tree_of_full_unsat(h):
    cnf = [[1, 2], [1, -2], [-1, 2], [-1, -2]]
    r = solve(cnf, heuristic=h, record_trace=True)
    assert (r.status, r.nodes, r.decisions, r.unit_props) == ("UNSAT", 3, 2, 2)
    assert r.trace["result"] == "UNSAT"
    assert [c["decision"] for c in r.trace["children"]] == [1, -1]
    assert [c["result"] for c in r.trace["children"]] == ["CONFLICT", "CONFLICT"]
    assert [c["units"] for c in r.trace["children"]] == [[2], [2]]


def test_free_variables_default_false():
    r = solve([[1, 2]], num_vars=3)
    assert r.model[3] is False and set(r.model) == {1, 2, 3}


def test_node_limit_boundary():
    cnf = random_3sat(20, 85, 5)
    full = solve(cnf, 20)
    assert full.nodes > 2
    assert solve(cnf, 20, max_nodes=full.nodes).status == full.status       # vừa đủ
    cut = solve(cnf, 20, max_nodes=full.nodes - 1)
    assert cut.status == "UNKNOWN" and cut.nodes == full.nodes
    assert solve(cnf, 20, max_nodes=1).nodes == 2


def test_invalid_heuristic_message():
    with pytest.raises(ValueError, match="heuristic"):
        solve([[1]], heuristic="x")


def test_choose_first():
    assert choose_literal([[3, 4], [3, -5], [2, 6, 7]], "first") == 2


def test_choose_jw():
    assert choose_literal([[1, 2], [1, 3], [-2, -3, 4]], "jw") == 1
    assert choose_literal([[-1, 2], [-1, 3]], "jw") == -1       # chọn literal âm điểm cao
    assert choose_literal([[1, 2]], "jw") == 1                   # hòa: biến nhỏ hơn
    assert choose_literal([[1, 2], [-1, 3]], "jw") == 1          # hòa: ưu tiên dương
    assert choose_literal([[-1, 2], [1, 3]], "jw") == 1          # hòa: dương thắng dù xuất hiện sau
    assert choose_literal([[1, 2, 3], [-1, 2, 3], [-1, 4]], "jw") == -1   # 2^-3 + .. vs .5


def test_choose_moms():
    assert choose_literal([[1, 2, 3], [-1, 2], [-1, 3], [1, -2]], "moms") == -1
    assert choose_literal([[1, 2], [3, 4]], "moms") == 1
    assert choose_literal([[-1, -2]], "moms") == -1
    assert choose_literal([[1, 2], [-1, 3]], "moms") == 1
    # tổng xuất hiện (2) thắng tích (0) khi tổng lớn hơn: biến 1 (3 lần) > biến 2 (1+1)
    assert choose_literal([[1, 3], [1, 4], [1, 5], [2, 6], [-2, 7]], "moms") == 1
    # hòa tổng: tích fp*fn lớn hơn thắng (biến 2: 1 dương + 1 âm) so với biến 1 (2 dương)
    assert choose_literal([[1, 3], [1, 4], [2, 5], [-2, 6]], "moms") == 2
    assert choose_literal([[1, 2], [1, 3], [-2, 3]], "moms") == 2
    # biến chỉ xuất hiện âm (fp vắng mặt = 0) không được tính như có 1 lần dương
    assert choose_literal([[-1, 3], [-1, 4], [2, 5], [-2, 6]], "moms") == 2


def test_heuristics_agree_on_status():
    cnf = random_3sat(20, 85, 11)
    assert len({solve(cnf, 20, heuristic=h).status for h in ("first", "jw", "moms")}) == 1


def test_pure_literal_rounds_accumulate():
    r = solve([[1, 2], [-2, 3, 4], [-3, -4]], record_trace=True)
    assert r.sat and r.nodes == 1 and r.decisions == 0
    assert r.trace["pures"] == [1, -2, -3, -4] and r.pure_lits == 4


def test_sat_tree_with_decision():
    r = solve([[1, 2], [-1, -2]], heuristic="first", record_trace=True)
    assert r.status == "SAT" and r.model == {1: True, 2: False}
    assert r.trace == {"decision": None, "units": [], "pures": [], "result": "SAT",
                       "children": [{"decision": 1, "units": [-2], "pures": [],
                                     "result": "SAT", "children": []}]}
    assert (r.nodes, r.decisions, r.unit_props) == (2, 1, 1)


def test_self_check_raises_on_bad_model(monkeypatch):
    import logiclab_sat.dpll as d
    monkeypatch.setattr(d, "evaluate", lambda cnf, model: False)
    with pytest.raises(AssertionError, match="^DPLL trả về mô hình không thỏa CNF"):
        solve([[1]])
    assert solve([[1]], verify=False).sat
