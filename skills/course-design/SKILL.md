---
name: course-design
description: Design a course and turn an approved lesson plan into editable Word documents and PowerPoint slides. Use when planning a course, workshop, onboarding path, syllabus, or lab.
---

# Thiết kế khóa học

1. Xác nhận người học, nhu cầu, mục tiêu, thời lượng, công cụ và ràng buộc. Dùng [chân dung người học](references/learner-personas.md), [loại khóa](references/course-types.md) và [mẫu chương trình](references/program-patterns.md). Khảo sát trước khi thiết kế nếu chưa rõ trình độ hoặc nhu cầu.
2. Lập [bản đồ khái niệm](references/concept-map-and-diagnosis.md) theo kiến thức tiên quyết. Ghi mức đã biết, chưa biết hoặc chưa rõ. Dẫn nguồn theo tệp, trang hoặc mục. Ghi rõ ý cần xác minh.
3. Dùng [kiến trúc chương trình](references/curriculum-architecture.md), [chuẩn mục tiêu](references/curriculum-standards.md) và [mẫu thiết kế buổi](references/design-patterns.md). Nối mỗi mục tiêu với hoạt động, minh chứng và thời lượng. Nếu cần khung sư phạm, dùng skill `instructional-design-frameworks`. Nếu cần câu hỏi, dùng `exam-design`. Nếu chấm dự án đã nộp, dùng `project-grading`.
4. Soạn một [LESSON-PLAN.md](assets/LESSON-PLAN.md) cho khóa. Ghi kịch bản từng buổi, nội dung thuyết trình, bước thực hành, phần đọc, minh chứng và ghi chú riêng cho giảng viên. Có thể dùng [prompt theo tác vụ](references/prompt-templates.md). Chỉ duyệt khi dữ liệu thực đầy đủ. Giữ Markdown này làm nguồn biên soạn.
5. Dùng [hướng dẫn xuất Word/PowerPoint](references/word-publishing.md) và [ánh xạ mẫu Word](references/template-mapping.md). Chọn đúng đối tượng và đóng gói học liệu theo [đặc tả đầu ra](references/deliverable-spec.md). [README workspace](assets/WORKSPACE-README.md) hỗ trợ tổ chức dữ liệu theo vai trò.
6. Mở tệp đích, kiểm khả năng sửa, phân trang, thứ tự, mục tiêu, hoạt động và thông tin riêng. Nhập lại thay đổi nội dung đã duyệt vào giáo án. Khi cần đầu ra tương thích, tham khảo [cấu trúc Excel/LMS](references/excel-template-structure.md) và [cấu trúc Word cũ](references/word-template-structure.md).

Khi bài tập mô phỏng việc tiếp nhận và báo giá dự án, dùng [Project Quoting](references/project-quoting.md).

Chạy [công cụ học liệu](scripts/course_materials.py) để kiểm và xuất giáo án, [công cụ workspace](scripts/academy_paths.py) để xem đích ghi, hoặc [công cụ workbook](scripts/curriculum_workbook.py) để kiểm tệp Excel cũ và xuất bảng ánh xạ câu hỏi.
