"""Thuật toán DPLL với lan truyền đơn vị và luật literal thuần nhất.

Ký hiệu: F|l = bỏ mọi mệnh đề chứa l, xóa -l khỏi các mệnh đề còn lại.
Ba phép biến đổi (chứng minh ở docs/PROOFS.md):
  (U) F chứa mệnh đề đơn vị {l}  =>  F thỏa được  <=>  F|l thỏa được.
  (P) l thuần nhất (-l không xuất hiện) => F thỏa được <=> F|l thỏa được.
  (B) F thỏa được <=> F|x thỏa được hoặc F|-x thỏa được (rẽ nhánh).
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .cnf import CNF, Clause, evaluate, normalize, num_vars_of

HEURISTICS = ("first", "jw", "moms")


class NodeLimit(Exception):
    """Vượt giới hạn số nút (dùng trong thực nghiệm)."""


@dataclass
class Result:
    status: str                       # "SAT" | "UNSAT" | "UNKNOWN"
    model: Optional[Dict[int, bool]] = None
    nodes: int = 0                    # số nút của cây tìm kiếm
    decisions: int = 0                # số lần rẽ nhánh
    unit_props: int = 0               # số lần lan truyền đơn vị
    pure_lits: int = 0                # số lần dùng luật thuần nhất
    trace: Optional[dict] = None      # cây tìm kiếm (JSON-able) nếu record_trace

    @property
    def sat(self) -> bool:
        return self.status == "SAT"


def assign_literal(clauses: List[Clause], lit: int) -> Optional[List[Clause]]:
    """Tính F|lit. Trả None nếu xuất hiện mệnh đề rỗng (mâu thuẫn)."""
    out: List[Clause] = []
    neg = -lit
    for c in clauses:
        if lit in c:
            continue
        if neg in c:
            c2 = [x for x in c if x != neg]
            if not c2:
                return None
            out.append(c2)
        else:
            out.append(c)
    return out


def find_pure_literals(clauses: List[Clause]) -> List[int]:
    lits = set()
    for c in clauses:
        lits.update(c)
    return sorted((l for l in lits if -l not in lits), key=abs)


def choose_literal(clauses: List[Clause], heuristic: str) -> int:
    """Chọn literal rẽ nhánh. Tie-break xác định => kết quả tái lập được."""
    if heuristic == "first":
        return min(abs(l) for c in clauses for l in c)
    if heuristic == "jw":  # Jeroslow–Wang: điểm(l) = sum 2^-|c| trên mệnh đề chứa l
        score: Dict[int, float] = defaultdict(float)
        for c in clauses:
            w = 2.0 ** -len(c)
            for l in c:
                score[l] += w
        return max(score, key=lambda l: (score[l], -abs(l), l > 0))
    # "moms": đếm literal trong các mệnh đề ngắn nhất
    k = min(len(c) for c in clauses)
    cnt: Dict[int, int] = defaultdict(int)
    for c in clauses:
        if len(c) == k:
            for l in c:
                cnt[l] += 1
    vars_ = {abs(l) for l in cnt}
    def vscore(v: int) -> Tuple[int, int]:
        fp, fn = cnt.get(v, 0), cnt.get(-v, 0)
        return ((fp + fn) * 1024 + fp * fn, -v)
    v = max(vars_, key=vscore)
    return v if cnt.get(v, 0) >= cnt.get(-v, 0) else -v


class _Search:
    def __init__(self, heuristic: str, max_nodes: Optional[int]):
        self.heuristic = heuristic
        self.max_nodes = max_nodes
        self.nodes = self.decisions = self.unit_props = self.pure_lits = 0

    @staticmethod
    def _close(node: Optional[dict], units, pures, result: str) -> None:
        if node is not None:
            node["units"], node["pures"], node["result"] = list(units), list(pures), result

    def search(self, clauses: List[Clause], assign: Dict[int, bool],
               node: Optional[dict]) -> Tuple[bool, Dict[int, bool]]:
        self.nodes += 1
        if self.max_nodes is not None and self.nodes > self.max_nodes:
            raise NodeLimit
        units: List[int] = []
        pures: List[int] = []
        while True:
            unit = next((c[0] for c in clauses if len(c) == 1), None)
            if unit is not None:                       # lan truyền đơn vị (U)
                assign[abs(unit)] = unit > 0
                units.append(unit)
                self.unit_props += 1
                clauses = assign_literal(clauses, unit)  # type: ignore[assignment]
                if clauses is None:
                    self._close(node, units, pures, "CONFLICT")
                    return False, assign
                continue
            pure = find_pure_literals(clauses)         # literal thuần nhất (P)
            if not pure:
                break
            for l in pure:
                assign[abs(l)] = l > 0
                clauses = assign_literal(clauses, l)     # type: ignore[assignment]
            pures.extend(pure)
            self.pure_lits += len(pure)
        if not clauses:
            self._close(node, units, pures, "SAT")
            return True, assign
        lit = choose_literal(clauses, self.heuristic)
        for choice in (lit, -lit):                      # rẽ nhánh (B)
            self.decisions += 1
            child = None
            if node is not None:
                child = {"decision": choice, "children": []}
                node["children"].append(child)
            new_assign = dict(assign)
            new_assign[abs(choice)] = choice > 0
            new_clauses = assign_literal(clauses, choice)
            # Bất biến: hết mệnh đề đơn vị nên gán 1 literal không thể tạo mệnh đề rỗng.
            assert new_clauses is not None
            ok, a = self.search(new_clauses, new_assign, child)
            if ok:
                self._close(node, units, pures, "SAT")
                return True, a
        self._close(node, units, pures, "UNSAT")
        return False, assign


def solve(cnf: CNF, num_vars: Optional[int] = None, heuristic: str = "jw",
          record_trace: bool = False, max_nodes: Optional[int] = None,
          verify: bool = True) -> Result:
    """Giải SAT cho CNF. Mô hình trả về luôn được kiểm tra lại (verify=True)."""
    if heuristic not in HEURISTICS:
        raise ValueError(f"heuristic phải thuộc {HEURISTICS}")
    clauses = normalize(cnf)
    n = num_vars_of(clauses) if num_vars is None else num_vars
    s = _Search(heuristic, max_nodes)
    root: Optional[dict] = {"decision": None, "children": []} if record_trace else None

    def stats(status: str, model=None) -> Result:
        return Result(status, model, s.nodes, s.decisions, s.unit_props,
                      s.pure_lits, root)

    if any(len(c) == 0 for c in clauses):
        s.nodes = 1
        _Search._close(root, [], [], "CONFLICT")
        return stats("UNSAT")
    try:
        ok, assign = s.search(clauses, {}, root)
    except NodeLimit:
        return stats("UNKNOWN")
    if not ok:
        return stats("UNSAT")
    model = {v: assign.get(v, False) for v in range(1, n + 1)}
    if verify and not evaluate(normalize(cnf), model):
        raise AssertionError("DPLL trả về mô hình không thỏa CNF (lỗi cài đặt)")
    return stats("SAT", model)
