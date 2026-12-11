# Bản đồ khái niệm, chẩn đoán và dẫn nguồn (bước 3 của `course-design`)

> Chỉ phần chênh so với những gì Academy đã có: research trước khi dựng (`../SKILL.md` nguyên tắc 2), quiz tiền kiểm của mô hình hybrid (`design-patterns.md` mục «40% Online + 60% Live Sessions»), chân dung người học (`learner-personas.md`). File này không lặp ba thứ đó, chỉ nói cách chúng nối vào bản đồ khái niệm.

## 1. Bản đồ khái niệm

Lập một bản đồ cho cả khóa trước khi chia chương. Mỗi dòng là một khái niệm người học phải nắm.

| Cột | Nội dung |
|---|---|
| Khái niệm | tên ngắn, một ý (ví dụ «quan hệ một-nhiều»), không gộp hai ý |
| Tiên quyết | các khái niệm phải nắm trước; để trống nếu là điểm vào |
| Liên kết | khái niệm gần nghĩa hoặc dùng chung ví dụ (không phải tiên quyết) |
| Chẩn đoán | một trong ba nhãn ở mục 2 |
| Nguồn | `<tệp>:<trang|mục>` hoặc `chưa có nguồn` (mục 4) |

Hai dạng trình bày, chọn một và giữ nhất quán:
- bảng Markdown với đủ năm cột trên;
- Mermaid `graph LR`, mũi tên đi từ tiên quyết đến khái niệm phụ thuộc (`A --> B` nghĩa là học A trước B); nhãn chẩn đoán đặt trong tên nút. Có kèm bảng nếu cần cột Nguồn.

Quy tắc xếp thứ tự: khái niệm còn thiếu tiên quyết thì xếp tiên quyết lên trước, kể cả khi tiên quyết nằm ngoài chủ đề chính. Không có vòng tiên quyết (A cần B, B cần A): gặp vòng thì tách một khái niệm thành hai mức (nhập môn và đầy đủ). Mỗi khái niệm xuất hiện ở ít nhất một chương, và mỗi chương ghi các khái niệm nó dạy; khái niệm không chương nào dạy là lỗ hổng cần xử lý trước khi xuất file.

## 2. Chẩn đoán từng khái niệm

Ba nhãn: `đã biết` · `chưa biết` · `chưa rõ`.

- Mặc định là `chưa rõ`. Chỉ đổi sang `đã biết` hoặc `chưa biết` khi có bằng chứng: kết quả bài tiền kiểm, hoặc hồ sơ người học (`learner-personas.md` hoặc hồ sơ thật do chủ khóa cung cấp). Lời người học tự khai KHÔNG đổi sang `đã biết`: chỉ đủ để gán `chưa biết` hoặc ghi một hiểu lầm cần kiểm tiếp (khớp `classroom/README.md` và nguồn `learner_claim`).
- Không suy mức thông thạo từ tên khóa, chức danh hay số năm kinh nghiệm. «Học viên là kế toán» không cho phép gán `đã biết` cho Excel nâng cao.
- Ghi kèm một dòng bằng chứng cho mỗi nhãn khác `chưa rõ`.
- Chương trình ưu tiên khái niệm `chưa biết`: dành nhiều thời lượng và hoạt động cho chúng, đặt sớm theo thứ tự tiên quyết. Khái niệm `đã biết` rút xuống ôn ngắn hoặc bỏ; khái niệm `chưa rõ` giữ nguyên thời lượng chuẩn và đưa vào danh sách cần đo (bài tiền kiểm đầu khóa).

### Thăm dò trước hay dạy trước

Khi chưa có bài kiểm và nhãn còn `chưa rõ`, hỏi người học (hoặc chủ khóa) muốn kiểu nào, rồi ghi lựa chọn vào DNA khóa học:
- **Thăm dò trước**: mở đầu bằng vài câu hỏi ngắn quanh khái niệm (dùng quiz tiền kiểm của `design-patterns.md`), nhãn cập nhật sau đó. Hợp khi nhóm học có trình độ lệch nhiều hoặc thời lượng đủ.
- **Dạy trước**: vào thẳng nội dung, nhãn `chưa rõ` coi như `chưa biết` cho việc chia giờ, kiểm lại ở cuối chương. Hợp khi người học nói rõ muốn học ngay, hoặc khóa ngắn.

Người học không nói gì thì mặc định thăm dò trước ở khóa từ 3 buổi trở lên, dạy trước ở khóa ngắn hơn (ngưỡng 3 buổi là giả định, chưa đo). Ghi lý do chọn.

## 3. Trích nguyên văn từ tài liệu nguồn

Chủ yếu diễn đạt lại bằng lời mình và ghi nguồn. Khi cần trích nguyên văn (định nghĩa, câu luật, thông báo lỗi):
- đoạn trích dài 5–25 từ; ngắn hơn thì không cần dấu trích, dài hơn thì tóm tắt;
- kiểm đoạn trích có thật trong nguồn bằng so khớp sau khi bỏ định dạng (in đậm, in nghiêng, dấu xuống dòng) và co khoảng trắng liền nhau về một; không khớp thì sửa hoặc bỏ, không giữ bản «gần đúng»;
- đoạn trích đi kèm nguồn `<tệp>:<trang|mục>`;
- không chép mã hay công thức dài nguyên khối từ tài liệu có bản quyền; viết lại ví dụ của mình.

## 4. Ghi nguồn cho nội dung giảng

Mỗi ý chính trong nội dung giảng (định nghĩa, bước làm, con số, khẳng định có thể sai) ghi nguồn dạng `<tệp>:<trang>` cho PDF, slide hoặc `<tệp>:<mục>` cho tài liệu có tiêu đề. Ý không tra được trong tài liệu nguồn của khóa mang nhãn `chưa có nguồn`.

- Nhãn `chưa có nguồn` không cấm dùng kiến thức ngoài tài liệu. Nó báo cho người duyệt biết ý này do người soạn thêm, cần xác minh hoặc bổ sung nguồn trước khi phát hành.
- Bản nháp có ý không nguồn mà không gắn nhãn là lỗi; bản nháp không có nhãn nào khi tài liệu nguồn ít thường là dấu hiệu đã bịa nguồn, kiểm lại (xem thêm nguyên tắc 9 «No hallucination» ở `../SKILL.md`).
- Trước khi xuất file, liệt kê các ý `chưa có nguồn` còn lại cho chủ khóa quyết: bổ sung nguồn, giữ có chú thích, hoặc bỏ.
