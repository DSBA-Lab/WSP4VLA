"""Spot checks against the manuscript, independent of the generated Markdown."""

from pathlib import Path
from runpy import run_path

import pytest


@pytest.fixture(scope="module")
def report():
    script = Path(__file__).resolve().parents[1] / "results/reproduce.py"
    return run_path(str(script))["report"]()


def test_frozen_report(report):
    assert (
        report
        == (Path(__file__).resolve().parents[1] / "results/tables.md").read_text()
    )


def test_published_contrasts(report):
    # Paired rotation, new-start controls, and joint gains on the two benchmarks.
    for row in [
        "matched | original | +18.1 [8.0, 27.4]",
        "matched | shuffled | +21.2 [11.5, 30.9]",
        "xvla-libero90 | joint | 50/64 | 42 | 41 | 0 | 63/64 | +9.4 [-4.7, 23.4]",
        "smol-metaworld | joint | 29/96 | 17 | 15 | 8 | 30/48 | -17.7 [-28.1, -8.3]",
        "smol-libero90 | translation | -18.8 [-34.4, -3.1]",
    ]:
        assert f"| {row} |" in report


def test_paired_figures(report):
    for row in [
        "xvla-libero90 | translation | 13/32 | 15/32 | 9/32 | 6/32",
        "xvla-libero90 | 16 | 1 | 25 | 12",
        "smol-metaworld | 6 | 1 | 9 | 29",
    ]:
        assert f"| {row} |" in report
