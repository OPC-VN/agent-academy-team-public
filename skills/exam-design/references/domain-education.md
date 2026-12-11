# Domain topics — education

> Tách từ domain-topics.md 18/08/2026 (H9) — đọc ĐÚNG file domain của đề thi, đừng đọc cả bộ.

### 3.4. EdTech / eLearning Product Design

#### Key decisions / conclusions
- Nền tảng EdTech của `{organization}` không nên chỉ là LMS; nên là **AI-enabled learning operation platform**.
- Giá trị khác biệt nằm ở:
  - số hoá nhanh nội dung
  - tuỳ biến lớp học theo nhu cầu
  - quiz/bài tập/chấm điểm
  - theo dõi tiến độ
  - hỗ trợ giảng viên / tổ chức đào tạo
- Nên liên hệ nội dung với nền tảng thực tế của `{organization}` như một năng lực sản phẩm.

#### Preferred approaches / frameworks
- Mô hình nội dung sản phẩm:
  - Course
  - Class
  - Lesson
  - Video
  - Quiz
  - Assignment
  - Progress
  - Report
- Hướng tiếp cận tính năng: bắt đầu từ **job-to-be-done của giảng viên, trung tâm, doanh nghiệp, học viên**.

#### Code snippets / templates quan trọng
```text
Content object template:
- Title
- Type: Lesson / Video / Quiz / Assignment
- Objective
- Content
- Assessment
- Tracking / reporting need
```

```text
Landing / subscription template:
- Hero value proposition
- Who is it for
- Features
- Pricing (monthly / annual)
- CTA
- FAQ
```

#### Always / Never
- **Luôn** nhấn mạnh lợi ích vận hành và đo lường đầu ra.
- **Luôn** gắn EdTech với tính ứng dụng, scale và ease-of-use.
- **Không bao giờ** mô tả nền tảng như một nền tảng học online chung chung.
- **Không bao giờ** nói về tính năng mà không nêu lợi ích cho teacher/admin/manager/learner.

---

### 3.6. Course Design / Training Program / Quiz / Rubric / Capstone

#### Key decisions / conclusions
- Nội dung đào tạo phải gắn với **bài toán thực tế**, có output kiểm chứng được.
- Quiz/Practice/Exam phải không chỉ có đáp án đúng; còn phải có:
  - hint
  - explanation
  - phân tích vì sao sai
- Capstone/rubric cần chấm theo nhóm năng lực thay vì chấm cảm tính.

#### Preferred approaches / frameworks
- Khi tạo quiz cần xác định trước:
  - đối tượng người học
  - cấp độ
  - lĩnh vực/chủ đề
  - mục tiêu
  - số lượng câu hỏi
- Cấu trúc quiz thường ưu tiên tỉ lệ:
  - True/False: 20–30%
  - Single Choice: 30–35%
  - Multiple Choice: 30–35%
  - Ordering: 5–15%
  - Matching: 5–15%
  - Fill in the Blank: 5–15%
- Rubric thường chia theo:
  - business understanding
  - data prep/modeling
  - calculation logic
  - visualization/storytelling
  - usability/presentation

#### Code snippets / templates quan trọng
```text
Quiz Output Table:
STT | Loại câu hỏi | Câu hỏi | Đáp án | Đáp án đúng | Gợi ý | Giải thích
```

```text
Rubric Template:
Hạng mục | Trọng số | Yêu cầu đạt | Lỗi thường gặp | Thang điểm
```

```text
Practice HTML pattern:
- one file only
- embedded question dataset
- answer checking
- progress tracking
- score summary
```

#### Always / Never
- **Luôn** kèm hint và explanation.
- **Luôn** thiên về tư duy giải bài, không học vẹt.
- **Không bao giờ** tạo bộ câu hỏi chỉ để “chọn đáp án”.
- **Không bao giờ** chấm capstone mà không có tiêu chí rõ.

---

