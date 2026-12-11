# Quiz ratio profiles — tỷ lệ dạng câu hỏi theo profile

> Một chỗ duy nhất ghi tỷ lệ quiz. `course-design` (curriculum, template Excel/Word, PATTERN 1) trỏ về đây.
> Bốn bộ số dưới đây KHÔNG mâu thuẫn mà là bốn profile cho bốn tình huống; giữ đủ, chọn theo cột «Áp khi».
> Viết tắt: SC single choice · MC multiple choice · TF true/false · Ord ordering · Match matching · Fill fill-in-the-blank.

## 1. Bảng profile (đơn vị %)

| Profile | SC | MC | TF | Ord | Match | Fill | Nguồn gốc | Áp khi |
|---|---:|---:|---:|---:|---:|---:|---|---|
| **A. Architecture — đa dạng** | 30 | 30 | 20 | 5 | 10 | 5 | chuẩn curriculum (Excel `QUIZ_STATS`, Word 6.3) | Quiz theo chuẩn curriculum đầy đủ; mặc định khi người dùng không nói gì thêm |
| **B. Architecture — SC + TF** | 80 | — | 20 | — | — | — | chuẩn curriculum, trường hợp 2 | Người dùng yêu cầu quiz chỉ gồm Single Choice và True/False (LMS đơn giản, kiểm tra nhanh) |
| **C. Tech course** | 25 | 35 | 15 | 10 | 10 | 5 | PATTERN 1 «Tech / Data Skills» | Khóa kỹ thuật/dữ liệu: MC cao vì nhiều lựa chọn đúng, Ordering cao vì có quy trình/các bước |
| **D. Khoảng mặc định của exam-design** | 30–35 | 30–35 | 20–30 | 5–15 | 5–15 | 5–15 | `exam-design/SKILL.md` bước 2 | Ra đề tự do, điều chỉnh theo mục tiêu; là khoảng, không phải số cố định |

Tổng mỗi hàng A, B, C đều = 100%. Hàng D là dải cho phép: chọn một điểm trong từng dải sao cho tổng = 100%.

## 2. Chọn profile

1. Người dùng nói "theo chuẩn curriculum / chuẩn project" → A (hoặc B nếu chỉ SC + TF).
2. Quiz của khóa kỹ thuật/dữ liệu có lab → C.
3. Đề thi/quiz độc lập, không gắn curriculum → D, điều chỉnh theo mục tiêu (ví dụ nhiều Ordering khi kiểm tra quy trình, nhiều Fill khi kiểm tra thuật ngữ).
4. Người dùng đưa tỷ lệ riêng → dùng tỷ lệ đó, bỏ qua bảng, ghi vào brief là tỷ lệ chỉ định.
5. Luôn **nêu tên profile đang dùng** trong kết quả (ví dụ «Profile C — Tech course»). Không trộn số giữa các profile.

## 3. Tính số câu khi có số lượng cụ thể

Nhân tỷ lệ với tổng số câu, làm tròn, rồi chỉnh để tổng đúng bằng số yêu cầu — dồn phần dư vào SC (hoặc loại có tỷ lệ lớn nhất). Ví dụ 30 câu theo profile A: SC 9 · MC 9 · TF 6 · Ord 2 (1,5 làm tròn) · Match 3 · Fill 1 (1,5 làm tròn) = 30. Báo lại tỷ lệ thực tế sau làm tròn.

## 4. Kiểm trong file Excel

Sheet `QUIZ_STATS` và công thức validation ở `course-design/references/excel-template-structure.md` đang nhúng profile A; khi dùng profile khác, sửa cột Target trong `QUIZ_STATS` cho khớp.
