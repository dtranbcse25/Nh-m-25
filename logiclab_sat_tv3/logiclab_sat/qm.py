"""Tối thiểu hóa DNF bằng Quine–McCluskey + phủ tối thiểu chính xác (nhánh cận).

Implicant = (value, mask): bit mask=1 là "-" (không quan tâm); value có bit 0 tại đó.
Biến x1 ứng với bit cao nhất (bit n-1), xn ứng với bit 0.
Chi phí tối thiểu hóa: (số số hạng, tổng số literal) theo thứ tự từ điển.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

Implicant = Tuple[int, int]


def num_literals(imp: Implicant, n: int) -> int:
    return n - bin(imp[1]).count("1")


def covers(imp: Implicant, m: int) -> bool:
    return (m & ~imp[1]) == imp[0]


def points_of(imp: Implicant, n: int) -> List[int]:
    return [m for m in range(1 << n) if covers(imp, m)]


def prime_implicants(minterms: Iterable[int], n: int,
                     dontcares: Iterable[int] = ()) -> Set[Implicant]:
    """Mọi prime implicant của hàm (minterm ∪ don't-care)."""
    terms: Set[Implicant] = {(m, 0) for m in set(minterms) | set(dontcares)}
    primes: Set[Implicant] = set()
    while terms:
        by_mask: Dict[int, Set[int]] = defaultdict(set)
        for v, m in terms:
            by_mask[m].add(v)
        nxt: Set[Implicant] = set()
        used: Set[Implicant] = set()
        for m, vals in by_mask.items():
            for v in vals:
                for b in range(n):
                    bit = 1 << b
                    if (m & bit) or (v & bit):
                        continue
                    if (v | bit) in vals:
                        nxt.add((v, m | bit))
                        used.add((v, m))
                        used.add((v | bit, m))
        primes |= terms - used
        terms = nxt
    return primes


@dataclass
class DNFResult:
    terms: List[Implicant]
    primes: List[Implicant]
    essential: List[Implicant]
    certified_optimal: bool           # True = đã chứng nhận tối ưu (M4)
    search_nodes: int
    n: int

    @property
    def cost(self) -> Tuple[int, int]:
        return len(self.terms), sum(num_literals(t, self.n) for t in self.terms)

    def __str__(self) -> str:
        return dnf_to_str(self.terms, self.n)


class _Limit(Exception):
    pass


def _min_cover(primes: List[Implicant], required: FrozenSet[int], n: int,
               node_limit: int) -> Tuple[List[Implicant], bool, int]:
    if not required:
        return [], True, 0
    cov = {p: frozenset(m for m in required if covers(p, m)) for p in primes}
    primes = [p for p in primes if cov[p]]
    cands = {m: [p for p in primes if m in cov[p]] for m in required}
    lit = {p: num_literals(p, n) for p in primes}

    # nghiệm khả thi ban đầu bằng tham lam (cận trên)
    unc, greedy = set(required), []
    while unc:
        p = max(primes, key=lambda q: (len(cov[q] & unc), -lit[q]))
        greedy.append(p)
        unc -= cov[p]
    best = [list(greedy)]
    best_cost = [(len(greedy), sum(lit[p] for p in greedy))]
    nodes = [0]

    def dfs(uncovered: FrozenSet[int], chosen: List[Implicant], lits: int) -> None:
        nodes[0] += 1
        if nodes[0] > node_limit:
            raise _Limit
        if not uncovered:
            c = (len(chosen), lits)
            if c < best_cost[0]:
                best_cost[0], best[0] = c, list(chosen)
            return
        if (len(chosen) + 1, lits) >= best_cost[0]:   # cận dưới từ điển
            return
        m = min(uncovered, key=lambda x: len(cands[x]))
        for p in sorted(cands[m], key=lambda q: (-len(cov[q] & uncovered), lit[q])):
            chosen.append(p)
            dfs(uncovered - cov[p], chosen, lits + lit[p])
            chosen.pop()

    try:
        dfs(frozenset(required), [], 0)
        return best[0], True, nodes[0]
    except _Limit:
        return best[0], False, nodes[0]


def minimize(minterms: Iterable[int], n: int, dontcares: Iterable[int] = (),
             node_limit: int = 200_000) -> DNFResult:
    """DNF tối thiểu (số số hạng, rồi số literal). Hết node_limit => certified_optimal=False."""
    mins = set(minterms)
    dcs = set(dontcares) - mins
    for m in mins | dcs:
        if not 0 <= m < (1 << n):
            raise ValueError(f"minterm {m} ngoài [0, 2^{n})")
    primes = sorted(prime_implicants(mins, n, dcs))
    essential = sorted({cs[0] for m in mins
                        if len(cs := [p for p in primes if covers(p, m)]) == 1})
    cover, certified, nodes = _min_cover(primes, frozenset(mins), n, node_limit)
    return DNFResult(sorted(cover), primes, essential, certified, nodes, n)


def implicant_to_str(imp: Implicant, n: int, names: Optional[Sequence[str]] = None) -> str:
    names = names or [f"x{i + 1}" for i in range(n)]
    parts = []
    for i in range(n):
        bit = 1 << (n - 1 - i)
        if imp[1] & bit:
            continue
        parts.append(names[i] if imp[0] & bit else "¬" + names[i])
    return " ∧ ".join(parts) if parts else "1"


def dnf_to_str(terms: Sequence[Implicant], n: int,
               names: Optional[Sequence[str]] = None) -> str:
    if not terms:
        return "0"
    strs = [implicant_to_str(t, n, names) for t in terms]
    if len(strs) > 1:
        strs = [f"({s})" if " ∧ " in s else s for s in strs]
    return " ∨ ".join(strs)


def dnf_points(terms: Sequence[Implicant], n: int) -> Set[int]:
    return {m for t in terms for m in points_of(t, n)}


def brute_force_min_dnf(minterms: Iterable[int], n: int) -> Tuple[int, int]:
    """Đối chứng độc lập (không dùng QM): thử mọi tập implicant, trả (số số hạng, số literal) nhỏ nhất.
    Chỉ dùng cho n nhỏ (n <= 4)."""
    target_set = set(minterms)
    target = sum(1 << m for m in target_set)
    if target == 0:
        return 0, 0
    valid: List[Tuple[int, int]] = []   # (bitmask điểm phủ, số literal)
    for mask in range(1 << n):
        for value in range(1 << n):
            if value & mask:
                continue
            pts = points_of((value, mask), n)
            if all(p in target_set for p in pts):
                valid.append((sum(1 << p for p in pts), n - bin(mask).count("1")))
    for k in range(1, len(valid) + 1):
        best = None
        for combo in combinations(valid, k):
            acc = 0
            for bits, _ in combo:
                acc |= bits
            if acc == target:
                lits = sum(l for _, l in combo)
                best = lits if best is None else min(best, lits)
        if best is not None:
            return k, best
    raise AssertionError("không tìm được phủ")  # không thể xảy ra
