"""Cầu nối giữa cây cú pháp (AST) của parser nhóm và lõi SAT/QM của thành viên 3.

AST (do parser.py của thành viên 1 sinh ra; module này chỉ dựa vào hình dạng tuple, không import parser):
    ("var", "p")  ("const", True|False)  ("not", x)  (op, trái, phải) với op ∈ {and, or, implies, iff}
Quy ước thống nhất với truth_table.py:
  * danh sách biến = sorted(tên biến); biến đứng đầu là bit CAO NHẤT khi đánh số minterm
    (khớp product([False, True]) của generate_truth_table và quy ước x1 = MSB của qm.py).
Ánh xạ sang lõi SAT: tên biến (đã sắp xếp) -> số 1..n; biến phụ của Tseitin đánh số tiếp theo.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple

from .cnf import CNF, Clause, normalize, to_dimacs
from .dpll import Result, solve
from .dpll_fast import solve_fast
from .qm import DNFResult, minimize

Node = Tuple[Any, ...]
BINARY = ("and", "or", "implies", "iff")

TAUTOLOGY = "HANG DUNG (TAUTOLOGY)"          # đúng nguyên văn classifier.py
CONTRADICTION = "HANG SAI (CONTRADICTION)"
SATISFIABLE = "THOA DUOC (SATISFIABLE)"


class CNFTooLarge(Exception):
    """Phép phân phối (CNF tương đương) vượt giới hạn số mệnh đề."""


# ------------------------------------------------------------------ AST cơ bản
def validate(node: Node) -> None:
    """Kiểm tra hình dạng AST; ném ValueError nếu sai."""
    if not isinstance(node, tuple) or not node:
        raise ValueError(f"nút AST không hợp lệ: {node!r}")
    tag = node[0]
    if tag == "var":
        if len(node) != 2 or not isinstance(node[1], str) or not node[1]:
            raise ValueError(f"nút var không hợp lệ: {node!r}")
    elif tag == "const":
        if len(node) != 2 or not isinstance(node[1], bool):
            raise ValueError(f"nút const không hợp lệ: {node!r}")
    elif tag == "not":
        if len(node) != 2:
            raise ValueError(f"nút not không hợp lệ: {node!r}")
        validate(node[1])
    elif tag in BINARY:
        if len(node) != 3:
            raise ValueError(f"nút {tag} không hợp lệ: {node!r}")
        validate(node[1])
        validate(node[2])
    else:
        raise ValueError(f"phép toán không hợp lệ: {tag!r}")


def variables(node: Node) -> List[str]:
    """Biến theo thứ tự sorted (cùng thứ tự với truth_table.generate_truth_table)."""
    if node[0] == "var":
        return [node[1]]
    if node[0] == "const":
        return []
    if node[0] == "not":
        return variables(node[1])
    return sorted(set(variables(node[1])) | set(variables(node[2])))


def evaluate(node: Node, values: Dict[str, bool]) -> bool:
    """Giá trị của AST (cùng ngữ nghĩa với truth_table.evaluate)."""
    tag = node[0]
    if tag == "var":
        return values[node[1]]
    if tag == "const":
        return node[1]
    if tag == "not":
        return not evaluate(node[1], values)
    a, b = evaluate(node[1], values), evaluate(node[2], values)
    if tag == "and":
        return a and b
    if tag == "or":
        return a or b
    if tag == "implies":
        return (not a) or b
    if tag == "iff":
        return a == b
    raise ValueError(f"phép toán không hợp lệ: {tag!r}")


def truth_minterms(node: Node, names: Optional[Sequence[str]] = None) -> List[int]:
    """Chỉ số các hàng của bảng chân lý có kết quả True (biến đầu = bit cao nhất)."""
    names = list(variables(node)) if names is None else list(names)
    n = len(names)
    out = []
    for idx, combo in enumerate(product([False, True], repeat=n)):
        if evaluate(node, dict(zip(names, combo))):
            out.append(idx)
    return out


# ------------------------------------------------------------------ AST -> CNF (Tseitin)
@dataclass
class Encoding:
    cnf: CNF
    var_map: Dict[str, int]       # tên biến gốc -> số 1..n
    num_vars: int                 # tổng số biến, kể cả biến phụ
    num_primary: int              # số biến gốc
    method: str

    def dimacs(self) -> str:
        return to_dimacs(self.cnf, self.num_vars)


def tseitin(node: Node) -> Encoding:
    """CNF tương đương về tính thỏa được, kích thước tuyến tính theo cỡ công thức.

    Mỗi phép and/or/iff được gán một biến phụ g với g <-> (...). `not` dùng literal đối; `implies a b` = `or (¬a) b`.
    Bất biến (được kiểm thử): với mọi phép gán biến gốc σ, công thức đúng dưới σ  <=>  CNF ∧ σ thỏa được.
    """
    validate(node)
    names = variables(node)
    var_map = {name: i + 1 for i, name in enumerate(names)}
    state = {"next": len(names) + 1}
    clauses: CNF = []
    memo: Dict[Node, int] = {}
    const_true: List[int] = []

    def fresh() -> int:
        v = state["next"]
        state["next"] += 1
        return v

    def lit(n: Node) -> int:
        tag = n[0]
        if tag == "var":
            return var_map[n[1]]
        if tag == "not":
            return -lit(n[1])
        if tag == "const":
            if not const_true:
                t = fresh()
                const_true.append(t)
                clauses.append([t])
            return const_true[0] if n[1] else -const_true[0]
        if n in memo:
            return memo[n]
        if tag == "implies":
            a, b = -lit(n[1]), lit(n[2])        # a -> b  ≡  ¬a ∨ b
            tag = "or"
        else:
            a, b = lit(n[1]), lit(n[2])
        g = fresh()
        if tag == "and":
            clauses.extend([[-g, a], [-g, b], [g, -a, -b]])
        elif tag == "or":
            clauses.extend([[-g, a, b], [g, -a], [g, -b]])
        else:  # iff
            clauses.extend([[-g, -a, b], [-g, a, -b], [g, a, b], [g, -a, -b]])
        memo[n] = g
        return g

    root = lit(node)
    clauses.append([root])
    return Encoding(clauses, var_map, state["next"] - 1, len(names), "tseitin")


# ------------------------------------------------------------------ AST -> CNF tương đương (phân phối)
def naive_cnf(node: Node, max_clauses: int = 20000) -> Encoding:
    """CNF *tương đương* (cùng tập mô hình trên biến gốc, không biến phụ) bằng NNF + phân phối.

    Có thể bùng nổ theo hàm mũ (xem tests/benchmark); vượt `max_clauses` thì ném CNFTooLarge.
    """
    validate(node)
    names = variables(node)
    var_map = {name: i + 1 for i, name in enumerate(names)}

    # NNF: ('t',) | ('f',) | ('l', literal) | ('and', a, b) | ('or', a, b)
    def nnf(n: Node, pos: bool) -> tuple:
        tag = n[0]
        if tag == "var":
            return ("l", var_map[n[1]] if pos else -var_map[n[1]])
        if tag == "const":
            return ("t",) if n[1] == pos else ("f",)
        if tag == "not":
            return nnf(n[1], not pos)
        a, b = n[1], n[2]
        if tag == "and":
            return ("and", nnf(a, True), nnf(b, True)) if pos else ("or", nnf(a, False), nnf(b, False))
        if tag == "or":
            return ("or", nnf(a, True), nnf(b, True)) if pos else ("and", nnf(a, False), nnf(b, False))
        if tag == "implies":
            return ("or", nnf(a, False), nnf(b, True)) if pos else ("and", nnf(a, True), nnf(b, False))
        if pos:   # iff
            return ("and", ("or", nnf(a, False), nnf(b, True)), ("or", nnf(a, True), nnf(b, False)))
        return ("and", ("or", nnf(a, True), nnf(b, True)), ("or", nnf(a, False), nnf(b, False)))

    def to_sets(t: tuple) -> Set[FrozenSet[int]]:
        k = t[0]
        if k == "t":
            return set()
        if k == "f":
            return {frozenset()}
        if k == "l":
            return {frozenset([t[1]])}
        left, right = to_sets(t[1]), to_sets(t[2])
        if k == "and":
            out = left | right
        else:
            out = set()
            for c1 in left:
                for c2 in right:
                    c = c1 | c2
                    if not any(-l in c for l in c):      # bỏ mệnh đề hằng đúng
                        out.add(c)
                    if len(out) > max_clauses:
                        raise CNFTooLarge(f"vượt {max_clauses} mệnh đề")
        if len(out) > max_clauses:
            raise CNFTooLarge(f"vượt {max_clauses} mệnh đề")
        return out

    sets = to_sets(nnf(node, True))
    cnf = normalize([sorted(c, key=lambda l: (abs(l), l)) for c in sets])
    cnf.sort(key=lambda c: (len(c), c))
    return Encoding(cnf, var_map, len(names), len(names), "naive")


# ------------------------------------------------------------------ giải SAT trên AST
@dataclass
class SatAnswer:
    status: str                              # "SAT" | "UNSAT" | "UNKNOWN"
    model: Optional[Dict[str, bool]]         # theo TÊN biến gốc (parser dùng chữ thường)
    result: Result                           # thống kê DPLL: nodes, decisions, unit_props, pure_lits, trace
    encoding: Encoding

    @property
    def sat(self) -> bool:
        return self.status == "SAT"


def check_sat(node: Node, method: str = "tseitin", heuristic: str = "jw", fast: bool = True,
              max_nodes: Optional[int] = None, record_trace: bool = False) -> SatAnswer:
    """Công thức có thỏa được không? Mô hình luôn được kiểm tra lại bằng `evaluate` của AST.

    `record_trace=True` dùng bản gốc (hỗ trợ trace); ngược lại dùng `solve_fast` nếu `fast` (cùng cây tìm kiếm).
    """
    if method not in ("tseitin", "naive"):
        raise ValueError("method phải là 'tseitin' hoặc 'naive'")
    enc = tseitin(node) if method == "tseitin" else naive_cnf(node)
    use_fast = fast and not record_trace and heuristic in ("first", "jw")
    if use_fast:
        res = solve_fast(enc.cnf, enc.num_vars, heuristic=heuristic, max_nodes=max_nodes)
    else:
        res = solve(enc.cnf, enc.num_vars, heuristic=heuristic, max_nodes=max_nodes,
                    record_trace=record_trace)
    model = None
    if res.status == "SAT":
        assert res.model is not None
        model = {name: res.model[i] for name, i in enc.var_map.items()}
        if not evaluate(node, model):
            raise AssertionError("mô hình SAT không thỏa công thức gốc (lỗi mã hóa)")
    return SatAnswer(res.status, model, res, enc)


def classify(node: Node, **kw: Any) -> str:
    """Phân loại công thức bằng DPLL; nhãn trùng nguyên văn classifier.classify_formula (drop-in)."""
    if not check_sat(node, **kw).sat:
        return CONTRADICTION
    if not check_sat(("not", node), **kw).sat:
        return TAUTOLOGY
    return SATISFIABLE


def are_equivalent(a: Node, b: Node, **kw: Any) -> bool:
    """a ≡ b  <=>  ¬(a ↔ b) không thỏa được. Chạy được cả khi số biến lớn (không cần bảng chân lý)."""
    return not check_sat(("not", ("iff", a, b)), **kw).sat


# ------------------------------------------------------------------ tối thiểu hóa DNF từ AST
def term_to_expr(imp: Tuple[int, int], n: int, names: Sequence[str], style: str = "unicode") -> str:
    neg, conj = ("¬", " ∧ ") if style == "unicode" else ("~", " & ")
    parts = []
    for i in range(n):
        bit = 1 << (n - 1 - i)
        if imp[1] & bit:
            continue
        parts.append(names[i] if imp[0] & bit else neg + names[i])
    return conj.join(parts) if parts else "TRUE"


def dnf_expression(terms: Sequence[Tuple[int, int]], names: Sequence[str], style: str = "unicode") -> str:
    """Chuỗi DNF mà parser.py của nhóm đọc lại được (∧ ∨ ¬ hoặc & | ~, hằng TRUE/FALSE)."""
    if style not in ("unicode", "ascii"):
        raise ValueError("style phải là 'unicode' hoặc 'ascii'")
    if not terms:
        return "FALSE"
    n = len(names)
    strs = [term_to_expr(t, n, names, style) for t in terms]
    if len(strs) == 1:
        return strs[0]
    disj = " ∨ " if style == "unicode" else " | "
    return disj.join(f"({s})" if len(s) > 1 and (" ∧ " in s or " & " in s) else s for s in strs)


@dataclass
class FormulaDNF:
    names: List[str]
    minterms: List[int]
    result: DNFResult
    expression: str


def minimize_formula(node: Node, max_vars: int = 12, node_limit: int = 200_000,
                     style: str = "unicode") -> FormulaDNF:
    """DNF tối thiểu của công thức (qua bảng chân lý + Quine–McCluskey).

    Bảng chân lý có 2^n hàng nên giới hạn n <= max_vars; vượt thì ném ValueError.
    `result.certified_optimal` cho biết nghiệm đã chứng nhận tối ưu hay chỉ là nghiệm tốt nhất tìm được.
    """
    validate(node)
    names = variables(node)
    if len(names) > max_vars:
        raise ValueError(f"{len(names)} biến > max_vars={max_vars}: bảng chân lý quá lớn")
    mins = truth_minterms(node, names)
    res = minimize(mins, len(names), node_limit=node_limit)
    return FormulaDNF(names, mins, res, dnf_expression(res.terms, names, style))


def dnf_to_ast(terms: Sequence[Tuple[int, int]], names: Sequence[str]) -> Node:
    """Chuyển DNF (danh sách implicant) về AST cùng dạng với parser, để kiểm tra tương đương bằng SAT."""
    n = len(names)
    disjuncts: List[Node] = []
    for value, mask in terms:
        lits: List[Node] = []
        for i in range(n):
            bit = 1 << (n - 1 - i)
            if mask & bit:
                continue
            v: Node = ("var", names[i])
            lits.append(v if value & bit else ("not", v))
        t: Node = ("const", True) if not lits else lits[0]
        for extra in lits[1:]:
            t = ("and", t, extra)
        disjuncts.append(t)
    if not disjuncts:
        return ("const", False)
    out = disjuncts[0]
    for d in disjuncts[1:]:
        out = ("or", out, d)
    return out
