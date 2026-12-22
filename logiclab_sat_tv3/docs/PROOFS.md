# Bản nháp chứng minh – DPLL và tối thiểu hóa (M1, M2, M3, M7)

> Bản nháp để bạn tự đọc, hiểu và viết lại bằng lời của mình. Kiểm tra lại các trích dẫn trước khi đưa vào báo cáo.

## 1. Phát biểu hình thức (M1)
- Biến Boole x₁…xₙ. Literal là x hoặc ¬x. Mệnh đề C là tập hữu hạn literal (rỗng = hằng sai). CNF F là tập hữu hạn mệnh đề (rỗng = hằng đúng).
- Phép gán đầy đủ σ: {1..n} → {0,1}. σ **thỏa** F nếu mỗi mệnh đề có ít nhất một literal đúng dưới σ.
- **SAT**: Vào F; ra "SAT" cùng σ thỏa F, hoặc "UNSAT" nếu không tồn tại σ như vậy.
- Với literal l: **F|l** = {C \ {¬l} : C ∈ F, l ∉ C}.
- Tối thiểu hóa DNF: Vào hàm f: {0,1}ⁿ → {0,1} (tập minterm, có thể kèm don't-care). Ra DNF D = t₁ ∨ … ∨ t_k (mỗi tᵢ là tích literal) tương đương f, cực tiểu theo (k, tổng số literal) theo thứ tự từ điển.

## 2. Các bổ đề (M2)
**Bổ đề 0.** σ thỏa F|l ⇒ σ' thỏa F, với σ' = σ nhưng đặt l đúng. Ngược lại σ thỏa F và σ(l)=1 ⇒ σ thỏa F|l.
*Chứng minh.* (⇐) Mệnh đề chứa l: đúng dưới σ'. Mệnh đề C\{¬l} còn lại: có literal đúng dưới σ; literal đó khác ¬l, và biến của l không xuất hiện trong F|l nên σ' giữ nguyên giá trị nó. (⇒) Mệnh đề không chứa l bị xóa ¬l: ¬l sai nên literal đúng của σ phải nằm trong phần còn lại. ∎

**Bổ đề 1 (lan truyền đơn vị).** Nếu {l} ∈ F thì F thỏa được ⇔ F|l thỏa được.
*Chứng minh.* σ thỏa F ⇒ σ(l)=1 do mệnh đề {l}; áp dụng Bổ đề 0 (⇒). Ngược lại dùng Bổ đề 0 (⇐). ∎

**Bổ đề 2 (literal thuần nhất).** Nếu ¬l không xuất hiện trong F thì F thỏa được ⇔ F|l thỏa được.
*Chứng minh.* (⇐) Bổ đề 0. (⇒) Giả sử σ thỏa F. Đặt σ' = σ trừ biến của l, gán l đúng. Chỉ có literal ¬l mới sai thêm, mà ¬l không xuất hiện ⇒ σ' vẫn thỏa F, rồi áp dụng Bổ đề 0 (⇒). ∎

**Bổ đề 3 (rẽ nhánh).** F thỏa được ⇔ F|x thỏa được hoặc F|¬x thỏa được.
*Chứng minh.* Mọi σ có σ(x)=1 hoặc σ(x)=0; áp dụng Bổ đề 0 cho literal x hoặc ¬x. ∎

**Định lý (đúng đắn + dừng của DPLL).** `solve(F)` trả "SAT" kèm mô hình thỏa F nếu F thỏa được, và "UNSAT" nếu không.
*Chứng minh.* Quy nạp mạnh theo số biến xuất hiện v(F). Mỗi lần gán (đơn vị, thuần nhất, rẽ nhánh) làm số biến xuất hiện giảm ít nhất 1 ⇒ **dừng**. Cơ sở: v(F)=0 ⇒ F rỗng (SAT) hoặc chứa mệnh đề rỗng (UNSAT, bị phát hiện ngay). Bước quy nạp: mỗi phép đơn vị/thuần nhất thay F bằng F' tương đương về tính thỏa được (Bổ đề 1, 2) có ít biến hơn; nếu F' xuất hiện mệnh đề rỗng thì F' không thỏa được. Nếu không còn đơn vị/thuần nhất, nhánh x và ¬x được thử, theo Bổ đề 3 kết quả đúng. Mô hình trả về: nhờ Bổ đề 0 (⇐), mỗi bước gán giữ được tính thỏa. Mã còn tự kiểm tra bằng `verify=True`. ∎

## 2b. Mã hóa Tseitin (cầu nối AST → CNF, `logiclab_sat/formula.py`)
Với công thức F có cây cú pháp T, mỗi nút trong and/or/iff (không tính `not`, `implies` quy về `or`) được gán một biến phụ g với
ràng buộc g ↔ (a ∘ b); `not` dùng literal đối; `const` dùng một biến phụ ép đúng bằng mệnh đề đơn vị. Cuối cùng thêm mệnh đề đơn vị {g_gốc}.
Bốn nhóm mệnh đề gate (and: ¬g∨a, ¬g∨b, g∨¬a∨¬b; or: ¬g∨a∨b, g∨¬a, g∨¬b; iff: 4 mệnh đề) chính là CNF của phép tương đương g ↔ (a ∘ b).

**Bổ đề 4.** Với mọi phép gán σ của biến gốc: F đúng dưới σ ⇔ CNF Tseitin ∧ σ thỏa được. Hơn nữa mô hình của CNF hạn chế lên biến gốc luôn làm F đúng.
*Chứng minh.* Quy nạp theo cấu trúc: với mỗi nút n, mọi phép gán thỏa các mệnh đề gate bên dưới n đều gán cho literal của n đúng giá trị của n dưới σ
(vì mỗi gate là phép tương đương và các toán hạng đã đúng theo giả thiết quy nạp; literal đối cho `not`). (⇒) Mở rộng σ bằng giá trị chính các nút: thỏa mọi mệnh đề gate,
và literal gốc = giá trị F = đúng nên thỏa {g_gốc}. (⇐) Một mô hình bất kỳ thỏa gate nên literal gốc = F(σ); mệnh đề {g_gốc} ép F(σ) = đúng. ∎
Kích thước: ≤ 4 mệnh đề mỗi nút trong + 1 mệnh đề gốc (+1 cho hằng) ⇒ tuyến tính theo cỡ công thức. Dùng chung nút con giống nhau (memo) không đổi tính đúng.
Ngược lại, CNF tương đương bằng phân phối (`naive_cnf`) có thể bùng nổ mũ (ví dụ chuỗi ↔); kiểm thử `test_naive_cnf_blows_up_but_tseitin_does_not`.
Bổ đề 4 được kiểm tra bằng Hypothesis trên công thức ngẫu nhiên (`tests/test_formula.py`) và, khi các module của TV1/TV2 xong, với parser thật (`tich_hop_sau/test_integration.py`).

## 3. Độ phức tạp (M3)
- Cây tìm kiếm là cây nhị phân có độ sâu ≤ n ⇒ ≤ 2ⁿ⁺¹−1 nút.
- Cài đặt này: mỗi nút làm tối đa n lần gán, mỗi lần quét L (tổng số literal) ⇒ O(n·L) ⇒ **thời gian xấu nhất O(2ⁿ · n · L)**.
- **Bộ nhớ**: mỗi mức đệ quy giữ một bản sao CNF ⇒ O(n·L) trong trường hợp xấu nhất.
- Hướng tối ưu cho R8: danh sách xuất hiện / watched literals để lan truyền đơn vị còn O(số mệnh đề bị ảnh hưởng) mỗi bước.
- QM: số prime implicant có thể lên tới Θ(3ⁿ/n) (Chandra & Markowsky, 1978 – *kiểm tra lại nguồn*); bước chọn phủ tối thiểu là phủ tập (NP-khó) nên có thể phải nhánh cận theo cấp số mũ ⇒ có cờ `certified_optimal`.

## 4. Cận dưới và độ khó (M7) – chọn ít nhất một để chứng minh/giải thích
1. SAT và 3-SAT là NP-đầy đủ (Cook 1971; Levin 1973; Karp 1972). Hệ quả: không kỳ vọng thuật toán đa thức; DPLL là mũ ở trường hợp xấu nhất.
2. DPLL không học mệnh đề ≈ chứng minh phân giải dạng cây ⇒ bài toán bồ câu (pigeonhole) cần kích thước mũ (Haken 1985 – *kiểm tra lại nguồn*).
3. Tìm DNF tối thiểu là NP-khó (Masek 1979 – *kiểm tra lại nguồn*). Bạn có thể tự chứng minh phần dễ hơn: **bước chọn phủ của QM là Set Cover** (quy dẫn từ bài toán phủ).
4. Bạn nên tự viết một chứng minh đầy đủ (ví dụ 3-SAT ∈ NP và khuôn quy dẫn), không chỉ trích dẫn.

## 5. Hình thức hóa bằng Lean 4 (M6)
Tệp `lean/DpllLemmas.lean` hình thức hóa **cả ba bổ đề** ở mục 2 (phát biểu và chứng minh, không còn phần dở dang):
`unit_propagation_sound`, `pure_literal_sound`, `branching_sound`. Chỉ dùng thư viện lõi của Lean 4, biên dịch với
Lean 4.22.0 (`lean-toolchain`). Biểu diễn: literal là cặp (biến, dấu) thay cho số nguyên ±v của Python để tránh trường hợp biên
"literal 0"; phép ánh xạ v ↦ (v, đúng), -v ↦ (v, sai) là hiển nhiên.
Lưu ý khi bảo vệ: đây là chứng minh **định lý toán học** (tính bảo toàn thỏa được), chưa phải chứng minh hàm `solve` bằng Python.
Mở rộng nếu còn thời gian: viết hàm DPLL bằng Lean và chứng minh tính đúng của chính hàm đó (M6 khuyến khích).
