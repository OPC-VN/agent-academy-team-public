# Hướng dẫn sử dụng

[English](GUIDE.md) · [README](README.vi.md) · [Trang Academy](https://opc-os.one/plugins/agent-academy-team/)

Các lệnh dưới đây dùng [bản phát hành công khai v0.5.0](https://github.com/OPC-VN/agent-academy-team-public/releases/tag/v0.5.0).

## Yêu cầu trước khi cài

- Cài Git và công cụ dòng lệnh của nền tảng đang dùng. Kiểm tra bằng `git --version` và `claude --version` hoặc `codex --version`.
- Cài Python 3.10 trở lên để kiểm giáo án và xuất học liệu. Môi trường do OpcOS quản lý khai báo Python 3.12. Kiểm tra bằng `python --version`.
- Để xuất Word và PowerPoint, cài [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) rồi chạy `officecli --version` trong cùng cửa sổ dòng lệnh. Bản đã dùng trong đợt thử trên Windows là OfficeCLI 1.0.164. Dùng Word và PowerPoint để rà bản xuất trước khi chia sẻ.
- Máy chủ lớp học tùy chọn dùng bộ công cụ Rust khai báo trong [classroom/rust-toolchain.toml](classroom/rust-toolchain.toml).

## Cài từ GitHub

Chạy từ thư mục cha nơi muốn đặt bản sao. Giữ nguyên đường dẫn này để danh mục plugin (marketplace) trên máy tìm được bản sao.

```sh
git clone --branch v0.5.0 --single-branch https://github.com/OPC-VN/agent-academy-team-public.git agent-academy-team
git -C agent-academy-team describe --tags --exact-match HEAD
```

Lệnh thứ hai phải in `v0.5.0`. Khi mở bản sao tại tag, trạng thái `detached HEAD` là bình thường. Để làm bảng chương trình, báo cáo chấm hoặc chạy kiểm thử Python, chạy `python -m pip install -r ./agent-academy-team/requirements-authoring.txt` từ cùng thư mục cha, bằng môi trường Python sẽ dùng cho Academy.

### Claude Code

```sh
claude plugin marketplace add ./agent-academy-team
claude plugin install agent-academy-team@agent-academy-team
claude plugin list --json
```

Kiểm mục Academy đã bật và có phiên bản `0.5.0`. Mở phiên Claude Code mới để thử các skill.

### Codex

```sh
codex plugin marketplace add ./agent-academy-team
codex plugin add agent-academy-team@agent-academy-team
codex plugin list --marketplace agent-academy-team
```

Kiểm trạng thái đã cài rồi mở phiên Codex mới. Muốn kiểm phiên bản trong mã nguồn tại tag, mở [`.codex-plugin/plugin.json`](.codex-plugin/plugin.json) trong bản sao và tìm `"version": "0.5.0"`.

Để đăng ký danh mục trực tiếp từ GitHub, dùng hai lệnh sau thay cho cách đăng ký bản sao cục bộ ở trên. Giữ checkout nếu cần chạy các script của repo.

```sh
codex plugin marketplace add OPC-VN/agent-academy-team-public --ref v0.5.0
codex plugin add agent-academy-team@agent-academy-team
```

### Antigravity

Bản phát hành có danh mục định dạng Claude và tệp khai báo Codex. Chạy `agy plugin --help` để xem các lệnh mà phiên bản đang dùng hỗ trợ. Nếu có hỗ trợ chuyển đổi plugin Claude, truyền thư mục đã clone vào lệnh `agy plugin install ./agent-academy-team`. Dùng `agy plugin list` để xem bản cài và kiểm tra đủ chín skill cùng các tệp đi kèm. Đường chuyển đổi này chưa được kiểm chứng đầu cuối cho bản 0.5.0. Có thể đọc [hướng dẫn từng skill](#các-skill) trong bản sao và chạy trực tiếp các lệnh bên dưới.

### Với bản OpcOS đang dùng

Nếu đã có bản OpcOS được quản lý, Academy có thể dùng workspace đã cấu hình ở đó. Nếu bản đang dùng có `system/operations/tasks/register-marketplace.ps1` và `install-plugin.ps1`, chỉ dùng hai tác vụ này khi danh mục trên máy trỏ Academy đến đúng bản sao công khai ở `plugins/agent-academy-team`. Trường hợp khác, cài riêng như trên rồi chọn workspace Academy. Xem [bản đồ hệ sinh thái](ECOSYSTEM.md) để biết các công cụ tùy chọn.

## Cập nhật và kiểm bản cài

Dùng đúng tag trên [trang phát hành GitHub](https://github.com/OPC-VN/agent-academy-team-public/releases). Lưu thay đổi mã nguồn cục bộ và lưu học liệu đang làm vào workspace trước khi đổi tag. Từ thư mục cha đã dùng ở trên, chạy các lệnh sau và thay `v0.5.0` bằng tag đã phát hành mà bạn muốn dùng khi nâng cấp.

```sh
git -C agent-academy-team fetch origin tag v0.5.0
git -C agent-academy-team switch --detach v0.5.0
git -C agent-academy-team describe --tags --exact-match HEAD
```

Với Claude Code, chạy `claude plugin marketplace update agent-academy-team`, sau đó chạy `claude plugin update agent-academy-team@agent-academy-team`. Với Codex, chạy lại `codex plugin add agent-academy-team@agent-academy-team`. Nếu Codex vẫn dùng bản cũ, chạy `codex plugin remove agent-academy-team@agent-academy-team` rồi chạy lại `plugin add`. Mở phiên mới, kiểm các skill đã hiện rồi chạy lại ví dụ đầu tiên.

## Thư mục tạo khi cài

Nền tảng quản lý bản cài hoặc bộ nhớ đệm plugin. Đặt giáo án, tệp xuất và hồ sơ học viên trong workspace riêng do bạn quản lý. Bước cài plugin chưa tạo workspace. Khi chưa cấu hình, bản sao Git có thể dùng đường dẫn dự phòng dưới `workspaces/`, thư mục được Git bỏ qua. Bản cài trong bộ nhớ đệm cần chọn workspace rõ ràng.

Khi biên dịch máy chủ lớp học, Cargo tạo `classroom/target/`. Máy chủ lưu dữ liệu phiên ở đường dẫn của vai trò `classroom` hoặc tại `--data-dir` nếu đã chỉ định. OpcOS có thể chuẩn bị môi trường biên soạn khai báo trong [`opcos-runtime.json`](opcos-runtime.json).

## Chọn workspace

Sao chép [mẫu workspace](skills/course-design/assets/WORKSPACE-README.md) thành `README.md` ở ngay gốc workspace. Sửa mục JSON `paths` bên dưới dấu `<!-- academy-workspace -->`. Dùng đường dẫn tương đối và dấu gạch xuôi, ví dụ `Courses/Design` cho `curriculum` và `Courses/Delivery` cho `materials`. Các vai trò còn lại là `academy`, `assessments`, `classroom`, `grading` và `learners`. Chạy từ gốc repo sau khi thay đường dẫn mẫu bằng đường dẫn thật.

```sh
python -B scripts/academy_paths.py materials --workspace "path/to/workspace"
```

Lệnh in đường dẫn mà chưa tạo thư mục. `--workspace` có ưu tiên cao hơn biến môi trường `WS_AGENT_ACADEMY_TEAM`. Cấu hình cũ qua `ACADEMY_WORK` giữ cách bố trí trước đây. Khi chưa chọn qua các cách trên, OpcOS có thể lấy vùng `academy_workspace` từ `paths.json` của bản đã cấu hình. Khi dời workspace, dời cả README và cập nhật đường dẫn gốc. Chỉ lưu hồ sơ học viên khi bật rõ bằng `--allow-learner-storage` hoặc `ACADEMY_SAVE_LEARNERS=1`.

## Ví dụ đầu tiên và học liệu Office

Mở [demo lớp Gemini và Antigravity](https://opc-os.one/plugins/agent-academy-team/media/workflow-demo.html) hoặc dùng `course-design` để rà [giáo án nguồn](docs/media/ai-agent/LESSON-PLAN.md). [Trang học liệu mẫu](https://opc-os.one/plugins/agent-academy-team/ho-so/) có giáo án giảng viên và slide đã biên tập. Lệnh dưới đây dùng nguồn đó để tạo bản xuất Office cơ bản. Chạy từ gốc repo và thay đường dẫn đầu ra bằng một thư mục mới trong workspace.

```sh
python -B scripts/course_materials.py validate docs/media/ai-agent/LESSON-PLAN.md
python -B scripts/course_materials.py publish docs/media/ai-agent/LESSON-PLAN.md --output-dir "path/to/workspace/demo-output" --audience learner --types syllabus slides
```

Bước kiểm giáo án chạy được khi chưa có OfficeCLI. Bước xuất tạo đề cương Word chỉnh sửa được và một tệp PowerPoint mỗi buổi. Chọn `instructor` cho học liệu dành cho giảng viên. Các loại khác gồm `lesson-plan`, `lab-guide` và `reading`. Công cụ xuất từ chối ghi đè tệp đã có. Nếu áp mẫu thất bại, xem kết quả lệnh và kiểm các tệp đã được tạo. Rà đối tượng, nội dung và định dạng trong ứng dụng đích trước khi chia sẻ.

Khi làm khóa học của mình, sao chép [mẫu giáo án](skills/course-design/assets/LESSON-PLAN.md) vào workspace. Đặt `status: approved` sau khi giảng viên duyệt. Ghi các chỉnh sửa đã duyệt vào giáo án nguồn trước khi xuất lại.

## Các skill

| Skill | Dùng để |
| --- | --- |
| [course-design](skills/course-design/SKILL.md) | Thiết kế khóa học và chuẩn bị học liệu có thể chỉnh sửa. |
| [instructional-design-frameworks](skills/instructional-design-frameworks/SKILL.md) | Chọn và vận dụng khung thiết kế giảng dạy. |
| [exam-design](skills/exam-design/SKILL.md) | Soạn đề, đáp án, tiêu chí chấm và câu hỏi luyện tập. |
| [project-grading](skills/project-grading/SKILL.md) | Rà dự án đã nộp theo tiêu chí và minh chứng. |
| [resume-review](skills/resume-review/SKILL.md) | Góp ý CV cho học viên hoặc người được cố vấn. |
| [classroom-roles](skills/classroom-roles/SKILL.md) | Dùng vai lớp học và quy tắc lượt nói. |
| [course-cheatsheet-site](skills/course-cheatsheet-site/SKILL.md) | Dựng trang tra cứu nhanh cho khóa học. |
| [literature-review](skills/literature-review/SKILL.md) | Lập kế hoạch và tổng hợp tài liệu nghiên cứu. |
| [scholar-evaluation](skills/scholar-evaluation/SKILL.md) | Đánh giá một công trình học thuật. |

## Lớp học

Máy chủ lớp học là tùy chọn. Dùng bản sao đầy đủ cùng Rust và Cargo để thử bộ sinh phản hồi giả lập trên bản biên dịch gỡ lỗi. Thay đường dẫn ví dụ bằng đường dẫn tuyệt đối tới thư mục trong workspace. Xem [tài liệu lớp học](classroom/README.md) để biết thẻ vai, kiểm cấu trúc dữ liệu và cách chạy.

```sh
cd classroom
cargo run --locked -q -p academy-classroom -- check-schemas
cargo run --locked -q -p academy-classroom -- serve --mode standalone --engine fake --data-dir "<đường dẫn tuyệt đối tới workspace>/classroom-demo"
```

Lệnh mở máy chủ cục bộ với phản hồi giả lập. Giữ riêng mã vào phiên và dùng Ctrl+C để dừng máy chủ sau khi thử.

## Chấm bài và bảo vệ dữ liệu

Đưa đề bài, tiêu chí chấm và minh chứng cho agent trong workspace có kiểm soát quyền. Bắt đầu với [skill chấm dự án](skills/project-grading/SKILL.md) và [mẫu đánh giá giả lập](skills/project-grading/assets/project-review.example.json). Kiểm tra bản nháp JSON bằng `python -B skills/project-grading/scripts/build_evaluation_docx.py --input "path/to/review.json" --check`. Khi giảng viên đã đối chiếu minh chứng và đặt `confirmed` thành true, thay `--check` bằng `--output "path/to/report.docx"`. Xem [hướng dẫn minh chứng Power BI](skills/project-grading/references/power-bi.md) nếu cần.

Giữ thông tin nhận dạng, bài nộp, điểm, đáp án và ghi chú giảng viên ngoài bản sao công khai. Dùng dữ liệu giả lập cho demo và kiểm thử chia sẻ. Xin giảng viên duyệt trước khi gửi nhận xét hoặc chuyển học liệu dành riêng cho giảng viên sang bản giao người học.

## Cấu trúc repo

| Đường dẫn | Nội dung |
| --- | --- |
| [`skills/`](skills/) | Mỗi quy trình có một `SKILL.md`. Skill có thể chứa mẫu trong `assets/`, phương pháp chi tiết trong `references/` và lệnh hỗ trợ trong `scripts/`. |
| [`scripts/`](scripts/) | Lệnh tìm đường dẫn workspace, tạo bảng chương trình, xuất học liệu và đóng gói bản phát hành. |
| [`classroom/`](classroom/) | Thẻ vai, cấu trúc dữ liệu, ví dụ và máy chủ Rust tùy chọn. |
| [`docs/`](docs/) | Trang giới thiệu và bản trình diễn giả lập. |
| [`tests/`](tests/) | Kiểm thử tự động, dữ liệu giả lập và ca đánh giá skill. |
| `.claude-plugin/`, `.codex-plugin/` | Khai báo danh mục và plugin của các nền tảng. |

## Xử lý lỗi và kiểm thử

- Nếu chưa thấy Academy, kiểm đường dẫn bản sao và nguồn của danh mục, sau đó xem danh sách plugin và mở phiên mới. Cùng tên danh mục có thể đã được đăng ký từ một đường dẫn khác.
- Nếu lệnh tìm đường dẫn báo thiếu vai trò hoặc có nhiều kết quả, sửa README ở workspace rồi chạy lại trước khi ghi. Chuyển đầu vào khỏi các đường dẫn được bảo vệ hoặc chuyển hướng.
- Nếu `publish` không tìm thấy OfficeCLI, chạy `officecli --version` trong cùng cửa sổ dòng lệnh. Nếu tệp đầu ra trùng tên, chọn thư mục trống. Nếu áp mẫu lỗi, xem thông báo và các tệp đã xuất.
- Chạy `python -B -m unittest discover -s tests -t .` từ gốc repo để kiểm thử Python. Trong `classroom/`, chạy `cargo test --workspace --locked` để kiểm thử Rust. Rà học liệu đầu ra trong ứng dụng đích.
