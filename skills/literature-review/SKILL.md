---
name: literature-review
description: "Systematic literature-review workflow across MANY sources: question framing (PICO), search protocol, search log, deduplication, staged screening, data extraction, thematic synthesis with confidence levels, citation verification. Use when: building a systematic/scoping/narrative review, mapping state of the art, finding gaps or contradictions, writing citation-backed background. Not: scoring ONE paper/proposal -> scholar-evaluation; grading learner work -> project-grading; designing a course -> course-design."
---

<!-- Third-party license and copyright: see the repository NOTICE. -->

# Tổng quan tài liệu (literature review)

Dùng khi phải **tìm, sàng, tổng hợp và trích dẫn** cả một khối tài liệu học thuật/kỹ thuật —
nhiều nguồn, có câu hỏi nghiên cứu. Chấm **một** bài hay một đề cương thì dùng
`scholar-evaluation`. Mẫu bảng, mẫu đầu ra, bộ tiêu chí loại: `references/literature-review.md`.

## Khi nào dùng

- Dựng tổng quan có hệ thống, phạm vi (scoping) hoặc tường thuật.
- Tổng hợp hiện trạng của một câu hỏi nghiên cứu; tìm khoảng trống, mâu thuẫn, hướng tiếp theo.
- Viết phần nền có trích dẫn cho bài báo/báo cáo.
- So sánh bằng chứng giữa bài bình duyệt, preprint, bằng sáng chế, báo cáo kỹ thuật.

## Chọn loại tổng quan

| Loại | Dùng để | Ghi chú |
|---|---|---|
| Narrative | Định hướng, bức tranh rộng | Nhẹ nhất, dễ thiên lệch |
| Scoping | Vẽ bản đồ khái niệm, phương pháp, khoảng trống bằng chứng | **Mặc định** cho việc khám phá |
| Systematic | Giao thức định trước, tìm kiếm tái lập được, loại trừ có lý do | **Mặc định** khi công bố hoặc có tuyên bố lâm sàng |
| Meta-analysis | Systematic + gộp định lượng hiệu ứng | Chỉ khi dữ liệu đủ đồng nhất |

Hỏi người dùng cần mức chặt nào; không nói thì theo cột «Mặc định» ở trên.

## Quy trình 8 bước

### 1. Xác định câu hỏi

Chuyển đề bài thành câu hỏi tìm được. Lâm sàng/y sinh dùng **PICO**: Population · Intervention
hoặc exposure · Comparator · Outcome. Kỹ thuật dùng: hệ thống/lĩnh vực · phương pháp/can
thiệp · mốc so sánh · thước đo đánh giá.

### 2. Lập giao thức tìm kiếm — TRƯỚC khi thu thập nguồn

Ghi: cơ sở dữ liệu · khoảng thời gian · ngôn ngữ · loại ấn phẩm · tiêu chí đưa vào · tiêu chí
loại · chuỗi truy vấn chính xác. Bộ CSDL tối thiểu: PubMed (y sinh), arXiv (CS/toán/lý/preprint),
Semantic Scholar hoặc Crossref (khám phá rộng), cộng nguồn chuyên ngành khi cần (đăng ký thử
nghiệm, bằng sáng chế, tổ chức chuẩn, tài liệu kỹ thuật chính thức).

### 3. Tìm và ghi nhật ký tìm kiếm

Nhật ký phải đủ để người khác **tái lập**: CSDL · ngày tìm · truy vấn · bộ lọc · số kết quả ·
định dạng xuất (mẫu bảng trong reference). ID thô, URL, DOI, abstract, ghi chú lưu **riêng**
khỏi văn bản cuối.

### 4. Khử trùng lặp

Theo thứ tự: DOI → PMID/arXiv ID → tiêu đề nguyên văn → tiêu đề chuẩn hoá + tác giả đầu + năm.
Ghi số bản trùng đã loại.

### 5. Sàng nguồn theo ba tầng

Tiêu đề → abstract → toàn văn. Với tổng quan có hệ thống, **ghi lý do loại** (sai quần thể,
sai can thiệp, sai kết cục, không phải nghiên cứu gốc, trùng, không có toàn văn, ngoài khoảng
thời gian).

### 6. Trích dữ liệu

Dùng bảng trích có cấu trúc (Study · Design · Population/Data · Method · Comparator · Outcome
· Key finding · Limitations). Bài kỹ thuật thêm dataset, benchmark, metric, baseline, ghi chú
tái lập.

### 7. Tổng hợp

Gom bằng chứng **theo chủ đề**, không tóm tắt từng bài. Các lăng kính: bằng chứng mạnh nhất ·
bằng chứng mâu thuẫn · điểm yếu phương pháp · giới hạn quần thể/dữ liệu · độ mới và khả năng
tái lập · hệ quả thực hành · câu hỏi chưa có lời đáp. Phân mức tin cậy cho từng tuyên bố:

- **Cao**: đã tái lập, chất lượng tốt, nhiều nguồn.
- **Trung bình**: hợp lý nhưng bị giới hạn bởi mẫu, phương pháp hoặc độ mới.
- **Thấp**: sớm, suy đoán, một nguồn hoặc đo yếu.

### 8. Kiểm trích dẫn

Trước khi chốt: xác minh DOI/PMID/arXiv ID/URL chính thức; kiểm tên tác giả và năm; không trích
bài cho tuyên bố nó không đưa ra; đánh dấu preprint là preprint; tách bài tổng quan khỏi bằng
chứng gốc.

## Đầu ra

Theo mẫu 9 mục trong reference: Câu hỏi nghiên cứu · Chiến lược tìm · Tiêu chí đưa vào/loại ·
Tóm tắt bằng chứng · Tổng hợp theo chủ đề · Khoảng trống và giới hạn · Tài liệu tham khảo ·
Nhật ký tìm kiếm (kèm đầu trang: ngày tạo, loại tổng quan, khoảng thời gian, CSDL).

## Bẫy

- Không coi đoạn trích kết quả tìm kiếm (snippet) là bằng chứng.
- Không trộn preprint, bài tổng quan và nghiên cứu gốc mà không gắn nhãn.
- Không bỏ phát hiện âm tính hoặc trái chiều.
- Không tuyên bố độ chặt của tổng quan có hệ thống khi chưa có giao thức tái lập được.
- Không dùng một CSDL cho tuyên bố rộng, trừ khi phạm vi nói rõ chỉ trong CSDL đó.

## Tài liệu đọc thêm

- [literature-review](references/literature-review.md)
