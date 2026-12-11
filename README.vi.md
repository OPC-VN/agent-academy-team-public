# Agent Academy Team

[English](README.md) · [Hướng dẫn](GUIDE.vi.md) · [Trang OpcOS](https://opc-os.one/plugins/agent-academy-team/) · [Ví dụ ngoại tuyến](docs/media/workflow-demo.html)

![Quy trình thiết kế học liệu](https://github.com/OPC-VN/agent-academy-team-public/releases/download/v0.5.0/academy-hero.png)

Bộ công cụ hỗ trợ thiết kế khóa học, chuẩn bị học liệu và chấm dự án học viên.

## Tính năng

Bắt đầu từ giáo án có cấu trúc, nối mục tiêu với hoạt động và minh chứng, rồi xuất Word và PowerPoint có thể chỉnh sửa. Giảng viên rà nội dung và duyệt nhận xét trước khi chia sẻ.

## Cài đặt

Sao kho GitHub công khai tại [tag v0.5.0](https://github.com/OPC-VN/agent-academy-team-public/releases/tag/v0.5.0). Đăng ký bản sao với Claude Code hoặc Codex theo [hướng dẫn cài đặt và workspace](GUIDE.vi.md).

```sh
git clone --branch v0.5.0 --single-branch https://github.com/OPC-VN/agent-academy-team-public.git agent-academy-team
```

## Cách dùng

Chuẩn bị `LESSON-PLAN.md` đã duyệt, kiểm tra giáo án, chọn đối tượng và xuất vào thư mục riêng. Rà nội dung cùng định dạng trước khi bàn giao. Giữ bài làm, dữ liệu cá nhân, ghi chú giảng viên và đáp án trong vùng riêng phù hợp, ngoài bản cài plugin.

## Các skill

Chín skill hỗ trợ thiết kế khóa học, khung giảng dạy, ra đề, chấm dự án, nhận xét CV, vai lớp học, trang tra cứu, tổng quan tài liệu và đánh giá học thuật. Xem [danh mục skill trong hướng dẫn](GUIDE.vi.md#các-skill) để chọn đúng quy trình.

## Ví dụ

Mẫu **Ứng dụng AI Agent với Gemini và Antigravity** có hai buổi, tổng 150 phút. Người học chốt yêu cầu và ca kiểm trong Gemini, sau đó duyệt kế hoạch, dựng công cụ kiểm giáo án và đối chiếu đầu ra với Antigravity. [Giáo án nguồn](docs/media/ai-agent/LESSON-PLAN.md) · [Demo sáu ca chạy cục bộ](https://opc-os.one/plugins/agent-academy-team/media/workflow-demo.html) · [Giáo án Word và hai bộ PowerPoint](https://opc-os.one/plugins/agent-academy-team/ho-so/)

## OpcOS

Có thể cài riêng Academy hoặc dùng cùng bản OpcOS đang có. Khai báo thư mục cho từng vai trò tính từ gốc workspace đã chọn. Xem [bản đồ hệ sinh thái](ECOSYSTEM.md) để chọn công cụ hỗ trợ và biết cách bàn giao đầu ra.

## Engine và model

Các skill Academy dùng mô hình ngôn ngữ của nền tảng agent đang chạy. [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) (Apache-2.0) xuất Word và PowerPoint có thể chỉnh sửa. [Máy chủ lớp học](classroom/README.md) là thành phần tùy chọn, có bộ sinh phản hồi giả lập để thử cục bộ.

## Tác giả

Tác giả là [Nguyễn Quang Đức](https://opc-os.one). Các góp ý về sự rõ ràng, minh chứng và tính hữu ích của quy trình đào tạo đều có giá trị. Giảng viên chịu trách nhiệm rà học liệu và quyết định liên quan đến người học của mình.

## Giấy phép

Mã nguồn, tài liệu và ví dụ giả lập đi kèm dùng giấy phép [MIT](LICENSE). Thông báo [NOTICE](NOTICE) ghi quyền tác giả và điều kiện của thành phần bên thứ ba.
