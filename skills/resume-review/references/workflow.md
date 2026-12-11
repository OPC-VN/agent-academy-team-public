# Quy trình nhận xét hồ sơ

1. Nhận CV, mô tả vị trí nếu có và ghi bản hiện tại là lần đầu hay bản đã sửa.
2. Kiểm cấu trúc, chọn dẫn chứng rồi chấm theo [thang điểm](scoring-rubric.md).
3. Với Word, chọn neo theo [hướng dẫn](word-review-guide.md). Có thể làm thủ công hoặc dùng `scripts/add_comments.py`. Công cụ tạo bản nhận xét riêng, dùng dữ liệu đầu vào từ [mẫu JSON giả lập](../assets/example_comments.json).
4. Với PDF hoặc liên kết, soạn nhận xét tổng hợp. Khi cần chuyển PDF có lớp văn bản để hỗ trợ đọc, dùng `scripts/pdf_to_docx.py` với `python -X utf8 scripts/pdf_to_docx.py <nguồn.pdf> <bản-sao.docx>` từ thư mục skill. Cần Poppler (`pdftotext` trong đường dẫn lệnh) và `python-docx`. Bản chuyển đổi có thể đổi đoạn hoặc bố cục. Kiểm lại theo PDF gốc trước khi dùng để hỗ trợ neo.
5. Với một nhóm hồ sơ, lập danh sách tệp theo định dạng mô tả trong `scripts/batch_review.py`. Chạy thử trên dữ liệu giả lập và đối chiếu cảnh báo, số nhận xét và kết quả từng tệp. Gộp điểm và ưu tiên vào một bảng cho giảng viên khi cần.
6. Dùng [mẫu thư](../assets/email-feedback.txt) hoặc [nguồn báo cáo Word](../assets/README.md). Ghi rõ bản nháp và trình giảng viên duyệt trước khi chia sẻ. Cập nhật trạng thái `confirmed` khi nhận được xác nhận, sau đó thực hiện bàn giao theo quyền của lớp.
