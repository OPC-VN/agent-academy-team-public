
## Mục lục

- Pattern công việc lặp lại cần tối ưu
- Quy tắc tùy biến theo loại chương trình
- Chuẩn thiết kế bài tập thực hành
- Output format ưa dùng
- Công cụ và miền kiến thức xuất hiện thường xuyên
- Nên / Không nên
## Pattern công việc lặp lại cần tối ưu

### 1. Thiết kế/chỉnh sửa chương trình đào tạo
- Tạo khóa học mới theo số buổi/chương
- Customize từ tài liệu mẫu của `{organization}`
- Xuất Word/Excel hoàn chỉnh
- Có intro, structure, chapter detail, blog/video, capstone, quiz

### 2. Sinh ngân hàng câu hỏi theo slide/tài liệu
- Single choice, multiple choice, true/false, matching, ordering, fill
- Bám sát nội dung slide
- Có hint, explanation, mapping slide/chương
- Random vị trí đáp án đúng khi phù hợp

### 3. Xây rubric/capstone/assessment
- Phân nhóm tiêu chí theo tầm quan trọng
- Có thang điểm, mô tả yêu cầu, điều kiện đạt/chưa đạt

### 4. Soạn nội dung giảng dạy và transcript
- Viết lời giảng cho từng slide
- Dễ hiểu, có logic, có flow văn nói
- Có thể ghép thành transcript hoàn chỉnh

### 5. Sinh prompt visual/infographic
- Prompt rõ bố cục, icon, bảng, luồng mũi tên
- Ưu tiên tiếng Việt khi phục vụ học viên nội địa

### 6. Chuẩn hóa HTML/email/nội dung học tập số
- HTML hiện đại, sạch, tone công nghệ
- Có header, section, highlight box, CTA/footer
- Có thể dùng ngay trong n8n hoặc automation

## Quy tắc tùy biến theo loại chương trình

### A. Khóa kỹ năng kỹ thuật
Ví dụ: SQL, Power BI, Python, Excel, Fabric
- Tỷ lệ gợi ý: 30% lý thuyết / 70% thực hành
- Mỗi kiến thức cần có bài tập áp dụng ngay trong buổi
- Nên có mini lab hoặc capstone cuối khóa

### B. Khóa đào tạo doanh nghiệp
Ví dụ: Banking, HR, Data Governance, Data Quality
- Tỷ lệ gợi ý: 40% lý thuyết / 40% case / 20% thảo luận
- Ưu tiên case theo ngành và bài toán thật
- Có output dùng ngay cho tổ chức nếu có thể

### C. Onboarding / Career Framework
- Chia theo level: Fresher → Junior → Mid → Senior → Lead → Manager
- Mỗi level phải có: năng lực, nội dung học, tiêu chí đánh giá, timeline

### D. Workshop / Masterclass ngắn
- Một chủ đề trọng tâm
- Học xong phải có sản phẩm hoặc output ngay
- Không nhồi nhét quá nhiều lý thuyết

### E. E-learning / self-paced
- Module nhỏ, học độc lập được
- Có video + reading + quiz + bài tập
- Có khả năng tách nhỏ thành blog, social snippets, video script
- Nên có portfolio output để học viên showcase

## Chuẩn thiết kế bài tập thực hành

Bài tập tốt cần:
1. Gần với công việc thật
2. Có mức độ tăng dần
3. Có dữ liệu/tệp mẫu để bắt đầu nhanh
4. Có tiêu chí đầu ra rõ ràng
5. Có phần mở rộng cho học viên nhanh

Ví dụ theo ngữ cảnh:
- SQL: truy vấn top khách hàng / tăng trưởng / cohort
- Power BI: dashboard theo bộ KPI và visual bắt buộc
- Data Analytics: phân tích dữ liệu và rút ra insight hành động
- BA/PM: viết BRD/SRS, vẽ flow, thiết kế ERD
- AI/Automation: thiết kế prompt chain hoặc workflow tự động hóa

## Output format ưa dùng

| Format | Dùng khi nào |
|---|---|
| Markdown có cấu trúc | Phác thảo nhanh, review nội bộ |
| Word (.docx) | Bàn giao chính thức, transcript, curriculum detail |
| Excel (.xlsx) | Curriculum sheet, question bank, rubric, data dictionary |
| HTML một file | Email, practice app, microsite, UI demo |
| Prompt template | Dùng tiếp với Gemini, ChatGPT, Stitch, Make, n8n |

## Công cụ và miền kiến thức xuất hiện thường xuyên

### Công cụ
- Excel
- Power Query
- Power Pivot
- Power BI
- DAX
- SQL Server
- Azure Data Studio
- Python
- Google Colab
- Pandas / NumPy / Matplotlib / scikit-learn / Statsmodels
- R / Posit Cloud
- Microsoft Fabric
- Power Platform / Power Apps / Power Automate / SharePoint
- Figma
- PowerPoint
- n8n / Make
- Gemini / ChatGPT / NotebookLM / Claude / Anti-gravity

### Miền kiến thức
- Growth Analytics / AARRR / North Star / ICE / OKR-KPI
- Data Governance / Data Stewardship / Data Quality Management
- AI / Vibe-Working / Vibe-Coding / AI tools
- Big Data / Spark / Kafka / Lakehouse / Pipeline
- IT BA / BRD / SRS / FRD / Use Case / ERD / Mockup
- Report Design / Data Visualization / Storytelling / Slide Design
- Data Analytics Framework (khung riêng của `{organization}`, nếu có): Key Objective, Data Dictionary, Key Analysis, Key Report, Timeline Flowchart

## Nên / Không nên

### Nên
- Bắt đầu từ “học xong làm được gì”
- Dùng dữ liệu thật hoặc case thật
- Tạo quick win ở giai đoạn đầu khóa học
- Thiết kế nội dung có thể chuyển thành nhiều định dạng khác nhau
- Ưu tiên nội dung dùng được ngay cho doanh nghiệp

### Không nên
- Copy nguyên giáo trình mẫu mà không tùy biến
- Nhồi quá nhiều nội dung trong một buổi
- Dạy công cụ trước khi làm rõ tư duy và bài toán
- Tạo câu hỏi không bám tài liệu gốc
- Thiết kế course mà thiếu bài tập, output hoặc tiêu chí đánh giá

