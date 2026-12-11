# Nháp và xuất báo cáo

Từ gốc bản cài, chạy bằng Python và python-docx. Ví dụ dữ liệu giả có ở [assets](../assets/project-review.example.json). Dùng đường dẫn kết quả trong workspace do người dùng chọn.

    python -B skills/project-grading/scripts/build_evaluation_docx.py --input draft.json --check
    python -B skills/project-grading/scripts/build_evaluation_docx.py --input approved.json --output report.docx --lang vi

Cùng đường dẫn script này hoạt động ở bản cài chỉ chứa các thư mục skill. Giữ course-design và project-grading trong cùng thư mục skills để tìm cấu hình workspace. Dùng --workspace với gốc đã khai README và đặt --output là tên tệp dưới thư mục grading.

Nháp mới có schema project-review/1, project_name, rubric_version, scores, evidence và confirmed. Dùng general/1 cho rubric mặc định. Với rubric riêng, cung cấp mỗi tiêu chí bằng id, label và max, cùng phiên bản do giảng viên quy định. Có thể khai pass_score và total_score. Điểm từng tiêu chí ở scores gồm score là số nguyên hoặc null, và comment là căn cứ của điểm. Cho mỗi quan sát, evidence dùng các trường ghi trong [mẫu JSON](../assets/project-review.example.json). Đặt verified thành false khi quan sát chưa kiểm được. Một tiêu chí chưa có điểm, nhận xét hoặc minh chứng đã kiểm giữ trạng thái cần kiểm và giữ tổng điểm trống.

Phản hồi dùng overview là chuỗi và strengths, weaknesses, improvements là danh sách đối tượng có title và detail. Dùng khóa tương ứng kết thúc bằng _en để thêm nội dung tiếng Anh. Có thể cung cấp email_summary và email_summary_en khi giảng viên cần nháp email. --lang nhận vi, en hoặc bilingual. --email-out sinh tệp văn bản cục bộ. Tệp đích cần có tên mới.

Giảng viên đặt confirmed thành true sau khi rà điểm và minh chứng. Khi còn mục cần kiểm hoặc chưa có xác nhận, lệnh xuất trả mã 2. --check chỉ đọc nháp và hiển thị điểm hay tiêu chí cần kiểm.

## Chuyển từ điểm vào cũ

- project-feedback chuyển sang đường dẫn scripts/build_evaluation_docx.py trong skill project-grading. Evaluation JSON viết tay cũ vẫn đọc được với confirmed ở cấp cao, năm tiêu chí và tổng điểm theo thang cũ. Giữ các cờ --input, --output, --email-out, --lang và --bilingual.
- powerbi-project-grading chuyển phần minh chứng về [tham chiếu Power BI](power-bi.md). Với .review.json có schema review/1, giảng viên vẫn xác nhận từng mục và từng trục điểm; phiên bản và trọng số cũ được giữ khi xuất.
- Báo cáo lớp tổng hợp dùng [khung Word](../assets/word-report-structure.md) từ các kết quả đã xác nhận. Bộ phát hành này hỗ trợ xuất Word từng bài.
