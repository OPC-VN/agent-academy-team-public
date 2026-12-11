#!/usr/bin/env python3
"""Compatibility entry point for the curriculum_workbook course-design tool."""

import sys

if __package__:
    from ._academy_course import load_tool
else:
    from _academy_course import load_tool


tool = load_tool("curriculum_workbook")
if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    raise SystemExit(tool.main())
sys.modules[__name__] = tool
