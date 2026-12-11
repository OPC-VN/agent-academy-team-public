# Thẻ vai và nội dung lớp học

## Chọn vai và chuẩn bị ngữ cảnh

- Dùng đúng mã trong `classroom/roles.yaml`. Kiểm tệp với `classroom/schemas/roles.schema.json` (JSON Schema Draft 2020-12). `classroom/roles.schema.json` trỏ về cùng hợp đồng.
- Bên điều phối chọn phần tài liệu, lời thoại, dàn ý, bảng hoặc hồ sơ theo `can_read`, rồi cấp cho vai dưới dạng ngữ cảnh. `can_write` chỉ định nội dung bên điều phối được nhận từ vai để ghi vào đúng đích.
- Giảng viên và gia sư được nhận phần hồ sơ cần thiết. Đối chiếu `profile_protocol` và `classroom/learner-profile.schema.json`. Phân biệt lời tự khai với bằng chứng quan sát hoặc đánh giá. Khi bên điều phối được giao lưu hồ sơ, dùng bí danh và lưu ngoài repo tại `ACADEMY_WORK/learners/`. Chưa đặt `ACADEMY_WORK` thì chưa ghi.
- Nạp lời nhắc ở `classroom/data/prompts/<mã-vai>.vi.md` cho vai mô phỏng. Tệp `human-learner.vi.md` ghi quy tắc nhận nội dung từ người học thật. `director.vi.md` dùng khi diễn tập trên giấy.

## Soạn và kiểm nội dung

1. Dùng `classroom/data/prompts/outline.vi.md` và `classroom/schemas/outline.schema.json` để soạn dàn bài. Đưa dàn bài đã kiểm cho giảng viên duyệt.
2. Dùng `script.vi.md` và `classroom/schemas/script.schema.json` để phát triển kịch bản từ dàn đã duyệt. Với cảnh trắc nghiệm, dùng `quiz.vi.md` và `classroom/schemas/quiz.schema.json`.
3. Lấy cấu trúc mẫu ở `classroom/schemas/examples/valid/`. Kiểm từng tệp JSON mới bằng trình kiểm Draft 2020-12 với lược đồ tương ứng. Đối chiếu riêng mã vai với danh mục và mã đoạn với tài liệu vì mỗi lược đồ chỉ kiểm cấu trúc của một tệp.
4. Chạy `academy-classroom check-schemas` từ repo để kiểm bộ ví dụ đúng, sai đã lưu. Giữ bản thử ngoài repo và dùng dữ liệu giả lập.

Máy chủ hiện hỗ trợ thử gia sư đơn với câu trả lời định sẵn. Các tuyến soạn và phát bài giảng của lớp học hiện báo `501`.
