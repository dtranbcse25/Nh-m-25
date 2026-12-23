# Dùng SAU, khi thành viên 1 và 2 làm xong

Hai tệp này cần `parser.py`, `truth_table.py`, `classifier.py`, `syntax_tree.py` của các bạn (đặt ở thư mục gốc cùng với `logiclab_sat/`).
Chúng **không** nằm trong `tests/` nên `pytest` bình thường không chạy chúng.

- `main_sat.py`: chương trình chạy đủ chuỗi parser → bảng chân lý → CNF → DPLL → phân loại → DNF tối thiểu. Chép ra thư mục gốc rồi chạy `python main_sat.py "p AND q -> r" --trace`.
- `test_integration.py`: chép vào `tests/` rồi chạy `pytest tests/test_integration.py`.
  Lưu ý: nếu `parser.py` của thành viên 1 vẫn còn lỗi `TRUE` → `("const", False)` (dòng ~120) thì 4 test sẽ hỏng, đó là lỗi bên parser, không phải bên bạn.

Quy ước phần của bạn đang giả định (suy ra từ code hiện tại của các bạn; nếu họ đổi thì chỉ cần sửa `logiclab_sat/formula.py`):
AST là tuple `("var",tên)`, `("const",bool)`, `("not",x)`, `(op,trái,phải)` với op ∈ and/or/implies/iff; thứ tự biến = `sorted(tên)`, biến đầu là bit cao nhất;
nhãn phân loại đúng nguyên văn `HANG DUNG (TAUTOLOGY)` / `HANG SAI (CONTRADICTION)` / `THOA DUOC (SATISFIABLE)`.

Việc nên nhắn các bạn khi tiện (chưa gấp): `TRUE` bị parse thành False; file rác `h origin maingit ...` (đầu ra của `less`) nên xóa khỏi kho.
