"""Prompt tuning experiment package for the Avai (சங்க அவை) agent.

``prompts_v1.json`` is the locked dataset, ``rubric_v1.json`` the scoring rubric,
``baseline.py`` the capture runner. PROTOCOL.md explains the experiment.
"""

__all__ = ["PROMPTS_FILE", "RUBRIC_FILE", "REPORTS_DIR"]

from pathlib import Path

PROMPTS_FILE = Path(__file__).resolve().parent / "prompts_v1.json"
RUBRIC_FILE = Path(__file__).resolve().parent / "rubric_v1.json"
REPORTS_DIR = Path(__file__).resolve().parent / "reports"
