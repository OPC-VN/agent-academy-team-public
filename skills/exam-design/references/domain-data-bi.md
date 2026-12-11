# Domain topics — data / bi

> Tách từ domain-topics.md 18/08/2026 (H9) — đọc ĐÚNG file domain của đề thi, đừng đọc cả bộ.

### 3.1. Data Analytics / BI / Power BI / Microsoft Fabric

#### Key decisions / conclusions
- Ưu tiên hướng tiếp cận **từ business question → KPI → data model → transformation → visualization → adoption**, không đi ngược từ tool trước.
- Power BI không chỉ là dashboard tool; trong nhiều bài toán phải nhìn như một phần của **hệ Data Platform** gồm Dataflow, Warehouse/Lakehouse, Semantic Model, governance.
- Microsoft Fabric được xem là hướng đi phù hợp cho các hệ thống cần scale, đồng bộ dữ liệu, semantic modeling, refresh, governance và tích hợp AI.
- Các bài toán phân tích phải đi theo logic **chỉ tiêu + chiều phân tích + báo cáo + ý nghĩa nghiệp vụ**, không chỉ dựng biểu đồ.

#### Preferred approaches / frameworks
- Framework lặp lại nhiều lần:
  1. **Business Objective**
  2. **Key Analysis / KPI**
  3. **Dimensions / chiều phân tích**
  4. **Data Dictionary**
  5. **Relationship Mapping**
  6. **Report List**
  7. **Prototype / Dashboard Design**
- Ưu tiên **star schema / semantic clarity / measure naming chuẩn**.
- Thích trình bày theo dạng:
  - mục tiêu
  - nguồn dữ liệu
  - metric
  - dimension
  - business meaning
  - visualization recommendation

#### Code snippets / templates quan trọng
```DAX
dim_date =
ADDCOLUMNS (
    CALENDAR ( DATE(2021,1,1), DATE(2030,12,31) ),
    "Year", YEAR ( [Date] ),
    "MonthNo", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMMM" ),
    "YearMonth", FORMAT ( [Date], "YYYY-MM" ),
    "Quarter", "Q" & FORMAT ( [Date], "Q" )
)
```

```DAX
-- Pattern measure naming
[Doanh thu]
[Doanh thu YTD]
[Doanh thu LY]
[Doanh thu YoY %]
[Rank Khách hàng theo Doanh thu]
```

```sql
-- Pattern: aggregate by CIF/customer before segmentation
WITH base AS (
    SELECT
        cif,
        SUM(deposit_balance) AS current_deposit_balance,
        SUM(loan_balance) AS current_loan_balance
    FROM fact_customer_balance
    GROUP BY cif
)
SELECT * FROM base;
```

#### Always / Never
- **Luôn** giải thích ý nghĩa nghiệp vụ của chỉ số.
- **Luôn** phân biệt measure tính toán, dimension phân loại, fact dữ liệu giao dịch.
- **Không bao giờ** chỉ đưa DAX/SQL mà không nói business meaning.
- **Không bao giờ** coi dashboard đẹp là đủ nếu KPI sai logic.

---

### 3.2. Data Warehouse / Lakehouse / Semantic Model / Integration

#### Key decisions / conclusions
- Nhiều dự án nên đi theo mô hình **Lakehouse/Warehouse + Semantic Model + Power BI** thay vì BI rời rạc.
- Với hệ thống doanh nghiệp, phải tính đến:
  - sync data
  - backup
  - refresh frequency
  - security
  - ownership
  - cost scaling
- Semantic layer là phần cực quan trọng để tránh logic KPI bị phân tán.

#### Preferred approaches / frameworks
- Chuẩn hoá tài liệu triển khai:
  - **Data Dictionary**
  - **Relationship Mapping**
  - **KPI Glossary**
  - **Danh sách báo cáo**
  - **Key Analysis**
- Khi phân tích giải pháp hạ tầng: so sánh theo
  - chi phí
  - độ mở rộng
  - thời gian triển khai
  - mức độ maintain
  - mức độ self-service

#### Code snippets / templates quan trọng
```text
Template Data Dictionary:
STT | Tên bảng | Tên cột | Loại dữ liệu | Mô tả | Ý nghĩa nghiệp vụ | PK/FK
```

```text
Template KPI Glossary:
STT | Tên chỉ tiêu | Nhóm | Định nghĩa | Cách tính | Ý nghĩa
```

#### Always / Never
- **Luôn** thiết kế theo hướng có thể mở rộng.
- **Luôn** xem semantic model là lớp logic chuẩn hóa.
- **Không bao giờ** triển khai integration mà bỏ qua lineage, refresh, ownership.
- **Không bao giờ** gom mọi logic KPI vào visual/report.

---

