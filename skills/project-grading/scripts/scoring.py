"""Tool-neutral validation of project scores, evidence, and instructor approval."""

from __future__ import annotations

from collections import defaultdict
import re


CURRENT_SCHEMA = "project-review/1"
LEGACY_SCHEMA = "review/1"
DEFAULT_MAX = {"requirement": 25, "technical": 25, "insight": 20, "presentation": 15, "polish": 15}
LEGACY_MAX = {"requirement": 25, "technical": 30, "insight": 20, "presentation": 20, "polish": 5}


class ReviewNotConfirmed(Exception):
    """An instructor confirmation or required evidence is missing."""

    def __init__(self, ids: list[str]) -> None:
        self.ids = ids
        super().__init__(", ".join(ids))


def object_value(value: object, label: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{label}: cần đối tượng JSON")
    return value


def list_value(value: object, label: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{label}: cần danh sách JSON")
    return value


def nonempty(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: cần nội dung")
    return value


def score_value(value: object, maximum: int, label: str) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{label}: điểm phải là số nguyên từ 0 đến {maximum}")
    return value


def rubric(doc: dict) -> dict[str, dict]:
    if "rubric" not in doc:
        if doc["rubric_version"] != "general/1":
            raise ValueError("rubric_version: dùng general/1 hoặc khai tiêu chí trong rubric")
        return {key: {"max": value} for key, value in DEFAULT_MAX.items()}
    if doc["rubric_version"] == "general/1":
        raise ValueError("rubric_version: general/1 dành cho rubric mặc định. Đặt mã riêng cho rubric tùy chỉnh.")
    criteria = {}
    for entry in list_value(doc["rubric"], "rubric"):
        entry = object_value(entry, "rubric")
        key = nonempty(entry.get("id"), "rubric.id")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", key) or key in criteria:
            raise ValueError(f"rubric.id: mã sai hoặc trùng {key}")
        label = nonempty(entry.get("label"), f"rubric.{key}.label")
        maximum = entry.get("max")
        if type(maximum) is not int or maximum < 1:
            raise ValueError(f"rubric.{key}.max: cần điểm tối đa là số nguyên dương")
        criteria[key] = {"label": label, "max": maximum}
    if not criteria:
        raise ValueError("rubric: cần ít nhất một tiêu chí")
    return criteria


def evidence_by_criterion(doc: dict, criteria: dict) -> dict[str, list[dict]]:
    grouped = defaultdict(list)
    for number, item in enumerate(list_value(doc.get("evidence", []), "evidence"), 1):
        label = f"evidence[{number}]"
        item = object_value(item, label)
        for field in ("artifact_type", "criterion_id", "observation", "evidence_ref"):
            nonempty(item.get(field), f"{label}.{field}")
        if not isinstance(item.get("limitations", ""), str):
            raise ValueError(f"{label}.limitations: cần ghi chú dạng văn bản")
        if "verified" in item and type(item["verified"]) is not bool:
            raise ValueError(f"{label}.verified: chỉ nhận true hoặc false")
        key = item["criterion_id"]
        if key not in criteria:
            raise ValueError(f"{label}.criterion_id: không có tiêu chí {key}")
        grouped[key].append(item)
    return grouped


def evaluate(doc: dict) -> tuple[dict, tuple[str, ...]]:
    """Normalize a draft, hold scoring when evidence is incomplete, and validate any declared total."""
    doc = object_value(doc, "Review")
    if doc.get("schema") != CURRENT_SCHEMA:
        raise ValueError(f"schema: dùng {CURRENT_SCHEMA}")
    nonempty(doc.get("rubric_version"), "rubric_version")
    nonempty(doc.get("project_name"), "project_name")
    if "confirmed" in doc and type(doc["confirmed"]) is not bool:
        raise ValueError("confirmed: chỉ nhận true hoặc false")
    criteria = rubric(doc)
    source = object_value(doc.get("scores", {}), "scores")
    if unknown := source.keys() - criteria.keys():
        raise ValueError(f"scores: tiêu chí lạ {', '.join(sorted(unknown))}")
    grouped = evidence_by_criterion(doc, criteria)

    scores = {}
    needs_review = []
    submitted_total = 0
    all_scores_present = True
    for key, criterion in criteria.items():
        entry = object_value(source.get(key, {}), f"scores.{key}")
        proposed = entry.get("score")
        if proposed is not None:
            submitted_total += score_value(proposed, criterion["max"], f"scores.{key}")
        else:
            all_scores_present = False
        comment = entry.get("comment", "")
        if not isinstance(comment, str):
            raise ValueError(f"scores.{key}.comment: cần nội dung dạng văn bản")
        evidence = grouped[key]
        if proposed is None or not comment.strip() or not any(item.get("verified", True) for item in evidence):
            needs_review.append(key)
            proposed = None
        scores[key] = {**criterion, "score": proposed, "comment": comment, "evidence": evidence}

    total_max = sum(criterion["max"] for criterion in criteria.values())
    if doc.get("total_score") is not None:
        declared = score_value(doc["total_score"], total_max, "total_score")
        if not all_scores_present or declared != submitted_total:
            raise ValueError("total_score phải bằng tổng điểm từng tiêu chí đã khai")
    if doc.get("pass_score") is not None:
        score_value(doc["pass_score"], total_max, "pass_score")

    normalized = {**doc, "scores": scores, "total_max": total_max,
                  "total_score": None if needs_review else submitted_total}
    normalized.pop("review_gate", None)
    return normalized, tuple(needs_review)


def legacy_scores(doc: dict, require_detail_approval: bool) -> dict:
    scores = object_value(doc.get("scores"), "scores")
    if scores.keys() != LEGACY_MAX.keys():
        raise ValueError(f"scores: cần đủ các tiêu chí {' '.join(LEGACY_MAX)}")
    normalized = {}
    for key, maximum in LEGACY_MAX.items():
        entry = object_value(scores[key], f"scores.{key}")
        if require_detail_approval and (entry.get("confirmed") is not True or entry.get("score") is None):
            raise ReviewNotConfirmed([f"score.{key}"])
        if "max" in entry and (type(entry["max"]) is not int or entry["max"] != maximum):
            raise ValueError(f"scores.{key}.max: cần {maximum}")
        normalized[key] = {"score": score_value(entry.get("score"), maximum, f"scores.{key}"), "max": maximum}
    return normalized


LEGACY_FEEDBACK = {
    "overview": "overview",
    "strength": "strengths",
    "weakness": "weaknesses",
    "improvement": "improvements",
    "knowledge_gap": "knowledge_gaps",
    "detailed": "detailed_comments",
}


def legacy_review(doc: dict) -> dict:
    """Decode the established review/1 format without importing the original reading tool."""
    items = list_value(doc.get("items"), "items")
    seen = set()
    collected: dict[str, list] = defaultdict(list)
    for entry in items:
        entry = object_value(entry, "items")
        item_id = nonempty(entry.get("id"), "items.id")
        if item_id in seen:
            raise ValueError(f"items: trùng mã {item_id}")
        seen.add(item_id)
        if entry.get("confirmed") is not True:
            raise ReviewNotConfirmed([item_id])
        key = nonempty(entry.get("kind"), f"{item_id}.kind")
        if "value" not in entry:
            raise ValueError(f"{item_id}: thiếu value")
        collected[key].append(entry["value"])

    scores = legacy_scores(doc, require_detail_approval=True)
    total = sum(entry["score"] for entry in scores.values())
    if "total_score" in doc and score_value(doc["total_score"], 100, "total_score") != total:
        raise ValueError("total_score phải bằng tổng điểm từng tiêu chí")
    evaluation = {
        "student_name": doc.get("student", ""),
        "project_name": doc.get("project_type") or "",
        "rubric_version": LEGACY_SCHEMA,
        "scores": scores,
        "total_score": total,
        "total_max": 100,
    }
    for legacy, canonical in LEGACY_FEEDBACK.items():
        for lang in ("vi", "en"):
            value = collected[f"{legacy}_{lang}"]
            field = canonical if lang == "vi" else f"{canonical}_en"
            evaluation[field] = "\n\n".join(nonempty(text, field) for text in value) if legacy == "overview" else value
    if total >= 90:
        evaluation.update(grade="Xuất sắc", grade_en="Excellent")
    elif total >= 80:
        evaluation.update(grade="Giỏi", grade_en="Good")
    elif total >= 65:
        evaluation.update(grade="Khá", grade_en="Above Average")
    elif total >= 50:
        evaluation.update(grade="Trung bình", grade_en="Average")
    else:
        evaluation.update(grade="Yếu", grade_en="Weak")
    name = evaluation["student_name"]
    evaluation["email_summary"] = f"Chào bạn {name},\n\nĐiểm dự án của bạn là {total}/100. Mời bạn đọc bản phản hồi đính kèm."
    evaluation["email_summary_en"] = f"Hello {name},\n\nYour project scored {total}/100. Please see the attached feedback."
    return evaluation


def load_confirmed(raw: dict, evaluation_date: str = "") -> dict:
    """Accept approved current reviews and the two supported legacy JSON formats."""
    raw = object_value(raw, "Review")
    schema = raw.get("schema")
    if schema == CURRENT_SCHEMA:
        evaluation, needs_review = evaluate(raw)
        pending = list(needs_review)
        if raw.get("confirmed") is not True:
            pending.insert(0, "confirmed")
        if pending:
            raise ReviewNotConfirmed(pending)
    elif schema == LEGACY_SCHEMA:
        evaluation = legacy_review(raw)
    elif schema is None:
        if raw.get("confirmed") is not True:
            raise ReviewNotConfirmed(["confirmed"])
        scores = legacy_scores(raw, require_detail_approval=False)
        total = sum(entry["score"] for entry in scores.values())
        if score_value(raw.get("total_score"), 100, "total_score") != total:
            raise ValueError("total_score phải bằng tổng điểm từng tiêu chí")
        evaluation = {**raw, "scores": scores, "total_max": 100}
    else:
        raise ValueError(f"schema không hỗ trợ: {schema}")
    if evaluation_date:
        evaluation.setdefault("evaluation_date", evaluation_date)
    return {**evaluation, "review_gate": "passed"}
