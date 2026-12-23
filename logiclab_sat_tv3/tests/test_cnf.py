"""Kiểm thử tiện ích CNF: PHP, DIMACS lỗi, sinh 3-SAT."""
from math import factorial

import pytest

from logiclab_sat import brute_force_sat, php_cnf, random_3sat, solve
from logiclab_sat.cnf import parse_dimacs


def test_php_shape_and_unsat():
    cnf, n = php_cnf(3)
    assert n == 12 and len(cnf) == 4 + 3 * 6            # 4 mệnh đề "có lồng" + 3 lồng × C(4,2)
    assert solve(cnf, n).status == "UNSAT"
    assert brute_force_sat(php_cnf(2)[0], 6) is None


def test_php_with_enough_holes_is_sat():
    cnf, n = php_cnf(3, pigeons=3)
    r = solve(cnf, n)
    assert r.sat


@pytest.mark.parametrize("h", range(1, 7))
def test_php_node_count_matches_observed_formula(h):
    """Quan sát (chưa chứng minh): số nút DPLL trên PHP(h+1, h) bằng 2·h! − 1."""
    cnf, n = php_cnf(h)
    assert solve(cnf, n).nodes == 2 * factorial(h) - 1


def test_php_rejects_bad_holes():
    with pytest.raises(ValueError):
        php_cnf(0)


def test_random_3sat_validation_and_determinism():
    assert random_3sat(10, 20, 5) == random_3sat(10, 20, 5)
    assert random_3sat(10, 20, 5) != random_3sat(10, 20, 6)
    with pytest.raises(ValueError):
        random_3sat(2, 5, 0)
    assert all(len({abs(l) for l in c}) == 3 for c in random_3sat(10, 20, 1))


def test_parse_dimacs_comments_and_bad_header():
    cnf, n = parse_dimacs("c ví dụ\np cnf 3 2\n1 -2 0\n2 3 0\n")
    assert cnf == [[1, -2], [2, 3]] and n == 3
    with pytest.raises(ValueError):
        parse_dimacs("p dnf 3 2\n1 0\n")
