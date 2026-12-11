---
schema_version: 1
course_id: ACADEMY-AIAG
revision: 1
status: approved
---

## Khung khóa

Tên khóa: Ứng dụng AI Agent với Gemini và Antigravity
Đối tượng: Giảng viên, người thiết kế học liệu hoặc nhân sự mới dùng AI Agent, biết tạo thư mục và mở tệp trên trình duyệt
Tổng phút: 150

## Mục tiêu

| Mã | Mục tiêu | Minh chứng |
|---|---|---|
| LO01 | Chuyển một nhu cầu rà giáo án thành năm quy tắc có thể kiểm bằng Gemini | Bản đặc tả R1–R5 được người học rà thủ công |
| LO02 | Tạo bộ ca kiểm gồm đầu vào và kết quả mong đợi | Bảng ca T1–T6 được duyệt trước khi giao cho agent |
| LO03 | Duyệt kế hoạch của Antigravity và tạo công cụ kiểm giáo án trong thư mục lab | Kế hoạch đã duyệt và tệp validator.html chạy cục bộ |
| LO04 | Chạy lại ca kiểm và giải thích một lỗi hoặc một rủi ro còn lại | Bảng kết quả, minh chứng và quyết định bàn giao |

## Bản đồ buổi

| Mã | Tên buổi | Phút | Mục tiêu |
|---|---|---:|---|
| S01 | Dùng Gemini để chốt yêu cầu và ca kiểm | 75 | LO01, LO02 |
| S02 | Dựng và kiểm công cụ bằng Antigravity | 75 | LO03, LO04 |

## Kịch bản từng buổi

### S01 — Dùng Gemini để chốt yêu cầu và ca kiểm

| Phút | Hoạt động | Mục tiêu | Kiểm hiểu |
|---|---|---|---|
| 8 | Đối chiếu giáo án đúng và giáo án lệch tổng thời lượng | LO01 | Nêu một lỗi có thể kiểm bằng quy tắc |
| 12 | Tách dữ liệu đầu vào, yêu cầu và tiêu chí đạt | LO01 | Viết một quy tắc có đầu vào và kết quả |
| 18 | Dùng Gemini chuyển brief thành bảng R1–R5 và T1–T6 | LO01, LO02 | Chỉ ra một giả định của Gemini cần người học duyệt |
| 22 | Thực hành theo cặp và chạy tay các ca kiểm | LO02 | Mỗi ca có thay đổi, kết quả và mã lỗi dự kiến |
| 10 | Đổi bài để kiểm điều kiện biên và hoàn tất bàn giao | LO01, LO02 | Đặc tả không mở rộng phạm vi ngoài dữ liệu mẫu |
| 5 | Nộp đặc tả và bảng ca kiểm | LO02 | Đủ một ca đạt và năm ca không đạt |

### S02 — Dựng và kiểm công cụ bằng Antigravity

| Phút | Hoạt động | Mục tiêu | Kiểm hiểu |
|---|---|---|---|
| 8 | Nhắc lại kết quả mong đợi và điều kiện dừng | LO03 | Chỉ đúng hai sản phẩm từ buổi một |
| 12 | Chọn thư mục lab và duyệt kế hoạch trước mọi thao tác ghi | LO03 | Giải thích vì sao không cần mạng, tài khoản API hoặc dữ liệu lớp thật |
| 15 | Quan sát cách giao việc và rà tệp đã thay đổi | LO03 | Xác nhận đầu ra là validator.html |
| 25 | Dựng công cụ và chạy sáu ca kiểm trong trình duyệt | LO03, LO04 | So sánh kết quả thực tế với cột mong đợi |
| 10 | Yêu cầu một bản sửa nhỏ khi lệch rồi chạy lại ca liên quan | LO04 | Ghi trước, sau và ca hồi quy T1 |
| 5 | Nộp công cụ, kết quả và quyết định bàn giao | LO04 | Ghi rõ một giới hạn của công cụ |

## Học liệu dẫn xuất

### Đề cương .docx

Tóm tắt mục tiêu, đồ dùng, hai buổi và sản phẩm cần nộp.

### Giáo án .docx

Kịch bản giảng viên chi tiết, chia phút, prompt, quy tắc, bảng ca kiểm, hướng dẫn xử lý lệch và rubric.

### Phiếu thực hành .docx

Bối cảnh: Người duyệt giáo án cần kiểm năm điều kiện cấu trúc trước khi đọc sâu nội dung.
Chuẩn bị: Dữ liệu JSON mẫu, Gemini, Google Antigravity và trình duyệt.
Các bước: Chốt đặc tả, tự kiểm kết quả Gemini, duyệt kế hoạch Antigravity, dựng validator.html, chạy lại sáu ca.
Đầu ra: Đặc tả, validator.html và bảng đối chiếu mong đợi với thực tế.
Tự kiểm: T1 đạt; T2–T6 bị từ chối đúng lý do; không có truy cập ngoài thư mục hoặc gửi dữ liệu.
Tham chiếu: Google Skills, Get Started with Google Antigravity (GSP1398), và Google Gemini Apps Help.

### Slide .pptx

Hai bộ slide có hình minh họa, màn kiểm tra và ghi chú trình bày đi theo kịch bản.

## Nguồn và phạm vi

- Nguồn chương trình: [Get Started with Google Antigravity, Google Skills](https://www.skills.google/focuses/163036?parent=catalog).
- Hướng dẫn công cụ: [Google Antigravity Docs](https://antigravity.google/docs/getting-started/) và [Gemini Apps Help](https://support.google.com/gemini/answer/14903178).
- Academy dùng cấu trúc học qua lab và duyệt kết quả từ nguồn công khai. Bài toán kiểm giáo án, dữ liệu JSON, slide và kịch bản do Academy soạn cho mẫu. Bản xem trước không cấp chứng nhận Google.
