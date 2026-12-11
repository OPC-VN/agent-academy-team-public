# Deliverable spec — mục lục đặc tả đầu ra (Excel · Word · rubric capstone)

> Mục lục có số cho hai file bàn giao chính của một curriculum hoàn chỉnh. Đặc tả chi tiết từng cột/phần
> giữ ở hai file template; file này cho biết ở đâu, bao nhiêu, và các con số cần khớp nhau.
> Số đếm dưới đây đo trực tiếp trên hai file template ngày chép vào repo.

## 1. Excel — `Curriculum_[TênKhóa]_v[X.X].xlsx`

Chi tiết cột, kiểu dữ liệu, validation, màu tab: `excel-template-structure.md`.

| # | Sheet | Cột (đếm) | Vai trò | Mục trong template |
|---|---|---:|---|---|
| 1 | README | — | hướng dẫn dùng, danh sách sheet, hướng dẫn import LMS | «README Sheet Content» |
| 2 | CHAPTER | 15 | từng chương: mục tiêu, nội dung, hoạt động, bài tập | SHEET 1 |
| 3 | BLOG | 15 | bài viết bổ trợ, prompt gợi ý | SHEET 2 |
| 4 | VIDEO | 15 | video: nội dung, outline kịch bản | SHEET 3 |
| 5 | CAPSTONE | 19 | dự án cuối khóa, dataset, rubric 4 cột `Rubric_*`, `Pass_Score`, `Max_Score` | SHEET 4 |
| 6 | QUIZ | 18 | ngân hàng câu hỏi (SC/MC/TF/Ordering/Matching/Fill), hint, explanation | SHEET 5 |
| 7 | QUIZ_STATS | — | tự tính tỷ lệ quiz so với target | «QUIZ_STATS Sheet» |
| 8 | FLASHCARD | 7 | thẻ ghi nhớ mới, ngày ôn kế mặc định là ngày xuất (không tự cập nhật lịch; lịch ôn thật do Anki khi nhập `deck.tsv`); sinh bằng `../../exam-design/scripts/flashcards.py` | SHEET 6 |

- **5 sheet nội dung** (CHAPTER, BLOG, VIDEO, CAPSTONE, QUIZ) là bắt buộc; README, QUIZ_STATS và FLASHCARD là ba sheet phụ, tổng 8 sheet (FLASHCARD chỉ có khi khoá dùng thẻ ghi nhớ).
- Bản tối thiểu (khung nhanh): 5 sheet với cột rút gọn ở `curriculum-architecture.md` (Chapter 5 cột · Blog 3 · Video 3 · Capstone 5 · Quiz 6).
- Tỷ lệ quiz nhúng trong file (`QUIZ_STATS`, công thức validation): profile "Architecture" của `../../exam-design/references/quiz-ratio-profiles.md`.
- Khóa liên kết: `Chapter_ID`, `Blog_ID`, `Video_ID` unique; `Related_Chapter` ở BLOG/VIDEO/QUIZ khớp `Chapter_ID`.

## 2. Word — `Curriculum_Detail_[TênKhóa]_v[X.X].docx`

Đề cương, giáo án và tài liệu theo loại được xuất theo [hướng dẫn Word và PowerPoint](word-publishing.md). Bên dưới là cấu trúc đề cương mở rộng cho workbook và Word cũ. Đọc [đặc tả bố cục](word-template-structure.md) khi quy trình nhận yêu cầu đủ sáu phần.

| # | Phần | Nội dung | Mục con (đếm) |
|---|---|---|---:|
| — | Trang bìa | tên khóa, đối tượng, thời lượng, hình thức, phiên bản, biên soạn (`{instructor}`), `{organization}` | — |
| 1 | Tổng quan chương trình | mục tiêu, đối tượng, thông tin | 3 (1.1–1.3) |
| 2 | Cấu trúc chương trình | sơ đồ outline, bảng phân bổ thời gian | 2 (2.1–2.2) |
| 3 | Chi tiết từng chương | template lặp cho mỗi chương | — |
| 4 | Blog & video bổ trợ | danh sách blog, danh sách video | 2 (4.1–4.2) |
| 5 | Capstone project | giới thiệu, bối cảnh, dataset, yêu cầu, rubric | 5 (5.1–5.5) |
| 6 | Đánh giá & chứng chỉ | cấu trúc, thang điểm, phân bổ quiz | 3 (6.1–6.3) |
| — | Phụ lục (tùy chọn) | glossary, reading list, sample quiz, dataset schema | 4 (A–D) |

**6 phần nội dung** (không tính bìa và phụ lục). Bản tối thiểu ở `curriculum-architecture.md` cũng đòi đủ 6 nhóm này.

**Bản đồ khái niệm trong Word.** Khi khóa đã lập bản đồ khái niệm (SKILL bước 3), đặt vào Word như sau, không thêm phần thứ 7:
- mục 2.1 (sơ đồ outline): chèn bản đồ khái niệm đã chốt, dạng bảng hoặc sơ đồ Mermaid `graph LR` đã dựng thành hình; cột gồm khái niệm · tiên quyết · nhãn chẩn đoán;
- mục 3 (chi tiết từng chương): mỗi chương ghi các khái niệm nó dạy và nguồn từng ý chính dạng `<tệp>:<trang|mục>`; ý thiếu nguồn giữ nhãn `chưa có nguồn` cho tới khi người duyệt xử lý;
- khóa chưa có hồ sơ người học hay bài tiền kiểm thì nhãn chẩn đoán giữ `chưa rõ`, không điền theo suy đoán.

Quy tắc lập: `concept-map-and-diagnosis.md`.

## 3. Rubric capstone — ba dạng, một khung

| Dạng | Ở đâu | Cấu trúc | Điểm |
|---|---|---|---|
| Lưới Word | `word-template-structure.md` mục 5.5 | **4 tiêu chí × 4 mức = 16 ô**: Functionality · Design/UX · Accuracy · Innovation; mức Xuất sắc 4đ / Tốt 3đ / Đạt 2đ / Cần cải thiện 1đ | đạt ≥ 10/16 (62.5%) |
| Cột Excel | `excel-template-structure.md`, CAPSTONE cột L–O | 4 cột `Rubric_Functionality/Design/Accuracy/Innovation` + `Pass_Score` (10) + `Max_Score` (16) | cùng ngưỡng |
| Rubric 5 nhóm cho bài lớn | `../../exam-design/SKILL.md` | business understanding · data prep/modeling · calculation logic · visualization/storytelling · usability/presentation | trọng số theo từng khóa |

Hai dạng đầu phải **khớp nhau** (cùng 4 tiêu chí, cùng 10/16). Dạng 5 nhóm dành cho chấm bài lớn của khóa dữ liệu; chấm bài của học viên thật dùng skill `project-grading`.

## 4. Cơ cấu đánh giá và thang điểm (Word mục 6)

- Cơ cấu mặc định: quiz hàng tuần 30% · bài tập thực hành 30% · capstone 40%.
- Thang: 90–100 Xuất sắc · 75–89 Tốt · 60–74 Đạt · dưới 60 Chưa đạt (retake 1 lần).

## 5. Kiểm trước khi xuất

Checklist đầy đủ nằm cuối từng template (`excel-template-structure.md` «Checklist Excel Trước Khi Xuất», `word-template-structure.md` «Checklist Trước Khi Xuất File»). Điểm hay trượt: placeholder `[Tên]`/`[N]` còn sót, `Related_Chapter` không khớp, rubric thiếu tiêu chí, tỷ lệ quiz lệch profile.
