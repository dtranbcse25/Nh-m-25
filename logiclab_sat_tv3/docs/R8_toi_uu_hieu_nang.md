# R8 – Một vòng tối ưu có số liệu trước/sau

## 1. Điểm nóng (profiler)
`python experiments/r8_optimization.py --profile` (5 mẫu 3-SAT, n = 75, m = 320, bản gốc `dpll.solve`):

| Hàm | Thời gian tích lũy | Ghi chú |
|---|---|---|
| `assign_literal` | 0,373 s / 0,594 s (**≈ 63%**) | mỗi phép gán sao chép toàn bộ CNF |
| `list.append` (trong `assign_literal`) | 0,127 s | 1,67 triệu lần gọi |

## 2. Tối ưu (`logiclab_sat/dpll_fast.py`)
Danh sách xuất hiện + bộ đếm mỗi mệnh đề + đếm literal "còn hoạt động" (phát hiện literal thuần nhất không cần quét CNF) + hoàn tác theo vết khi quay lui.
Bộ nhớ O(n·L) → O(L + n). **Không đổi thuật toán**: kiểm thử khẳng định cùng trạng thái và cùng số nút/quyết định với bản gốc
(Hypothesis + 480 ca ngẫu nhiên); chỉ số lần lan truyền đơn vị có thể lệch khi gặp mâu thuẫn do thứ tự lấy mệnh đề đơn vị.

## 3. Số liệu trước/sau
Dữ liệu: 3-SAT ngẫu nhiên, m/n = 4,26, 20 mẫu mỗi cỡ, mỗi mẫu đo 5 lần lấy trung vị, seed 2026,
heuristic Jeroslow–Wang. Máy: Linux x86_64, Python 3.12.3 (**hãy chạy lại trên máy của nhóm và ghi cấu hình CPU/RAM**).

| n | m | Trước: trung vị [IQR] (s) | Sau: trung vị [IQR] (s) | Tăng tốc (trung vị) | Cây tìm kiếm giống nhau |
|---|---|---|---|---|---|
| 50 | 213 | 0,0064 [0,0076] | 0,0031 [0,0031] | 2,1× | có |
| 75 | 320 | 0,0546 [0,0515] | 0,0199 [0,0176] | 2,6× | có |
| 100 | 426 | 0,2006 [0,3677] | 0,0533 [0,1140] | 3,0× | có |

Profiler sau tối ưu (cùng 5 mẫu, n = 75): tổng 0,169 s so với 0,594 s.

## 4. Giới hạn và bước tiếp theo
- Điểm nóng mới là `choose` (≈ 53% sau tối ưu): quét mọi mệnh đề ở mỗi nút để tính điểm Jeroslow–Wang. Có thể tính tăng dần.
- Vẫn chậm hơn MiniSat nhiều lần (MiniSat dùng học mệnh đề, watched literals, khởi động lại...). Đây là điều cần nói rõ trong báo cáo (M5):
  đối sánh là với DPLL thuần, không phải với bộ giải CDCL.
- Nếu đề yêu cầu ngưỡng quy mô lớn hơn, thử Cython/Numba cho phần nóng hoặc đổi heuristic.
- Kết luận chỉ áp dụng cho dữ liệu ngẫu nhiên đã thử trên một cấu hình máy (loại (b) theo M5).
