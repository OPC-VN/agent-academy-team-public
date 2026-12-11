# Ánh xạ giáo án và Markdown sang HTML

## Giáo án dùng chung

Ưu tiên `LESSON-PLAN.md` với `schema_version: 1`. Kiểm tra `course_id`, `revision`, `status` và liên kết từ buổi tới mục tiêu trước khi dựng. Theo [mẫu giáo án](../../course-design/assets/LESSON-PLAN.md) và [hướng dẫn đối chiếu](../../course-design/references/word-publishing.md) nếu cần đối chiếu chi tiết.

| Mục nguồn | Phần trên trang | Cách chuyển |
|---|---|---|
| Khung khóa | Tiêu đề và mô tả đầu trang | Lấy tên và phạm vi dành cho người học. Giữ mã khóa và lần sửa ở ghi chú nguồn hoặc đầu trang nếu người học cần đối chiếu. |
| Mục tiêu | Phần “Mục tiêu” | Hiển thị mã như `LO01` và kết quả học viên cần thể hiện. |
| Bản đồ buổi | Các phần theo thứ tự buổi | Dùng `<h2 id="s01">S01 · [tên buổi]</h2>`. Tựa buổi đổi được và mã neo giữ ổn định. |
| Kịch bản từng buổi | Nội dung dưới mỗi buổi | Chọn khái niệm, quy trình, ví dụ và bài tự kiểm được phép phát. Giữ mã mục tiêu ở chỗ người học dùng được. |
| Học liệu dẫn xuất | Liên kết tham khảo trong phần liên quan | Ghi nhãn dễ hiểu và chỉ liên kết phiên bản đã duyệt. Nêu rõ tài liệu nào cần mạng nếu còn liên kết ngoài. |

## Nguồn Markdown cũ

- Nếu chỉ có `LESSON_PLAN.md`, `SYLLABUS.md` hoặc `<mã>_SYLLABUS.md`, giữ nguyên tệp cũ và lập bản nháp ánh xạ: tên và giới thiệu vào đầu trang, mục tiêu vào phần mục tiêu, lịch hoặc đề mục buổi vào các phần theo buổi. Ghi phần chưa có kịch bản hoặc tiêu chí để người soạn bổ sung trước khi giao cho người học.
- Nếu có cả `LESSON-PLAN.md` và `LESSON_PLAN.md`, so cùng nội dung sau khi chuẩn hóa dấu BOM và xuống dòng. Nếu khác, dừng dựng bản bàn giao, nêu hai tệp và để chủ nội dung chọn nguồn. Nếu trùng, dùng `LESSON-PLAN.md`.
- Nếu được giao nhiều Markdown cũ có nội dung bổ trợ, giữ thứ tự tiền tố số như `01-`, `02-` hoặc thứ tự người dùng cung cấp. Tiêu đề tài liệu hoặc buổi vào `h2` có neo riêng. Các mục con vào `h3`.

## Chuyển phần tử

| Markdown | HTML |
|---|---|
| Đoạn, danh sách | `<p>`, `<ul>` hoặc `<ol>`. |
| Bảng có tiêu đề cột | `<div class="table-wrap" tabindex="0" role="region" aria-label="Tên bảng">` chứa `<table>`, `<caption>`, `<thead>` và `<th scope="col">` phù hợp. |
| Khối mã | `<pre><code>` với các ký tự HTML đã thoát. Mẫu thêm nút Sao chép khi tải. |
| Link hoặc hình | Đặt tên link theo tài liệu đích. Dùng hình có quyền và nội dung thay thế. Nếu hình cần chạy ngoại tuyến, nhúng dữ liệu ảnh vào cùng tệp. |

Thoát `&`, `<`, `>` và dấu nháy theo ngữ cảnh. Với đầu vào Markdown có HTML thô, chuyển thành dạng hiển thị hoặc duyệt thủ công trước khi đưa vào mẫu. Soát lại số mục, hàng bảng và khối mã trên cả nguồn lẫn HTML.
