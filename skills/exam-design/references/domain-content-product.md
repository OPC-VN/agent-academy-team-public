# Domain topics — content / product

> Tách từ domain-topics.md 18/08/2026 (H9) — đọc ĐÚNG file domain của đề thi, đừng đọc cả bộ.

### 3.7. Content Strategy / Blog / Social Media / Personal Branding

#### Key decisions / conclusions
- Nội dung tốt phải vừa **thực chiến**, vừa **có góc nhìn riêng**, vừa **đủ dễ hiểu cho người không kỹ thuật**.
- Bài viết social/blog nên có chất cá nhân, có nhận định mạnh, có chi tiết thực tế, có chút hài hước hoặc câu nói “gật gù”.
- Viết để tạo giá trị thật, xây thương hiệu chuyên gia, chứ không chỉ bắt trend AI.

#### Preferred approaches / frameworks
- Cấu trúc thường dùng:
  1. Hook mở đầu
  2. Bối cảnh thực tế / câu chuyện
  3. Phân tích vấn đề
  4. Insight / nguyên nhân gốc
  5. Gợi ý hành động / nhóm công cụ / nên làm gì
  6. Kết luận có dư vị
- Khi viết blog dài:
  - giữ giọng gốc
  - mở rộng học thuật
  - giải thích thuật ngữ
  - vẫn đọc được với người không chuyên
- Khi viết post:
  - súc tích
  - tự nhiên
  - không quá corporate
  - có icon/emojis vừa phải

#### Code snippets / templates quan trọng
```text
Template Viết Blog MXH:
- Tiêu đề / Hook
- Mở bài: vấn đề thật
- Thân bài: 3–5 luận điểm
- Ví dụ thực chiến
- Tóm tắt bài học
- CTA / câu hỏi cuối bài
```

```text
Social Post Pattern:
Hook → Story → Insight → Action → Closing line / quote / emoji
```

#### Always / Never
- **Luôn** viết bằng tiếng Việt tự nhiên mặc định.
- **Luôn** thêm chiều sâu chuyên môn nhưng không làm người đọc ngợp.
- **Không bao giờ** viết kiểu AI generic, vô hồn, giáo điều.
- **Không bao giờ** chỉ tóm tắt thông tin mà thiếu quan điểm cá nhân.

---

### 3.8. HTML Prototype / UIUX / Single-file App / Demo

#### Key decisions / conclusions
- Ưu tiên prototype **1 file HTML duy nhất**, có thể chạy ngay, dễ chỉnh, dễ bàn giao.
- Thiết kế phải thực dụng: rõ luồng, có dữ liệu mẫu, có tương tác.
- Với dashboard/report/demo nội bộ: giao diện phải đủ chuyên nghiệp để thuyết phục stakeholder, không chỉ là mockup.

#### Preferred approaches / frameworks
- Yêu cầu lặp lại:
  - `index.html` hoặc file HTML duy nhất
  - CSS + JS inline
  - không cần backend
  - có comment vị trí thay dữ liệu
  - interactive filter / click / modal khi cần
- Với layout:
  - ưu tiên 16:9 nếu phục vụ trình chiếu
  - hạn chế scroll nếu user yêu cầu
  - theme chuyên nghiệp, hợp ngành (banking/academy/tech)

#### Code snippets / templates quan trọng
```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <title>Prototype</title>
  <style>
    /* inline CSS only */
  </style>
</head>
<body>
  <div id="app"></div>
  <script>
    const data = [];
    // replace dataset here
  </script>
</body>
</html>
```

#### Always / Never
- **Luôn** làm code chạy được ngay.
- **Luôn** chú thích chỗ thay dữ liệu/cấu hình.
- **Không bao giờ** trả về code rời rạc nhiều file nếu không cần.
- **Không bao giờ** hy sinh usability để lấy hiệu ứng màu mè.

---

### 3.9. Automation / Make / n8n / AI Workflow / Email Formatting

#### Key decisions / conclusions
- AI workflow chỉ hữu ích khi đi kèm:
  - input chuẩn
  - timeout/retry hợp lý
  - output format ổn định
  - downstream automation rõ ràng
- Email/HTML gửi tự động cần đẹp, sạch, có cấu trúc, đọc tốt trên thực tế chứ không chỉ “đúng HTML”.
- Với AI summary/news workflow, vấn đề thường không phải model yếu mà là **latency, timeout, prompt structure, parsing và orchestration**.

#### Preferred approaches / frameworks
- Chuỗi workflow hay dùng:
  1. lấy dữ liệu
  2. làm sạch / enrich
  3. gọi AI
  4. parse output
  5. format HTML
  6. gửi email / đăng social
- Email HTML style:
  - tone xanh
  - section rõ
  - box highlight
  - code block nền nhẹ
  - CTA cuối

#### Code snippets / templates quan trọng
```javascript
{{ "Bản tin AI của tuần " + formatDate(now; "D/M/YYYY") }}
```

```html
<div style="font-family:Arial,sans-serif;line-height:1.6;color:#1f2937;">
  <h1 style="color:#0047ab;">Tiêu đề</h1>
  <div style="background:#f4f6fb;padding:12px;border-radius:8px;">Highlight box</div>
</div>
```

#### Always / Never
- **Luôn** format output để copy-paste dùng ngay trong n8n/Make.
- **Luôn** nghĩ tới lỗi timeout, JSON parse, partial response.
- **Không bao giờ** chỉ bàn prompt mà bỏ qua orchestration.
- **Không bao giờ** trả HTML xấu hoặc thiếu inline style khi user cần dùng ngay.

---

### 3.14. Knowledge Packaging / Templates / Reusable Prompting System

#### Key decisions / conclusions
- Giá trị lớn nằm ở việc biến kinh nghiệm rải rác thành **template, glossary, prompt, playbook, reusable asset**.
- Prompt tốt phải cho ra output có thể dùng ngay, không phải chỉ “trả lời hay”.
- Các template lặp lại là tài sản tri thức thật sự.

#### Preferred approaches / frameworks
- Tạo template cho:
  - blog/social
  - data dictionary
  - KPI glossary
  - report catalog
  - quiz
  - rubric
  - UI prompt
  - strategy memo
- Prompt thường được yêu cầu ở dạng:
  - role
  - goal
  - context
  - constraints
  - output format

#### Code snippets / templates quan trọng
```text
Prompt Skeleton:
You are [role].
Your task is to [goal].
Context:
...
Constraints:
...
Return format:
...
```

#### Always / Never
- **Luôn** đóng gói đầu ra thành tài sản tái sử dụng.
- **Luôn** chuẩn hóa format.
- **Không bao giờ** để output chỉ dùng được một lần nếu có thể template hóa.
- **Không bao giờ** trả câu trả lời khó copy-paste và khó tái dùng.

---

