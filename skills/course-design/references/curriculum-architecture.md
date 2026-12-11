## Chuẩn kiến trúc khóa học

### Cấp độ khóa học

```text
Tên khóa học
├── Giới thiệu chương trình
│   ├── Mục tiêu tổng thể
│   ├── Đối tượng học viên
│   ├── Điều kiện đầu vào
│   └── Thời lượng / hình thức học
├── Chương 1: Nền tảng
├── Chương 2: Kiến thức lõi
├── Chương 3: Thực hành ứng dụng
├── Chương N: Nâng cao / tích hợp
├── Capstone Project
└── Đánh giá / chứng chỉ / tiêu chí hoàn thành
```

### Cấp độ bài học

Dùng vòng lặp:
**Mở vấn đề → Giải thích → Thực hành → Đánh giá nhanh**

| Giai đoạn | Mục tiêu | Gợi ý thời lượng |
|---|---|---:|
| Mở vấn đề | Hook bằng case, câu hỏi, insight, demo | 5-10 phút |
| Giải thích | Truyền đạt khái niệm/công cụ/tư duy | 15-25 phút |
| Thực hành | Làm bài có hướng dẫn rồi tự làm | 15-30 phút |
| Đánh giá nhanh | Quiz, phản biện, reflection, checkpoint | 5-10 phút |

## Chuẩn viết mục tiêu học tập

Ưu tiên động từ hành động theo Bloom:
- Nhớ: liệt kê, nhận diện, mô tả
- Hiểu: giải thích, so sánh, tóm tắt
- Áp dụng: sử dụng, xây dựng, tính toán
- Phân tích: phân tích, phân loại, đánh giá nguyên nhân
- Đánh giá: phản biện, lựa chọn, đề xuất
- Sáng tạo: thiết kế, xây dựng, hoàn thiện

Ví dụ tốt:
- "Viết được truy vấn SQL để tính doanh thu theo tháng"
- "Thiết kế được dashboard Power BI theo yêu cầu nghiệp vụ"
- "Xây dựng được Data Quality Framework cho doanh nghiệp"

Ví dụ yếu:
- "Hiểu về SQL"
- "Biết về Power BI"

(Bậc Bloom đầy đủ và động từ: `../../instructional-design-frameworks/references/blooms-taxonomy.md`; quy tắc tối thiểu 3 mục tiêu mỗi chương: `curriculum-standards.md`.)

## Chuẩn output của curriculum hoàn chỉnh (bản tối thiểu)

Khi người dùng yêu cầu curriculum hoàn chỉnh, ưu tiên sinh **2 output chính**. Đặc tả đầy đủ (cột, kiểu dữ liệu, số sheet/phần, rubric): `deliverable-spec.md`.

### 1. Excel – Curriculum Template — 5 sheet nội dung, cột tối thiểu

| Sheet | Cột chuẩn tối thiểu |
|---|---|
| Chapter | Tên chương · Mục tiêu · Nội dung chính · Hoạt động · Bài tập |
| Blog | Chủ đề · Tóm tắt · Prompt gợi ý |
| Video | Tên video · Nội dung · Outline kịch bản |
| Capstone | Tên dự án · Mục tiêu · Yêu cầu · Các bước · Dữ liệu mẫu |
| Quiz | Loại câu hỏi · Nội dung · Lựa chọn · Đáp án · Gợi ý · Giải thích |

### 2. Word – Curriculum Detail — tối thiểu 6 nhóm nội dung

Giới thiệu chương trình · Cấu trúc chương trình · Chi tiết từng chương · Blog & Video bổ trợ · Capstone Project · Quiz / Đánh giá.

## Tỷ lệ quiz chuẩn

Khi người dùng yêu cầu quiz theo chuẩn của curriculum, dùng profile "Architecture" trong `../../exam-design/references/quiz-ratio-profiles.md` (đa dạng loại: SC 30 / MC 30 / TF 20 / Ordering 5 / Matching 10 / Fill 5; hoặc chỉ SC 80 / TF 20). Đó là nơi duy nhất ghi các bộ tỷ lệ quiz, kèm khi nào dùng bộ nào.
Nếu người dùng yêu cầu số lượng câu cụ thể, tính lại phân bổ sao cho gần nhất và hợp lý.
