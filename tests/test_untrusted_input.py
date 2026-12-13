"""Untrusted input at the engine's edges: sign-in redirect paths, CSV cells, feasibility overrides and list limits.
These run without the database: each check happens before any query."""

import pytest

from engine.accounts import _safe_next
from engine.csv_cells import read_cell, safe_cell


@pytest.mark.parametrize(
    "bad",
    [
        None,
        "",
        "deals",
        "//evil.example",
        "/\\evil.example",
        "/\t/evil.example",
        "/\n/evil.example",
        "https://evil.example/",
        "javascript:alert(1)",
    ],
)
def test_sign_in_next_refuses_other_sites(bad):
    assert _safe_next(bad) == "/"


@pytest.mark.parametrize("good", ["/", "/deals", "/parcels/16121020310000/feasibility?exit=hold#scenario-b"])
def test_sign_in_next_keeps_paths_on_this_site(good):
    assert _safe_next(good) == good


@pytest.mark.parametrize(
    "text", ['=HYPERLINK("http://evil.example","x")', "+1+1", "-2+3", "@SUM(A1)", "\tx", "\rx"]
)
def test_csv_cells_cannot_run_formulas(text):
    assert safe_cell(text) == "'" + text
    assert read_cell(safe_cell(text)) == text


def test_csv_cells_leave_numbers_and_plain_text_alone():
    assert safe_cell(-275000) == -275000 and safe_cell(1.5) == 1.5 and safe_cell(None) is None
    assert safe_cell("Humboldt Park") == "Humboldt Park"
    assert read_cell("'quoted") == "'quoted"
