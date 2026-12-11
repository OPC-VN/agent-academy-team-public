# AGENTS.md — agent-academy-team

> File hướng dẫn chuẩn cho mọi AI agent (Claude Code · Codex · Antigravity). `.claude/CLAUDE.md` (một
> dòng `@../AGENTS.md`) và `GEMINI.md` chỉ là con trỏ về file này — sửa ở đây.

## 0. Mục đích

Thiết kế khóa học và học liệu, đánh giá bài làm, hỗ trợ lớp học và tổng quan tài liệu.
Xem [GUIDE.vi.md](GUIDE.vi.md), [LICENSE](LICENSE) và [NOTICE](NOTICE).

## 1. Chín skill

| Skill | Việc |
|---|---|
| `course-design` | thiết kế khóa học, kiểm giáo án và tạo học liệu Word/PowerPoint |
| `exam-design` | ra đề, ma trận đề, đáp án và thang điểm |
| `project-grading` | chấm dự án theo rubric của giảng viên hoặc tiêu chí chung, có minh chứng và bước duyệt |
| `resume-review` | review CV cho học viên/mentee trong khoá |
| `course-cheatsheet-site` | dựng cheatsheet site cho khoá học |
| `literature-review` | tổng quan tài liệu |
| `scholar-evaluation` | đánh giá học thuật |
| `instructional-design-frameworks` | khung ADDIE, SAM, UbD, Bloom, Biggs, Merrill, Kirkpatrick, UDL |
| `classroom-roles` | đóng vai lớp học (giảng viên, trợ giảng, học viên giả lập, đạo diễn lượt nói, gia sư 1-1) theo thẻ vai ở `classroom/roles.yaml` |

Mỗi skill có một cửa vào tại `skills/<skill>/SKILL.md`. Tìm mẫu Word trong hướng dẫn của `course-design`
và các ví dụ theo công cụ trong tài liệu tham chiếu của `project-grading`.

## 2. Luật cứng

1. **Không dữ liệu học viên vào repo:** bài nộp, điểm thật, tên, số điện thoại, email. Gồm cả ví dụ và
   test — chỉ dùng dữ liệu giả.
2. **Script chấm không gọi mạng.**
3. **Bản nháp không gửi học viên** khi giảng viên chưa `confirmed`.
4. **Ghi trong workspace người dùng chọn.** Dùng `scripts/academy_paths.py` với `--workspace`, biến
   `WS_AGENT_ACADEMY_TEAM` hoặc trạm OpcOS đã cấu hình. Đường thư mục con tính từ gốc workspace
   và khai trong README tại đó. Kiểm vị trí phân giải trước khi ghi. Bản sao Git dùng thư mục
   `workspaces/` bị Git bỏ qua khi thiếu cấu hình. Bản cài từ cache cần workspace riêng.
5. Không đọc hay in secret; không đọc cây OneDrive/SharePoint (placeholder).
6. `resume-review` chỉ phục vụ học viên/mentee; tuyển dụng nội bộ thuộc `agent-hr-team`.
7. Giữ tài liệu khách hàng, bộ nhận diện riêng và mẫu có điều kiện phân phối trong kho được cấp quyền.
   Ví dụ phân phối cùng plugin dùng dữ liệu giả và tài nguyên có quyền phân phối.

## 3. Chạy test

    python -B -m unittest discover -s tests -t .

## 4. Quy ước sửa repo

- Thân tài liệu tiếng Việt; frontmatter, manifest, description tiếng Anh.
- Nháp tạm vào `.tmp/` và xoá khi xong. Không commit file nhị phân.
- Không ghi `registry.json`, `plugins/INDEX.md` hay marketplace OpcOS từ repo này.
- Chạy lại checklist chống rò (quét denylist, grep đường dẫn máy/secret) trước mỗi lần push.

## 5. Lớp học

- `cargo test --workspace --locked --manifest-path classroom/Cargo.toml`
- Mọi vai lớp học không dùng công cụ, không đọc tệp, không ra mạng.
- Không ghi tên nguồn đã chắt lọc (distill) vào tệp của repo.
