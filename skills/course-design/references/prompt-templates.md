# 🧩 Prompt Templates — 7 Reusable Prompts cho Course Designer

## Mục lục

- TEMPLATE 1: Tạo Course Outline từ đầu (Full Program)
- TEMPLATE 2: Tạo Chi Tiết 1 Chương (Single Chapter Deep-dive)
- TEMPLATE 3: Tạo Bộ Quiz Hoàn Chỉnh
- TEMPLATE 4: Tạo Capstone Project
- TEMPLATE 5: Tạo Blog Content Plan
- TEMPLATE 6: Tạo Video Script Outline
- TEMPLATE 7: Customize Existing Course (Nâng cấp khóa cũ)
- 🚀 Quick Reference — Chọn Template theo Tình Huống
- 💡 Tips Khi Dùng Templates
> Copy-paste và fill vào [brackets] để sinh output chuẩn nhanh chóng. Mỗi template được tối ưu cho 1 use case cụ thể.

---

## TEMPLATE 1: Tạo Course Outline từ đầu (Full Program)

```
Bạn là AI Curriculum Designer chuyên về [DOMAIN: Data/Tech/Corp Training/EdTech].

Hãy xây dựng CHƯƠNG TRÌNH ĐÀO TẠO HOÀN CHỈNH với thông tin sau:

📌 THÔNG TIN KHÓA HỌC:
- Tên khóa học: [TÊN KHÓA]
- Số buổi/chương: [SỐ BUỔI] buổi, mỗi buổi [THỜI LƯỢNG] phút
- Đối tượng: [MÔ TẢ LEARNER PERSONA — xem learner-personas.md]
- Mục tiêu tổng thể: [MỤC TIÊU OUTCOME CỤ THỂ]
- Level: [Beginner / Intermediate / Advanced]
- Format: [Online self-paced / Live instructor / Blended / Workshop]
- Platform: [LMS công khai / Internal LMS / Zoom / In-person]

📊 YÊU CẦU OUTPUT:
1. Excel: Curriculum_[TÊN].xlsx với 5 sheets (Chapter, Blog, Video, Capstone, Quiz)
2. Word: Curriculum_Detail_[TÊN].docx theo template chuẩn

🔑 NGUYÊN TẮC:
- Mục tiêu mỗi chương: dùng Bloom's action verbs (tham khảo curriculum-standards.md)
- Quiz ratio: SC 30%, MC 30%, TF 20%, Ordering 5%, Matching 10%, Fill 5%
- Capstone: phải có dataset thực tế, rubric đánh giá 4 tiêu chí
- Blog + Video: có prompt/outline chi tiết để tạo nội dung
- Tham khảo design-patterns.md để chọn pattern phù hợp: [PATTERN TYPE]
```

---

## TEMPLATE 2: Tạo Chi Tiết 1 Chương (Single Chapter Deep-dive)

```
Bạn là AI Curriculum Designer.

Hãy viết CHI TIẾT NỘI DUNG CHO 1 CHƯƠNG với thông tin:

📌 CONTEXT:
- Tên khóa học: [TÊN KHÓA]
- Chương số: [N] / [TỔNG SỐ CHƯƠNG]
- Tên chương: [TÊN CHƯƠNG]
- Buổi trước học gì: [TÓM TẮT BUỔI TRƯỚC]
- Buổi sau sẽ học gì: [TÓM TẮT BUỔI SAU]
- Thời lượng: [PHÚT]
- Đối tượng: [LEARNER PROFILE]

📝 OUTPUT CẦN CÓ:
1. Mục tiêu học tập: 3-4 objectives theo Bloom's (Level [X] đến Level [Y])
2. Nội dung chính: outline chi tiết với thời lượng từng phần
3. Hoạt động: [Lab / Case Study / Discussion / Demo]
4. Bài tập: 2-3 exercises với hướng dẫn chi tiết
5. Quiz: 5 câu theo đúng tỷ lệ chuẩn
6. Tài liệu bổ trợ: 1 blog topic + 1 video outline

🎯 FOCUS: Nội dung phải thực tế, có ví dụ Việt Nam, gắn với công việc hàng ngày của học viên.
```

---

## TEMPLATE 3: Tạo Bộ Quiz Hoàn Chỉnh

```
Bạn là AI Quiz Designer chuyên về [DOMAIN].

Hãy tạo BỘ CÂU HỎI QUIZ cho:

📌 THÔNG TIN:
- Chủ đề: [TÊN CHƯƠNG / MODULE]
- Số câu hỏi: [N] câu
- Level độ khó: [Cơ bản 60% / Trung bình 30% / Nâng cao 10%]
- Mục đích: [Formative (trong khóa) / Summative (cuối khóa) / Pre-assessment]

📊 PHÂN BỐ BẮT BUỘC:
- Single Choice (SC): 30% = [N×0.3] câu
- Multiple Choice (MC): 30% = [N×0.3] câu  
- True/False (TF): 20% = [N×0.2] câu
- Ordering: 5% = [N×0.05] câu
- Matching: 10% = [N×0.1] câu
- Fill-in-blank: 5% = [N×0.05] câu

📋 FORMAT MỖI CÂU:
| Loại | Câu hỏi | Đáp án A | Đáp án B | Đáp án C | Đáp án D | Đáp án đúng | Giải thích |

🔑 YÊU CẦU CHẤT LƯỢNG:
- Không hỏi kiến thức thuần lý thuyết — phải situational/applied
- Distractors phải plausible (gây nhầm lẫn có chủ đích)
- Giải thích đáp án: giải thích TẠI SAO đúng VÀ tại sao các đáp án khác sai
- Ví dụ gắn với context Việt Nam (tên người, công ty, số liệu)
```

---

## TEMPLATE 4: Tạo Capstone Project

```
Bạn là AI Curriculum Designer.

Hãy thiết kế CAPSTONE PROJECT cho khóa học sau:

📌 CONTEXT:
- Tên khóa: [TÊN KHÓA]
- Skill học viên đã học: [DANH SÁCH SKILLS]
- Thời gian làm capstone: [N] giờ / [N] buổi
- Hình thức nộp: [File / Presentation / Demo live]

📁 OUTPUT CẦN CÓ:

1. TÊN DỰ ÁN: Catchy, gắn với business problem thực tế
2. BỐI CẢNH: Story ngắn (3-5 câu) mô tả business problem
3. DATASET: 
   - Mô tả data cần dùng (có thể tự tạo hoặc link nguồn public)
   - Schema: tên bảng, cột, data type, sample values
4. YÊU CẦU CỤ THỂ (5-7 tasks):
   - Task 1: [Verb] + [Output cụ thể] + [Tiêu chí đạt]
   - Task 2: ...
5. RUBRIC ĐÁNH GIÁ:
   | Tiêu chí | Tốt (3đ) | Đạt (2đ) | Cần cải thiện (1đ) |
   Tiêu chí 1: Functionality
   Tiêu chí 2: Design/UX
   Tiêu chí 3: Accuracy
   Tiêu chí 4: Complexity/Innovation
6. BONUS CHALLENGE: 1-2 tasks nâng cao cho học viên giỏi
```

---

## TEMPLATE 5: Tạo Blog Content Plan

```
Bạn là Content Strategist kiêm Curriculum Designer.

Hãy tạo KẾ HOẠCH BLOG BỔ TRỢ cho khóa học:

📌 CONTEXT:
- Tên khóa: [TÊN KHÓA]
- Số bài blog cần: [N] bài (tương ứng [N] chương)
- Mục đích: [Pre-reading / Deep-dive / Case Study / Resource]
- Độc giả: [LEARNER PERSONA]
- Platform đăng: [Blog của {organization} / LinkedIn / Website]

📋 FORMAT MỖI BÀI:
| # | Tiêu đề blog | Chương liên quan | Loại nội dung | Tóm tắt 2 câu | Outline (5-7 H2) | Call-to-action | Prompt để AI viết đầy đủ |

🔑 NGUYÊN TẮC:
- Tiêu đề: gây tò mò, có số liệu hoặc câu hỏi
- Không viết lại slide deck — phải có góc nhìn mới, ví dụ thực tế
- Mỗi bài: 800-1500 từ, đọc trong 5-8 phút
- Kết thúc bằng CTA gắn với khóa học
```

---

## TEMPLATE 6: Tạo Video Script Outline

```
Bạn là Instructional Video Designer.

Hãy tạo OUTLINE KỊCH BẢN VIDEO cho:

📌 THÔNG TIN:
- Tên video: [TÊN]
- Chương thuộc về: [N]
- Loại video: [Intro / Concept / Demo / Case Study / Recap]
- Thời lượng target: [N] phút
- Presenter style: [Talking head / Screen recording / Animation / Voiceover only]

📋 OUTLINE CẦN CÓ:
[00:00-00:30] HOOK — Câu hỏi kích thích hoặc pain point
[00:30-XX:XX] INTRO — Giới thiệu topic + mục tiêu video
[XX:XX-XX:XX] MAIN CONTENT — Chia 3-5 sections, mỗi section:
  - Key message (1 câu)
  - Nội dung trình bày
  - Visual cần dùng (slide / demo / chart)
  - Transition sang phần sau
[XX:XX-XX:XX] DEMO (nếu có) — Step-by-step actions cần thực hiện
[XX:XX-XX:XX] SUMMARY — 3 key takeaways dạng bullet
[XX:XX-END] CTA — Hướng dẫn bước tiếp theo (quiz / bài tập)

🎨 VISUAL NOTES:
- Highlight: những concept quan trọng cần zoom/arrow
- B-roll suggestions: screenshot, data viz, real-world example
- Lower third: definitions hoặc key terms
```

---

## TEMPLATE 7: Customize Existing Course (Nâng cấp khóa cũ)

```
Bạn là AI Curriculum Optimizer.

Tôi có 1 khóa học cũ cần NÂNG CẤP. Hãy phân tích và đề xuất:

📌 THÔNG TIN KHÓA CŨ:
- Tên: [TÊN CŨ]
- Số module: [N]
- Được tạo: [NĂM]
- Vấn đề hiện tại: [Completion rate thấp / Content outdated / Quiz quá khó / Thiếu lab]

📊 PHÂN TÍCH CẦN THỰC HIỆN:
1. GAP ANALYSIS: So sánh nội dung hiện tại vs skills thị trường đang cần
2. CONTENT AUDIT: 
   - Keep: nội dung vẫn còn giá trị
   - Update: nội dung cần refresh
   - Remove: nội dung outdated hoặc redundant
   - Add: nội dung mới cần bổ sung
3. STRUCTURE REVIEW: Thứ tự module có logic không?
4. ENGAGEMENT REVIEW: Có đủ interactive elements không?

📋 OUTPUT:
- Revised Course Outline với track changes
- List of specific changes + rationale
- New quiz questions cho phần content mới
- Updated capstone project (nếu cần)
- Estimated effort để implement changes
```

---

## 🚀 Quick Reference — Chọn Template theo Tình Huống

| Tình huống | Template |
|-----------|----------|
| Khách hàng/học viên cần khóa mới từ đầu | #1 Full Program |
| Cần chi tiết hóa 1 buổi học cụ thể | #2 Single Chapter |
| Chỉ cần tạo bộ câu hỏi | #3 Quiz |
| Thiết kế bài thi cuối khóa | #4 Capstone |
| Lên kế hoạch content marketing khóa học | #5 Blog Plan |
| Cần script cho video e-learning | #6 Video Script |
| Refresh khóa học cũ lỗi thời | #7 Customize |

---

## 💡 Tips Khi Dùng Templates

1. **Fill đầy đủ [brackets]** trước khi gửi — thiếu thông tin → output generic
2. **Attach file mẫu** nếu có (chương trình cũ, dataset sample, brand guideline)
3. **Chỉ định learner persona cụ thể** → dùng tên từ learner-personas.md
4. **Review output** với checklist trong SKILL.md trước khi gửi cho client
5. **Iterate**: Sinh draft 1 → feedback → refine → final output
