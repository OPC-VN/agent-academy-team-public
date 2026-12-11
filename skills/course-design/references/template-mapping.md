# Ánh xạ mẫu Word theo loại

Dựng bản Word trung tính trước. Chọn mẫu .docx phù hợp với loại tài liệu, đặt các placeholder dạng {{FIELD_NAME}} vào đoạn hoặc ô bảng trong thân mẫu rồi khai đường dẫn trong JSON. Mỗi placeholder chỉ xuất hiện một lần.

Với bản học viên, trình xuất dựng Word mới từ thứ tự đoạn và bảng. Nội dung được lấy từ các trường đã duyệt cùng nhãn soạn sẵn. Dùng một đầu trang và một chân trang với nhãn chuẩn như “Học liệu học viên” hoặc “Tài liệu học viên”. Nội dung tùy ý, trường động, phần sửa theo dõi và nội dung ẩn trong thân mẫu có thể làm ánh xạ bị từ chối. Với bản giảng viên, có thể giữ mẫu đầy đủ sau khi đã rà quyền và nội dung.

Bảng trường cần ánh xạ:

| Loại | Trường |
|---|---|
| syllabus | title, metadata, audience, objectives, schedule, assessment |
| lesson-plan | title, metadata, audience, objectives, schedule, assessment, activities |
| lab-guide, reading | title, metadata, audience, context, preparation, steps, deliverable, self_check, references |

Khi xuất bản giảng viên với ghi chú, mục syllabus và lesson-plan thêm trường instructor_notes. Tệp ánh xạ tối thiểu cho một mẫu đề cương:

    {
      "syllabus": {
        "template": "syllabus.docx",
        "fields": {
          "title": "{{TITLE}}",
          "metadata": "{{METADATA}}",
          "audience": "{{AUDIENCE}}",
          "objectives": "{{OBJECTIVES}}",
          "schedule": "{{SCHEDULE}}",
          "assessment": "{{ASSESSMENT}}"
        }
      }
    }

Đường dẫn tương đối tính từ thư mục chứa tệp JSON. Kết quả có hậu tố -template.docx. Khi trường bắt buộc thiếu, marker sai, xuất hiện nhiều lần hay cấu trúc Word lỗi, lệnh trả mã 2 và bản trung tính vẫn có ở đích. Để thử lại dùng thư mục mới. Mở bản áp mẫu để rà văn bản xuống dòng, phân trang, bảng, đầu trang và chân trang.
