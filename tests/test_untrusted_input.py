"""Untrusted input at the engine's edges: sign-in redirect paths, CSV cells, feasibility overrides and list limits.
These run without the database: each check happens before any query."""

import pytest

from engine.accounts import _safe_next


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
