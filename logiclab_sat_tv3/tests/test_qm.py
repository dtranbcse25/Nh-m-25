"""Kiểm thử Quine–McCluskey: đối chứng vét cạn (n<=4) và tính đúng (n lớn hơn)."""
import random

from hypothesis import given, settings, strategies as st

from logiclab_sat.qm import (brute_force_min_dnf, covers, dnf_points, dnf_to_str,
                             minimize, points_of, prime_implicants)


def fn_st(n):
    return st.sets(st.integers(0, (1 << n) - 1))


def test_constants_and_known_example():
    assert str(minimize([], 3)) == "0"
    assert str(minimize(range(8), 3)) == "1"
    # f = x1 ∧ x2 ∨ ¬x1 ∧ ¬x2 (XNOR) : minterm 00, 11
    r = minimize([0, 3], 2)
    assert r.cost == (2, 4) and r.certified_optimal
    # ví dụ kinh điển n=4 (có don't-care)
    r = minimize([4, 8, 10, 11, 12, 15], 4, dontcares=[9, 14])
    assert dnf_points(r.terms, 4) >= {4, 8, 10, 11, 12, 15}
    assert dnf_points(r.terms, 4) <= {4, 8, 10, 11, 12, 15, 9, 14}


@settings(max_examples=150, deadline=None)
@given(st.integers(1, 4).flatmap(lambda n: st.tuples(st.just(n), fn_st(n))))
def test_matches_brute_force(case):
    n, mins = case
    r = minimize(mins, n)
    assert dnf_points(r.terms, n) == set(mins)             # tương đương hàm gốc
    assert r.certified_optimal
    assert r.cost == brute_force_min_dnf(mins, n)          # tối thiểu đúng


@settings(max_examples=60, deadline=None)
@given(st.integers(1, 4).flatmap(lambda n: st.tuples(st.just(n), fn_st(n))))
def test_primes_are_maximal_implicants(case):
    n, mins = case
    for v, m in prime_implicants(mins, n):
        assert set(points_of((v, m), n)) <= mins           # là implicant
        for b in range(n):                                 # bỏ 1 literal => hết là implicant
            bit = 1 << b
            if m & bit:
                continue
            bigger = (v & ~bit, m | bit)
            assert not set(points_of(bigger, n)) <= mins


def test_random_larger_functions_correct():
    rng = random.Random(2026)
    for n in (5, 6, 7, 8):
        for dens in (0.2, 0.5, 0.8):
            mins = {m for m in range(1 << n) if rng.random() < dens}
            r = minimize(mins, n)
            assert dnf_points(r.terms, n) == mins


def test_dontcares_used_and_node_limit_flag():
    r = minimize([1, 3], 2, dontcares=[2])
    assert dnf_points(r.terms, 2) >= {1, 3}
    rng = random.Random(1)
    mins = {m for m in range(256) if rng.random() < 0.5}
    r = minimize(mins, 8, node_limit=1)                     # buộc dừng sớm
    assert not r.certified_optimal
    assert dnf_points(r.terms, 8) == mins                   # vẫn là nghiệm khả thi


def test_to_str():
    assert dnf_to_str([(0b11, 0)], 2) == "x1 ∧ x2"
    assert dnf_to_str([], 2) == "0"
