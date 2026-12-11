---
name: resume-review
description: "Review a learner or mentee resume or CV in a course using inline Word comments, a draft feedback email and a score out of 10. Use for .docx or .pdf resumes with an optional target job description. Not for hiring or recruitment shortlisting."
---

# Nhận xét CV học viên

Thu thập CV, vị trí hoặc mô tả công việc nếu có, và trạng thái soạn lần đầu hay đã chỉnh sửa. Đọc toàn bộ hồ sơ trước khi nhận xét. Dùng tên và thông tin liên hệ trong bản bàn giao riêng theo quyền của lớp. Đặt tài liệu làm việc theo biến `ACADEMY_WORK` hoặc thư mục `out` cục bộ.

1. Kiểm các mục thiếu, trùng lặp và liên kết theo [danh sách lỗi thường gặp](references/red-flags-checklist.md).
2. Đối chiếu [phương pháp nhận xét](references/review-methodology.md) và [chuẩn trình bày CV](references/resume-standards.md). Hỏi lại khi cần một kết quả, số liệu hoặc dẫn chứng mà CV chưa nêu.
3. Chấm năm tiêu chí theo [thang điểm /10](references/scoring-rubric.md). Ghi nhận một điểm mạnh, nêu một đến hai việc ưu tiên và giải thích ngắn cách tính điểm.
4. Với Word, ghi nhận xét vào lề tại đoạn liên quan và đặt nhận xét tổng quan ở đầu. Có thể dùng [hướng dẫn neo nhận xét](references/word-review-guide.md), [thư viện câu hỏi](references/comment-library.md) và `scripts/add_comments.py`. Với PDF hoặc liên kết, bàn giao nhận xét tổng hợp. Bản Word được chuyển đổi từ PDF chỉ dùng để hỗ trợ người nhận xét khi đã kiểm lại đoạn và định dạng.
5. Soạn [thư phản hồi](assets/email-feedback.txt) ở dạng văn bản thuần. Có thể lập [báo cáo Word riêng](assets/README.md) khi giảng viên yêu cầu. Dùng tiếng Việt mặc định, hoặc làm bản song ngữ theo nhu cầu người học.
6. Bàn giao điểm, nhận xét và thư dưới dạng nháp để giảng viên duyệt. Khi bản duyệt yêu cầu ghi trạng thái, ghi `confirmed` sau khi giảng viên xác nhận. Chỉ gửi theo quyền đã được cấp cho lớp.

[Quy trình đầy đủ](references/workflow.md) mô tả cách làm một hồ sơ hoặc theo nhóm. Các chương trình hỗ trợ gồm `scripts/add_comments.py`, `scripts/batch_review.py` và `scripts/pdf_to_docx.py`.
