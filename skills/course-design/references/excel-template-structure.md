# 📊 Excel Template Structure — Curriculum_Template.xlsx

## Đọc workbook cũ và xuất CSV

Luồng tương thích dùng Python với openpyxl trong requirements-authoring.txt. Chạy từ gốc bản cài:

    python -B scripts/curriculum_workbook.py validate course.xlsx
    python -B scripts/curriculum_workbook.py export-quiz course.xlsx --workspace path/to/workspace --output quiz.csv

Với bản cài chỉ chứa các thư mục skill, dùng đường dẫn skills/course-design/scripts/curriculum_workbook.py thay cho scripts/curriculum_workbook.py. Giữ các tham số và trỏ workbook về vùng dữ liệu của bạn.

Lệnh kiểm chấp nhận bảy sheet theo thứ tự trong tài liệu này, thêm FLASHCARD cuối nếu có. Lệnh đối chiếu cột, ô bắt buộc, mã duy nhất, chương liên quan, tham chiếu từ chương đến blog/video và thang điểm dự án. CHAPTER cần ít nhất một dòng. Các dòng tổng kết tỷ lệ đã đặt cuối QUIZ được giữ trong workbook. Công thức QUIZ_STATS được giữ nguyên.

Với câu một hoặc nhiều lựa chọn, giá trị đúng phải trỏ vào phương án đã điền. Câu đúng/sai cần đáp án dạng chữ, câu sắp xếp cần danh sách mục, câu ghép đôi cần hai danh sách cùng độ dài, và câu điền từ cần Fill_Answer. Dấu chấm phẩy phân tách mục hoặc mã lựa chọn.

Lệnh xuất lấy đúng thứ tự và giá trị của 18 cột câu hỏi, gồm đáp án và giải thích, cho giảng viên ánh xạ vào hệ quản lý học tập (LMS) theo định dạng hệ đó yêu cầu. Tệp CSV dùng UTF-8 có dấu nhận diện đầu tệp. Kiểm quyền chia sẻ vì CSV có đáp án. Lệnh xuất đọc các dòng câu hỏi theo thứ tự trong workbook, kể cả dòng đang ẩn hoặc lọc. Công thức, lỗi Excel và văn bản trông như công thức làm lệnh báo vị trí để người soạn rà lại. Hãy chọn tên đích chưa có. Workbook nguồn được mở chỉ đọc. Khi đã chọn workspace hoặc có cấu hình trạm OpcOS, tên CSV tương đối tính từ thư mục assessments được phân giải.

## Mục lục

- 📁 File Naming Convention
- SHEET 1: CHAPTER (Chương Học)
- SHEET 2: BLOG (Bài Viết Bổ Trợ)
- SHEET 3: VIDEO (Nội Dung Video E-Learning)
- SHEET 4: CAPSTONE (Dự Án Cuối Khóa)
- SHEET 5: QUIZ (Ngân Hàng Câu Hỏi)
- SHEET 6: FLASHCARD (Thẻ Ghi Nhớ, tuỳ chọn)
- 🎨 Workbook-Level Settings
- ✅ Checklist Excel Trước Khi Xuất
> Hướng dẫn chi tiết năm sheet nội dung và các sheet bổ trợ trong workbook. AI phải tuân thủ đúng column names, data types, và validation rules để đảm bảo compatibility với LMS import và review workflow.

---

## 📁 File Naming Convention
```
Curriculum_[TênKhóa]_v[X.X].xlsx
Ví dụ: Curriculum_PowerBI_Foundation_v1.0.xlsx
       Curriculum_DataGovernance_Corp_v2.1.xlsx
```

---

## SHEET 1: CHAPTER (Chương Học)
**Tab color: Blue** (#1F4E79)

### Column Structure
| Cột | Tên Cột | Data Type | Bắt Buộc | Mô Tả | Ví Dụ |
|-----|---------|----------|---------|-------|-------|
| A | Chapter_ID | Text | ✅ | Mã chương: CH01, CH02... | CH01 |
| B | Chapter_Name | Text | ✅ | Tên chương học | Giới thiệu Power BI |
| C | Part/Section | Text | ⬜ | Phần lớn (nếu có) | Phần 1: Foundation |
| D | Duration_Min | Number | ✅ | Thời lượng (phút) | 90 |
| E | Bloom_Level | Text | ✅ | Bloom taxonomy level | L2-L4 |
| F | Learning_Objectives | Text | ✅ | Mục tiêu học (dùng Bloom verbs) | Học viên có thể xây dựng... |
| G | Key_Concepts | Text | ✅ | Các khái niệm chính (phân cách bằng ;) | Dashboard; Report; Visual |
| H | Main_Content | Text | ✅ | Nội dung chính theo outline | 1. Intro (15p)\n2. Demo (30p)... |
| I | Activities | Text | ✅ | Hoạt động: Demo/Lab/Discussion | Hands-on Lab + Case Study |
| J | Exercises | Text | ✅ | Mô tả bài tập | Tạo bar chart từ dataset mẫu |
| K | Supporting_Blog | Text | ⬜ | ID blog liên quan | BL01, BL02 |
| L | Supporting_Video | Text | ⬜ | ID video liên quan | VD01 |
| M | Dataset_File | Text | ⬜ | Tên file dataset đính kèm | Sales_Data_2024.xlsx |
| N | Tools_Required | Text | ✅ | Công cụ cần chuẩn bị | Power BI Desktop, Excel |
| O | Notes | Text | ⬜ | Ghi chú thêm cho instructor | |

### Validation Rules
- `Chapter_ID`: Unique, format CH01-CH99
- `Duration_Min`: Số nguyên, 30-240
- `Bloom_Level`: Dropdown: L1, L2, L3, L4, L5, L6, L2-L4, L3-L5...
- `Activities`: Dropdown: Lecture, Lab, Demo, Workshop, Case Study, Discussion, Mixed

### Formatting
- Row 1: Header, Blue fill (#1F4E79), White text, Bold
- Row 2+: Alternating White / Light Blue (#D6E4F0)
- Freeze panes: Row 1 (header)
- Column widths: A(8), B(25), C(15), D(10), E(12), F(40), G(25), H(50), I(20), J(40)...

---

## SHEET 2: BLOG (Bài Viết Bổ Trợ)
**Tab color: Green** (#375623)

### Column Structure
| Cột | Tên Cột | Data Type | Bắt Buộc | Mô Tả | Ví Dụ |
|-----|---------|----------|---------|-------|-------|
| A | Blog_ID | Text | ✅ | Mã blog: BL01, BL02... | BL01 |
| B | Related_Chapter | Text | ✅ | Chapter_ID liên quan | CH02 |
| C | Blog_Title | Text | ✅ | Tiêu đề bài blog (catchy) | 5 lý do Power BI thay thế Excel |
| D | Blog_Type | Text | ✅ | Pre-reading/Deep-dive/Case Study | Pre-reading |
| E | Summary | Text | ✅ | Tóm tắt 2-3 câu | Bài viết giải thích... |
| F | Target_Reader | Text | ✅ | Ai nên đọc bài này | Data Analyst, Business User |
| G | Estimated_ReadTime | Number | ✅ | Thời gian đọc (phút) | 7 |
| H | Word_Count | Number | ⬜ | Số từ ước tính | 1200 |
| I | Outline_H2 | Text | ✅ | Outline các heading H2 (;-separated) | Vấn đề; Giải pháp; Case Study; Tips |
| J | Key_Points | Text | ✅ | 3-5 key takeaways | 1. Power BI real-time\n2. DAX... |
| K | Writing_Prompt | Text | ✅ | Prompt đầy đủ để AI viết bài | Viết bài blog 1000 từ về... |
| L | Call_To_Action | Text | ✅ | CTA cuối bài | Đăng ký khóa học... |
| M | Platform | Text | ✅ | Nơi đăng | LMS của {organization} / LinkedIn / Website |
| N | Status | Text | ✅ | Trạng thái | Draft / Review / Published |
| O | URL | Text | ⬜ | Link khi đã published | https://... |

### Validation Rules
- `Blog_ID`: Unique, format BL01-BL99
- `Blog_Type`: Dropdown: Pre-reading, Deep-dive, Case Study, Tutorial, Resource
- `Estimated_ReadTime`: 3-20 phút
- `Status`: Dropdown: Draft, Review, Published

---

## SHEET 3: VIDEO (Nội Dung Video E-Learning)
**Tab color: Orange** (#C55A11)

### Column Structure
| Cột | Tên Cột | Data Type | Bắt Buộc | Mô Tả | Ví Dụ |
|-----|---------|----------|---------|-------|-------|
| A | Video_ID | Text | ✅ | Mã video: VD01, VD02... | VD01 |
| B | Related_Chapter | Text | ✅ | Chapter_ID liên quan | CH01 |
| C | Video_Title | Text | ✅ | Tên video | Power BI Interface Tour |
| D | Video_Type | Text | ✅ | Loại video | Demo |
| E | Duration_Min | Number | ✅ | Thời lượng (phút) | 12 |
| F | Presenter_Style | Text | ✅ | Cách quay | Screen recording |
| G | Content_Summary | Text | ✅ | Nội dung tóm tắt | Video hướng dẫn... |
| H | Script_Outline | Text | ✅ | Kịch bản theo timestamp | [00:00] Hook\n[00:30] Intro... |
| I | Key_Sections | Text | ✅ | Các phần chính (;-separated) | Intro; Demo; Summary |
| J | Visual_Notes | Text | ⬜ | Ghi chú về visuals cần dùng | Zoom vào menu, Arrow highlight |
| K | Software_Tools | Text | ✅ | Công cụ demo trong video | Power BI Desktop v2024 |
| L | Dataset_Used | Text | ⬜ | Dataset dùng trong video | AdventureWorks.xlsx |
| M | Production_Notes | Text | ⬜ | Ghi chú sản xuất | Record 1080p, subtitle tiếng Việt |
| N | Status | Text | ✅ | Trạng thái | Script / Recording / Edit / Done |
| O | Video_URL | Text | ⬜ | Link khi đã upload | https://youtube.com/... |

### Validation Rules
- `Video_Type`: Dropdown: Intro, Concept, Demo, Tutorial, Case Study, Recap, Interview
- `Presenter_Style`: Dropdown: Screen recording, Talking head, Both, Animation, Voiceover
- `Duration_Min`: 1-20 phút
- `Status`: Dropdown: Script, Recording, Editing, Review, Done

---

## SHEET 4: CAPSTONE (Dự Án Cuối Khóa)
**Tab color: Purple** (#7030A0)

### Column Structure
| Cột | Tên Cột | Data Type | Bắt Buộc | Mô Tả | Ví Dụ |
|-----|---------|----------|---------|-------|-------|
| A | Capstone_ID | Text | ✅ | Mã capstone: CP01 | CP01 |
| B | Project_Name | Text | ✅ | Tên dự án (catchy) | Sales Analytics Dashboard |
| C | Business_Context | Text | ✅ | Mô tả bối cảnh kinh doanh | Công ty XYZ cần phân tích... |
| D | Objective | Text | ✅ | Mục tiêu dự án | Xây dựng dashboard doanh thu... |
| E | Duration_Hours | Number | ✅ | Thời gian thực hiện (giờ) | 4 |
| F | Submission_Format | Text | ✅ | Hình thức nộp | .pbix + PDF screenshots |
| G | Dataset_Description | Text | ✅ | Mô tả dataset cung cấp | 3 bảng: Sales, Product, Region |
| H | Dataset_Schema | Text | ✅ | Schema chi tiết | Sales: OrderID, Date, Amount... |
| I | Dataset_File | Text | ✅ | Tên file dataset | Capstone_Dataset.xlsx |
| J | Required_Tasks | Text | ✅ | Các task bắt buộc (numbered) | 1. Tạo data model\n2. Viết 3 DAX... |
| K | Bonus_Tasks | Text | ⬜ | Task nâng cao | 1. Thêm RLS\n2. Mobile layout |
| L | Rubric_Functionality | Text | ✅ | Tiêu chí đánh giá: Functionality | Hoàn thành tất cả tasks (3đ)... |
| M | Rubric_Design | Text | ✅ | Tiêu chí đánh giá: Design/UX | Dashboard đẹp, dễ đọc (3đ)... |
| N | Rubric_Accuracy | Text | ✅ | Tiêu chí đánh giá: Accuracy | Số liệu chính xác (3đ)... |
| O | Rubric_Innovation | Text | ✅ | Tiêu chí đánh giá: Innovation | Có giải pháp sáng tạo (3đ)... |
| P | Pass_Score | Number | ✅ | Điểm tối thiểu để pass | 10 |
| Q | Max_Score | Number | ✅ | Điểm tối đa | 16 |
| R | Deadline | Text | ⬜ | Thời hạn nộp | Buổi 8 hoặc 7 ngày sau buổi 7 |
| S | Sample_Output | Text | ⬜ | Link/mô tả output mẫu | dashboard_sample.pdf |

---

## SHEET 5: QUIZ (Ngân Hàng Câu Hỏi)
**Tab color: Red** (#C00000)

### Column Structure
| Cột | Tên Cột | Data Type | Bắt Buộc | Mô Tả | Ví Dụ |
|-----|---------|----------|---------|-------|-------|
| A | Quiz_ID | Text | ✅ | Mã câu hỏi: QZ001 | QZ001 |
| B | Related_Chapter | Text | ✅ | Chapter_ID | CH02 |
| C | Quiz_Type | Text | ✅ | Loại câu hỏi | SC |
| D | Bloom_Level | Text | ✅ | Bloom level của câu hỏi | L3 |
| E | Difficulty | Text | ✅ | Độ khó | Medium |
| F | Question | Text | ✅ | Nội dung câu hỏi | Power BI dùng ngôn ngữ gì...? |
| G | Option_A | Text | ⬜ | Đáp án A (SC/MC) | DAX |
| H | Option_B | Text | ⬜ | Đáp án B | MDX |
| I | Option_C | Text | ⬜ | Đáp án C | SQL |
| J | Option_D | Text | ⬜ | Đáp án D | Python |
| K | Correct_Answer | Text | ✅ | Đáp án đúng | A (hoặc A;C cho MC) |
| L | Explanation | Text | ✅ | Giải thích đáp án đúng VÀ sai | DAX đúng vì... MDX sai vì... |
| M | Ordering_Items | Text | ⬜ | Các items cần sắp xếp (TF/Ordering) | Bước 1; Bước 2; Bước 3 |
| N | Matching_Left | Text | ⬜ | Cột trái (Matching) | Term A; Term B; Term C |
| O | Matching_Right | Text | ⬜ | Cột phải (Matching) | Def A; Def B; Def C |
| P | Fill_Answer | Text | ⬜ | Đáp án cho fill-in | calculated column |
| Q | Time_Limit_Sec | Number | ⬜ | Giới hạn thời gian (giây) | 45 |
| R | Tags | Text | ⬜ | Tags phân loại | DAX; Measure; Calculation |

### Validation Rules
- `Quiz_Type`: Dropdown: **SC, MC, TF, Ordering, Matching, Fill**
- `Difficulty`: Dropdown: Easy, Medium, Hard
- `Bloom_Level`: Dropdown: L1, L2, L3, L4, L5, L6
- `Correct_Answer` cho MC: Nhiều đáp án phân cách bằng ";" (VD: "A;C")

### Quiz Ratio Validation Formula (thêm ở bottom của sheet)
```
Tổng câu hỏi: =COUNTA(A:A)-1
SC count: =COUNTIF(C:C,"SC")
SC %: =SC_count/Total → Target: 30%
MC count: =COUNTIF(C:C,"MC") → Target: 30%
TF count: =COUNTIF(C:C,"TF") → Target: 20%
Ordering: =COUNTIF(C:C,"Ordering") → Target: 5%
Matching: =COUNTIF(C:C,"Matching") → Target: 10%
Fill: =COUNTIF(C:C,"Fill") → Target: 5%
```

---

## SHEET 6: FLASHCARD (Thẻ Ghi Nhớ, tuỳ chọn)
Sinh bằng `../../exam-design/scripts/flashcards.py build` (xem `exam-design/SKILL.md`); không bắt buộc với mọi khoá.

### Column Structure
| Cột | Tên Cột | Data Type | Bắt Buộc | Mô Tả | Ví Dụ |
|-----|---------|----------|---------|-------|-------|
| A | Card_ID | Text | ✅ | Mã thẻ, duy nhất | FC001 |
| B | Front | Text | ✅ | Mặt trước (câu hỏi gợi nhớ) | Hàm CALCULATE làm gì? |
| C | Back | Text | ✅ | Mặt sau (đáp án ngắn) | Đổi ngữ cảnh lọc |
| D | Concept | Text | | Khái niệm liên quan | DAX cơ bản |
| E | Source | Text | | Nguồn `<tệp>:<mục>` hoặc `chưa có nguồn` | bai-04.md:mục 1 |
| F | Difficulty | Text | | Độ khó | Easy / Medium / Hard |
| G | Next_Review | Text | ✅ | Ngày ôn kế, ISO `YYYY-MM-DD` | 2026-12-05 |

---

## 🎨 Workbook-Level Settings

### Sheet Order (bắt buộc)
1. **README** ← thêm 1 sheet đầu giải thích cách dùng file
2. **CHAPTER** (Blue tab)
3. **BLOG** (Green tab)
4. **VIDEO** (Orange tab)
5. **CAPSTONE** (Purple tab)
6. **QUIZ** (Red tab)
7. **QUIZ_STATS** ← sheet tự động tính quiz ratio
8. **FLASHCARD** ← tuỳ chọn, chỉ khi khoá dùng thẻ ghi nhớ

### README Sheet Content
```
HƯỚNG DẪN SỬ DỤNG FILE CURRICULUM TEMPLATE
Tên khóa: [...]
Phiên bản: v[X.X] — [Ngày]
Tạo bởi: AI Curriculum Designer

SHEETS:
- CHAPTER: Nội dung từng chương học
- BLOG: Danh sách bài viết bổ trợ  
- VIDEO: Kịch bản và thông tin video
- CAPSTONE: Chi tiết dự án cuối khóa
- QUIZ: Ngân hàng câu hỏi đầy đủ

CHUẨN BỊ DỮ LIỆU CHO LMS:
- Xuất QUIZ thành CSV để giảng viên ánh xạ theo định dạng của LMS đang dùng
- Cột màu vàng: required fields
- Cột màu xanh nhạt: optional fields
```

### QUIZ_STATS Sheet
```
| Metric | Count | Percentage | Target | Status |
| Total Questions | [formula] | 100% | ≥20 | ✅/❌ |
| Single Choice | [formula] | [%] | 30% | ✅/❌ |
| Multiple Choice | [formula] | [%] | 30% | ✅/❌ |
| True/False | [formula] | [%] | 20% | ✅/❌ |
| Ordering | [formula] | [%] | 5% | ✅/❌ |
| Matching | [formula] | [%] | 10% | ✅/❌ |
| Fill-in-blank | [formula] | [%] | 5% | ✅/❌ |
```

---

## ✅ Checklist Excel Trước Khi Xuất

- [ ] 5 sheets đầy đủ (CHAPTER, BLOG, VIDEO, CAPSTONE, QUIZ)
- [ ] Sheet README có thông tin khóa học
- [ ] Tất cả cột bắt buộc (✅) được điền đầy đủ
- [ ] Không có ô trống ở cột bắt buộc
- [ ] Quiz ratio đúng (kiểm tra QUIZ_STATS sheet)
- [ ] Chapter_ID, Blog_ID, Video_ID unique và nhất quán
- [ ] Related_Chapter trong BLOG/VIDEO/QUIZ match với Chapter_ID
- [ ] Rubric trong CAPSTONE có đủ 4 tiêu chí
- [ ] File name đúng: Curriculum_[TênKhóa]_v[X.X].xlsx
