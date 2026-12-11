# Mẫu nhận xét trung tính

- [Nguồn báo cáo Word](resume-feedback-report.md) chứa cấu trúc có thể điền riêng cho từng học viên.
- [Mẫu thư văn bản thuần](email-feedback.txt) dùng để soạn bản nháp cần giảng viên duyệt.
- [Ví dụ JSON](example_comments.json) chỉ dùng tình huống giả lập. Để tập chạy công cụ, tạo một CV giả có hai đoạn “Tạo bảng kiểm tồn kho” và “Hồ sơ dự án”.

## Tạo lại báo cáo Word từ nguồn

Trong Microsoft Word, tạo tài liệu trắng, dán nội dung rồi dùng kiểu Tiêu đề 1 và Tiêu đề 2 theo cấp dấu `#`. Lưu tệp mới vào thư mục đầu ra của công việc. Giữ điểm và trạng thái `draft` cho tới khi giảng viên xác nhận.

Có thể dùng OfficeCLI để chuyển nguồn Markdown ngắn này thành Word. Từ thư mục gốc repo, chạy đoạn PowerShell sau với đường dẫn đầu ra chưa tồn tại. Có thể thay `out` bằng thư mục dành riêng cho công việc.

```powershell
$reportSource = 'skills/resume-review/assets/resume-feedback-report.md'
$reportDirectory = if ($env:ACADEMY_WORK) { $env:ACADEMY_WORK } else { 'out' }
New-Item -ItemType Directory -Path $reportDirectory -Force | Out-Null
$reportTarget = Join-Path $reportDirectory 'resume-feedback-report.docx'
if (Test-Path -LiteralPath $reportTarget) { throw "Output already exists: $reportTarget" }

officecli create $reportTarget
if ($LASTEXITCODE -ne 0) { throw 'Could not create the Word report.' }
try {
    foreach ($reportLine in Get-Content -LiteralPath $reportSource -Encoding utf8) {
        if (-not $reportLine.Trim()) { continue }
        $reportStyle = 'Normal'
        $reportText = $reportLine
        if ($reportLine -match '^(#{1,2}) (.+)$') {
            $reportStyle = 'Heading' + $Matches[1].Length
            $reportText = $Matches[2]
        }
        officecli add $reportTarget /body --type paragraph --prop "text=$reportText" --prop "style=$reportStyle"
        if ($LASTEXITCODE -ne 0) { throw 'Could not add a report paragraph.' }
    }
} finally {
    officecli close $reportTarget
}
officecli validate $reportTarget
$reportValidation = $LASTEXITCODE
officecli close $reportTarget
if ($reportValidation -ne 0) { throw 'Word validation failed.' }
```
