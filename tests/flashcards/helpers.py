"""Chèn đường dẫn script thẻ ghi nhớ vào sys.path (theo mẫu tests/powerbi_grading/helpers.py)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "skills", "exam-design", "scripts")
FIXTURES = os.path.join(HERE, "fixtures")
CARDS = os.path.join(FIXTURES, "cards.yaml")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
