# Xuất Word và PowerPoint từ giáo án

Một [LESSON-PLAN.md](../assets/LESSON-PLAN.md) là nguồn chuẩn cho mỗi khóa. Dùng UTF-8. Metadata có schema_version: 1, course_id, revision và status: draft hoặc approved. Bảng mục tiêu và buổi học dùng mã LO01, S01. Mỗi buổi có tổng phút và bảng hoạt động, mục tiêu, cách kiểm hiểu. Với từng hoạt động, ghi rõ đây là giải thích, làm mẫu, thực hành hoặc đánh giá trong cột Hoạt động. Đối chiếu mọi mục tiêu với hoạt động và minh chứng.

Đặt nội dung riêng trên các dòng Ghi chú giảng viên: và Đáp án: bên dưới bảng của đúng buổi. Giữ dòng bảng, tên, mục tiêu và các trường học liệu ở mức có thể đưa cho học viên. Khi xuất bản giảng viên, phần riêng của buổi vào giáo án Word và ghi chú PowerPoint. Bản học viên chỉ dùng nội dung dùng chung. Rà tệp học viên sau xuất và trước khi gửi.

## Từ nguồn tới tệp Office

Từ gốc bản phát hành, kiểm và xuất bằng Python 3.10 trở lên. Bước publish cần OfficeCLI trên PATH. Ca dưới dùng giáo án giả lập và xuất ra thư mục mới.

    python -B scripts/course_materials.py validate tests/course_materials/fixtures
    python -B scripts/course_materials.py publish tests/course_materials/fixtures --output-dir out/course-r1 --audience learner

Nếu bản cài chỉ chứa các thư mục skill, chạy cùng lệnh qua đường dẫn trong skill từ gốc chứa thư mục skills. Có thể dùng đường dẫn tuyệt đối tới tệp lệnh khi đang làm việc ở thư mục khác.

    python -B skills/course-design/scripts/academy_paths.py materials --workspace path/to/workspace
    python -B skills/course-design/scripts/course_materials.py validate path/to/LESSON-PLAN.md
    python -B skills/course-design/scripts/course_materials.py publish path/to/LESSON-PLAN.md --workspace path/to/workspace --audience learner

Các lệnh dùng giáo án trong workspace. Lệnh import-legacy cũng nhận cùng đường dẫn script nằm trong skill.

Dùng --workspace với gốc đã khai [README mẫu](../assets/WORKSPACE-README.md) để lưu theo vai trò materials. Có thể dùng --output-dir để chọn đích cụ thể. Không chọn hai cờ cùng lúc. Đặt --audience instructor khi xuất bản dành cho giảng viên.

| Loại | Đầu ra | Nội dung chính |
|---|---|---|
| syllabus | Word | Đối tượng, mục tiêu, minh chứng, lộ trình và đánh giá |
| lesson-plan | Word | Mục tiêu, thời lượng từng buổi, hoạt động và cách kiểm hiểu |
| lab-guide, reading | Word theo từng loại có dữ liệu | Bối cảnh, chuẩn bị, các bước, đầu ra, tự kiểm, tham chiếu |
| slides | Một PowerPoint cho mỗi mã buổi | Tiêu đề, mục tiêu và từng hoạt động trong đối tượng văn bản chỉnh được, có ghi chú theo đối tượng |

Dùng --types để chọn đúng loại, ví dụ --types syllabus lab-guide. Nếu xuất phiếu hoặc tài liệu đọc, khai mục con Phiếu thực hành .docx hoặc Tài liệu đọc .docx dưới Học liệu dẫn xuất. Điền từng trường theo [giáo án mẫu](../assets/LESSON-PLAN.md). Đề, đáp án và ngân hàng câu hỏi thuộc exam-design. Phiếu chấm và phản hồi thuộc project-grading.

Word sử dụng Calibri 11, tiêu đề chính và heading phân cấp có màu nhấn, mỗi khối liệt kê có mục riêng. Trình xuất đối chiếu cấu trúc Office trước khi ghi ra đích. Khi mở bằng Word hoặc PowerPoint, kiểm bố cục, nội dung còn sửa được, số trang hoặc slide, và thông tin khóa, phiên bản, đối tượng. Xem [ánh xạ mẫu](template-mapping.md) khi cần bố cục tại đơn vị. Thay đổi trực tiếp trong Office cần được giảng viên đưa về giáo án trước lần sinh tiếp theo. Dùng thư mục hoặc phiên bản mới cho mỗi lần xuất.

## Nhập hồ sơ cũ

    python -B scripts/course_materials.py import-legacy path/to/old-course --output out/imported/LESSON-PLAN.md

Có thể chọn tệp LESSON_PLAN.md, SYLLABUS.md hoặc <mã>_SYLLABUS.md bằng đường dẫn trực tiếp. Khi dùng thư mục, hai tên giáo án khác nội dung sẽ báo để chọn một tệp. Nếu giống nhau sau khi bỏ BOM và chuẩn hóa xuống dòng, dùng tên có dấu gạch ngang. Lệnh nhập ghi bản nháp mới có phần nguồn cũ để giảng viên rà và điền hoạt động cũng như thời lượng trước khi duyệt.

Người dùng từng dùng docx-publishing chuyển sang publish và [ánh xạ mẫu](template-mapping.md). Các mẫu riêng của đơn vị được quản lý tại nơi sở hữu và có thể đưa vào ánh xạ theo từng loại.
