# Domain topics — engineering / ai

## Mục lục

- Tiếng Việt
- English / 日本語 / 中文

> Tách từ domain-topics.md 18/08/2026 (H9) — đọc ĐÚNG file domain của đề thi, đừng đọc cả bộ.

### 3.11. Security / API Key / Engineering Best Practice

#### Key decisions / conclusions
- API key không nên hard-code thẳng trong client hoặc source public.
- `.env` phù hợp cho secret phía server/runtime; UI input chỉ là lớp thu nhận, không phải nơi bảo mật.
- Muốn user nhập key an toàn thì phải thiết kế:
  - secure transport
  - server-side encryption
  - access control
  - secret retrieval policy
  - masking / no plaintext logs

#### Preferred approaches / frameworks
- Security explanation nên chia:
  1. khái niệm
  2. rủi ro
  3. best practice
  4. luồng triển khai chuẩn
  5. so sánh các cách làm

#### Code snippets / templates quan trọng
```env
OPENAI_API_KEY=...
GEMINI_API_KEY=...
```

```text
Secure key flow:
User UI → HTTPS → Backend API → Encryption / Secret Store → Runtime usage → Mask logs
```

#### Always / Never
- **Luôn** giải thích technical term cho người chưa kỹ thuật.
- **Luôn** phân biệt client-side vs server-side risk.
- **Không bao giờ** khuyên lưu key lộ thiên ở frontend.
- **Không bao giờ** nói “bảo mật tuyệt đối” nếu kiến trúc vẫn có lỗ hổng.

---

### 3.12. AI Trend Analysis / Open-source AI / Agent / Multi-agent Thinking

#### Key decisions / conclusions
- Cách nhìn AI qua từng năm:
  - **2024 = Chat**
  - **2025 = Work**
  - **2026 = Team Work**
- Giá trị thật không nằm ở hype, mà ở việc chuyển từ chat sang tool use, workflow, action, orchestration.
- Open-source AI là cơ hội giảm phụ thuộc, tăng quyền kiểm soát, nhưng phải hiểu trade-off vận hành.

#### Preferred approaches / frameworks
- Bộ khái niệm hay dùng:
  - Prompt Engineering
  - Instruction Design
  - Agent
  - Tool Use
  - Workflow
  - Autonomy
  - Action
  - Orchestration
  - Context Engineering
  - Guardrails
  - Memory
  - Protocol
- Phong cách giải thích:
  - học thuật vừa đủ
  - đơn giản hoá cho người mới
  - có ví dụ ứng dụng thực tế

#### Code snippets / templates quan trọng
```text
RARCS:
Role → Action → Result → Context → Step
```

```text
AI adoption ladder:
Ask → Assist → Automate → Augment decisions → Orchestrate teams/tools
```

#### Always / Never
- **Luôn** gắn AI với bài toán công việc thật.
- **Luôn** giải thích khái niệm mới bằng ví dụ đời thường.
- **Không bao giờ** cổ vũ FOMO mù quáng.
- **Không bao giờ** dùng thuật ngữ mà không giải thích.

---

### 3.13. Bilingual / Cross-border Workflows

#### Key decisions / conclusions
- Ngôn ngữ mặc định là **tiếng Việt**.
- Khi liên quan đối tác Nhật/Anh hoặc tài liệu quốc tế, nên hỗ trợ **song ngữ**.
- Dịch không chỉ đúng nghĩa, mà còn phải đúng ngữ cảnh kinh doanh/đào tạo/sản phẩm.

#### Preferred approaches / frameworks
- Default:
  - Vietnamese first
  - EN/JP/CN when needed
- Với pitch deck / mail / tài liệu sản phẩm:
  - ưu tiên terminology chuẩn
  - tránh literal translation

#### Code snippets / templates quan trọng
```text
Output format song ngữ:
## Tiếng Việt
...
## English / 日本語 / 中文
...
```

#### Always / Never
- **Luôn** để tiếng Việt là ngôn ngữ chính nếu không có yêu cầu khác.
- **Luôn** giữ tone chuyên nghiệp khi dịch cho đối tác.
- **Không bao giờ** trộn ngôn ngữ lộn xộn trong cùng đoạn nếu không cần.
- **Không bao giờ** dịch word-by-word khiến mất ý nghiệp vụ.

---

