---
name: scholar-evaluation
description: "Structured evaluation of ONE scholarly work with a repeatable 9-dimension rubric scored 1-5: papers, proposals, thesis chapters, methods sections, evidence quality, citation support, revision feedback. Use when: reviewing a research paper or proposal, checking claims against cited evidence, comparing a few papers on one rubric. Not: synthesising many sources -> literature-review; grading learner project work -> project-grading; course structure -> course-design."
---

<!-- Third-party license and copyright: see the repository NOTICE. -->

# Đánh giá công trình học thuật (scholar evaluation)

Dùng để đánh giá **một** công trình học thuật/khoa học bằng thang chấm lặp lại được. Nếu việc
là tổng hợp cả khối nguồn thì dùng `literature-review`. Câu hỏi chi tiết của từng chiều, mẫu
bảng đầu ra: `references/scholar-evaluation.md`.

## Khi nào dùng

- Duyệt bài nghiên cứu, đề cương, chương luận văn hoặc bài tổng quan.
- Kiểm tuyên bố có được bằng chứng trích dẫn chống đỡ không.
- Đánh giá phương pháp, thiết kế nghiên cứu, phân tích, giới hạn.
- So sánh hai bài trở lên về chất lượng hoặc mức liên quan.
- Viết phản hồi có cấu trúc để sửa bài.

## Phạm vi đánh giá

Trước hết xác định **loại tài liệu**: bài nghiên cứu thực nghiệm · bài lý thuyết · báo cáo kỹ
thuật · tổng quan (có hệ thống/tường thuật) · đề cương · chương luận văn/luận án · abstract hội
nghị hoặc bài ngắn.

Rồi chọn **phạm vi**:

- **Toàn diện (comprehensive)**: mọi chiều trong thang chấm.
- **Mục tiêu (targeted)**: một–hai chiều, ví dụ phương pháp hoặc trích dẫn.
- **So sánh (comparative)**: xếp hạng nhiều công trình trên cùng một thang.

## Thang chấm

Chấm từng chiều áp dụng từ 1 đến 5:

| Điểm | Nghĩa |
|---|---|
| 5 | Xuất sắc: rõ ràng, chặt chẽ, sẵn sàng công bố |
| 4 | Tốt: cần chỉnh nhỏ |
| 3 | Đạt: còn lỗ hổng đáng kể nhưng dùng được |
| 2 | Yếu: cần sửa lớn |
| 1 | Kém: lỗi nghiêm trọng về tính hợp lệ hoặc độ rõ |

Chiều không áp dụng cho loại tài liệu → ghi `N/A`, không trừ điểm.

## Chín chiều đánh giá

Mỗi chiều có bộ câu hỏi riêng trong reference; ở đây chỉ nêu trọng tâm.

1. **Vấn đề và câu hỏi nghiên cứu** — rõ, cụ thể, đóng góp có ý nghĩa, phạm vi và giả định tường minh, câu hỏi khớp với đóng góp tuyên bố.
2. **Tài liệu và bối cảnh** — phủ công trình liên quan, tổng hợp chứ không liệt kê, khoảng trống nêu đúng, cân bằng nguồn mới và nền tảng.
3. **Phương pháp** — trả lời được câu hỏi, lựa chọn thiết kế có lý do, mô tả rõ biến/dữ liệu/đối tượng, người khác tái lập được, nêu ràng buộc đạo đức và thực tế.
4. **Dữ liệu và bằng chứng** — nguồn đáng tin và phù hợp, cỡ mẫu/độ phủ đủ, quyết định đưa vào/loại/tiền xử lý có ghi, bàn về dữ liệu thiếu và rủi ro thiên lệch.
5. **Phân tích** — phương pháp thống kê/định tính/tính toán phù hợp, baseline và đối chứng công bằng, có kiểm tra độ bất định/nhạy/vững khi cần, xét giải thích thay thế.
6. **Kết quả và diễn giải** — trình bày rõ, tuyên bố không vượt bằng chứng, hình/bảng/thước đo dễ hiểu, kết quả âm tính hoặc rỗng được xử lý trung thực.
7. **Giới hạn và đe doạ tính hợp lệ** — giới hạn cụ thể chứ không chung chung, xét rủi ro nội tại/ngoại tại/cấu trúc/kết luận, phân biệt suy đoán với điều đã chứng minh.
8. **Văn phong và cấu trúc** — lập luận dễ theo, mục xoay quanh câu hỏi, định nghĩa và ký hiệu rõ, giọng chính xác, học thuật.
9. **Trích dẫn** — nguồn trích có chống đỡ đúng tuyên bố gắn kèm, ưu tiên nguồn gốc, bài tổng quan ghi rõ là tổng quan, preprint ghi rõ là preprint, metadata và link đúng.

## Quy trình đánh giá

1. Đọc abstract, mở đầu, hình và kết luận để nắm đóng góp tuyên bố.
2. Đọc phương pháp và kết quả để xét chất lượng bằng chứng.
3. Đối chiếu các tuyên bố mạnh nhất với nguồn được trích.
4. Chấm từng chiều áp dụng.
5. Tách **vấn đề chặn** (critical blockers) khỏi **đề xuất sửa**.
6. Kết bằng các chỉnh sửa cụ thể tiếp theo.

## Đầu ra

Theo mẫu trong reference: Đánh giá tổng (điểm tổng 1–5 hoặc N/A · độ tin cậy cao/trung bình/thấp
· tóm tắt 3–5 câu) → bảng điểm 9 chiều (Điểm · Bằng chứng · Ưu tiên sửa) → Vấn đề chặn → Sửa đổi
đề xuất → Bằng chứng cần kiểm thêm.

## Bẫy

- Không lấy điểm số thay cho phản hồi cụ thể.
- Không trừ điểm vì thiếu chiều nằm ngoài phạm vi của loại tài liệu.
- Không coi số trích dẫn, nơi đăng hay uy tín tác giả là bằng chứng chất lượng.
- Không chấp nhận tuyên bố thiếu chống đỡ chỉ vì nó xuất hiện trong abstract.

## Tài liệu đọc thêm

- [scholar-evaluation](references/scholar-evaluation.md)
