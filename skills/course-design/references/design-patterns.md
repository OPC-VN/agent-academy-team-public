# 🏗️ Course Design Patterns — 5 Course Types

## Mục lục

- PATTERN 1: Tech / Data Skills Course
- PATTERN 2: Corporate Training Program
- PATTERN 3: Onboarding Program
- PATTERN 4: Short Workshop / Bootcamp (1-3 ngày)
- PATTERN 5: E-Learning / Self-Paced Course
- 🔀 Hybrid Pattern (Blended Learning)
- 🎯 Pattern Selection Guide
> Reference cho AI Curriculum Designer — Mỗi loại khóa học có cấu trúc, tỷ lệ, và format khác nhau. Áp dụng đúng pattern để ra output chuẩn.

---

## PATTERN 1: Tech / Data Skills Course
**Ví dụ:** Power BI, SQL, Python, Microsoft Fabric, DAX, Data Governance, AI/ML Tools

### Đặc điểm
- Nặng về hands-on lab và demo thực tế
- Mỗi chương có 1 mini-project hoặc exercise file
- Capstone = xây dựng 1 sản phẩm hoàn chỉnh (dashboard, model, script)

### Cấu trúc module chuẩn (6-8 buổi)
```
Buổi 1: Overview + Setup Environment
Buổi 2-3: Core Concepts + Basic Features
Buổi 4-5: Advanced Features + Real-world Use Cases
Buổi 6: Integration + Best Practices
Buổi 7: Capstone Workshop
Buổi 8: Review + Q&A + Certification Prep
```

### Chapter Template
| Phần | Nội dung |
|------|----------|
| **Objective** | 3-4 mục tiêu theo Bloom Level 2-5 |
| **Theory** | 20-30 phút: concept, architecture, key terms |
| **Demo** | Instructor live demo (screen-share/video) |
| **Lab** | Step-by-step guided exercise với dataset mẫu |
| **Challenge** | Bài tập tự làm nâng cao (optional) |
| **Quiz** | 3-5 câu kiểm tra cuối buổi |

### Quiz Distribution cho Tech Course
- SC (Single Choice): 25%
- MC (Multiple Choice): 35% ← cao hơn vì nhiều options đúng trong tech
- TF (True/False): 15%
- Ordering: 10% ← quan trọng cho quy trình (steps, workflow)
- Matching: 10%
- Fill-in: 5%

### Capstone Format
```
Tên: [Tên Dashboard / Script / Model]
Dataset: Cung cấp sẵn file Excel/CSV mẫu realistic
Yêu cầu: 5-7 tasks cụ thể (tạo visual X, viết DAX Y, build model Z)
Deliverable: File .pbix / .xlsx / .ipynb nộp lên
Rubric: Đánh giá theo 4 tiêu chí (Functionality, Design, Accuracy, Complexity)
```

---

## PATTERN 2: Corporate Training Program
**Ví dụ:** Data Literacy cho toàn tổ chức, Data Governance, Digital Transformation, BI Adoption

### Đặc điểm
- Đa dạng đối tượng (từ nhân viên → quản lý)
- Nặng về policy, process, mindset thay vì kỹ thuật
- Outcome đo lường bằng KPI adoption, không phải skill score
- Thường kết hợp blended learning (online + workshop)

### Cấu trúc chuẩn (theo Level)

#### Level 1 — Awareness (All Staff, 2-4 giờ)
```
Module 1: Tại sao Data quan trọng? (30 phút)
Module 2: Các khái niệm cơ bản (45 phút)
Module 3: Quy trình & Policy công ty (45 phút)
Module 4: Công cụ tôi sẽ dùng hàng ngày (30 phút)
Assessment: Quiz + Certificate
```

#### Level 2 — Practitioner (Data Users, 8-16 giờ)
```
Module 1-2: Data Foundations + Governance
Module 3-4: Tool Training (Power BI / Excel)
Module 5: Data Quality & Reporting Standards
Module 6: Case Studies từ doanh nghiệp
Capstone: Xây dựng báo cáo phòng ban thực tế
```

#### Level 3 — Champion (Power Users, 16-24 giờ)
```
Module 1-3: Advanced Analytics
Module 4-5: Data Architecture cơ bản
Module 6: Project Management cho Data Projects
Capstone: Lead 1 data initiative nhỏ
```

### Nội dung bắt buộc cho Corporate Training
- [ ] Business context: Tại sao công ty đầu tư training này?
- [ ] ROI statement rõ ràng: Sau training, nhân viên sẽ làm được gì khác?
- [ ] Real data từ chính doanh nghiệp (anonymized)
- [ ] Manager briefing guide (cho quản lý trực tiếp)
- [ ] 30-day action plan sau training

---

## PATTERN 3: Onboarding Program
**Ví dụ:** Data Team Onboarding, ICT Department Induction, New Hire Technical Training

### Đặc điểm
- Học viên = người mới, cần hệ thống hóa kiến thức nhanh
- Mix giữa culture/process và technical skills
- Có timeline cố định (30-60-90 days)
- Nhiều stakeholders: HR, Team Lead, IT

### Cấu trúc 30-60-90 Day Plan
```
WEEK 1-2 (30 Days): Foundation
├── Company culture, values, org chart
├── Tools & systems setup (email, Jira, Git, BI tools)
├── Team introduction + buddy system
└── Shadow senior colleague

WEEK 3-8 (60 Days): Integration
├── Core technical training (role-specific)
├── Attend real meetings, take notes
├── First small project (with mentor)
└── Mid-point check-in với Manager

WEEK 9-12 (90 Days): Contribution
├── Independent project
├── Process improvement proposal
├── 360° feedback
└── Career development plan
```

### Chapter Template cho Onboarding
| Yếu tố | Nội dung |
|--------|----------|
| **Who** | Người phụ trách dẫn dắt (HR? Team Lead? IT?) |
| **What** | Kiến thức/kỹ năng cụ thể |
| **How** | Format: self-paced / shadowing / workshop |
| **Verify** | Cách confirm đã hoàn thành (quiz, checklist, demo) |
| **Timeline** | Ngày X đến ngày Y |

---

## PATTERN 4: Short Workshop / Bootcamp (1-3 ngày)
**Ví dụ:** Power BI Weekend Bootcamp, SQL Intensive, AI Tools Sprint

### Đặc điểm
- Density cao: nhiều nội dung trong ít thời gian
- Không có homework, mọi thứ làm tại chỗ
- Kết thúc bằng mini demo/showcase
- Năng lượng quan trọng: gamification, breaks, networking

### Cấu trúc 1-Day Workshop (7 giờ)
```
09:00-09:30  Kickoff + Icebreaker + Goal setting
09:30-11:00  Module 1: Foundation (90 phút)
11:00-11:15  Break
11:15-12:30  Module 2: Core Skills Lab (75 phút)
12:30-13:30  Lunch + Networking
13:30-15:00  Module 3: Advanced Application (90 phút)
15:00-15:15  Break
15:15-16:30  Capstone Sprint (75 phút)
16:30-17:00  Showcase + Certificate + Wrap-up
```

### Cấu trúc 3-Day Bootcamp
```
Day 1: Foundation — Concept + Basic Tools + Mini Challenge
Day 2: Application — Real Cases + Advanced Features + Group Project
Day 3: Mastery — Optimization + Capstone + Demo Day
```

### Gamification Elements (khuyến nghị cho Workshop)
- Points system cho mỗi exercise hoàn thành
- Team competition (nếu >10 người)
- "Fastest solver" badge
- Leaderboard real-time

---

## PATTERN 5: E-Learning / Self-Paced Course
**Ví dụ:** Online course trên nền tảng LMS/MOOC của {organization}, asynchronous learning

### Đặc điểm
- Không có instructor trực tiếp → nội dung phải self-explanatory
- Video là xương sống (không phải slide)
- Quiz sau mỗi lesson (gating: phải pass quiz mới học tiếp)
- Community + Q&A forum thay thế live session

### Cấu trúc Module chuẩn cho khóa self-paced
```
Module N: [Tên]
├── Video 1: Intro + Overview (3-5 phút)
├── Video 2: Concept Explanation (8-12 phút)
├── Video 3: Demo / Walkthrough (10-15 phút)
├── Quiz: 5-8 câu (pass rate 70%)
├── Video 4: Case Study (8-10 phút)
├── Practice File: Dataset + Exercise
└── Blog Post: Deep-dive reading (optional)
```

### Video Production Guidelines
| Loại video | Độ dài tối ưu | Style |
|-----------|---------------|-------|
| Intro/Hook | 1-2 phút | Energetic, problem statement |
| Concept | 5-8 phút | Slides + voiceover |
| Demo/Tutorial | 8-15 phút | Screen recording + talking head |
| Case Study | 5-10 phút | Story + data visualization |
| Recap | 2-3 phút | Summary, key takeaways |

Voiceover bằng giọng clone: viết lời đọc theo skill `voice-routing` (plugin `agent-voice-studio`, `vietnamese-tts-script.md`): chuẩn hoá từ nước ngoài và gắn marker sắc thái của giọng thay cho việc đổi giọng.

### Điều chỉnh cho người học online tự học
- Ngôn ngữ conversational, có humor nhẹ; quick win sớm (Module 1 phải cho học viên làm được gì đó ngay)
- Video tối đa 12 phút/video, có progress bar, auto-pause quiz; micro-chunking 15-20 phút/module
- Gamification: points, badges, streak, leaderboard; cộng đồng: discussion forum, Q&A với giảng viên
- Capstone dạng portfolio có thể showcase (LinkedIn); nhắc nhở qua email nếu không đăng nhập 3 ngày
- Certificate mang logo tổ chức phát hành `{organization}`, chia sẻ được

### SEO & Discoverability cho khóa self-paced
- Course title: [Tool/Skill] + [Job Role] + [Outcome] (VD: "Power BI cho Data Analyst: Từ Zero đến Dashboard")
- Tags: tối thiểu 5 tags liên quan
- Description: Problem → Solution → What you'll learn → Who it's for
- Thumbnail: Tool logo + số lesson + level badge

---

## 🔀 Hybrid Pattern (Blended Learning)

### Công thức: 40% Online + 60% Live Sessions
```
Pre-work (Online, self-paced):
├── Video intro: 15-20 phút
├── Reading materials
└── Pre-assessment quiz

Live Session (2-3 giờ):
├── Q&A từ pre-work
├── Deep-dive labs
├── Group discussion & case study
└── Assignment briefing

Post-work (Online):
├── Practice exercises
├── Final quiz
└── Capstone submission
```

---

## 🎯 Pattern Selection Guide

| Nếu... | Dùng Pattern |
|--------|-------------|
| Khóa kỹ thuật, nhiều lab, dataset | Tech/Data (#1) |
| Training cho toàn công ty, nhiều level | Corporate (#2) |
| Người mới vào team | Onboarding (#3) |
| Giới hạn 1-3 ngày, intensity cao | Workshop (#4) |
| Video-based, học online | E-Learning (#5) |
| Kết hợp online + live | Hybrid |
