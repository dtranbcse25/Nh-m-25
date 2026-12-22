# LogicLab – Phần thành viên 3: SAT/DPLL & tối thiểu hóa DNF

Phạm vi: F5; T2, T5, T6; N2, N4.

## Cấu trúc
```
logiclab_sat/cnf.py    CNF, DIMACS, vét cạn đối chứng, sinh 3-SAT ngẫu nhiên (seed cố định)
logiclab_sat/dpll.py   DPLL: lan truyền đơn vị + literal thuần nhất + 3 heuristic (first/jw/moms)
logiclab_sat/formula.py  Cầu nối AST (parser nhóm) ↔ CNF/QM: tseitin, check_sat, classify, minimize_formula
logiclab_sat/dpll_fast.py  DPLL tối ưu (R8): cùng cây tìm kiếm, nhanh ~2-3x, không hỗ trợ trace
logiclab_sat/qm.py     Quine–McCluskey + phủ tối thiểu chính xác (nhánh cận) + vét cạn đối chứng
tests/                 pytest + Hypothesis (bất biến M2, đối chứng vét cạn)
experiments/           n2_minisat.py (N2), n3_phase_transition.py (N3: chuyển pha + PHP), n4_dnf.py (N4), r8_optimization.py (R8)
tich_hop_sau/          chương trình/test tích hợp với parser của TV1, TV2 – dùng sau khi họ xong
lean/DpllLemmas.lean   Lean 4: hình thức hóa 3 bổ đề đúng đắn của DPLL (M6)
docs/PROOFS.md         bản nháp chứng minh, độ phức tạp, cận dưới
docs/R8_toi_uu_hieu_nang.md  profiler + số liệu trước/sau (R8)
.github/workflows/ci.yml     CI: mypy, pytest + độ phủ, biên dịch Lean
```

## Cài đặt & chạy
```bash
pip install -r requirements.txt
pytest --cov=logiclab_sat --cov-branch      # kiểm thử + độ phủ nhánh
mypy logiclab_sat                            # kiểm tra kiểu
mutmut run --max-children 4                  # kiểm thử đột biến (cấu hình trong setup.cfg), rồi: mutmut results
python experiments/r8_optimization.py --n 50 75 100   # số liệu trước/sau tối ưu
lean lean/DpllLemmas.lean                    # kiểm tra Lean 4.22.0 (không in lỗi = đạt)
python experiments/n2_minisat.py --n 50 75 100 --ratios 3.0 4.26 5.0 --instances 20
python experiments/n4_dnf.py --mode sample --samples 3000
```

## Hợp đồng giao diện với module khác
```python
from logiclab_sat import solve, minimize
r = solve(cnf, num_vars=n, record_trace=True)   # cnf = [[1,-2],[3]]  (DIMACS: biến 1..n, âm = phủ định)
r.status      # "SAT" | "UNSAT" | "UNKNOWN"
r.model       # {1: True, 2: False, ...} nếu SAT
r.nodes, r.decisions, r.unit_props, r.pure_lits
r.trace       # cây {"decision","units","pures","result","children"} (JSON-able) để vẽ
d = minimize(minterms, n, dontcares=())         # d.terms, d.certified_optimal, str(d)
```

## Tình trạng so với yêu cầu
- M6 Lean: 3 bổ đề hoàn chỉnh (đã biên dịch với Lean 4.22.0, không còn phần dở dang).
- R3: độ phủ nhánh ≈ 96%; mutation testing trên `dpll.py`: 331/338 đột biến bị phát hiện (≈ 97,9%); 7 đột biến còn lại là tương đương
  (ví dụ `l > 0` ↔ `l >= 0` với literal khác 0) hoặc thực tế không phân biệt được (hệ số 1024 ↔ 1025).
- R8: xem docs/R8_toi_uu_hieu_nang.md.

## Việc còn lại (tự làm)
- Chạy lại mọi số liệu trên máy của nhóm và ghi cấu hình CPU/RAM vào báo cáo; chạy N2/N4 theo đúng cấu hình đề bài.
- Đưa Lean và CI vào kho chung của nhóm (phối hợp thành viên 4); mỗi thay đổi qua Pull Request có người duyệt.
- Viết lại chứng minh/giải thích bằng lời của bạn và tự trả lời được: vì sao Bổ đề 1–3 đúng, vì sao DPLL dừng, vì sao bản tối ưu
  có cùng cây tìm kiếm.
- Tùy chọn: hình thức hóa chính hàm DPLL trong Lean (khuyến khích ở M6); kiểm thử đột biến cho `qm.py`.
- Khai báo AI đã hỗ trợ viết khung code, kiểm thử, tài liệu và bổ đề Lean này theo quy định của nhóm/giảng viên.
