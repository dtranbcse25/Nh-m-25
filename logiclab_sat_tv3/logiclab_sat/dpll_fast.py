"""DPLL tối ưu (vòng tối ưu R8): cùng thuật toán với dpll.py nhưng không sao chép CNF.

Cải tiến so với bản gốc (profiler chỉ ra `assign_literal` chiếm ~63% thời gian vì
mỗi phép gán sao chép toàn bộ CNF):
  * danh sách xuất hiện occ[l] -> chỉ duyệt các mệnh đề chứa l hoặc ¬l;
  * bộ đếm mỗi mệnh đề: số literal chưa sai `unas`, số literal đúng `sat`;
  * đếm literal "còn hoạt động" để phát hiện literal thuần nhất mà không quét CNF;
  * hoàn tác theo vết (trail) khi quay lui thay vì giữ bản sao ở mỗi mức đệ quy.
Cùng luật (lan truyền đơn vị, thuần nhất) và cùng heuristic nên cây tìm kiếm được kỳ vọng
giống bản gốc (được kiểm thử); bộ nhớ O(L + n) thay vì O(n·L).
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .cnf import CNF, evaluate, normalize, num_vars_of
from .dpll import NodeLimit, Result

FAST_HEURISTICS = ("first", "jw")


class _Fast:
    def __init__(self, clauses: List[List[int]], n: int, heuristic: str,
                 max_nodes: Optional[int]):
        self.n, self.cl, self.heuristic, self.max_nodes = n, clauses, heuristic, max_nodes
        m = len(clauses)
        self.occ: List[List[int]] = [[] for _ in range(2 * n + 1)]   # chỉ số l + n
        self.active = [0] * (2 * n + 1)        # số mệnh đề chưa thỏa chứa literal đó
        for ci, c in enumerate(clauses):
            for x in c:
                self.occ[x + n].append(ci)
                self.active[x + n] += 1
        self.val = [0] * (n + 1)               # 0 chưa gán, 1 đúng, -1 sai
        self.sat = [0] * m
        self.unas = [len(c) for c in clauses]  # số literal chưa sai
        self.unsat = m                         # số mệnh đề chưa thỏa
        self.trail: List[int] = []
        self.units: List[int] = [ci for ci, c in enumerate(clauses) if len(c) == 1]
        self.nodes = self.decisions = self.unit_props = self.pure_lits = 0

    def assign(self, l: int) -> bool:
        """Gán l đúng. Trả False nếu có mệnh đề rỗng (luôn hoàn tất sổ sách để hoàn tác được)."""
        n, cl, sat, unas, active = self.n, self.cl, self.sat, self.unas, self.active
        self.val[abs(l)] = 1 if l > 0 else -1
        self.trail.append(l)
        for ci in self.occ[l + n]:
            sat[ci] += 1
            if sat[ci] == 1:
                self.unsat -= 1
                for x in cl[ci]:
                    active[x + n] -= 1
        ok = True
        for ci in self.occ[-l + n]:
            unas[ci] -= 1
            if sat[ci] == 0:
                if unas[ci] == 0:
                    ok = False
                elif unas[ci] == 1:
                    self.units.append(ci)
        return ok

    def undo_to(self, mark: int) -> None:
        n, cl, sat, unas, active = self.n, self.cl, self.sat, self.unas, self.active
        trail = self.trail
        while len(trail) > mark:
            l = trail.pop()
            self.val[abs(l)] = 0
            for ci in self.occ[-l + n]:
                unas[ci] += 1
            for ci in self.occ[l + n]:
                sat[ci] -= 1
                if sat[ci] == 0:
                    self.unsat += 1
                    for x in cl[ci]:
                        active[x + n] += 1
        self.units = []

    def choose(self) -> int:
        n, val, cl, sat, unas = self.n, self.val, self.cl, self.sat, self.unas
        if self.heuristic == "first":
            return min(abs(x) for ci, c in enumerate(cl) if sat[ci] == 0
                       for x in c if val[abs(x)] == 0)
        score = [0.0] * (2 * n + 1)
        for ci, c in enumerate(cl):
            if sat[ci] == 0:
                w = 2.0 ** -unas[ci]
                for x in c:
                    if val[abs(x)] == 0:
                        score[x + n] += w
        best, best_key = 0, None
        for idx in range(2 * n + 1):
            s = score[idx]
            if s > 0.0:
                l = idx - n
                key = (s, -abs(l), l > 0)
                if best_key is None or key > best_key:
                    best, best_key = l, key
        return best

    def search(self) -> bool:
        self.nodes += 1
        if self.max_nodes is not None and self.nodes > self.max_nodes:
            raise NodeLimit
        mark = len(self.trail)
        n, val, sat, unas = self.n, self.val, self.sat, self.unas
        while True:
            while self.units:                             # lan truyền đơn vị
                ci = self.units.pop()
                if sat[ci] > 0:
                    continue
                if unas[ci] == 0:
                    self.undo_to(mark)
                    return False
                lit = next(x for x in self.cl[ci] if val[abs(x)] == 0)
                self.unit_props += 1
                if not self.assign(lit):
                    self.undo_to(mark)
                    return False
            pure = []
            for v in range(1, n + 1):                     # literal thuần nhất
                if val[v] == 0:
                    p, q = self.active[v + n], self.active[-v + n]
                    if p > 0 and q == 0:
                        pure.append(v)
                    elif q > 0 and p == 0:
                        pure.append(-v)
            if not pure:
                break
            for l in pure:
                self.assign(l)
            self.pure_lits += len(pure)
        if self.unsat == 0:
            return True
        lit = self.choose()
        for choice in (lit, -lit):
            self.decisions += 1
            m2 = len(self.trail)
            self.units = []
            if self.assign(choice) and self.search():
                return True
            self.undo_to(m2)
        self.undo_to(mark)
        return False


def solve_fast(cnf: CNF, num_vars: Optional[int] = None, heuristic: str = "jw",
               max_nodes: Optional[int] = None, verify: bool = True) -> Result:
    """Giống `solve` (không hỗ trợ trace và heuristic 'moms')."""
    if heuristic not in FAST_HEURISTICS:
        raise ValueError(f"heuristic phải thuộc {FAST_HEURISTICS}")
    clauses = normalize(cnf)
    n = num_vars_of(clauses) if num_vars is None else max(num_vars, num_vars_of(clauses))
    if any(len(c) == 0 for c in clauses):
        return Result("UNSAT", None, 1)
    s = _Fast(clauses, n, heuristic, max_nodes)

    def res(status: str, model: Optional[Dict[int, bool]] = None) -> Result:
        return Result(status, model, s.nodes, s.decisions, s.unit_props, s.pure_lits, None)

    try:
        ok = s.search()
    except NodeLimit:
        return res("UNKNOWN")
    if not ok:
        return res("UNSAT")
    model = {v: s.val[v] == 1 for v in range(1, n + 1)}
    if verify and not evaluate(normalize(cnf), model):
        raise AssertionError("solve_fast trả về mô hình không thỏa CNF (lỗi cài đặt)")
    return res("SAT", model)
