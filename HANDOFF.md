# 25x125 handoff

Written 2026-12-10 for anyone, person or Claude session, picking this project up cold. Facts were checked against the repository, GitHub, the shared project folder, project memory and the project's past threads on that date. Where a fact could go stale, the date it was checked is given.

This file is a map. The detailed sources stay where they are: `CLAUDE.md` (rules for the code), `docs/v1-spec.md` (the build spec), `TASKS.md` (milestones), `docs/regions.md` (the nine new cities). When this file and one of those disagree, the source file wins, and this file should be corrected.

No passwords, keys or tokens are in this file. Section 15 says where each one is kept.

---

## Contents

1. What the product is
2. Who decides what: Marlon's standing rules
3. State on 2026-12-10, in one page
4. Architecture and stack
5. Repository layout
6. Ways to run it (desktop program, internet link, Codespaces, local dev, hosted)
7. Data sources and loaders
8. Module math (zoning, comps, costs, feasibility, score, incentives)
9. State of each feature
10. The nine new cities (Texas, Florida, Georgia)
11. Pull requests, branches and the merge shortcut
12. Public records (FOIA) requests
13. Launch plan, pricing, providers and costs
14. Claude API use and model rules
15. Where secrets and private details are kept
16. Key documents and artifacts
17. Gotchas
18. Open items that need Marlon
19. Dated items coming up
20. How to start a new session on this project

---

## 1. What the product is

25x125 is development pipeline software for small, vertically integrated real estate companies (brokerage through construction), Illinois first, Chicago first of all. It is named for the standard Chicago lot, 25 by 125 feet.

Version 1 answers four questions for any parcel:

1. What can be built here under zoning (units, floor area, height, parking, approval path)?
2. What would it cost, in dollars with dollar margins (for example `$1,375,000 (-$275,000 / +$413,000)`, never `±20%`)?
3. Which incentives apply, at their maximum value, with toggles?
4. Does it make money, as a build-and-sell or a build-and-hold?

It covers 2 to 6 unit buildings and small mixed-use. Only modules 1 (site finder) and 2 (feasibility) of the 11 in `docs/module-outlines.md` are in version 1. The full business plan (8 pipeline stages, separate brands Interim and the wholesale tools, incentives, legal) is `docs/plan.md`; it is context, not a build list.

Ten rules in `CLAUDE.md` govern the code. The ones that shape every change:

- Rules live in data (`data/rules/`), each with a source URL and a verified-on date. A rule change is a data edit.
- Every number on screen shows its source and date (and comp count where it rests on comps).
- Price by neighborhood with fallbacks (Assessor neighborhood, community area, neighboring community areas), widening the margin at each step.
- Show the numbers, don't recommend. Results are labeled estimates, not tax, legal, zoning or appraisal advice.
- Everything is overridable per deal. CSV in and out at every step, plus a PDF one-pager.
- Never query the data portals live from the app. Nightly jobs copy data into Postgres; screens read Postgres.
- Free public data only in version 1. No MLS (MRED) data until Marlon says the feed is approved, and then only under the MLS rules in `CLAUDE.md`.

Owner: Marlon (GitHub `GeddyLifeson`). He is a Realtor and works on Windows.

## 2. Who decides what: Marlon's standing rules

These were set by Marlon in his own words and apply to all work on this project. They are also in project memory (`/channel_private/`).

1. **Do everything yourself. Ask Marlon only for what truly needs him.** (2026-10-30, reaffirmed 2026-11-09: "JUST DO IT ALL YOURSELF UNLESS IM REQUIRED".) Answer your own open questions with your own judgment. Only things like payments, sign-ups, logins, clicks on his PC and legal or licensing choices go to him.
2. **Spend nothing, and warn before anything that could cost money.** (2026-10-30 after a FOIA fee notice surprised him; 2026-11-17: "no spending money, find everything free however you can wherever you can".) That covers fees, paid data, subscriptions, hosting and records requests. Give a dollar estimate first. Paid Claude API runs over about $5 wait for his go-ahead (`CLAUDE.md`, AI tooling).
3. **Opus by default; Fable only where it is exceptional.** (2026-11-17, corrected twice.) Threads run on Opus. Use a Fable (`claude-fable-5-2`) subagent only for work that needs what Fable is exceptional at, which is a higher bar than Opus, for example reading an unclear zoning code. The app's own paid API jobs stay on `claude-haiku-5-5` unless a sample shows a bigger model is needed. Fable is never used inside the app.
4. **Three independent checks on every diagnosis, fix and "done", and a full system sweep before forming a theory.** (2026-11-17, made standing "for everything" 2026-11-19; text in `CLAUDE.md`, "Triple-check everything".) The three: (1) the log or test, with command, output and exit code; (2) a direct record of what changed (Postgres rows, an engine API response, the file); (3) the output as the user sees it (the screen for a real parcel, a screenshot). Reading code is not a check. A checking script is checked before its result counts. If a check can't run, report it as not done, with the reason. When something is slow or failing, sweep the whole system first (our own retries and loops, then RAM, disk, CPU, then tool config and logs, then network and security software), fix everything found in one batch, and show before and after numbers. Report the three checks in every reply and PR.
5. **Research depth.** (2026-10-30.) Every method is weighed against papers, standards and established practice, never a skim. "Channels" means data sources and the depth of each module's own logic.
6. **No usage cap.** (2026-11-26: "continue until everything is done now, forget the weekly cap".) The 5%-a-day budget from 2026-11-17 is void.
7. **Writing.** Plain English, short sentences, numbers over adjectives, no hype, no "not X, it's Y". End each reply to Marlon with a short list of open questions. He wants the numbers shown. Anything written for him to send to other people must not mention AI and is signed as him.
8. **Merges go through his desktop shortcut.** PRs that need merging are added to the merge list (section 11). He clicks "Merge All PRs" on his desktop.
9. **Claude API practices.** Before any Claude API work, read `docs/claude-api-practices.md` (section 1 of his master CLAUDE.md, word for word): routing order (scripts, then a Haiku batch, then a Claude session), Batch for bulk, prompt caching with the 1-hour TTL at 512+ tokens, the Files API for repeated files, structured outputs, a free `count_tokens` estimate first, and a row in `docs/ai-runs.md` for every run.

Marlon gets frustrated by surprises that cost money, by links that need extra steps (he wants "the website itself"), and by work that looks unlike his mockups. When he sends a short or angry message, act on the most likely reading and say which reading you chose.

## 3. State on 2026-12-10, in one page

- **Chicago version 1 is code-complete** on `main`: data loads, zoning engine, comps, costs, land values, rents, feasibility, nightly score, map and list, parcel page, feasibility screen, PDF, CSV in and out, deals and outreach log, email sign-in, organizations with row-level security, Stripe code, audit log, rate limits, feedback form, help, sources and community-area pages, tax sale flag.
- **Marlon uses it himself** through the Windows desktop program (no sign-in), which also shares it at a password-protected internet link from his PC through Tailscale Funnel. GitHub Codespaces is the backup way in.
- **Nothing is hosted for paying users yet.** Hosting sign-ups (Supabase, Fly.io, Stripe, Sentry) were prepared and costed, then Marlon chose $0 options. The paid launch target in the V1 plan is the week of 2027-04-19.
- **Nine new cities** (Tampa, Orlando, Jacksonville, Miami, Houston, Dallas, Austin, San Antonio, Atlanta) load and score. Days 1-5 are merged (PRs #30-#33). Day 6 is **PR #35, open, draft, CI green, on the merge list, waiting for Marlon's click** since 2026-11-26.
- **One open PR:** #35. This handoff adds a second one.
- **Latest desktop release:** `desktop-v0.1.5` (2026-11-17). Merging PR #35 publishes 0.1.6 (Region menu).
- **Weekly data snapshot** (Codespaces) last published 2026-12-08 02:29 UTC; the Monday runs on 2026-11-30 and 2026-12-07 both succeeded.
- **FOIA:** no records came back. Two city requests (Buildings, Planning) show no reply in the mailbox; one was withdrawn; the Land Bank redirected to another portal and was not resubmitted. Free sources replaced all of them (section 12).
- **Public page** `geddylifeson.github.io/25x125` returns 404: the Pages workflow failed on 2026-11-01 because Pages is not switched on in the repo settings (section 18).

## 4. Architecture and stack

```
Public portals (Socrata, ArcGIS, Census, FHFA, FRED, state tax rolls)
        │  nightly jobs only (jobs/, Python 3.12)
        ▼
PostgreSQL 16 + PostGIS 3  ◄──── engine/ (FastAPI): zoning, comps, costs, rents,
        │                         feasibility, score, deals, accounts, billing,
        │                         tiles (desktop/Codespaces), basemap
        ▼
web/ (Next.js 16.4.6, React 19.2, MapLibre GL 6.15.0) ── /api/* ─► engine
        │                                              └─ /tiles/* ─► Martin (hosted) or engine (desktop)
        ▼
Browser, Electron window (desktop/), or Codespaces port 3000
```

- **One engine.** The nightly scorer and the live feasibility screen call the same Python code, so results never drift.
- **Database:** Postgres 16 with PostGIS. Docker Compose locally (`docker-compose.yml`, also runs Martin tiles). 45 migrations in `db/migrations/` on PR #35 (0001-0027 core, 0050-0059 data extras, 0090-0094 hosted lockdown and speed, 0100-0102 regions). `python -m db.migrate` applies them.
- **Tiles:** PostGIS functions in `db/migrations/0022_map_tiles.sql`. Martin serves them in the hosted setup; the engine serves the same functions at `/tiles/...` on the desktop and in Codespaces. Background map: `data/basemap/chicago.pmtiles` (about 70 MB, cut from Protomaps' OpenStreetMap build by `python -m jobs.build_basemap`), served by `engine/basemap.py`; falls back to OpenFreeMap Positron when the file is missing.
- **Identity:** email magic links (30-minute, one-use), 30-day sessions, tokens stored as SHA-256. The web app signs a 60-second HMAC claim (`X-25x125-Claim`, `ENGINE_SHARED_SECRET`); the engine checks membership, then switches to the restricted `x25_app` role with `app.org_id` set for row-level security (`0024_org_rls.sql`). `LOCAL_MODE=1` (desktop, Codespaces) makes one local owner on Pro and skips sign-in; `APP_ENV=production` refuses it.
- **Regions:** one install serves one region. `REGION=<id>` plus that region's own database (`x25_<id>`). Chicago is the default and keeps its rules in `data/rules/`. Other regions live in `data/regions/<id>/`, with shared non-Chicago rules in `data/regions/_shared/rules/` layered by `"extends": true` (`core/region.py`, `region.rules_json`).
- **Cross-platform:** Marlon's machine is Windows. Use `python`, not `python3`, in docs. No bash-only steps in the main path.

## 5. Repository layout

| Path | What it is |
| --- | --- |
| `CLAUDE.md` | Project rules for code and sessions. Read first. |
| `HANDOFF.md` | This file. |
| `KICKOFF.md` | The first prompt from 2026-10-29 (historical). |
| `TASKS.md` | Milestone checklist, steps 0-8, SaaS setup, V1.1, later. |
| `README.md` | Setup and screen reference. Its "Status" line (step 0) is out of date; `TASKS.md` is current. |
| `core/` | Settings, DB access, source tracking, Socrata and ArcGIS clients, region loader. |
| `db/` | SQL migrations and the runner. |
| `engine/` | FastAPI app (`engine/app.py`) and the math: `zoning.py`, `comps.py`, `costs.py`, `rents.py`, `feasibility.py`, `parcel_feasibility.py`, `older_sales.py`, `rules.py`, `parcels.py`, `sites.py`, `areas.py`, `deals.py`, `accounts.py`, `auth.py`, `billing.py`, `feedback.py`, `mail.py`, `sources.py`, `basemap.py`. |
| `jobs/` | Loaders and nightly jobs (55 modules on PR #35). `python -m jobs.nightly` runs the set for the current region. `check_*` modules are acceptance checks. |
| `web/` | Next.js app. `web/proxy.ts` (site password, same-origin check, sign-in redirects), `web/lib/tiles.ts` (gzip tile protocol), `web/scripts/smoke.cjs` (Playwright smoke run). |
| `desktop/` | Electron Windows program. `desktop/README.md` covers install, use, Norton, building. |
| `.devcontainer/`, `scripts/codespace.py` | GitHub Codespaces setup and launcher. |
| `deploy/`, `scripts/deploy.py`, `docs/deploy.md` | Hosted setup (Fly.io + Supabase), prepared, never deployed. |
| `martin/` | Martin tile server config. |
| `site/` | Static landing page for GitHub Pages (not live). |
| `data/rules/` | Chicago rules and defaults as data (zoning, steps, heights, feasibility defaults, score weights, incentives, plans, rate limits, freshness, source notes, special districts, fire limits, pending rules). |
| `data/regions/` | One folder per city (`chicago`, `tampa`, `orlando`, `jacksonville`, `miami`, `houston`, `dallas`, `austin`, `san_antonio`, `atlanta`) plus `_shared`. |
| `data/sources/datasets.csv` | Every dataset ID and endpoint (52 rows). |
| `data/reference/` | Acceptance sets (`test_parcels.csv`, 35 buildings; `hand_check_parcels.csv`, 19), the comp pool, cost index files, rezoning extraction results and hand checks. |
| `docs/` | Spec, plan, module outlines, calibration, costs, international practices, methods review (`docs/research/`), regions, hosting, deploy, Codespaces, AI runs, launch drafts (`docs/launch/`). |
| `scripts/research/` | Throwaway research scripts from 2026-10-28/29. Port logic into jobs; never import them. |
| `mockups/` | The four screen mockups (search, parcel, feasibility, deals). Need the canvas runtime; live versions linked in section 16. |
| `tests/` | Python tests (37 files). Database tests skip unless the database is up. |
| `.github/workflows/` | `ci.yml` (Python, web, dependency scan), `desktop.yml` (Windows build and release), `data-snapshot.yml` (weekly), `deploy.yml` (skips without `FLY_API_TOKEN`), `pages.yml` (landing page). |

## 6. Ways to run it

### 6.1 Desktop program (what Marlon uses)

- Windows installer from https://github.com/GeddyLifeson/25x125/releases (`25x125-Setup-<version>.exe`, about 310-344 MB). Unsigned, so SmartScreen shows "More info > Run anyway".
- Bundles Postgres 16.13 + PostGIS 3.5.3, Python 3.12.10, Node 22.23.4 (`node.exe` only). URLs and SHA-256 pinned in `desktop/scripts/prepare-runtime.mjs`. No Docker.
- Data in `%APPDATA%\25x125` (`pgdata`, `logs`, `config.json`). Postgres port 54325 (or the next free one). First start runs the full load (1-2 hours, about 3 GB). Then a daily update when data is over 20 hours old, a full reload every 30 days, only while the program is open.
- **Release process:** `.github/workflows/desktop.yml` builds on `windows-latest`, self-tests, and on `main` publishes `desktop-v<version>` the first time that version builds. To release, bump `desktop/package.json` `version` and merge. Claude sessions cannot push tags (the proxy blocks it), so bumping the version is the only route.
- **Region menu** (0.1.6, in PR #35): switches between Chicago and the nine new cities, each with its own database and load dates. Leave Marlon's PC on Chicago: his internet link runs from it.
- **Norton** flags the unsigned program (`IDP.Generic`, Behavioral Protection) and on 2026-11-09 deleted the Postgres DLLs in the install folder. Marlon must keep two folders excluded from Scans and from Auto-Protect/SONAR: `%LOCALAPPDATA%\Programs\25x125` and `%APPDATA%\25x125`. Steps in `desktop/README.md`.
- Code signing costs money (Trusted Signing about $10 a month; SignPath free needs an open-source licence), so it was not done.

### 6.2 Internet link from Marlon's PC (Tailscale Funnel)

- Since 2026-11-09 the desktop program shares itself at a fixed `https://<pc-name>.<tailnet>.ts.net` address through free Tailscale Funnel, with a site password. The exact link is in project memory (`25x125-website`) and in the program (**File > Copy the internet link**). It is left out of this file because the repository is public.
- Works only while the PC is on and 25x125 is open. While shared (0.1.4+), the program keeps the PC awake and starts with Windows. Web port is fixed at 54326.
- Password: set as `sitePassword` in `%APPDATA%\25x125\config.json` on his PC. It was chosen as temporary; Marlon may change it. Never put it in the repo or chat.
- Hugging Face Spaces was tried first (PR #26) and dropped on 2026-11-09 because Docker Spaces now cost $9 a month. The `website.yml` workflow listed in GitHub Actions is a leftover from that attempt; the file is no longer in the repo.
- Data on the PC was partial on 2026-11-09 (the daily update had stopped at step 6 of 21). It was never confirmed that a full reload finished afterwards.

### 6.3 GitHub Codespaces (backup, no sign-ups)

- https://codespaces.new/GeddyLifeson/25x125?quickstart=1. First start restores the weekly snapshot (5-15 minutes); later starts about a minute. `LOCAL_MODE=1`, no sign-in. Details in `docs/codespaces.md`.
- Snapshot: `.github/workflows/data-snapshot.yml` runs the full Chicago load every Monday 09:00 UTC on a free runner and publishes the `pg_dump` (325 MB on 2026-12-08) and `chicago-basemap.pmtiles` on the release tag `data-snapshot`.
- Free within 120 core-hours (60 hours on 2 cores) and 15 GB-month a month. With no card on the GitHub account it stops instead of charging. Idle stop 30 minutes; GitHub deletes a codespace after 30 days unused (deals go with it).
- Commands: `python scripts/codespace.py status | update | full-reload | restart | check`.
- Sessions cannot list Marlon's codespaces (the API is blocked). Ask him for the codespace name to build the `https://<name>-3000.app.github.dev` link.

### 6.4 Local development (any OS)

From `README.md`: install Git, Docker Desktop, Python 3.12, Node 22. Copy `.env.example` to `.env` (no keys needed to start). `docker compose up -d`; `python -m venv .venv`, activate, `python -m pip install -e ".[dev]"`; `python -m db.migrate`; `python -m pytest`; `python -m uvicorn engine.app:app --port 8000`; `cd web && npm install && npm run dev`. A full Chicago load is `python -m jobs.nightly` (1-2 hours); restoring the `data-snapshot` dump is faster.

For a region: set `REGION=<id>` and `DATABASE_URL` to that region's database, then `python -m db.migrate`, `python -m jobs.nightly`, `python -m jobs.check_region --write`, `python -m jobs.check_rents_acs --write`.

### 6.5 Hosted (prepared, not live)

`docs/deploy.md`: Supabase Pro (us-east-1, Small compute) for Postgres + PostGIS, Fly.io `iad` for the engine (runs migrations on deploy), web, Martin tiles and a daily nightly Machine (2 GB; the scorer peaks at 1.6 GB). `python -m scripts.deploy --dry-run`, then `--first-load`. `deploy.yml` skips every step until the `FLY_API_TOKEN` repo secret exists. About $42-47 a month (section 13). Marlon declined all hosting sign-ups on 2026-11-02, so this waits for him.

Free option for all nine new cities at once: Oracle Cloud Always Free Arm VM (4 cores, 24 GB, 200 GB). It asks for a card at sign-up, so it was skipped on 2026-11-22 under rule 2 (`docs/hosting-regions.md`).

## 7. Data sources and loaders

All sources are free and public. Dataset IDs and endpoints: `data/sources/datasets.csv`. Each loaded table keeps `source` and `pulled_at` (or a `source_pull` row). `python -m jobs.report` prints row counts, latest pull per source, failed pulls in 7 days and count drops over 10%. `GET /health` reports freshness; nightly sources over 36 hours old mark the screens stale.

### Chicago

| What | Source | Loader |
| --- | --- | --- |
| Parcel universe (ward, community area, tract, Assessor neighborhood, TIF per PIN) | Cook `pabr-t5kh` | `load_parcels` |
| Addresses | Cook `3723-97qp` | `load_addresses` |
| Sales | Cook `wvhk-k5uv` (lags 3-5 months at the source) | `load_sales` |
| Assessed and market values | Cook `uzyt-m557` | `load_assessed_values` |
| Residential and condo characteristics | Cook `x54s-btds`, `3r7i-mrz4` | `load_building_chars`, `load_condos` |
| Parcel polygons | Cook County GIS Parcel 2025 layer (613,510 Chicago lots) | `load_parcel_shapes` |
| Zoning | Chicago `dj47-wfun` | `load_zoning` |
| Permits | Chicago `ydr8-5enu` | `load_permits` |
| Signals: violations, 311 vacant building/lot, scofflaw, city land, demolition, environmental holds, hearing fines, vacant-building fines, foreclosed rentals | Chicago `22u3-xenr`, `v6vf-nfxy`, `rz4d-qp2m`, `aksk-kvfp`, `qhb4-qx8k`, `6gqn-e2ij`, `6br9-quuz`, `kc9i-wq85`, `yhcw-iu53` | `load_signals` |
| Parcel extras: proximity, Assessor permits, exempt parcels, building footprints | Cook `ydue-e5u3`, `6yjf-dfxs`, `vgzx-68gb`; Chicago `syp8-uezg` (city last updated it in 2015) | `load_parcel_extras` |
| Transit-served areas, ADU zones, 606 and Pilsen districts, ARO areas, pedestrian streets, Enterprise Zones | City GIS server `gisapps.chicago.gov/arcgis/rest/services/ExternalApps/` (Zoning and operational MapServers), not on the portal | `load_city_layers` |
| 2018 Opportunity Zones | U.S. DOT copy of the Treasury list | `load_city_layers` / `load_overlays` |
| Fire limits | Traced from Municipal Code 13-116-010 into `data/rules/fire_limits.geojson` | `load_city_layers` |
| TIF, historic survey, landmarks, CTA, Metra (GTFS), boundaries | Chicago `eejr-xtfb`, `2u8t-236p`, `uct4-hrvh`, `8pix-ypme`, Metra GTFS, `igwz-8jzy`, `p293-wvbd`, `7qjk-677h`, `pcdw-pxtg` | `load_overlays`, `load_transit`, `load_boundaries` |
| Street centerlines (block faces) | Chicago `pr57-gg9e` | `load_streets`, `build_lot_use` |
| Rezonings 2010+ | City Clerk eLMS API (`api.chicityclerkelms.chicago.gov`), districts read from 6,703 ordinance scans by Claude Haiku (section 14) | `load_rezonings`, `extract_rezoning_districts` |
| Lots for sale | City land / ChiBlockBuilder, Cook County Land Bank public JSON (`public-cclba.epropertyplus.com`) | `load_lots_for_sale` |
| Foreclosure auctions | Judicial Sales Corp and Cook County Sheriff pages | `load_foreclosure_auctions` |
| Tax sale (2026-12-15 sale) | Cook County Treasurer's free ward PDFs (4,817 Chicago properties, $35.1M owed; 4,302 lots flagged). Copies in `/mnt/project-files/research/tax-sale-2026/`. The $250 paid list was not used. | `load_tax_sale` |
| House price index | FHFA (tract, ZIP, metro; metro chosen) | `load_hpi` |
| Cost escalation | FRED `WPUIP2311001` | `load_cost_escalation` |
| Rents | Census ACS from keyless summary files; Zillow ZORI growth rates only (never shown) | `load_rents` |

Hard-to-find layer notes, in project memory `25x125-data-sources`: the city's ArcGIS server has layers the portal lacks; the portal's Enterprise Zone dataset `64xf-pyvh` has empty geometry; Metra `nqm8-q2ym` returns 403; the 606 polygon may predate the 2025-07-16 expansion; Assessor year values after 2023 end in `.0`; amlegal code pages return 403 to curl (WebFetch works); the Clerk's recordings site is Cloudflare-protected (do not scrape); chicago.gov blocks scripted downloads from cloud machines; the CCAO model code is AGPL (port ideas only).

**No free source exists** for: permits still in review, administrative adjustments, mortgages, liens and lis pendens.

### The nine new cities

See section 10 and `docs/regions.md`.

## 8. Module math

The spec (`docs/v1-spec.md`) holds the formulas. Defaults are in `data/rules/feasibility_defaults.json` and can all be overridden per deal. Decisions from the 2026-10-30 methods review (66 items) are in `docs/research/decisions-2026-10-30.md`; the review itself is `docs/research/reports/Methods review for V1 build.md`.

### 8.1 Zoning (`engine/zoning.py`, `GET /parcels/{pin}/zoning`)

Districts covered: RS-1 to RM-6.5 and B/C -1 to -5 (`data/rules/zoning_districts.csv`, heights by frontage in `zoning_heights.csv`). D, M, PMD, PD, POS and T return "not covered". Ten steps per parcel and path:

1. Units by right = floor(lot area / lot area per unit).
2. Floor area = lot area x FAR.
3. RS-3 block-face rule: 2 units on a 25-ft lot where 60%+ of the block face has 2+ units (1,500 sq ft per unit). Block faces come from street centerline segments.
4. Administrative adjustment: lot area may be 90% of the minimum; height +10%. Labeled as a disputed reading (needs counsel, section 18).
5. ADU path: +1 unit (coach house or conversion) in RT-4 and up and B/C; RS districts where the ADU map allows it (ordinance permanent citywide since 2026-04-01).
6. Rezoning path to a target from `zoning_steps.json` (the engine picks a target that adds units; users can pick another with `?target=`).
7. Transit-served: no car parking, 1 bike space per unit; the affordable density bonus shows only in B3-3 and C3-3 (the code says so; the spec said all -3 districts). Metra-only lots get 50% by right. Parking otherwise by district (17-10-0207).
8. Ground floor: residential by right only in B2 (and DR); others flag a special use or adjustment.
9. ARO flag at 10+ units on a rezoning.
10. Flags: historic rating (90-day demolition hold), 606/Pilsen surcharge ($20,000 a unit or $60,000 a building, whichever is greater, through 2029-12-31), fire limits.

Zoning is taken from the district with the largest share of the lot; the second district is kept. Units are summed over all building cards; condo parking PINs are dropped. Acceptance: `python -m jobs.check_zoning` (35 of 35 test buildings fit a path; 19 of 19 hand-check parcels as expected, 2026-10-30).

### 8.2 Sale values (`engine/comps.py`, `GET /parcels/{pin}/sale-value`)

Comp pool from `jobs/build_comps.py`: 2-6 unit buildings and condo units in them, built in the last 12 years, first arm's-length sale; dropped sales stay in `comp` with the reason. Method chosen on an out-of-time holdout: FHFA metro index for time, condo size elasticity 0.50, 3-year window, distance rings, 0.70 factor on condo comps for whole-building estimates, calibrated 80% range in `data/rules/sale_band.json`. Where no comps exist, older-building sales fill in (`engine/older_sales.py`, `data/rules/older_sale_fallback.json`). Details: `docs/research/step3-comps-2026-10-30.md`.

Measured 2026-10-30 (`python -m jobs.check_comps`): test set 69% within 15% (24 of 35; target 70%), median error 7.4%; holdout 57% within 15% (target 55%), median error 12.4%, range coverage 76%. Misses: COD 24.8 for buildings (target 20) and 16.3 for condo units (target 15); PRB -0.13.

### 8.3 Costs (`engine/costs.py`, `jobs/build_cost_index.py`)

- Presets per sq ft (2-3 units / 4-6 units): production $155 / $160 (lowered from $165 / $170 on 2026-11-01), standard $200 / $215, high $250 / $265. From published evidence (`docs/construction-costs-2026-10-29.md`): Missing Middle awards, NAHB 2024 x Chicago 1.174, Assessor sizes. No contractor numbers exist yet; real job costs replace defaults when they come.
- Neighborhood cost index from 861 permits over 5 years, recency weights by quarter (1.00, 0.75, 0.56, 0.42); community areas with under 10 permits blend with neighbors and widen the margin 10 points. The index picks the preset (1.3+ standard, 1.8+ high). On production only, adjustment = 1 + 0.5 x (min(index, 1.3) - 1), so the area is not counted twice (the double count found 2026-10-30 had Lincoln Park at $368 a sq ft; now $250).
- Sprinklers $5 a sq ft in 4+ unit buildings; contingency 5%; soft cost 22% (+$30,000 on a rezoning); permit fee placeholder $0.50 a sq ft construction factor; Open Space Impact Fee by unit size; financing interest 0.65 x cost x 8% x (12/12 x 0.55 + 6/12); tax and insurance 1.5% x cost x 18/12.
- Margins at the feasibility stage: -20% / +35%, in dollars, on every line except land.
- Acceptance (`python -m jobs.check_costs`): 63% of test buildings break even at actual sale (22 of 35, target 60%, 2026-11-03); standard 3-flat $306,230 a unit, range $248,984 to $406,410, covering the $308,000-365,000 target.

### 8.4 Land (`jobs/build_land_values.py`)

Vacant and teardown sales over 36 months by Assessor neighborhood, per lot sq ft and per buildable sq ft, with counts (664 vacant, 407 teardown on 2026-10-30; elasticity 0.858 to a 3,125 sq ft lot). Examples: Humboldt Park $16 a lot sq ft (50 sales), Logan Square $169 (46), Lincoln Park $414 (51). Asking price wins when entered.

### 8.5 Rents (`engine/rents.py`, `GET /parcels/{pin}/rent`)

ACS B25031/B25064 by tract or ZIP, grown with ZORI growth, times a new-building factor. The spec's +25% premium was measured against 171 Assessor income worksheets (apartments built 2014+): new buildings rent at 0.98 of ACS grown to 2024, so Chicago's factor is 0.98. The HUD Small Area FMR floor is not built (needs a free HUD token from Marlon).

### 8.6 Feasibility (`engine/feasibility.py`, `engine/parcel_feasibility.py`)

- Size: gross floor area = min(lot x FAR, units x unit size x 1.12). Unit sizes 1,300 (2-flat), 1,200 (3-flat), 1,000 (4-6). Scenarios come from the pattern library (`data/rules/building_patterns.json`) checked against each zoning path.
- Sell: net sale = sale value x 0.94; profit = net sale - total cost; return on cost; residual land value (max land price) solved exactly at a 20% target with 15/20/25% reference lines; existing-use check against Assessor market value.
- Hold: NOI = rent x 12 x units x 0.95 x 0.65; yield on cost; value at a 6.25% cap rate; spread over cap rate (reference 1.0 pt); DSCR reference 1.3; buyer financing class (2-4 residential vs 5+ commercial) and FHA limit flag.
- Cost at P50 and P80; profit as a range (low sale minus high cost to high sale minus low cost).
- Fast path: by right, no relief, 1-8 units, no landmark or demolition hold (125,250 lots on 2026-11-01).

### 8.7 Development score (`jobs/score_parcels.py`, `data/rules/development_score.json`)

0-100 from zoning upside (30), profit (30, by-right return on cost 0% to 25%), acquisition signals (20), location (10), incentives (10), minus penalties (historic, landmark, 606/Pilsen, fire limits; outside Chicago also flood, floodway, historic, conservation and lot-size overlays). The tax sale flag shows but does not change the score. Nightly run: 604,808 Chicago lots in about 3-4 minutes, peak 1.6 GB.

### 8.8 Incentives (`data/rules/incentives_v1.csv`, `incentive_questions.json`)

Shown at maximum value with toggles set by short eligibility questions: bonus depreciation (hold; a tax deferral shown apart from cash profit), Opportunity Zone ($0 on a sale, which needs a 10-year hold; 23.8% on value created for a hold), Enterprise Zone materials sales tax (flag: confirm residential eligibility), TIF SBIF (flag only), Cook County Class 7a/7b/8 (flag: needs city resolution), Missing Middle (up to $150,000 a unit). Outside Chicago only bonus depreciation and the Opportunity Zone show, with two questions.

## 9. State of each feature

From `TASKS.md` and the PRs, checked 2026-12-10.

| Area | State |
| --- | --- |
| Step 0 setup and calibration inputs | Done |
| Step 1 data foundation | Done (all loaders, spatial joins, signals, depth channels) |
| Step 2 rules engine | Done, except Marlon's own hand-check parcels |
| Methods review | Done; spec proposals wait on Marlon |
| Step 3 comps and cost | Mostly done. Open: PPI escalation of presets, HUD SAFMR floor, comps test 69% vs 70% target, COD targets |
| Step 4 feasibility and score | Done (85+ formula tests) |
| Step 5 parcel report | Screens and PDF done. Open: 2-week live use by Marlon and his contractor (trial kit ready) |
| Step 6 map, deals, sign-in, tax sale flag | Done |
| SaaS: orgs and RLS, security, Stripe code | Done. Stripe waits on Marlon's account and test keys |
| SaaS: hosting, staging, PMTiles, uptime, tested restore | Config done; not deployed (Marlon chose $0 options) |
| SaaS: Chicago cloud tax on invoices | Open; accountant to confirm |
| SaaS: licensing review | `/sources` page done; lawyer review open |
| SaaS: onboarding | Done except the 2-minute video (script in `docs/launch/video-script.md`) and a support inbox |
| Step 7 private test | "Report an error" done. Staging host and 5-10 testers open |
| Step 8 launch | Area pages and free address check done; landing page not live; billing, lawyer-reviewed terms, first paying users open |
| V1.1 | Rezoning history near each parcel done; the rest open |
| UI | Rebuilt to match the four mockups on 2026-11-02 (PR #19); Marlon approved it the same day. Pages under 0.3 s server time after PR #24; map draws in 1.4-2.0 s with the self-hosted basemap |
| Desktop | 0.1.5 released; 0.1.6 waits on PR #35 |
| Codespaces | Working; weekly snapshot green |
| Regions | Nine cities load, score and open in the app once PR #35 merges |

Test counts: 168 on 2026-11-03; 240-242 on PR #35 (2026-11-26, CI green on head `26ad002`).

## 10. The nine new cities (Texas, Florida, Georgia)

Marlon asked for Texas, Florida and Georgia versions on 2026-11-17. Plan doc (section 16): order was Florida wave 1, Houston, Miami, Atlanta, then Austin, Dallas and San Antonio. Chicago's April 2027 launch stays first. All nine were built 2026-11-17 to 11-26 on branch `claude/project-thread-i390ky` (PRs #30-#33 merged, #35 open).

- **Data:** Florida DOR statewide NAL tax roll (two latest sales per parcel, with price and qualification code) and parcel maps (`load_fl_dor`); ArcGIS parcel layers for Houston, San Antonio, Atlanta (`load_arcgis_parcels`); Dallas DCAD CSV (`load_dcad`); Austin TCAD fixed-width (`load_tcad`); city zoning layers (`load_zoning_layer`); overlays (`load_region_overlays`: flood, historic, ADU areas, driveway streets, airport zones, MARTA radius); census tracts for the whole state (`load_tracts`); ACS rents (`load_rents`); Atlanta year built from finished permits (`load_permits_year_built`) and floor area from Fulton footprints (`load_footprints`); 2018 Opportunity Zones from HUD's copy (381 tracts, all in IRS Notice 2018-48; 328,628 lots).
- **Texas does not publish sale prices** (Gov. Code 552.148). Texas comps are appraisal-district market values of 1-6 unit buildings built 2019+, labeled as values, with the range widened 10 points. No MLS anywhere; Texas MLS would cost money and is Marlon's call.
- **Georgia:** Fulton's parcel layer has no sale price; Atlanta comps come from finished new-house permits and Fulton appraised values (median error 42.7% to 15.0% after footprints).
- **Costs outside Chicago:** $162 a sq ft base (NAHB 2024; Tampa's own sales imply $162 too), margin -25% / +45%.
- **Per city on PR #35:** new-building rent factor 1.031-1.248, property tax rate 1.508% (Jacksonville) to 2.33% (San Antonio), impact fees from listed components (example: Orlando 3-flat $40,164), city zoning steps as feasibility scenarios (Orlando duplex lots, multiplexes, townhomes; Houston reduced lot size and 35-per-acre shared-driveway lots assuming a 50 ft wide site; Austin HOME two and three units; Jacksonville townhomes), MARTA no-parking rule (2,640 ft, 31,820 lots), Illinois programs hidden.
- **Database sizes:** about 8.4 GB for all nine (Houston 1.6 GB, San Antonio 1.9 GB). Free managed Postgres tiers don't fit; one region at a time on the PC, or Oracle Always Free if Marlon signs up.
- **Known gaps:** Jacksonville mobility fee is an estimate labeled "Estimate:" (the city gives rates only by email; draft request `docs/launch/jacksonville-mobility-fee-request.md`, not sent); Miami-Dade mobility zone per lot not mapped; Orlando multifamily parks fee is the 2017 rate; Dallas parkland 2025 amendment amounts unconfirmed; DeKalb part of Atlanta has no floor area; several city steps are data only (list in `docs/regions.md`, "Not built yet"); each city's uncertain points are in `data/regions/<id>/notes.md`.
- **Legal context found:** Florida statewide ADU bill SB 48 died 2026-03-13; Texas SB 673 ADU bill died; Georgia HB 1166 died; Texas SB 15 and SB 840 and Georgia SB 447 are law. Atlanta's Zoning 2.0 was held in committee in September 2026, so current Chapter 16 is encoded.
- **Rescore 2026-11-26:** 2.5 million lots across nine cities, 0 errors.

## 11. Pull requests, branches and the merge shortcut

### Pull requests (checked 2026-12-10)

- **#35** open, draft. "Expansion day 6: rents, property tax, impact fees and Opportunity Zones for the nine new cities." Branch `claude/project-thread-i390ky`, 12 commits ahead of `main`, head `26ad002`. CI, Desktop, web and dependency scan all pass. It is on the merge list (row `0,25x125,35,...`), so Marlon's next "Merge All PRs" click marks it ready and merges it, which also publishes desktop 0.1.6. Needs nothing else.
- **This handoff PR** (adds `HANDOFF.md`, docs only).
- **#1-#34** merged (2026-10-29 to 2026-11-26). Highlights: #1 international practices and cost presets; #2 V1 build steps 0-2; #3-#5, #8, #11, #12 data depth, rezoning history, presets (into `v1-build`); #13 launch prep; #14 API key name; #15-#16 desktop program; #17 rezoning districts from scans; #18, #20, #22, #23 Codespaces; #19 mockup look; #21 cost test tick; #24-#25 speed sweep and self-hosted basemap; #26-#27 Tailscale sharing; #28 tax sale flag; #29 website finish; #30-#33 regions days 1-5; #34 triple-check rule.

### Branches

Every remote branch except `claude/project-thread-i390ky` is fully merged into `main` (0 commits ahead): `v1-build`, `v1-launch`, `international-practices` and twelve `claude/project-thread-*` branches (15 in all, not counting this handoff's branch). They can be deleted once Marlon agrees; nothing depends on them.

### The merge shortcut

- Marlon's desktop shortcut **"Merge All PRs"** runs three steps: Myth-and-Blood auto-merge, Gridiron-Manager, then `merge-safe-prs.ps1 -Only 25x125` (log `Desktop\merge-safe-prs-25x125.log`, a popup per project).
- At every run the script downloads `merge-order.csv` and `merge-safe-config.json` from the repo **GeddyLifeson/Global-Repo, branch `claude/project-thread-zuc996`, folder `merge-safe/`**, and overwrites the desktop copies. **Edit the list there, never on the PC.**
- A PR listed in the CSV is "clear": a draft gets marked ready, then merged. Unlisted 25x125 PRs are skipped unless they are non-draft.
- To add a PR from a cloud session: attach Global-Repo with push access (`add_repo`), make a sparse clone of that branch (`git sparse-checkout set merge-safe`), append a row `0,25x125,<number>,main,<head branch>,,"<title>"`, commit and push. `gh api` writes to it are blocked by the proxy.
- When a PR is still being worked on, keep it off the list (or take it off) until its thread is done.

## 12. Public records (FOIA) requests

Five requests went out on 2026-10-30 from Marlon's connected Gmail; tracker in `/mnt/project-files/research/foia-requests-2026-10-30.md` and drafts in `docs/launch/foia-requests.md`. Commercial requests get 21 business days, so answers were due about 2026-12-01.

Mailbox check on 2026-12-10:

| Office | Status |
| --- | --- |
| Chicago Department of Buildings (permit applications) | Sent, plus a follow-up "cancel if any fee applies". No reply found. |
| Chicago Department of Planning and Development (map amendments, ZBA, admin adjustments) | Same. No reply found. |
| Cook County Treasurer (tax sale lists) | Sent through the Treasurer's portal (reference in project memory); replies go to that portal account, which a session can't see. The Treasurer later posted the free 2026 tax sale list, which is loaded. |
| Cook County Clerk (recordings index) | Withdrawn 2026-10-30 after a fee notice (FOIA 369D53A); the Clerk confirmed the withdrawal. |
| Cook County Land Bank (inventory) | The Land Bank replied 2026-10-30 that its FOIA requests go through the County President's FOIA portal. It was not resubmitted. The inventory is loaded free from its public JSON instead. |

After the fee notice Marlon said: no more government requests; find the data ourselves (`docs/launch/free-sources-instead-of-foia.md`). Free sources now cover the Land Bank fully, rezonings from 2010 (better than the request), ZBA cases about 95%, permit timelines about 90%, the tax sale list, and recordings about 40%. **Do not file new records requests or answer any fee notice with anything but a cancellation, unless Marlon says so.** If a city office does reply with records, they are free to use; if it quotes a fee, the standing answer is to decline.

## 13. Launch plan, pricing, providers and costs

- **V1 plan to paid launch:** 23 working weeks from 2026-11-02, launch week of 2027-04-19 (plan doc in section 16). The plan predates the desktop pivot; the build ran ahead of it, the sign-up and hosting steps did not.
- **Pricing** (Marlon, 2026-11-01, "handle it all"): Pro $129 a month, founding price $79 a month, 14-day Pro trial, Stripe Tax on. Free tier: search, parcel page, map, feasibility (edits kept in the browser). Exports are Pro-only; Pro has no seat cap; a deleted owner's organization passes to the longest-standing member. Prices in `data/rules/plans.json`.
- **Providers chosen 2026-11-01** (prices checked that day; recheck before any sign-up): Supabase Pro $25 + Small compute net $5; Fly.io about $12-17 (engine, web, tiles, nightly Machine); Gmail SMTP with an app password (500 a day) until a domain exists, then Resend free (3,000 a month); GitHub Pages for the landing page; Sentry free; UptimeRobot free; Stripe 2.9% + 30¢ plus about 0.5% Stripe Tax. Total about $42-47 a month plus a domain ($10-15 a year; `25x125.com` was unregistered on 2026-10-29). Rejected: Hetzner US, Neon, Vercel Hobby (no commercial use).
- **Every one of these costs money or needs a sign-up**, so each waits for Marlon (rule 2). On 2026-11-01 and 2026-11-02 he said to skip sign-ups and use it himself first.
- **Launch drafts** in `docs/launch/`: terms of use, privacy policy, lawyer questions, accountant questions, LLC filing prep, tester outreach, video script, Jacksonville fee request. Launch checklist and contractor trial kit are artifacts (section 16).
- **Business setup still open (Marlon):** LLC, trademark and domain, hosting account, free Socrata app tokens and Census key (not needed so far: keyless pulls work), E&O insurance quote, MRED feed (license and fee; MRED rules in `CLAUDE.md`), attorney and construction lender quotes.

## 14. Claude API use and model rules

- Key: `CLAUDE_API_KEY_25X125` in cloud sessions (Claude Code reserves `ANTHROPIC_API_KEY` there and never passes it to sessions). Jobs read `CLAUDE_API_KEY_25X125` first, fall back to `ANTHROPIC_API_KEY`, and pass the key to the SDK explicitly. Only sessions started after the key was saved can see it. Locally either name works, in `.env`.
- **Only paid run so far:** rezoning districts from 6,703 ordinance scans, 2026-11-01, `claude-haiku-5-5` via Batch, $1.35 total (50-row check $0.01, full run $1.34; 22.5M tokens in). No cache (prompt about 450 tokens, under 512) and no Files API (each scan sent once). Cross-check against the Section 1 OCR text: 99.0% agreement. 282 rows flagged; 152 cleared by code fixes, 130 checked by hand (37 unresolved and hidden from screens). Log: `docs/ai-runs.md`. Results applied nightly after the rezoning reload.
- Rules for any new run: section 2, rule 9, and `CLAUDE.md` "AI tooling for the build". Warn Marlon with a dollar estimate before any paid run; over about $5 waits for his go-ahead. AI output is data to check, never a source: store the model per value and spot-check before it reaches a screen. MLS data never goes to any model.
- `OPENROUTER_API_KEY` is reserved in `.env.example` for a router Marlon may set up; unused.

## 15. Where secrets and private details are kept

Nothing secret is in the repository, and nothing secret goes in chat. If a key is pasted in chat, tell Marlon to revoke it.

| What | Where |
| --- | --- |
| Claude API key | Cloud: environment variable `CLAUDE_API_KEY_25X125` in the project's environment settings. Local: `.env` (git-ignored). |
| Site password for the internet link | `sitePassword` in `%APPDATA%\25x125\config.json` on Marlon's PC. Also noted in project memory. Never in the repo. |
| The internet link itself | Project memory note `25x125-website`; the desktop program's File menu. Kept out of this public repo. |
| Tailscale account | Marlon's free personal account; Funnel enabled by him on 2026-11-09. |
| Treasurer FOIA portal login and reference | Marlon's account; reference in project memory `25x125-data-sources`. |
| Hosting, Stripe, Sentry, Fly secrets | Not created. When they are: Fly secrets per app (names listed in `deploy/fly.*.toml`), GitHub Actions secrets (`FLY_API_TOKEN`), `.env.production` (git-ignored). |
| Hugging Face token (abandoned attempt) | On Marlon's PC only. Not needed. |
| `ENGINE_SHARED_SECRET` | Random per desktop start; set per host in production. |

## 16. Key documents and artifacts

Live documents (claude.ai artifacts):

| What | Link |
| --- | --- |
| Business plan (live) | https://claude.ai/artifact/P5vJ5Cgu14bcMuijpGP1y5 |
| Module outlines (live) | https://claude.ai/artifact/Mqo3gVuyK3ofaVCDTmqCMF |
| V1 spec (live) | https://claude.ai/artifact/1Mrw49gFoYWLQ8cYo6Vtuv |
| Screen mockups (live) | https://claude.ai/artifact/6DDPyW9FBpVud4X3ANfiU4 |
| Review, V1 plan and roadmap (2026-10-29) | https://claude.ai/artifact/BbGMmUHCyGKz2KPs4g4xjf |
| V1: today to paid launch (launch week of 2027-04-19) | https://claude.ai/artifact/SxJ23K1yPFYBrRnMY4h4Jj |
| Channel depth audit (2026-10-30) | https://claude.ai/artifact/KDGRZ9tKEgCwC2cUYq5Ydg |
| Launch checklist | https://claude.ai/artifact/Cqfx3mmPLtumvdioQgy1Xv |
| Contractor trial kit | https://claude.ai/artifact/NcqjdcrFNPAALPtGNQNPHj |
| Texas, Florida and Georgia game plan | https://claude.ai/artifact/8ymLFJL6xW4ABBY9dXWx8B |
| Marlon's master CLAUDE.md (API practices) | https://github.com/GeddyLifeson/DiaithirRPG/blob/engine/docs/MASTER_CLAUDE.md |

The markdown copies in `docs/` of the plan, outlines and spec were exported on 2026-10-28; if Marlon edits a live doc, re-export it rather than editing the copy. The newer master CLAUDE.md with the three-checks rule is on Marlon's PC (`E:\mnt\project-files\CLAUDE.md`); the DiaithirRPG copy is older and lacks it.

Shared project folder (`/mnt/project-files/`): `claude-api-practices.md`; `25x125/` (the revised planning package from 2026-10-29, now superseded by the repo); `research/` (methods review, decisions, FOIA tracker, free sources instead of FOIA, step 3 comps, channel audit HTML, MRED email draft, 2026 tax sale ward PDFs and CSV); `screens-2026-11-02/` and `screens-2026-11-17/` (screenshots); `HANDOFF.md` (a copy of this file).

Project memory (`/channel_private/`, readable by sessions in this project only): index `MEMORY.md` plus one note per subject (build status, data sources, desktop app, Codespaces, website, website finish, bug sweep, health check, UI mockup match, AI tooling, launch providers, expansion plan and build, merge-safe shortcut, three-step verification, Marlon's preferences).

## 17. Gotchas

**Data**
- Cook County sales lag 3-5 months at the source (newest sale 2026-08-12 when checked on 2026-11-03). That is not a loader bug; only MLS fixes it.
- Assessor year values after 2023 end in `.0` (`year='2026.0'`).
- 1,533 parcels carry Assessor placeholder neighborhood codes (x999) with no neighborhood shape.
- Footprints (`syp8-uezg`) were last updated by the city in 2015.
- `check_older_sales` rewrites `verified_on` in `data/rules/older_sale_fallback.json` on every run; revert it if the numbers didn't change.
- The rezoning reload wipes its table; `jobs.nightly` reapplies the hand-checked districts afterwards. Printed codes RT-4.5, DC-3 and POS-4 are not real; DX-10, DS-7 and POS-3 are.
- FEMA's own flood server and Houston's flood server are unreliable; use Esri's free FEMA copy (URL in `docs/regions.md`).
- The BLS API daily quota is shared and runs out; bls.gov blocks scripted downloads.

**Database and jobs**
- Never truncate a table readers use. `build_parcel_site` used to lock `parcel_site` for about 12 minutes; it now builds a copy and swaps (PR #23). Use `set lock_timeout` before DDL while a nightly build runs.
- Docker's default `/dev/shm` is 64 MB: run at most two big scorers at once.
- A new cloud container needs a full DB load (1-2 hours) or a snapshot restore (about a minute plus download).
- `test_nightly` fails if a real nightly run holds the lock.

**Web**
- Next.js 16.4.2 `next build` fails (SecurityFatalError); the lockfile pins 16.4.6. Install from the lockfile (`npm ci`); a stale local install gave a false security warning on 2026-11-26.
- Next.js 16.4.5+ strips `content-encoding` from route handler responses. Tiles are gzipped in the body on `?gz=1` with `x-tile-encoding` and unpacked in `web/lib/tiles.ts` (MapLibre protocol `x25tile`).
- `<Source>` renders `<details>`; never put it inside a `<p>` (hydration error 418).
- Parcel IDs outside Cook County contain letters and spaces (Tampa, Jacksonville, Atlanta, part of Dallas). Only strip Cook County dashes.
- The smoke run (`node scripts/smoke.cjs`) needs an engine without `LOCAL_MODE`, `ADMIN_EMAILS=smoke-test@example.com`, and an empty `EMAIL_SERVER`.

**Sandbox and tooling**
- Run pytest without `LOCAL_MODE` in the shell (the rate-limit test fails with it set).
- `pkill -f`/`pgrep -f` match your own command line; kill by an anchored pattern.
- Docker Hub rate-limits devcontainer image builds in cloud sandboxes; test the Codespaces path with `scripts/codespace.py` on the host instead.
- In a cloud sandbox, apt goes over HTTPS through the proxy with the CA bundle; build Docker images with `--network host`.
- Claude sessions cannot push git tags, list codespaces, or write to Global-Repo with `gh api`. The GitHub Pages settings API is blocked too.

**Marlon's PC**
- Norton deletes the bundled Postgres DLLs and installers unless both 25x125 folders (and Temp/Downloads while installing) are excluded. A Norton-triggered restart took the link down on 2026-11-09.
- Remote Control on his PC must use the `Desktop` folder (other folders failed with a network error). Auto mode there blocks running downloaded installers, Startup shortcuts and `tailscale set --unattended` unless Marlon approves in the thread.
- A normal close of the program did not stop Tailscale sharing on 2026-11-09 (Remote Control had to force-close it). Possibly a bug; not investigated since.

## 18. Open items that need Marlon

Only things a session cannot do itself. Everything else should just be done.

1. **Click "Merge All PRs"** to merge PR #35 (and this handoff PR once it is on the list). That publishes desktop 0.1.6.
2. **Turn on GitHub Pages** (free, one click): repo Settings > Pages > Source: GitHub Actions. Then re-run "Public page" from the Actions tab. Its "Open the app" link still has no host to point at.
3. **Hosting choice.** Keep serving from his PC (free; Chicago only, PC must stay on), or sign up for paid hosting (about $42-47 a month), or Oracle Always Free for all cities (asks for a card at sign-up). Nothing proceeds without his say.
4. **Stripe** account and test-mode keys, when he wants billing on.
5. **Free HUD API token** (huduser.gov) for the rent floor.
6. **Support inbox address** (needs a domain or his choice of address).
7. **Hand-check parcels** he knows (about 20: B/C-3, mixed use, RS-3, a 606 lot, a historic building) for `data/reference/hand_check_parcels.csv`.
8. **Two-week live trial** with his contractor (trial kit artifact), and contractor job costs to replace the published presets.
9. **Counsel and other people only he can hire:** a zoning and real estate attorney for the questions in `docs/launch/lawyer-questions.md` and decisions [42], [62]-[64], [37] (administrative adjustment reading; whether automated values need an appraisal license given the exemption repeal on 2027-01-01; Opportunity Zone dates); an accountant (Chicago cloud tax registration); a construction lender quote.
10. **Spec proposals** in `docs/research/decisions-2026-10-30.md`.
11. **Business setup:** LLC, trademark and domain, E&O insurance quote, MRED license and fee.
12. **Texas MLS** (costs money): only if appraisal-based comps prove too rough.
13. **Jacksonville mobility fee email** (`docs/launch/jacksonville-mobility-fee-request.md`), if he wants the exact rate; it goes from his address.
14. **A 606 edge address** near the July 2025 expansion line, checked with the city or his zoning attorney (the city's polygon may be out of date).
15. **Keep Norton exclusions in place** on his PC, and say whether the PC's data should get a full reload (status unknown since 2026-11-09).
16. Optional clean-up: approve deleting the 15 merged branches.

## 19. Dated items coming up

- **2026-12-15:** Cook County annual tax sale. The flag turns off when the sale starts. Reload the list for the next sale when the Treasurer posts it.
- **By 2026-12-27:** Treasury designates the Opportunity Zone 2.0 tracts (Illinois nominated about 240); the new list takes effect 2027-01-01. Load it when published (`data/rules/pending_rules.json`); counsel to confirm the dates.
- **2027-01-01:** Illinois appraisal-license exemption repeal (225 ILCS 458, section 5-5) that may affect showing automated values; a question for counsel.
- **2026-12-01 (passed):** the 2026 Chicago construction code became mandatory. Stair, sprinkler, CO and accessibility thresholds are still marked unverified, and the permit fee factor is a placeholder.
- **Week of 2027-04-19:** paid launch target in the V1 plan.
- **Every Monday 09:00 UTC:** the data snapshot workflow.

## 20. How to start a new session on this project

1. Read `CLAUDE.md`, then this file, then `TASKS.md`. Before any Claude API work, read `docs/claude-api-practices.md`.
2. In a project session, list `/channel_private/` and read the notes that bear on the task. Treat them as notes to verify, not facts.
3. Check what changed since 2026-12-10: open PRs (`gh api repos/GeddyLifeson/25x125/pulls?state=open`), recent commits on `main`, the newest `desktop-v*` release and `data-snapshot` date, and the merge list in Global-Repo.
4. To run the app in a cloud sandbox: start Docker (`dockerd &`), run PostGIS as in `.devcontainer/compose.yml`, make a Python 3.12 venv, download the `data-snapshot` dump and restore it, then start the engine and `next start` (or `python scripts/codespace.py run`).
5. Work on a branch, open a draft PR, report the three checks in the PR, and add the PR to the merge list when it is done.
6. Do it yourself; ask Marlon only for what needs him; warn before anything that costs money.
7. When you learn something a later session would need, save it in project memory and correct this file.
