import csv
import io
import json
import threading
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Literal

import psycopg
from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from core import errors, region
from core.db import connect
from engine import accounts, areas, basemap, billing, deals, feedback, sources
from engine.accounts import export_gate
from engine.auth import Caller, caller, check_rate
from engine.comps import Target, estimate, miles, params_from_files
from engine.csv_cells import safe_cell
from engine.parcel_feasibility import comp_tables, feasibility
from engine.parcels import LOT_COLUMNS, lots, parcel, search
from engine.rents import rent
from engine.rules import Rules
from engine.sites import site_by_pin
from engine.zoning import evaluate
from jobs.report import count_drops


def _warm() -> None:
    """Load the comp pool, price index and older sales once at startup, so the first parcel page is not the slow one."""
    try:
        with connect() as conn:
            comp_tables(conn)
    except Exception:  # noqa: BLE001, S110 - no database yet (tests, first start): the first request loads them
        pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    threading.Thread(target=_warm, daemon=True).start()
    yield


app = FastAPI(title="25x125 engine", version="0.1.0", lifespan=lifespan)
app.include_router(deals.router)
app.include_router(areas.router)
app.include_router(sources.router)
app.include_router(accounts.router)
app.include_router(billing.router)
app.include_router(feedback.router)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    """Send unexpected errors to the error tracker (no-op without SENTRY_DSN) and answer 500."""
    errors.report(exc, {"path": request.url.path, "method": request.method})
    return JSONResponse({"detail": "The engine hit an error. It has been logged."}, status_code=500)


FRESHNESS = json.loads(region.rules_file("freshness.json").read_text())


def freshness(conn, now=None) -> dict:
    """Latest finished pull per source; nightly sources older than 36 hours (data/rules/freshness.json) are
    stale, other sources after 400 days."""
    rows = conn.execute(
        """select host, dataset_id, max(finished_at), now() from source_pull
           where status = 'ok' and finished_at is not null group by host, dataset_id order by host, dataset_id"""
    ).fetchall()
    nightly = set(FRESHNESS["nightly_datasets"])
    out, stale = [], []
    for host, ds, at, db_now in rows:
        hours = ((now or db_now) - at).total_seconds() / 3600
        is_nightly = ds in nightly
        limit = FRESHNESS["stale_after_hours"] if is_nightly else FRESHNESS["yearly_stale_after_days"] * 24
        item = {"host": host, "dataset_id": ds, "label": FRESHNESS["labels"].get(ds, ds), "nightly": is_nightly,
                "finished_at": at.isoformat(), "hours_old": round(hours, 1), "stale": hours > limit}  # fmt: skip
        out.append(item)
        if item["stale"]:
            stale.append(item)
    return {"stale_after_hours": FRESHNESS["stale_after_hours"], "sources": out, "stale": stale}


@app.get("/health")
def health(response: Response) -> dict:
    """Engine is up; reports whether the database and PostGIS answer, and how fresh each source is.

    status: ok, stale (a nightly source is over 36 hours old) or degraded (503: no database)."""
    try:
        with connect() as conn:
            postgis = conn.execute("select postgis_version()").fetchone()[0]
            fresh = freshness(conn)
            drops = count_drops(conn)
        return {"status": "stale" if fresh["stale"] else "ok", "database": "ok", "postgis": postgis, **fresh,
                "count_drops": drops}  # fmt: skip
    except (psycopg.Error, OSError) as e:  # report, don't crash, so the host can see what's wrong
        response.status_code = 503
        return {"status": "degraded", "database": f"error: {type(e).__name__}"}


def _pid(raw: str) -> str:
    pid = region.clean_parcel_id(raw)
    if pid is None:
        raise HTTPException(400, region.parcel_id_error())
    return pid


_REGION_BOUNDS: dict = {}


@app.get("/region")
def region_info() -> dict:
    """Which market this install serves: name, parcel ID label, price basis and map bounds for the screens."""
    r = region.current()
    out = {"id": r["id"], "name": r["name"], "state": r.get("state", "IL"), "chicago": region.is_chicago(),
           "parcel_id_label": r.get("parcel_id_label", "PIN"), "price_basis": r.get("price_basis", "recorded sales"),
           "parcel_source": r.get("parcel_source"), "value_source": r.get("value_source"),
           "zoning_source": (r.get("zoning_layer") or {}).get("url"), "center": r.get("center"),
           "comps_source": (r.get("comps") or {}).get("source")}  # fmt: skip
    if r["id"] not in _REGION_BOUNDS:
        try:
            with connect() as conn:
                b = conn.execute(
                    "select st_xmin(e), st_ymin(e), st_xmax(e), st_ymax(e) from (select st_extent(geom) e from"
                    " (select geom from parcel where geom is not null limit 200000) p) x"
                ).fetchone()
            _REGION_BOUNDS[r["id"]] = [float(v) for v in b] if b and b[0] is not None else None
        except Exception:  # noqa: BLE001 - no database yet: the screens fall back to the center
            _REGION_BOUNDS[r["id"]] = None
    out["bounds"] = _REGION_BOUNDS[r["id"]]
    return out


@app.get("/parcels/{pin}/zoning")
def parcel_zoning(pin: str, target: str | None = None) -> dict:
    """Zoning capacity paths and flags for a PIN (14 digits) or lot (10 digits), from the stored rules.

    `target` picks the rezoning district (e.g. RM-4.5); the default is the first listed target.
    """
    pin = _pid(pin)
    with connect() as conn:
        site = site_by_pin(conn, pin)
        if site is None:
            raise HTTPException(404, f"PIN {pin} is not in the parcel table")
        rules = Rules.from_db(conn)
    return evaluate(site, rules, rezoning_target=target).to_dict()


@app.get("/parcels/{pin}/sale-value")
def parcel_sale_value(
    pin: str, units: int = 3, sell: str = "building", sqft_per_unit: float | None = None
) -> dict:
    """Sale price per unit for new construction on this lot, from comps, with the 80% range.

    `sell` is 'building' (whole building, both comp kinds) or 'condo' (condo units, condo comps only).
    """
    pin = _pid(pin)
    low = 2 if region.is_chicago() else 1
    if sell not in ("building", "condo") or not low <= units <= 6:
        raise HTTPException(400, f"sell must be building or condo; units {low} to 6")
    with connect() as conn:
        row = conn.execute(
            "select st_y(geom), st_x(geom) from parcel where (pin = %s or pin10 = %s) and geom is not null"
            " order by tax_year desc limit 1",
            (pin, region.lot_id(pin)),
        ).fetchone()
        if row is None:
            raise HTTPException(404, f"PIN {pin} has no location in the parcel table")
        pool, index, _ = comp_tables(conn)
    sqft = sqft_per_unit or {2: 1300, 3: 1200}.get(units, 1000)
    t = Target(row[0], row[1], units, date.today(), sqft, "condo" if sell == "condo" else None)
    e = estimate(t, pool, params_from_files(), index)
    if e is None:
        raise HTTPException(404, "no comps")
    if e.radius_mi > 3:
        return {"per_unit": None, "low": None, "high": None, "comps": 0,
                "missing": "no new-construction sales within 3 miles: enter a sale price per unit",
                "source": "Cook County Assessor sales (wvhk-k5uv) and characteristics", "comp_list": []}  # fmt: skip
    top = sorted(e.comps, key=lambda x: -x[2])[:25]
    with connect() as conn:
        addr = dict(conn.execute("select pin, address from parcel_address where pin = any(%s)",
                                 ([c.pin for c, _, _ in top],)).fetchall())  # fmt: skip
    return {
        "per_unit": round(e.per_unit), "low": round(e.low) if e.low else None,
        "high": round(e.high) if e.high else None, "range": "80% range from tested errors",
        "comps": e.n, "radius_mi": e.radius_mi, "same_size_group": e.same_group, "notes": e.notes,
        "time_index": e.index_used,
        "source": "Cook County Assessor sales (wvhk-k5uv) and characteristics; FHFA HPI",
        "label": "estimate, not an appraisal",
        "comp_list": [
            {"pin": c.pin, "address": addr.get(c.pin), "kind": c.kind, "units": c.units,
             "sale_date": c.sale_date.isoformat(), "miles": round(miles(row[0], row[1], c.lat, c.lon), 2),
             "price_per_unit": round(c.price_per_unit), "adjusted": round(v), "weight": round(w, 3)}
            for c, v, w in top
        ],
    }  # fmt: skip


@app.get("/parcels/{pin}/rent")
def parcel_rent(pin: str, bedrooms: int = 2) -> dict:
    """Monthly rent per unit for a new unit on this lot: Census ACS rent, grown to today, x the new-building factor."""
    pin = _pid(pin)
    with connect() as conn:
        row = conn.execute(
            "select tract_geoid, zip from parcel where pin = %s or pin10 = %s order by tax_year desc limit 1",
            (pin, region.lot_id(pin)),
        ).fetchone()
        if row is None:
            raise HTTPException(404, f"PIN {pin} is not in the parcel table")
        defaults = region.rules_json("feasibility_defaults.json")
        r = rent(conn, bedrooms, row[0], row[1], defaults, date.today())
    if r is None:
        raise HTTPException(404, "no Census rent for this tract or ZIP area")
    return {
        **r,
        "label": "estimate, not an appraisal",
        "source": "U.S. Census Bureau ACS 5-year, tables B25031 and B25064",
    }


class ScenarioOverrides(BaseModel):
    """What a user may change on the feasibility screen (web/lib/overrides.ts). Bounded, so a bad number gets a
    422 instead of an engine error."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    units: int | None = Field(None, ge=1, le=500)
    unit_sqft: float | None = Field(None, gt=0, le=20_000)
    gross_sqft: float | None = Field(None, gt=0, le=2_000_000)
    land: float | None = Field(None, ge=0, le=1_000_000_000)
    sale_per_unit: float | None = Field(None, ge=0, le=100_000_000)
    rent_per_unit: float | None = Field(None, ge=0, le=1_000_000)
    existing_use_value: float | None = Field(None, ge=0, le=1_000_000_000)
    cost_index: float | None = Field(None, ge=0.1, le=5)
    escalation: float | None = Field(None, ge=0.5, le=2)
    preset: Literal["production", "standard", "high"] | None = None
    stage: Literal["feasibility", "layout", "drawings", "bids"] | None = None
    sell_as: Literal["building", "condo"] | None = None
    toggles: dict[str, bool] | None = None
    answers: dict[str, bool | int | float] | None = None


@app.post("/parcels/{pin}/feasibility")
def parcel_feasibility(
    pin: str,
    exit: str = "sell",
    target: str | None = None,
    overrides: Annotated[dict[Literal["all", "0", "1", "2"], ScenarioOverrides] | None, Body()] = None,
) -> dict:
    """Scenarios A/B/C (build and sell, or build and hold) with every line, range, incentive and source.

    `overrides` sets any input per scenario ("0", "1", "2") or for all ("all"): units, unit_sqft, land,
    sale_per_unit, rent_per_unit, cost_index, preset, stage, sell_as, toggles, answers.
    """
    pin = _pid(pin)
    if exit not in ("sell", "hold"):
        raise HTTPException(400, "exit must be sell or hold")
    with connect() as conn:
        o = {k: v.model_dump(exclude_none=True) for k, v in (overrides or {}).items()}
        out = feasibility(conn, pin, exit, o, target)
    if out is None:
        raise HTTPException(404, f"PIN {pin} is not in the parcel table")
    return out


@app.get("/search")
def search_parcels(
    c: Annotated[Caller, Depends(caller)], q: str, limit: Annotated[int, Query(ge=1, le=25)] = 10
) -> list[dict]:
    """Find parcels by street address (prefix, then similarity) or by 10- or 14-digit PIN. Rate limited."""
    check_rate("search", c.key)
    if len(q.strip()) < 3:
        raise HTTPException(400, "type at least 3 characters")
    with connect() as conn:
        return search(conn, q, min(limit, 25))


@app.get("/lots")
def list_lots(
    c: Annotated[Caller, Depends(caller)],
    community_area: int | None = None,
    zone: str | None = None,
    min_score: float = 0,
    min_units: int = 0,
    signal: str | None = None,
    for_sale: bool = False,
    vacant: bool = False,
    fast_path: bool = False,
    tax_sale: bool = False,
    sort: Annotated[str, Query(pattern="^(score|return|upside|lot)$")] = "score",
    limit: Annotated[int, Query(ge=1, le=5000)] = 100,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
    format: Annotated[str, Query(pattern="^(json|csv)$")] = "json",
):
    """Scored lots for the list and map, with filters. format=csv returns the same rows as a CSV file
    (signed-in Pro members only; logged). Rate limited."""
    if format == "csv":
        export_gate(accounts.member_or_401(c), "export.lots_csv", f"community area {community_area}")
    else:
        check_rate("search", c.key)
    with connect() as conn:
        rows = lots(conn, community_area=community_area, zone_prefix=zone, min_score=min_score, min_units=min_units,
                    signal=signal, for_sale=for_sale, vacant=vacant, fast_path=fast_path, tax_sale=tax_sale, sort=sort,
                    limit=min(limit, 5000 if format == "csv" else 500), offset=offset)  # fmt: skip
    if format == "json":
        return rows
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([*LOT_COLUMNS, "source"])
    for r in rows:
        w.writerow([safe_cell(json.dumps(r[c]) if c == "details" else r[c]) for c in LOT_COLUMNS]
                   + ["25x125 nightly score; estimates, not tax, legal, zoning or appraisal advice"])  # fmt: skip
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=25x125-lots.csv"})  # fmt: skip


@app.get("/lots/{pin10}")
def one_lot(pin10: str) -> dict:
    """One lot's row from the scored list (same columns as /lots), for the map's side panel."""
    pin10 = region.lot_id(_pid(pin10))
    with connect() as conn:
        rows = lots(conn, pin10=pin10, limit=1)
    if not rows:
        raise HTTPException(404, f"lot {pin10} has no score")
    return rows[0]


@app.get("/parcels/{pin}")
def parcel_facts(pin: str) -> dict:
    """The parcel page's facts: lot, zoning, overlays, what stands on the lot, signals and recent sales."""
    pin = _pid(pin)
    with connect() as conn:
        out = parcel(conn, pin)
    if out is None:
        raise HTTPException(404, f"PIN {pin} is not in the parcel table")
    return out


# Map tiles straight from the PostGIS functions in db/migrations/0022_map_tiles.sql, for setups without the
# Martin tile server (the desktop program). Zoom ranges match martin/config.yaml. Empty tiles answer 204.
TILE_FUNCTIONS = {
    "lots": ("lot_tiles", 9, 18),
    "land_value": ("land_value_tiles", 9, 16),
    "lots_for_sale": ("lot_for_sale_tiles", 9, 18),
}


@app.get("/basemap")
def basemap_info() -> dict:
    """The local background map: zooms, bounds and the attribution the map must show. 404 when there is none."""
    i = basemap.info()
    if i is None:
        raise HTTPException(404, "no local basemap; run python -m jobs.build_basemap")
    return i


@app.get("/tiles/basemap/{z}/{x}/{y}")
def basemap_tile(z: int, x: int, y: int) -> Response:
    if not (0 <= x < 2**z and 0 <= y < 2**z):
        raise HTTPException(400, "tile out of range")
    t = basemap.tile(z, x, y)
    if t is None:
        return Response(status_code=204)
    body, encoding = t
    headers = {"content-encoding": encoding} if encoding else {}
    return Response(body, media_type="application/x-protobuf", headers=headers)


@app.get("/tiles/{layer}/{z}/{x}/{y}")
def tile(layer: str, z: int, x: int, y: int) -> Response:
    if layer not in TILE_FUNCTIONS:
        raise HTTPException(404, "unknown tile layer")
    fn, minzoom, maxzoom = TILE_FUNCTIONS[layer]
    if not (0 <= x < 2**z and 0 <= y < 2**z):
        raise HTTPException(400, "tile out of range")
    if not minzoom <= z <= maxzoom:
        return Response(status_code=204)
    with connect() as conn:
        body = conn.execute(f"select {fn}(%s, %s, %s)", (z, x, y)).fetchone()[0]
    if not body:
        return Response(status_code=204)
    return Response(bytes(body), media_type="application/x-protobuf")
