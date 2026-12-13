"""Untrusted input at the engine's edges: sign-in redirect paths, CSV cells, feasibility overrides and list limits.
These run without the database: each check happens before any query."""

import contextlib

import pytest
from fastapi.testclient import TestClient

import engine.app as app_module
from engine.accounts import _safe_next
from engine.csv_cells import read_cell, safe_cell

client = TestClient(app_module.app)
PIN = "16121020310000"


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


@pytest.mark.parametrize(
    "overrides",
    [
        {"all": {"units": 0}},
        {"all": {"units": -3}},
        {"all": {"units": 100_000}},
        {"all": {"units": "ten"}},
        {"0": {"land": -1}},
        {"all": {"sale_per_unit": 1e15}},
        {"all": {"gross_sqft": 0}},
        {"all": {"cost_index": 50}},
        {"all": {"escalation": 9}},
        {"all": {"preset": "luxury"}},
        {"all": {"toggles": {"tif": "maybe"}}},
        {"all": {"unknown_field": 1}},
        {"9": {"units": 2}},
    ],
)
def test_feasibility_overrides_are_bounded(overrides):
    r = client.post(f"/parcels/{PIN}/feasibility", json=overrides)
    assert r.status_code == 422, r.text


def test_feasibility_overrides_reach_the_engine_unchanged(monkeypatch):
    got = {}

    def fake(conn, pin, exit_, overrides, target):
        got.update(overrides)
        return {"pin": pin}

    monkeypatch.setattr(app_module, "connect", contextlib.nullcontext)
    monkeypatch.setattr(app_module, "feasibility", fake)
    body = {
        "all": {"land": 60000, "toggles": {"tif": False}},
        "0": {"units": 4, "preset": "high", "sell_as": "condo", "answers": {"q": 1, "r": True}},
    }
    r = client.post(f"/parcels/{PIN}/feasibility", json=body)
    assert r.status_code == 200, r.text
    assert got == body


@pytest.mark.parametrize(
    "url",
    [
        "/search?q=1500 N&limit=0",
        "/search?q=1500 N&limit=-5",
        "/search?q=1500 N&limit=1000",
        "/lots?limit=0",
        "/lots?limit=-1",
        "/lots?limit=999999",
        "/lots?offset=-10",
    ],
)
def test_list_limits_are_bounded(url):
    assert client.get(url).status_code == 422
