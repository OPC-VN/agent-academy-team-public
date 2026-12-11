# Bố cục và điều hướng

Mẫu dùng luồng cuộn của trang. Trên màn hình rộng, mục lục nằm cạnh nội dung và bám theo mép trên. Trên màn hình hẹp, mục lục nằm trước nội dung. Dùng `minmax(0, 1fr)` cho cột chính, để bảng và khối mã tự cuộn ngang khi cần.

- Đặt mỗi phần tra cứu trong `section[data-topic]` dưới vùng nội dung. Mục lục lấy tiêu đề `h2` và `h3` có `id` trong từng phần. Dùng neo duy nhất, không có khoảng trắng, và ưu tiên mã buổi khi có.
- Giữ nhãn cho ô tìm kiếm và đường dẫn “Đến nội dung”. Tìm theo từ khóa bằng tiếng Việt có dấu hoặc không dấu, kiểm cả `Đ/đ`. Mục lục và nội dung cùng lọc theo kết quả. Xóa ô tìm kiếm để hiện lại tất cả.
- Mở ở 1440 px và 390 px. Cuộn bằng chuột và bàn phím, chọn một mục con rồi mở lại liên kết neo. Tại 390 px, thanh cuộn ngang chỉ xuất hiện bên trong bảng hoặc khối mã rộng. Kiểm nội dung khi bàn phím đang tập trung vào bảng.
- Tăng cỡ hiển thị và thử phím Tab từ đầu đến cuối. Kiểm chỉ báo bàn phím, trạng thái kết quả rỗng và sao chép. Khi JavaScript bị tắt, nội dung vẫn đọc được theo luồng trang.
