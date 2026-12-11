---
name: exam-design
description: "Design exams, quizzes, question banks, rubrics and learning assessments with hint and explanation on every question, using quiz ratio profiles and domain-specific topic files. Use when: writing quiz or exam questions from slides or course content, building a question bank, setting question-type ratios, drafting a capstone rubric, making an interactive practice HTML. Not: designing the whole course or syllabus, or the capstone project brief inside a course outline -> course-design; picking a pedagogy framework or writing learning outcomes -> instructional-design-frameworks; grading real learner submissions -> project-grading."
---

# Thiết kế đề thi / quiz

Thiết kế đề thi, quiz, ngân hàng câu hỏi, rubric và bài đánh giá cho chương trình đào tạo của `{organization}`
— thực chiến, có cấu trúc, output dùng được ngay. Giảng viên mặc định: `{instructor}` (hỏi người dùng nếu chưa biết).

## Mục đích

- Tạo quiz/đề thi/ngân hàng câu hỏi gắn với bài toán thực tế, có output kiểm chứng được.
- Mọi câu hỏi phải kèm **hint + explanation** (và phân tích vì sao đáp án sai là sai khi phù hợp) — không tạo bộ câu hỏi chỉ để "chọn đáp án".
- Rubric/capstone chấm theo **nhóm năng lực có trọng số**, không chấm cảm tính.

## Workflow

1. **Xác định trước khi tạo đề**: đối tượng người học · cấp độ · lĩnh vực/chủ đề · mục tiêu · số lượng câu hỏi. Thiếu thì hỏi.
2. **Chọn profile tỷ lệ dạng câu hỏi** trong `references/quiz-ratio-profiles.md` (bốn profile: Architecture đa dạng, SC+TF, Tech course, khoảng mặc định). Nêu tên profile đã chọn. Khoảng mặc định khi ra đề tự do:
   - True/False 20–30% · Single Choice 30–35% · Multiple Choice 30–35%
   - Ordering 5–15% · Matching 5–15% · Fill in the Blank 5–15%
3. **Soạn từng câu** đủ thành phần: nội dung câu hỏi, phương án, đáp án đúng, gợi ý, giải thích. Câu hỏi map đúng slide/chương nguồn; không bịa số liệu, case.
4. **Xuất theo bảng chuẩn**:
   ```text
   STT | Loại câu hỏi | Câu hỏi | Đáp án | Đáp án đúng | Gợi ý | Giải thích
   ```
5. **Rubric** (khi chấm capstone/bài lớn) — chia theo nhóm: business understanding · data prep/modeling · calculation logic · visualization/storytelling · usability/presentation.
   ```text
   Hạng mục | Trọng số | Yêu cầu đạt | Lỗi thường gặp | Thang điểm
   ```
   Rubric capstone dạng lưới 4 tiêu chí × 4 mức cho file curriculum: `../course-design/references/deliverable-spec.md` mục 3.
6. **Practice HTML** (khi cần bài luyện tập tương tác): 1 file duy nhất, dataset câu hỏi nhúng, answer checking, progress tracking, score summary.
7. **Thẻ ghi nhớ** (khi cần ôn cách quãng): soạn `cards.yaml` (`example: true` nếu là mẫu; mỗi thẻ có `Front`, `Back`, tuỳ chọn `Card_ID`, `Concept`, `Source`, `Difficulty`), rồi chạy ngoại tuyến:
   ```text
   python scripts/flashcards.py build --in cards.yaml --out-dir <thư mục> [--today YYYY-MM-DD]
   ```
   Sinh `deck.xlsx` (sheet `FLASHCARD`: `Card_ID, Front, Back, Concept, Source, Difficulty, Next_Review`), `deck.html` (ôn trong một tệp, bấm mặt trước để lật, không gọi mạng) và `deck.tsv` (nhập Anki: ba dòng đầu `#separator:tab`, `#html:true`, `#tags column:3`, rồi mỗi dòng mặt trước, mặt sau, thẻ; tab thay bằng dấu cách, xuống dòng thành `<br>`). Mã thoát 0 khi đạt, 2 khi đầu vào sai hoặc không ghi được tệp (ba tệp ghi tạm trước rồi mới đổi tên lần lượt; nếu máy lỗi đúng giữa lúc đổi tên, ba tệp có thể lệch nhau — chạy lại lệnh để ghi đè cả ba; ô chữ luôn là chuỗi, không thành công thức Excel). Cần PyYAML và openpyxl. Giới hạn: lệnh `build` chỉ xuất thẻ mới, cột `Next_Review` mặc định là ngày chạy (hoặc giá trị bạn khai); lệnh không tự cập nhật lịch sau khi ôn. `schedule(ef, interval, reps, grade, today)` là hàm thư viện SM-2 (điểm tự chấm 0–5; dưới 3 thì học lại từ đầu) cho bên chạy buổi ôn gọi; lịch ôn thật do Anki tính khi nhập `deck.tsv`. Lệnh `review` cập nhật lịch là việc để sprint sau. Không dùng dữ liệu học viên thật làm thẻ.

## Checklist trước khi bàn giao

- [ ] Đã xác định learner type / level / topic / objective / số câu trước khi soạn?
- [ ] Cơ cấu dạng câu hỏi đúng profile đã nêu (hoặc lệch có lý do)?
- [ ] MỌI câu có hint + explanation, thiên về tư duy giải bài, không học vẹt?
- [ ] Output đúng bảng chuẩn, copy-paste dùng ngay?
- [ ] Capstone/bài lớn có rubric tiêu chí rõ + trọng số?
- [ ] Mỗi phương án sai gắn một hiểu lầm có tên (`references/templates-principles.md` mục 6)?
- [ ] Ngôn ngữ mặc định tiếng Việt, thuật ngữ mới có giải thích?

## Tài liệu tham chiếu (đọc khi cần)

| File | Nội dung | Khi nào đọc |
|---|---|---|
| `references/quiz-ratio-profiles.md` | Bốn profile tỷ lệ dạng câu hỏi (A–D), cách chọn, cách tính số câu | Bước 2 — luôn đọc khi đặt tỷ lệ |
| `references/domain-topics.md` | INDEX bối cảnh người dùng (`{instructor}`/`{organization}`) + bảng trỏ 5 file domain: `domain-data-bi` (BI/Fabric/DWH) · `domain-business` (CRM/growth) · `domain-education` (EdTech/course) · `domain-content-product` (content/UIUX/automation) · `domain-engineering-ai` (security/AI trend) | Đọc index trước, rồi mở ĐÚNG 1 file domain khớp đề thi — đừng nạp cả bộ |
| `references/templates-principles.md` | 4 pack template lặp lại nhiều nhất (Data Documentation, Training/Assessment, Product/Strategy, Content/Branding) + nguyên tắc làm việc cốt lõi | Khi dựng bộ tài liệu đào tạo quanh đề thi, hoặc chỉnh tone/format output |
| Brain: `50_KNOWLEDGE/57_FRAMEWORKS/57.09_Banking_Marketing_Analytics_Playbook.md` · `57.04_Domain_Business_Playbooks.md` | Phân khúc ngân hàng theo CIF; khung miền business chiến lược | Khi ra đề miền banking/business chiến lược; không có Brain thì bỏ qua |

Lịch ôn dùng SM-2 và xuất được sang Anki. Có thể thử FSRS khi cần đánh giá một cách xếp lịch khác.

Chọn khung/LO: `../instructional-design-frameworks/SKILL.md`. Dựng cả khóa: `../course-design/SKILL.md`.

Khi khóa học đã có LESSON-PLAN.md, lấy mã mục tiêu, thời lượng và bằng chứng từ giáo án do `course-design` quản lý. Giữ đề học viên và tập đáp án giảng viên ở hai đích riêng. Bàn giao rubric đã chốt cho `project-grading` khi bắt đầu chấm.

## Tài liệu đọc thêm

- [domain-business](references/domain-business.md)
- [domain-content-product](references/domain-content-product.md)
- [domain-data-bi](references/domain-data-bi.md)
- [domain-education](references/domain-education.md)
- [domain-engineering-ai](references/domain-engineering-ai.md)
- [domain-topics](references/domain-topics.md)
- [quiz-ratio-profiles](references/quiz-ratio-profiles.md)
- [templates-principles](references/templates-principles.md)
