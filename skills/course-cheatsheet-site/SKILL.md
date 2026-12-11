---
name: course-cheatsheet-site
description: "Build a course quick-reference site from a lesson plan or legacy Markdown. Deliver a single self-contained HTML file with offline navigation and accent-insensitive search. Use for learner handbooks, offline course summaries, or repairs to an existing cheatsheet."
---

# Trang tra cứu cho khóa học

Sao chép [mẫu HTML tự chứa](assets/cheatsheet-template.html) vào thư mục đầu ra. Mở tệp bằng trình duyệt để xem, kể cả khi máy chưa cài các công cụ khác hoặc đang ngoại tuyến.

1. Chọn nguồn theo [bảng ánh xạ](references/markdown-content-tables.md). Lấy nội dung dành cho học viên, cùng mã buổi và mục tiêu để giảng viên có thể đối chiếu. Tôn trọng thứ tự học và giữ nguyên các đoạn mã, bảng hoặc trích dẫn cần dùng.
2. Đổi tiêu đề trang, thanh đầu và mô tả. Thay nội dung minh họa bằng các phần `section[data-topic]` với `h2[id]` và các `h3[id]` nếu cần. Mẫu tự lập mục lục, lọc toàn văn theo từ khóa bỏ dấu và gắn nút sao chép cho khối mã.
3. Mở tệp ngoại tuyến. Kiểm tra điều hướng bàn phím, cuộn và chiều rộng trên hai kích cỡ màn hình theo [hướng dẫn bố cục](references/traps-and-layout.md).
4. Kiểm tra nội dung trước khi bàn giao theo [hướng dẫn đóng gói](references/excel-verify-packaging.md). Tạo bản Excel bổ sung khi người dùng yêu cầu.

Với `LESSON-PLAN.md` có trạng thái `draft` hoặc tài liệu cũ đang nhập, giao bản xem trước cho người duyệt. Phần học viên nhìn thấy phải dựa trên nội dung đã duyệt, với các mâu thuẫn nguồn đã được giải quyết. Chỉ gửi hoặc xuất bản khi người có thẩm quyền đã cho phép.
