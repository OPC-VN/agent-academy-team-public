---
name: project-grading
description: "Grade a learner project, assessment, or capstone using an instructor rubric and evidence from any tool. Use when reviewing a report, spreadsheet, presentation, analysis, or similar submission, drafting feedback, validating a draft, or exporting an approved report. For designing assessment items or a new exam rubric, use exam-design. For learner CVs, use resume-review."
---

# Chấm dự án

1. Nhận đề bài, sản phẩm, tiêu chí và nơi ghi do người dùng chọn. Dùng rubric của giảng viên hoặc [rubric chung](references/rubric-general.md).
2. Đọc từng tiêu chí và ghi minh chứng có vị trí kiểm lại. Với bài SQL, bảng tính, slide hay bài luận, dùng [hướng dẫn đọc theo loại](references/artifact-evidence.md). Với tệp Power BI, dùng [quy trình bàn giao minh chứng](references/power-bi.md).
3. Tạo nháp dựa trên [mẫu JSON](assets/project-review.example.json). Mỗi tiêu chí cần điểm trong thang, một nhận xét và ít nhất một minh chứng kiểm được. Khi chưa đủ dữ liệu, để điểm trống và ghi cần kiểm. Viết điểm mạnh, điều cần cải thiện và việc tiếp theo theo [nguyên tắc phản hồi](references/grading-principles.md).
4. Kiểm nháp bằng cờ --check của scripts/build_evaluation_docx.py. Giảng viên xem minh chứng, sửa điểm và đặt confirmed thành true trước khi xuất. Chọn định dạng và cách đọc tệp cũ ở [hợp đồng đầu ra](references/output-format.md).

Trình xuất gọi `scripts/scoring.py` để kiểm rubric và tính điểm. Chạy trình xuất khi cần kiểm hoặc xuất Word.

Giữ kết quả và bài nộp ở workspace của người dùng. Chỉ dùng công cụ được quyền đọc bài nộp. Kết quả Word và nội dung email được ghi cục bộ; giảng viên phụ trách phát kết quả.
