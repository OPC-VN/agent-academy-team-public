# Literature review — mẫu bảng và bộ tiêu chí

Phần chi tiết của `SKILL.md` (các bước 3, 5, 6 và mục Đầu ra). Điền theo quy trình, không đổi thứ tự cột.

## Nhật ký tìm kiếm (bước 3)

```markdown
| Database | Date searched | Query | Filters | Results | Export |
| --- | --- | --- | --- | ---: | --- |
| PubMed | 2026-05-11 | `("CRISPR"[tiab] OR "Cas9"[tiab]) AND "sickle cell"[tiab]` | 2020:2026, English | 86 | PMID list |
| arXiv | 2026-05-11 | `CRISPR sickle cell gene editing` | q-bio, 2020:2026 | 9 | BibTeX |
```

Lưu ID thô, URL, DOI, abstract, ghi chú ở file riêng; nhật ký chỉ giữ truy vấn và số đếm.

## Lý do loại nguồn (bước 5)

- sai quần thể (wrong population)
- sai can thiệp (wrong intervention)
- sai kết cục (wrong outcome)
- không phải nghiên cứu gốc (not primary research)
- trùng (duplicate)
- không có toàn văn (unavailable full text)
- ngoài khoảng thời gian (outside date range)

Ghi số lượng loại theo từng lý do để dựng sơ đồ dòng chảy sàng lọc.

## Bảng trích dữ liệu (bước 6)

```markdown
| Study | Design | Population/Data | Method | Comparator | Outcome | Key finding | Limitations |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Author Year | RCT/cohort/review/etc. | sample or corpus | method | baseline | measured outcome | result | caveat |
```

Bài kỹ thuật: thêm dataset, benchmark, metric, baseline, ghi chú tái lập.

## Mẫu đầu ra

```markdown
# Literature Review: <Topic>

Generated: <date>
Review type: <narrative | scoping | systematic | meta-analysis>
Search window: <dates>
Databases: <list>

## Research Question

## Search Strategy

## Inclusion and Exclusion Criteria

## Evidence Summary

## Thematic Synthesis

## Gaps and Limitations

## References

## Search Log
```
