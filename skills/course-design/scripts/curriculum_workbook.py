#!/usr/bin/env python3
"""Validate an existing Academy curriculum workbook and export its quiz rows to CSV."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import date
import math
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

if __package__:
    from .academy_paths import find_path, safe_path
    from .course_materials import publish_new
else:
    from academy_paths import find_path, safe_path
    from course_materials import publish_new


@dataclass(frozen=True)
class TableSchema:
    columns: tuple[str, ...]
    optional: frozenset[str]

    @classmethod
    def from_columns(cls, names: str, optional: str = "") -> TableSchema:
        return cls(tuple(names.split()), frozenset(optional.split()))


SCHEMA = {
    "CHAPTER": TableSchema.from_columns(
        "Chapter_ID Chapter_Name Part/Section Duration_Min Bloom_Level Learning_Objectives "
        "Key_Concepts Main_Content Activities Exercises Supporting_Blog Supporting_Video Dataset_File Tools_Required Notes",
        "Part/Section Supporting_Blog Supporting_Video Dataset_File Notes",
    ),
    "BLOG": TableSchema.from_columns(
        "Blog_ID Related_Chapter Blog_Title Blog_Type Summary Target_Reader Estimated_ReadTime Word_Count "
        "Outline_H2 Key_Points Writing_Prompt Call_To_Action Platform Status URL",
        "Word_Count URL",
    ),
    "VIDEO": TableSchema.from_columns(
        "Video_ID Related_Chapter Video_Title Video_Type Duration_Min Presenter_Style Content_Summary "
        "Script_Outline Key_Sections Visual_Notes Software_Tools Dataset_Used Production_Notes Status Video_URL",
        "Visual_Notes Dataset_Used Production_Notes Video_URL",
    ),
    "CAPSTONE": TableSchema.from_columns(
        "Capstone_ID Project_Name Business_Context Objective Duration_Hours Submission_Format Dataset_Description "
        "Dataset_Schema Dataset_File Required_Tasks Bonus_Tasks Rubric_Functionality Rubric_Design Rubric_Accuracy "
        "Rubric_Innovation Pass_Score Max_Score Deadline Sample_Output",
        "Bonus_Tasks Deadline Sample_Output",
    ),
    "QUIZ": TableSchema.from_columns(
        "Quiz_ID Related_Chapter Quiz_Type Bloom_Level Difficulty Question Option_A Option_B Option_C Option_D "
        "Correct_Answer Explanation Ordering_Items Matching_Left Matching_Right Fill_Answer Time_Limit_Sec Tags",
        "Option_A Option_B Option_C Option_D Ordering_Items Matching_Left Matching_Right Fill_Answer Time_Limit_Sec Tags",
    ),
    "FLASHCARD": TableSchema.from_columns(
        "Card_ID Front Back Concept Source Difficulty Next_Review", "Concept Source Difficulty"
    ),
}
REQUIRED_SHEETS = ("README", "CHAPTER", "BLOG", "VIDEO", "CAPSTONE", "QUIZ", "QUIZ_STATS")
QUIZ_TYPES = {"SC", "MC", "TF", "Ordering", "Matching", "Fill"}
DIFFICULTIES = {"Easy", "Medium", "Hard"}
QUIZ_FOOTERS = {
    "tổng câu hỏi", "ordering", "matching", "fill",
    *(f"{kind.lower()} {suffix}" for kind in QUIZ_TYPES for suffix in ("count", "%")),
}
NUMERIC_COLUMNS = {
    "Duration_Min", "Estimated_ReadTime", "Word_Count", "Duration_Hours", "Pass_Score", "Max_Score", "Time_Limit_Sec",
}
INTEGER_COLUMNS = {"Duration_Min", "Estimated_ReadTime", "Word_Count", "Time_Limit_Sec"}


def blank(value: object) -> bool:
    return value is None or isinstance(value, str) and not value.strip()


def validate_cell(value: object, column: str, location: str) -> None:
    if column in NUMERIC_COLUMNS:
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{location}: {column} must be a non-negative number")
        if column in INTEGER_COLUMNS and not float(value).is_integer():
            raise ValueError(f"{location}: {column} must be a whole number")
    elif column == "Next_Review":
        if isinstance(value, date):
            return
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            try:
                date.fromisoformat(value)
                return
            except ValueError:
                pass
        raise ValueError(f"{location}: {column} must be an Excel date or YYYY-MM-DD")
    elif not isinstance(value, str):
        raise ValueError(f"{location}: {column} must be text")


def quiz_list(value: str | None, column: str, location: str) -> list[str]:
    items = [item.strip() for item in (value or "").split(";")]
    if not all(items):
        raise ValueError(f"{location}: {column} needs nonempty items separated by semicolons")
    return items


def validate_quiz(record: dict, location: str) -> None:
    kind = record["Quiz_Type"]
    if kind not in QUIZ_TYPES:
        raise ValueError(f"{location}: unsupported Quiz_Type {kind!r}")
    if record["Difficulty"] not in DIFFICULTIES:
        raise ValueError(f"{location}: invalid Difficulty {record['Difficulty']!r}")
    if kind in ("SC", "MC"):
        selected = quiz_list(record["Correct_Answer"], "Correct_Answer", location)
        available = {letter for letter in "ABCD" if not blank(record[f"Option_{letter}"])}
        expected = len(selected) == 1 if kind == "SC" else len(selected) >= 2
        if not expected or len(set(selected)) != len(selected) or set(selected) - available or len(available) < 2:
            raise ValueError(f"{location}: Correct_Answer for {kind} must select distinct populated Option_A–D values")
    elif kind == "TF" and record["Correct_Answer"].strip().casefold() not in ("true", "false", "t", "f", "đúng", "sai"):
        raise ValueError(f"{location}: Correct_Answer for TF must clearly indicate true or false")
    elif kind == "Ordering":
        if len(quiz_list(record["Ordering_Items"], "Ordering_Items", location)) < 2:
            raise ValueError(f"{location}: Ordering_Items requires at least two items")
    elif kind == "Matching":
        left = quiz_list(record["Matching_Left"], "Matching_Left", location)
        right = quiz_list(record["Matching_Right"], "Matching_Right", location)
        if len(left) < 2 or len(left) != len(right):
            raise ValueError(f"{location}: Matching_Left and Matching_Right must have the same size, at least two")
    elif kind == "Fill" and blank(record["Fill_Answer"]):
        raise ValueError(f"{location}: Fill_Answer is required for Fill")


def read_table(sheet, schema: TableSchema) -> list[dict]:
    # Some workbooks include styled blank columns beyond the header.
    rows = sheet.iter_rows()
    header = [cell.value for cell in next(rows, ())]
    while header and blank(header[-1]):
        header.pop()
    if tuple(header) != schema.columns:
        raise ValueError(f"{sheet.title}: row 1 must be {' | '.join(schema.columns)}")

    result = []
    known_ids = set()
    seen_footer = False
    id_column = schema.columns[0]
    for number, cells in enumerate(rows, 2):
        values = tuple(cell.value for cell in cells)
        if all(blank(value) for value in values):
            continue
        if (sheet.title == "QUIZ" and isinstance(values[0], str)
                and values[0].strip().rstrip(":").lower() in QUIZ_FOOTERS
                and all(blank(value) for value in values[3:])):
            seen_footer = True
            continue
        location = f"{sheet.title} row {number}"
        if seen_footer:
            raise ValueError(f"{location}: move authored quiz rows before the statistics footer")
        if any(not blank(value) for value in values[len(schema.columns):]):
            raise ValueError(f"{location}: data extends beyond the defined workbook columns")

        record = dict(zip(schema.columns, values))
        for column, cell in zip(schema.columns, cells):
            value = cell.value
            if cell.data_type in ("f", "e"):
                raise ValueError(f"{location}: {column} must contain an authored value, without a formula or error")
            if blank(value):
                if column not in schema.optional:
                    raise ValueError(f"{location}: missing {column}")
            else:
                validate_cell(value, column, location)

        identifier = record[id_column]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", identifier) or identifier in known_ids:
            raise ValueError(f"{location}: invalid or duplicate {id_column} {identifier!r}")
        known_ids.add(identifier)
        if sheet.title == "QUIZ":
            validate_quiz(record, location)
        if sheet.title == "CAPSTONE" and not 0 <= record["Pass_Score"] <= record["Max_Score"]:
            raise ValueError(f"{location}: Pass_Score must be between zero and Max_Score")
        result.append(record)
    return result


def validate_references(tables: dict[str, list[dict]]) -> None:
    chapters = {row["Chapter_ID"] for row in tables["CHAPTER"]}
    if not chapters:
        raise ValueError("CHAPTER requires at least one authored row")
    for sheet in ("BLOG", "VIDEO", "QUIZ"):
        for row in tables[sheet]:
            if row["Related_Chapter"] not in chapters:
                identifier = row[SCHEMA[sheet].columns[0]]
                raise ValueError(f"{sheet} {identifier}: unknown Related_Chapter {row['Related_Chapter']!r}")
    for sheet, column in (("BLOG", "Supporting_Blog"), ("VIDEO", "Supporting_Video")):
        id_column = SCHEMA[sheet].columns[0]
        known = {row[id_column] for row in tables[sheet]}
        for row in tables["CHAPTER"]:
            if blank(row[column]):
                continue
            linked = set(re.split(r"[,;\s]+", row[column].strip().strip(",;")))
            if unknown := linked - known:
                raise ValueError(f"CHAPTER {row['Chapter_ID']}: {column} references unknown IDs {', '.join(sorted(unknown))}")


def read_curriculum(source: Path) -> dict[str, list[dict]]:
    source = safe_path(source)
    if source.suffix.lower() != ".xlsx":
        raise ValueError("Source must be an existing .xlsx workbook")
    try:
        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
    except ModuleNotFoundError as exc:
        raise ValueError("Workbook support needs openpyxl from requirements-authoring.txt") from exc

    try:
        workbook = load_workbook(source, read_only=True, data_only=False, keep_links=False)
    except (BadZipFile, InvalidFileException, KeyError, ParseError) as exc:
        raise ValueError(f"Cannot open workbook {source.name}: {exc}") from exc
    try:
        names = tuple(workbook.sheetnames)
        if names not in (REQUIRED_SHEETS, (*REQUIRED_SHEETS, "FLASHCARD")):
            raise ValueError(f"Expected sheets in this order: {', '.join(REQUIRED_SHEETS)}; optional FLASHCARD last")
        tables = {name: read_table(workbook[name], schema) for name, schema in SCHEMA.items() if name in names}
        validate_references(tables)
        return tables
    finally:
        workbook.close()


def export_quiz(tables: dict[str, list[dict]], target: Path) -> Path:
    """Write one new UTF-8 CSV with the authored QUIZ columns and row order."""
    target = safe_path(target)
    if target.suffix.lower() != ".csv":
        raise ValueError("Quiz export needs a .csv output path")
    if os.path.lexists(target):
        raise FileExistsError(f"Output already exists: {target}")
    rows = tables["QUIZ"]
    if not rows:
        raise ValueError("QUIZ has no authored question rows to export")
    for row in rows:
        for column, value in row.items():
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                raise ValueError(f"QUIZ {row['Quiz_ID']}: {column} begins with a spreadsheet formula prefix. "
                                 "Review that authored cell before exporting CSV.")

    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".academy-", dir=target.parent) as temp:
        staged = Path(temp) / target.name
        with staged.open("w", encoding="utf-8-sig", newline="") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=SCHEMA["QUIZ"].columns)
            writer.writeheader()
            writer.writerows(rows)
        publish_new(staged, target)
    return target


def output_path(target: Path, workspace: Path | None) -> Path:
    environ = dict(os.environ)
    workspace_keys = ("WS_AGENT_ACADEMY_TEAM", "ACADEMY_WORK", "OPCOS_ROOT", "OPCOS_WORKSPACES")
    if not (workspace or any(environ.get(key) for key in workspace_keys)):
        return safe_path(target)
    root = find_path("assessments", repo=Path(__file__).resolve().parents[3], environ=environ,
                     explicit=workspace, allow_learners=False)
    selected = safe_path(target if target.is_absolute() else root / target)
    if selected == root or not selected.is_relative_to(root):
        raise ValueError(f"Quiz export must be under the selected assessments directory: {root}")
    return selected


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    validation = commands.add_parser("validate", help="check the existing workbook without writing files")
    validation.add_argument("source", type=Path)
    export = commands.add_parser("export-quiz", help="export quiz rows for third-party LMS mapping")
    export.add_argument("source", type=Path)
    export.add_argument("--output", type=Path, required=True)
    export.add_argument("--workspace", type=Path)
    args = parser.parse_args(argv)

    try:
        tables = read_curriculum(args.source)
        if args.action == "validate":
            print(", ".join(f"{name}: {len(rows)}" for name, rows in tables.items()))
        else:
            print(export_quiz(tables, output_path(args.output, args.workspace)))
    except (ValueError, OSError, ParseError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
