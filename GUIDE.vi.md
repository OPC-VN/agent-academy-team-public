# Hướng dẫn sử dụng

[English](GUIDE.md) · [README](README.vi.md)

Hướng dẫn này dùng cho phiên bản `0.5.0`. Xem demo trên [trang Academy của OpcOS](https://opc-os.one/plugins/agent-academy-team/).

## Yêu cầu và cài đặt

Để xuất Office, cần Python 3 và OfficeCLI có trong `PATH`; kiểm tra bằng `python --version` và `officecli --version`. Bài thử cục bộ dùng OfficeCLI 1.0.164. Nếu thiếu công cụ, xem hướng dẫn cài của chính công cụ. Kiểm giáo án và phân giải đường không cần OfficeCLI. Lớp học và công cụ chuyên biệt có thể cần thêm thành phần riêng; xem tài liệu tương ứng.

### Cài riêng

Sao kho theo tag hoặc tải ZIP và `release-manifest.json` từ cùng một [bản phát hành GitHub](https://github.com/OPC-VN/agent-academy-team-public/releases/tag/v0.5.0). Trên Windows, chạy `Get-FileHash -Algorithm SHA256 ./agent-academy-team-0.5.0.zip` rồi đối chiếu với mã của ZIP trong danh mục trước khi giải nén. Giữ khóa học và dữ liệu học viên ngoài thư mục cài và bản lưu của plugin.

```sh
git clone --branch v0.5.0 https://github.com/OPC-VN/agent-academy-team-public.git agent-academy-team
claude plugin marketplace add ./agent-academy-team
claude plugin install agent-academy-team@agent-academy-team
```

Với Codex, chạy `codex plugin marketplace add ./agent-academy-team` rồi `codex plugin add agent-academy-team@agent-academy-team`. Nếu dùng ZIP, thay đường ví dụ bằng thư mục giải nén. Kiểm phiên bản đang dùng sau khi đổi nguồn cài. Claude Code đã được thử cài mới và cập nhật trên Windows. Codex đã đọc được chín skill từ marketplace cục bộ.

### Cài cùng OpcOS

Dùng checkout Academy ở `plugins/agent-academy-team` tính từ [gốc OpcOS](https://github.com/OPC-VN/opcos). Chạy hai tác vụ sau từ `OPCOS_ROOT`. Chọn `-Tool codex` cho Codex hoặc `-Tool claude` cho Claude Code.

```powershell
pwsh -NoProfile -File system/operations/tasks/register-marketplace.ps1 -Tool claude -Marketplace agent-academy-team
pwsh -NoProfile -File system/operations/tasks/install-plugin.ps1 -Tool claude -Marketplace agent-academy-team -Name agent-academy-team -Refresh
```

Với Antigravity, xem trước kế hoạch đồng bộ của OpcOS bằng `system/workshop/upstream/sync-skills.ps1`. Rà các mục dự kiến thay đổi trước khi áp dụng. Có thể dùng công cụ Office và chấm từ thư mục skill đã đồng bộ. Máy chủ lớp học dùng bản checkout đầy đủ.

### Cập nhật bản cài đang dùng

Lưu khóa học đang làm ở workspace. Trỏ nguồn cài cục bộ tới tag hoặc ZIP đã xác minh rồi cập nhật plugin trong nền tảng đang sử dụng. Phân giải lại vai trò `materials` từ cùng gốc workspace và xuất thử giáo án mẫu để kiểm đường ghi. Dùng [danh sách phụ thuộc Python](requirements-authoring.txt) với trình Python của Academy khi chạy workbook, chấm hoặc kiểm thử.

## Workspace

Sao `skills/course-design/assets/WORKSPACE-README.md` thành `README.md` ở gốc một workspace riêng. Điều chỉnh ánh xạ vai trò sang đường tương đối mà không đưa dữ liệu cá nhân vào plugin. Để xem đường curriculum mà không tạo hay di chuyển tệp:

```sh
python -B scripts/academy_paths.py curriculum --workspace <root>
```

Thay `<root>` bằng đường workspace. Khi chuyển workspace, mang README theo và trỏ cấu hình về gốc mới. Trong OpcOS, vai trò `academy_workspace` đọc từ `paths.json` tính theo `OPCOS_ROOT`. Có thể dùng `WS_AGENT_ACADEMY_TEAM` để chọn một workspace khác. Kiểm đường trả về trước khi lưu. Lưu hồ sơ học viên cần bật rõ.

## Giáo án và học liệu Office

Nguồn giả lập ở `tests/course_materials/fixtures/LESSON-PLAN.md`. Sao vào workspace để thử, thay nội dung mẫu và chỉ đặt `status: approved` sau khi giảng viên phụ trách duyệt. Thay `<lesson-plan>` và `<output-dir>` bằng đường phù hợp:

```sh
python -B scripts/course_materials.py validate <lesson-plan>
python -B scripts/course_materials.py publish <lesson-plan> --output-dir <output-dir> --audience learner --types syllabus slides
```

Hai loại trên tạo đề cương Word và một PowerPoint cho mỗi buổi. Chọn `instructor` cho bản giảng viên; các loại khác gồm `lesson-plan`, `lab-guide` và `reading`. Không dùng tên đầu ra đã tồn tại: công cụ từ chối ghi đè. Có thể dùng ánh xạ mẫu; kiểm riêng lỗi mẫu và bản mặc định. Nếu ánh xạ lỗi, bản mặc định vẫn có thể đã được tạo, vì vậy mã lỗi không có nghĩa là chưa có tệp nào.

Rà nội dung, đối tượng, bố cục và ghi chú bằng ứng dụng đích trước khi chia sẻ. Bài thử trên Windows đã mở, sửa, lưu và mở lại đề cương và slide mẫu trong Word và PowerPoint. Đã xem bố cục hồ sơ giả lập trong bản kết xuất từ Office. Nhập thay đổi thủ công đã duyệt trở lại giáo án nguồn trước khi sinh lại. [Ví dụ ngoại tuyến](docs/media/workflow-demo.html) chỉ dùng nội dung giả lập.

## Bài làm và chấm dự án

Giao cho agent đề bài, tiêu chí và minh chứng trong workspace được kiểm soát. Bắt đầu từ [skill chấm dự án](skills/project-grading/SKILL.md). Kiểm bản nháp bằng `python -B skills/project-grading/scripts/build_evaluation_docx.py --input <review.json> --check`. Khi giảng viên đã kiểm minh chứng và đặt `confirmed` thành true, thay `--check` bằng `--output <report.docx>`. Với bài Power BI, xem [tài liệu lấy minh chứng theo công cụ](skills/project-grading/references/power-bi.md).

## Kiểm tra

Tại bản sao kho chạy `python -B -m unittest discover -s tests -t .` để kiểm bộ test. Kết quả phụ thuộc công cụ tùy chọn và phiên bản ứng viên. Test không thay thế việc giảng viên duyệt, nghiệm thu bằng ứng dụng Office hay quyết định phát hành.
