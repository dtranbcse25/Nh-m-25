"""Biểu diễn CNF và tiện ích.

Quy ước (hợp đồng giữa các module):
  * Biến là số nguyên dương 1..n; literal dương = +v, literal âm = -v.
  * Mệnh đề là list[int]; CNF là list[mệnh đề]. CNF rỗng = hằng đúng,
    mệnh đề rỗng = hằng sai. Trùng khớp định dạng DIMACS.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional, Tuple

Clause = List[int]
CNF = List[Clause]


def normalize(cnf: CNF) -> CNF:
    """Bỏ literal trùng trong mệnh đề và bỏ mệnh đề hằng đúng (chứa l và -l)."""
    out: CNF = []
    for clause in cnf:
        s = set(clause)
        if any(-l in s for l in s):
            continue
        out.append(sorted(s, key=lambda l: (abs(l), l)))
    return out


def num_vars_of(cnf: CNF) -> int:
    return max((abs(l) for c in cnf for l in c), default=0)


def evaluate(cnf: CNF, model: Dict[int, bool]) -> bool:
    """Giá trị của CNF dưới phép gán đầy đủ `model`."""
    return all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)


def brute_force_sat(cnf: CNF, n: Optional[int] = None) -> Optional[Dict[int, bool]]:
    """Vét cạn 2^n phép gán – lời giải đối chứng cho dữ liệu nhỏ (n <= ~20)."""
    n = num_vars_of(cnf) if n is None else n
    for bits in range(1 << n):
        model = {v: bool((bits >> (v - 1)) & 1) for v in range(1, n + 1)}
        if evaluate(cnf, model):
            return model
    return None


def random_3sat(n: int, m: int, seed: int, k: int = 3) -> CNF:
    """Sinh k-SAT ngẫu nhiên: m mệnh đề, mỗi mệnh đề k biến phân biệt. Seed cố định."""
    if n < k:
        raise ValueError("cần n >= k")
    rng = random.Random(seed)
    cnf: CNF = []
    for _ in range(m):
        vs = rng.sample(range(1, n + 1), k)
        cnf.append([v if rng.random() < 0.5 else -v for v in vs])
    return cnf


def parse_dimacs(text: str) -> Tuple[CNF, int]:
    cnf: CNF = []
    n = 0
    cur: Clause = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("c"):
            continue
        if line.startswith("p"):
            parts = line.split()
            if len(parts) != 4 or parts[1] != "cnf":
                raise ValueError(f"dòng 'p' không hợp lệ: {line!r}")
            n = int(parts[2])
            continue
        for tok in line.split():
            x = int(tok)
            if x == 0:
                cnf.append(cur)
                cur = []
            else:
                cur.append(x)
    if cur:
        raise ValueError("mệnh đề cuối chưa kết thúc bằng 0")
    return cnf, max(n, num_vars_of(cnf))


def to_dimacs(cnf: CNF, n: Optional[int] = None) -> str:
    n = num_vars_of(cnf) if n is None else n
    lines = [f"p cnf {n} {len(cnf)}"]
    lines += [" ".join(map(str, c)) + " 0" for c in cnf]
    return "\n".join(lines) + "\n"


def php_cnf(holes: int, pigeons: Optional[int] = None) -> Tuple[CNF, int]:
    """Bài toán chuồng bồ câu PHP: `pigeons` (mặc định holes+1) bồ câu vào `holes` lồng.

    Biến x(i,j) = "bồ câu i ở lồng j" được đánh số i*holes + j + 1. Luôn không thỏa được khi pigeons > holes.
    Trả về (CNF, số biến).
    """
    if holes < 1:
        raise ValueError("cần holes >= 1")
    p = holes + 1 if pigeons is None else pigeons

    def x(i: int, j: int) -> int:
        return i * holes + j + 1

    cnf: CNF = [[x(i, j) for j in range(holes)] for i in range(p)]      # mỗi bồ câu có lồng
    for j in range(holes):                                              # mỗi lồng ≤ 1 bồ câu
        for i in range(p):
            for k in range(i + 1, p):
                cnf.append([-x(i, j), -x(k, j)])
    return cnf, p * holes
