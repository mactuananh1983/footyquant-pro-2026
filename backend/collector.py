"""
Data Collector & JSON Repository Manager.
Fetches real match data for the past 2+ years (2024-25, 2025-26, 2026-27)
for Premier League (EPL) and UEFA Champions League (UCL).

Strict storage design:
- Each league & season is saved as its own standalone JSON file in `data/seasons/`:
  - `data/seasons/epl_2024-2025.json`
  - `data/seasons/epl_2025-2026.json`
  - `data/seasons/epl_2026-2027.json`
  - `data/seasons/ucl_2024-2025.json`
  - `data/seasons/ucl_2025-2026.json`
  - `data/seasons/ucl_2026-2027.json`
- Player lineups & tactical formations cached in `data/squads/<team_slug>.json`.
- During analysis, the aggregator dynamically scans and merges ALL `data/seasons/*.json` files!
"""
from __future__ import annotations
import csv
import io
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .teams import get_team_info, normalize_team

import sys


def get_runtime_base_dir() -> Path:
    """Resolve writable runtime base folder seamlessly in both source mode and compiled PyInstaller .exe."""
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        # Check if parent folder is project root with writable data/ (e.g., running dist\FootyQuant_Pro_2026.exe)
        if not (exe_dir / "data" / "seasons").exists() and (exe_dir.parent / "data" / "seasons").exists():
            return exe_dir.parent
        target_data = exe_dir / "data"
        meipass = getattr(sys, "_MEIPASS", None)
        if not (target_data / "seasons").exists() and meipass and (Path(meipass) / "data").exists():
            try:
                import shutil
                shutil.copytree(Path(meipass) / "data", target_data, dirs_exist_ok=True)
            except Exception:
                pass
        return exe_dir
    return Path(__file__).resolve().parent.parent


BASE_DIR = get_runtime_base_dir()
DATA_DIR = BASE_DIR / "data"
SEASONS_DIR = DATA_DIR / "seasons"
SQUADS_DIR = DATA_DIR / "squads"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FootyQuantPro/2.0",
    "Accept": "application/json, text/csv, */*",
}

SEASON_SOURCES = [
    {
        "league_id": "EPL",
        "league_name": "English Premier League",
        "season": "2024-2025",
        "filename": "epl_2024-2025.json",
        "fixture_url": "https://fixturedownload.com/feed/json/epl-2024",
        "stats_csv_url": "https://www.football-data.co.uk/mmz4281/2425/E0.csv",
        "espn_slug": "eng.1",
    },
    {
        "league_id": "EPL",
        "league_name": "English Premier League",
        "season": "2025-2026",
        "filename": "epl_2025-2026.json",
        "fixture_url": "https://fixturedownload.com/feed/json/epl-2025",
        "stats_csv_url": "https://www.football-data.co.uk/mmz4281/2526/E0.csv",
        "espn_slug": "eng.1",
    },
    {
        "league_id": "EPL",
        "league_name": "English Premier League",
        "season": "2026-2027",
        "filename": "epl_2026-2027.json",
        "fixture_url": "https://fixturedownload.com/feed/json/epl-2026",
        "stats_csv_url": "https://www.football-data.co.uk/mmz4281/2627/E0.csv",
        "espn_slug": "eng.1",
    },
    {
        "league_id": "UCL",
        "league_name": "UEFA Champions League",
        "season": "2024-2025",
        "filename": "ucl_2024-2025.json",
        "fixture_url": "https://fixturedownload.com/feed/json/champions-league-2024",
        "stats_csv_url": None,
        "espn_slug": "uefa.champions",
    },
    {
        "league_id": "UCL",
        "league_name": "UEFA Champions League",
        "season": "2025-2026",
        "filename": "ucl_2025-2026.json",
        "fixture_url": "https://fixturedownload.com/feed/json/champions-league-2025",
        "stats_csv_url": None,
        "espn_slug": "uefa.champions",
    },
    {
        "league_id": "UCL",
        "league_name": "UEFA Champions League",
        "season": "2026-2027",
        "filename": "ucl_2026-2027.json",
        "fixture_url": "https://fixturedownload.com/feed/json/champions-league-2026",
        "stats_csv_url": None,
        "espn_slug": "uefa.champions",
    },
]


def _http_get(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _safe_float(val: Optional[str]) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        return round(float(val), 3)
    except ValueError:
        return None


def _safe_int(val: Optional[str]) -> Optional[int]:
    if val is None or val == "":
        return None
    try:
        return int(float(val))
    except ValueError:
        return None


def _parse_fduk_date(d_str: str) -> str:
    """Convert DD/MM/YYYY or DD/MM/YY to YYYY-MM-DD."""
    parts = d_str.strip().split("/")
    if len(parts) == 3:
        dd, mm, yy = parts
        if len(yy) == 2:
            yy = "20" + yy
        return f"{yy}-{mm.zfill(2)}-{dd.zfill(2)}"
    return d_str


def _fetch_fduk_stats(csv_url: str) -> Dict[Tuple[str, str], dict]:
    """
    Returns dict keyed by (home_canonical, away_canonical) -> detailed match stats & market odds.
    """
    stats_map: Dict[Tuple[str, str], dict] = {}
    try:
        raw = _http_get(csv_url, timeout=15).decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(raw))
        for row in reader:
            h_raw = row.get("HomeTeam", "").strip()
            a_raw = row.get("AwayTeam", "").strip()
            if not h_raw or not a_raw:
                continue
            home = normalize_team(h_raw)
            away = normalize_team(a_raw)
            fthg = _safe_int(row.get("FTHG"))
            ftag = _safe_int(row.get("FTAG"))
            stats_map[(home, away)] = {
                "date_local": _parse_fduk_date(row.get("Date", "")),
                "time_local": row.get("Time", ""),
                "fthg": fthg,
                "ftag": ftag,
                "hthg": _safe_int(row.get("HTHG")),
                "htag": _safe_int(row.get("HTAG")),
                "referee": row.get("Referee") or None,
                "home_xg": _safe_float(row.get("HxG")),
                "away_xg": _safe_float(row.get("AxG")),
                "home_shots": _safe_int(row.get("HS")),
                "away_shots": _safe_int(row.get("AS")),
                "home_sot": _safe_int(row.get("HST")),
                "away_sot": _safe_int(row.get("AST")),
                "home_corners": _safe_int(row.get("HC")),
                "away_corners": _safe_int(row.get("AC")),
                "home_fouls": _safe_int(row.get("HF")),
                "away_fouls": _safe_int(row.get("AF")),
                "home_yellow": _safe_int(row.get("HY")),
                "away_yellow": _safe_int(row.get("AY")),
                "home_red": _safe_int(row.get("HR")),
                "away_red": _safe_int(row.get("AR")),
                "odds_home": _safe_float(row.get("AvgH") or row.get("B365H")),
                "odds_draw": _safe_float(row.get("AvgD") or row.get("B365D")),
                "odds_away": _safe_float(row.get("AvgA") or row.get("B365A")),
                "odds_over25": _safe_float(row.get("Avg>2.5") or row.get("B365>2.5")),
                "odds_under25": _safe_float(row.get("Avg<2.5") or row.get("B365<2.5")),
            }
    except Exception as exc:
        print(f"[WARN] Could not fetch CSV stats from {csv_url}: {exc}")
    return stats_map


def _american_to_decimal(val: object) -> Optional[float]:
    """Converts American moneyline odds (e.g. '+270', '-115', 250) to Decimal odds (e.g. 3.70, 1.87)."""
    if val is None or val == "":
        return None
    s = str(val).strip().upper()
    if s == "EVEN" or s == "EV":
        return 2.0
    try:
        am = float(s)
    except ValueError:
        return None
    if am == 0:
        return None
    if am > 0:
        # Handle if already decimal (e.g. 1.85 .. 15.0) vs American (+100 .. +2500)
        if am < 25.0 and not s.startswith("+"):
            return round(am, 3)
        return round(1.0 + (am / 100.0), 3)
    return round(1.0 + (100.0 / abs(am)), 3)


def _extract_espn_comp_odds(comp: dict) -> dict:
    """Extracts pre-match & closing 1X2 + O/U 2.5 decimal odds & opening line movement from ESPN competition JSON."""
    odds_list = comp.get("odds") or []
    if not odds_list:
        return {}
    o0 = odds_list[0] or {}
    ml = o0.get("moneyline") or {}
    tot = o0.get("total") or {}

    h_close = _american_to_decimal(((ml.get("home") or {}).get("close") or {}).get("odds"))
    a_close = _american_to_decimal(((ml.get("away") or {}).get("close") or {}).get("odds"))
    d_close = _american_to_decimal(((ml.get("draw") or {}).get("close") or {}).get("odds"))
    if d_close is None:
        d_close = _american_to_decimal((o0.get("drawOdds") or {}).get("moneyLine"))

    h_open = _american_to_decimal(((ml.get("home") or {}).get("open") or {}).get("odds"))
    a_open = _american_to_decimal(((ml.get("away") or {}).get("open") or {}).get("odds"))
    d_open = _american_to_decimal(((ml.get("draw") or {}).get("open") or {}).get("odds"))

    ov_line = str((((tot.get("over") or {}).get("close") or {}).get("line") or o0.get("overUnder") or "")).lower()
    ov_close, un_close = None, None
    if "2.5" in ov_line or o0.get("overUnder") == 2.5:
        ov_close = _american_to_decimal(((tot.get("over") or {}).get("close") or {}).get("odds"))
        un_close = _american_to_decimal(((tot.get("under") or {}).get("close") or {}).get("odds"))

    if not (h_close and d_close and a_close):
        return {}
    return {
        "home": h_close,
        "draw": d_close,
        "away": a_close,
        "over25": ov_close,
        "under25": un_close,
        "open_home": h_open,
        "open_draw": d_open,
        "open_away": a_open,
        "provider": ((o0.get("provider") or {}).get("name") or "ESPN Sportsbook"),
    }


def _fetch_espn_recent_scores(espn_slug: str, days_back: int = 14, days_ahead: int = 21) -> Tuple[Dict[Tuple[str, str], Tuple[int, int]], Dict[Tuple[str, str], dict]]:
    """
    Fetches BOTH real-time completed match scores AND live pre-match bookmaker odds
    from ESPN Scoreboard API over `[now - days_back .. now + days_ahead]`.
    """
    live_scores: Dict[Tuple[str, str], Tuple[int, int]] = {}
    live_odds: Dict[Tuple[str, str], dict] = {}
    if not espn_slug:
        return live_scores, live_odds
    now_utc = datetime.now(timezone.utc)
    events = []
    # Query past 14d window and upcoming 21d window cleanly
    windows = [
        ((now_utc - timedelta(days=days_back)).strftime("%Y%m%d"), now_utc.strftime("%Y%m%d")),
        (now_utc.strftime("%Y%m%d"), (now_utc + timedelta(days=days_ahead)).strftime("%Y%m%d")),
    ]
    for s_str, e_str in windows:
        try:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{espn_slug}/scoreboard?dates={s_str}-{e_str}"
            data = json.loads(_http_get(url, timeout=10).decode("utf-8"))
            events.extend(data.get("events", []))
        except Exception:
            continue
    if not events:
        try:
            d_doc = json.loads(
                _http_get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{espn_slug}/scoreboard", timeout=8).decode("utf-8")
            )
            events.extend(d_doc.get("events", []))
        except Exception:
            pass

    for ev in events:
        comps = ev.get("competitions") or []
        if not comps:
            continue
        comp = comps[0]
        competitors = comp.get("competitors") or []
        if len(competitors) != 2:
            continue
        c_home = next((c for c in competitors if c.get("homeAway") == "home"), None)
        c_away = next((c for c in competitors if c.get("homeAway") == "away"), None)
        if not c_home or not c_away:
            continue
        h_name = normalize_team((c_home.get("team") or {}).get("displayName", ""))
        a_name = normalize_team((c_away.get("team") or {}).get("displayName", ""))
        if not (h_name and a_name):
            continue

        parsed_odds = _extract_espn_comp_odds(comp)
        if parsed_odds:
            live_odds[(h_name, a_name)] = parsed_odds

        st = (comp.get("status") or {}).get("type") or {}
        if st.get("completed"):
            hg = _safe_int(str(c_home.get("score", "")))
            ag = _safe_int(str(c_away.get("score", "")))
            if hg is not None and ag is not None:
                live_scores[(h_name, a_name)] = (hg, ag)
    return live_scores, live_odds


def build_season_json(source_cfg: dict, prev_odds_map: Optional[Dict[Tuple[str, str], dict]] = None) -> dict:
    """Downloads and merges fixture, CSV stats, real-time ESPN scores & live pre-match bookmaker odds."""
    league_id = source_cfg["league_id"]
    league_name = source_cfg["league_name"]
    season = source_cfg["season"]
    fixture_url = source_cfg["fixture_url"]
    stats_csv_url = source_cfg.get("stats_csv_url")
    espn_slug = source_cfg.get("espn_slug", "")

    raw_fixtures = json.loads(_http_get(fixture_url, timeout=18).decode("utf-8"))
    fduk_map = _fetch_fduk_stats(stats_csv_url) if stats_csv_url else {}
    espn_live_map, espn_odds_map = (
        _fetch_espn_recent_scores(espn_slug, days_back=14, days_ahead=21)
        if season == "2026-2027"
        else ({}, {})
    )

    matches = []
    teams_set = set()

    for item in raw_fixtures:
        home = normalize_team(item.get("HomeTeam", ""))
        away = normalize_team(item.get("AwayTeam", ""))
        if not home or not away:
            continue
        teams_set.add(home)
        teams_set.add(away)

        dt_utc_raw = item.get("DateUtc", "")
        # Normalize '2026-12-12 15:00:00Z' -> ISO '2026-12-12T15:00:00Z'
        dt_iso = dt_utc_raw.replace(" ", "T") if dt_utc_raw else ""
        date_only = dt_iso[:10] if len(dt_iso) >= 10 else ""

        h_score = item.get("HomeTeamScore")
        a_score = item.get("AwayTeamScore")

        extra = fduk_map.get((home, away), {})
        if h_score is None and extra.get("fthg") is not None:
            h_score = extra["fthg"]
            a_score = extra["ftag"]
        if h_score is None and (home, away) in espn_live_map:
            h_score, a_score = espn_live_map[(home, away)]

        status = "FINISHED" if (h_score is not None and a_score is not None) else "SCHEDULED"
        result = None
        if status == "FINISHED":
            if h_score > a_score:
                result = "H"
            elif h_score < a_score:
                result = "A"
            else:
                result = "D"

        match_id = f"{league_id}_{season}_{item.get('MatchNumber', len(matches)+1)}"
        match_obj = {
            "match_id": match_id,
            "league_id": league_id,
            "league_name": league_name,
            "season": season,
            "round": item.get("RoundNumber"),
            "match_number": item.get("MatchNumber"),
            "datetime_utc": dt_iso,
            "date": date_only,
            "venue": item.get("Location") or "",
            "home_team": home,
            "away_team": away,
            "status": status,
            "home_goals": int(h_score) if h_score is not None else None,
            "away_goals": int(a_score) if a_score is not None else None,
            "result": result,
            "ht_home_goals": extra.get("hthg"),
            "ht_away_goals": extra.get("htag"),
            "referee": extra.get("referee"),
            "stats": {
                "home_xg": extra.get("home_xg"),
                "away_xg": extra.get("away_xg"),
                "home_shots": extra.get("home_shots"),
                "away_shots": extra.get("away_shots"),
                "home_sot": extra.get("home_sot"),
                "away_sot": extra.get("away_sot"),
                "home_corners": extra.get("home_corners"),
                "away_corners": extra.get("away_corners"),
                "home_yellow": extra.get("home_yellow"),
                "away_yellow": extra.get("away_yellow"),
                "home_red": extra.get("home_red"),
                "away_red": extra.get("away_red"),
            },
            "market_odds": (
                {
                    "home": extra.get("odds_home"),
                    "draw": extra.get("odds_draw"),
                    "away": extra.get("odds_away"),
                    "over25": extra.get("odds_over25"),
                    "under25": extra.get("odds_under25"),
                }
                if extra.get("odds_home")
                else (
                    espn_odds_map.get((home, away))
                    or (prev_odds_map or {}).get((home, away))
                    or {
                        "home": None,
                        "draw": None,
                        "away": None,
                        "over25": None,
                        "under25": None,
                    }
                )
            ),
        }
        matches.append(match_obj)

    # Also check if fduk_map has any played matches not in raw_fixtures (safety)
    matches.sort(key=lambda m: (m["datetime_utc"], m["match_number"] or 0))
    finished_count = sum(1 for m in matches if m["status"] == "FINISHED")
    scheduled_count = len(matches) - finished_count

    payload = {
        "meta": {
            "league_id": league_id,
            "league_name": league_name,
            "season": season,
            "file": source_cfg["filename"],
            "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sources": [s for s in [fixture_url, stats_csv_url] if s],
            "total_matches": len(matches),
            "finished_matches": finished_count,
            "scheduled_matches": scheduled_count,
            "teams_count": len(teams_set),
        },
        "teams": sorted(teams_set),
        "matches": matches,
    }
    return payload


def sync_all_season_files(force: bool = True, current_only: bool = False) -> List[dict]:
    """
    Downloads/updates league-season JSON files in data/seasons/ atomically (crash-safe .tmp -> .json).
    Tracks newly finished matches (e.g. Man City 3-3 Chelsea) so the UI can report exact score updates!
    """
    SEASONS_DIR.mkdir(parents=True, exist_ok=True)
    SQUADS_DIR.mkdir(parents=True, exist_ok=True)
    summaries = []

    for src in SEASON_SOURCES:
        out_path = SEASONS_DIR / src["filename"]
        is_current_season = src["season"] == "2026-2027"

        if current_only and not is_current_season and out_path.exists():
            try:
                with open(out_path, "r", encoding="utf-8") as f:
                    m_old = json.load(f).get("meta", {})
                    m_old["newly_finished"] = []
                    summaries.append(m_old)
                continue
            except Exception:
                pass

        if out_path.exists() and not force:
            with open(out_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
                m_old = existing.get("meta", {})
                m_old["newly_finished"] = []
                summaries.append(m_old)
                continue

        old_finished_ids = set()
        prev_odds_saved: Dict[Tuple[str, str], dict] = {}
        if out_path.exists():
            try:
                with open(out_path, "r", encoding="utf-8") as f:
                    prev_doc = json.load(f)
                for pm in prev_doc.get("matches", []):
                    if pm.get("status") == "FINISHED":
                        old_finished_ids.add((pm.get("home_team"), pm.get("away_team")))
                    mo = pm.get("market_odds") or {}
                    if mo.get("home") and mo.get("draw") and mo.get("away"):
                        prev_odds_saved[(pm.get("home_team"), pm.get("away_team"))] = mo
            except Exception:
                pass

        try:
            payload = build_season_json(src, prev_odds_map=prev_odds_saved)
            newly_finished = []
            for nm in payload.get("matches", []):
                if nm.get("status") == "FINISHED" and (nm["home_team"], nm["away_team"]) not in old_finished_ids:
                    newly_finished.append(f"{nm['home_team']} {nm['home_goals']}-{nm['away_goals']} {nm['away_team']} ({nm['date']})")

            # Atomic crash-safe write (.tmp -> os.replace)
            tmp_path = out_path.with_suffix(".json.tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            os.replace(str(tmp_path), str(out_path))

            meta_out = dict(payload["meta"])
            meta_out["newly_finished"] = newly_finished
            summaries.append(meta_out)
            print(
                f"[SYNC OK] {src['filename']}: {meta_out['finished_matches']} finished / "
                f"{meta_out['scheduled_matches']} scheduled (new={len(newly_finished)})"
            )
        except Exception as exc:
            print(f"[SYNC ERR] {src['filename']}: {exc}")
            if out_path.exists():
                with open(out_path, "r", encoding="utf-8") as f:
                    summaries.append(json.load(f)["meta"])
    return summaries


def load_aggregated_dataset() -> dict:
    """
    Reads EVERY `*.json` file in `data/seasons/` and aggregates all historical & scheduled matches
    into a unified dataset for cross-competition & multi-season probability modeling.
    """
    SEASONS_DIR.mkdir(parents=True, exist_ok=True)
    json_files = sorted(SEASONS_DIR.glob("*.json"))
    if not json_files:
        sync_all_season_files(force=True)
        json_files = sorted(SEASONS_DIR.glob("*.json"))

    all_matches: List[dict] = []
    files_meta: List[dict] = []
    all_teams = set()

    for jf in json_files:
        try:
            with open(jf, "r", encoding="utf-8") as f:
                doc = json.load(f)
            meta = doc.get("meta", {})
            meta["file_path"] = str(jf.relative_to(BASE_DIR)).replace("\\", "/")
            meta["size_kb"] = round(jf.stat().st_size / 1024, 1)
            files_meta.append(meta)
            for m in doc.get("matches", []):
                all_matches.append(m)
                all_teams.add(m["home_team"])
                all_teams.add(m["away_team"])
        except Exception as exc:
            print(f"[WARN] Skipping invalid JSON {jf}: {exc}")

    all_matches.sort(key=lambda m: m.get("datetime_utc", ""))
    finished = [m for m in all_matches if m.get("status") == "FINISHED"]
    scheduled = [m for m in all_matches if m.get("status") != "FINISHED"]

    return {
        "files": files_meta,
        "total_files": len(files_meta),
        "total_matches": len(all_matches),
        "finished_count": len(finished),
        "scheduled_count": len(scheduled),
        "teams": sorted(all_teams),
        "all_matches": all_matches,
        "finished_matches": finished,
        "scheduled_matches": scheduled,
    }


# ==============================================================================
# REAL TACTICAL FORMATION & STARTING XI FETCHER (ESPN API + CACHE)
# ==============================================================================

# Coordinates (x: 0..100 from own goal line to midfield/attack, y: 0..100 top-to-bottom)
# Normalized to full pitch later: Home plays Left->Right (x in 5..48), Away Right->Left (x in 95..52)
FORMATION_COORDS: Dict[str, List[Tuple[float, float, str]]] = {
    "4-2-3-1": [
        (7, 50, "GK"),
        (22, 15, "LB"), (20, 38, "CB"), (20, 62, "CB"), (22, 85, "RB"),
        (31, 36, "CDM"), (31, 64, "CDM"),
        (40, 16, "LW"), (39, 50, "CAM"), (40, 84, "RW"),
        (46, 50, "ST"),
    ],
    "4-3-3": [
        (7, 50, "GK"),
        (22, 15, "LB"), (20, 38, "CB"), (20, 62, "CB"), (22, 85, "RB"),
        (30, 50, "CDM"), (34, 30, "CM"), (34, 70, "CM"),
        (43, 17, "LW"), (46, 50, "ST"), (43, 83, "RW"),
    ],
    "3-4-2-1": [
        (7, 50, "GK"),
        (19, 25, "CB"), (18, 50, "CB"), (19, 75, "CB"),
        (31, 13, "LWB"), (29, 38, "CM"), (29, 62, "CM"), (31, 87, "RWB"),
        (40, 34, "AM"), (40, 66, "AM"),
        (46, 50, "ST"),
    ],
    "3-5-2": [
        (7, 50, "GK"),
        (19, 25, "CB"), (18, 50, "CB"), (19, 75, "CB"),
        (31, 13, "LWB"), (28, 50, "CDM"), (33, 33, "CM"), (33, 67, "CM"), (31, 87, "RWB"),
        (45, 37, "ST"), (45, 63, "ST"),
    ],
    "4-4-2": [
        (7, 50, "GK"),
        (22, 15, "LB"), (20, 38, "CB"), (20, 62, "CB"), (22, 85, "RB"),
        (34, 15, "LM"), (32, 38, "CM"), (32, 62, "CM"), (34, 85, "RM"),
        (45, 37, "ST"), (45, 63, "ST"),
    ],
    "4-1-4-1": [
        (7, 50, "GK"),
        (22, 15, "LB"), (20, 38, "CB"), (20, 62, "CB"), (22, 85, "RB"),
        (28, 50, "CDM"),
        (38, 15, "LM"), (36, 38, "CM"), (36, 62, "CM"), (38, 85, "RM"),
        (46, 50, "ST"),
    ],
}

# Standard ESPN formationPlace (1..11) mapping for 4-back & 3-back
PLACE_ORDER = {"1": 0, "3": 1, "6": 2, "5": 3, "2": 4, "4": 5, "8": 6, "11": 7, "10": 8, "7": 9, "9": 10}


def _team_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _extract_espn_roster_stats(espn_id: str, leagues: List[str]) -> Dict[str, dict]:
    """
    Fetches full season per-player statistics from ESPN Roster endpoint:
    saves, goalsConceded, appearances, totalGoals, goalAssists, totalShots, shotsOnTarget,
    foulsCommitted, foulsSuffered, yellowCards, redCards, offsides.
    Keyed by normalized player display name AND jersey number for exact matching.
    """
    player_stats: Dict[str, dict] = {}
    for lg in leagues:
        try:
            ros_url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/teams/{espn_id}/roster"
            ros_data = json.loads(_http_get(ros_url, timeout=8).decode("utf-8"))
            athletes = ros_data.get("athletes", [])
            if not athletes:
                continue
            for a in athletes:
                dname = (a.get("displayName") or "").strip()
                jersey = str(a.get("jersey") or "").strip()
                cats = (a.get("statistics") or {}).get("splits", {}).get("categories", [])
                flat = {}
                for c in cats:
                    for st in c.get("stats", []):
                        nm = st.get("name")
                        if nm:
                            flat[nm] = float(st.get("value", 0.0) or 0.0)
                rec = {
                    "appearances": int(flat.get("appearances", 0)),
                    "sub_ins": int(flat.get("subIns", 0)),
                    "goals": int(flat.get("totalGoals", 0)),
                    "assists": int(flat.get("goalAssists", 0)),
                    "shots": int(flat.get("totalShots", 0)),
                    "sot": int(flat.get("shotsOnTarget", 0)),
                    "saves": int(flat.get("saves", 0)),
                    "goals_conceded": int(flat.get("goalsConceded", 0)),
                    "fouls_committed": int(flat.get("foulsCommitted", 0)),
                    "fouls_suffered": int(flat.get("foulsSuffered", 0)),
                    "yellow_cards": int(flat.get("yellowCards", 0)),
                    "red_cards": int(flat.get("redCards", 0)),
                    "offsides": int(flat.get("offsides", 0)),
                }
                # Merge / prefer league record with higher appearances (e.g. domestic league stats)
                prev = player_stats.get(dname.lower())
                if not prev or rec["appearances"] > prev["appearances"]:
                    if dname:
                        player_stats[dname.lower()] = rec
                    if jersey:
                        player_stats[f"#{jersey}"] = rec
            if player_stats:
                break
        except Exception:
            continue
    return player_stats


def _score_and_classify_player(player: dict, role: str, stats: dict) -> dict:
    """
    Computes a positional Form Rating (5.5 .. 9.5), Discipline/Card Risk, Corner/Flank Impact,
    and a plain-Vietnamese tactical evaluation for GK, Defenders, Midfielders, and Forwards!
    """
    apps = max(1, int(stats.get("appearances", 0)))
    has_real_stats = int(stats.get("appearances", 0)) > 0

    goals = int(stats.get("goals", 0))
    assists = int(stats.get("assists", 0))
    shots = int(stats.get("shots", 0))
    sot = int(stats.get("sot", 0))
    saves = int(stats.get("saves", 0))
    conceded = int(stats.get("goals_conceded", 0))
    fouls_c = int(stats.get("fouls_committed", 0))
    fouls_s = int(stats.get("fouls_suffered", 0))
    yc = int(stats.get("yellow_cards", 0))
    rc = int(stats.get("red_cards", 0))

    fouls_per_game = round(fouls_c / apps, 2) if has_real_stats else (1.15 if role in ("CB", "CDM", "LB", "RB") else 0.75)
    drawn_per_game = round(fouls_s / apps, 2) if has_real_stats else (1.35 if role in ("LW", "RW", "CAM", "ST") else 0.70)
    card_rate = round((yc + rc * 2.0) / apps, 2) if has_real_stats else (0.18 if role in ("CB", "CDM") else 0.10)

    if role == "GK":
        line_unit = "GK"
        line_vi = "Thủ môn"
        saves_pg = round(saves / apps, 2) if has_real_stats else 2.65
        ga_pg = round(conceded / apps, 2) if has_real_stats else 1.15
        save_pct = round((saves / max(1, saves + conceded)) * 100, 1) if has_real_stats else 70.5
        rating = 6.8 + (save_pct - 68.0) * 0.045 - max(0.0, ga_pg - 1.2) * 0.35
        rating = round(max(5.8, min(9.2, rating)), 2)
        key_stat = f"{apps} trận • {saves} cứu thua ({save_pct}%) • Thủng {ga_pg} bàn/trận" if has_real_stats else "Chốt chặn khung gỗ chính thức"
        style_note = (
            "Phản xạ xuất sắc, cứu thua ổn định" if rating >= 7.25
            else ("Phong độ khung gỗ tròn vai" if rating >= 6.65 else "Đang chịu áp lực lớn, dễ thủng lưới")
        )
        corner_factor = 0.05
    elif role in ("LB", "RB", "LWB", "RWB", "CB"):
        line_unit = "DEF"
        line_vi = "Hậu vệ"
        is_fullback = role in ("LB", "RB", "LWB", "RWB")
        ga_pg = round(conceded / apps, 2) if has_real_stats else 1.20
        g_a = goals + assists
        rating = 6.75 + min(0.9, g_a * 0.14) - max(0.0, ga_pg - 1.25) * 0.35 - max(0.0, card_rate - 0.25) * 0.6
        rating = round(max(5.8, min(9.1, rating)), 2)
        key_stat = (
            f"{apps} trận • {goals}G/{assists}A • Lỗi {fouls_per_game}/trận • {yc} thẻ vàng"
            if has_real_stats else ("Leo biên tạt bóng & bọc lót cánh" if is_fullback else "Không chiến & khóa trung lộ")
        )
        if card_rate >= 0.24 or fouls_per_game >= 1.35:
            style_note = "Tranh chấp rát, dễ phạm lỗi & nhận thẻ khi bị vây ép"
        elif is_fullback:
            style_note = "Dâng cao chồng biên mạnh (tạo nhiều phạt góc)"
        else:
            style_note = "Phán đoán bọc lót chắc chắn, giữ kỷ luật vị trí"
        corner_factor = 0.42 if is_fullback else 0.12
    elif role in ("CDM", "CM", "CAM", "AM", "LM", "RM"):
        line_unit = "MID"
        line_vi = "Tiền vệ"
        is_dm = role == "CDM"
        is_wide_or_am = role in ("CAM", "AM", "LM", "RM")
        g_a = goals + assists
        shots_pg = round(shots / apps, 2) if has_real_stats else (1.7 if is_wide_or_am else 0.9)
        rating = 6.80 + min(1.35, (g_a / apps) * 1.95) + min(0.45, shots_pg * 0.16) - max(0.0, card_rate - 0.28) * 0.4
        rating = round(max(5.9, min(9.3, rating)), 2)
        key_stat = (
            f"{apps} trận • {goals} bàn, {assists} kiến tạo • Sút {shots_pg}/trận • {yc} thẻ"
            if has_real_stats else ("Thu hồi bóng & đánh chặn tuyến giữa" if is_dm else "Nhạc trưởng kiến thiết & sút xa")
        )
        if is_dm and (fouls_per_game >= 1.25 or card_rate >= 0.22):
            style_note = "Máy quét tuyến giữa, thường phạm lỗi chiến thuật cắt phản công (nguy cơ thẻ)"
        elif g_a >= 4 or shots_pg >= 1.6:
            style_note = "Phong độ sáng tạo cao, tạo đột biến & dứt điểm tuyến hai tốt"
        else:
            style_note = "Điều tiết nhịp độ và giữ cự ly đội hình ổn định"
        corner_factor = 0.36 if is_wide_or_am else 0.18
    else:
        line_unit = "FWD"
        line_vi = "Tiền đạo"
        is_winger = role in ("LW", "RW")
        g_a = goals + assists
        shots_pg = round(shots / apps, 2) if has_real_stats else 2.35
        sot_pg = round(sot / apps, 2) if has_real_stats else 0.95
        rating = 6.80 + min(1.65, (goals / apps) * 1.85 + (assists / apps) * 1.15) + min(0.45, sot_pg * 0.25)
        rating = round(max(5.9, min(9.5, rating)), 2)
        key_stat = (
            f"{apps} trận • {goals} bàn, {assists} kiến tạo • Sút {shots_pg}/trận (trúng {sot_pg})"
            if has_real_stats else ("Đột phá biên, tạt/căng ngang tạo phạt góc" if is_winger else "Mũi nhọn săn bàn trong vòng cấm")
        )
        if (goals / apps) >= 0.40:
            style_note = "Hiệu suất săn bàn rực sáng, mối đe dọa trực diện khung thành"
        elif is_winger or drawn_per_game >= 1.3:
            style_note = "Khuấy đảo hành lang cánh, kéo hậu vệ phạm lỗi & cày phạt góc mạnh"
        else:
            style_note = "Làm tường, pressing tầm cao và tìm khoảng trống vòng cấm"
        corner_factor = 0.52 if is_winger else 0.28

    form_badge = "🔥 Rất cao" if rating >= 7.55 else ("✔ Ổn định" if rating >= 6.80 else "⚠ Dưới sức")

    return {
        "line_unit": line_unit,
        "line_vi": line_vi,
        "rating": rating,
        "form_badge": form_badge,
        "appearances": apps if has_real_stats else 0,
        "goals": goals,
        "assists": assists,
        "shots": shots,
        "sot": sot,
        "saves": saves,
        "goals_conceded": conceded,
        "yellow_cards": yc,
        "red_cards": rc,
        "fouls_per_game": fouls_per_game,
        "drawn_fouls_per_game": drawn_per_game,
        "card_risk": round(min(0.65, max(0.04, card_rate * 0.85 + fouls_per_game * 0.08)), 2),
        "corner_drive": round(corner_factor + min(0.28, (shots / apps) * 0.08 if has_real_stats else 0.12), 2),
        "key_stat_text": key_stat,
        "style_note": style_note,
    }


def fetch_team_lineup(team_name: str) -> dict:
    """
    Retrieves projected starting XI, formation, and FULL PER-PLAYER POSITIONAL FORM & STATS
    (Goalkeeper, Defenders, Midfielders, Forwards, Fouls/Cards discipline, Corner wing pressure).
    """
    SQUADS_DIR.mkdir(parents=True, exist_ok=True)
    info = get_team_info(team_name)
    canon = info["name"]
    cache_file = SQUADS_DIR / f"{_team_slug(canon)}_v2.json"

    if cache_file.exists():
        age_hours = (time.time() - cache_file.stat().st_mtime) / 3600.0
        if age_hours < 96:
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                if cached.get("unit_ratings"):
                    return cached
            except Exception:
                pass

    espn_id = info.get("espn_id")
    leagues_to_try = [info.get("default_league", "eng.1"), "eng.1", "uefa.champions"]
    seen_lg = []
    for lg in leagues_to_try:
        if lg and lg not in seen_lg:
            seen_lg.append(lg)

    formation = "4-2-3-1"
    starters_list = []
    bench_list = []
    source_note = "Projected Tactical XI"
    roster_stats_map: Dict[str, dict] = {}

    if espn_id:
        # Fetch rich per-player season stats (saves, goals, assists, shots, fouls, cards)
        roster_stats_map = _extract_espn_roster_stats(espn_id, seen_lg)

        # Step A: Try last completed match summary for exact real starting XI + formation
        for lg in seen_lg:
            try:
                sched_url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/teams/{espn_id}/schedule"
                sched = json.loads(_http_get(sched_url, timeout=8).decode("utf-8"))
                completed = [
                    ev for ev in sched.get("events", [])
                    if ev.get("competitions", [{}])[0].get("status", {}).get("type", {}).get("completed")
                ]
                if not completed:
                    continue
                completed.sort(key=lambda e: e.get("date", ""))
                last_ev = completed[-1]
                summ_url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/summary?event={last_ev['id']}"
                summ = json.loads(_http_get(summ_url, timeout=8).decode("utf-8"))
                for ros in summ.get("rosters", []):
                    if str(ros.get("team", {}).get("id")) == str(espn_id):
                        if ros.get("formation"):
                            formation = ros["formation"]
                        raw_roster = ros.get("roster", [])
                        raw_starters = [p for p in raw_roster if p.get("starter")]
                        raw_bench = [p for p in raw_roster if not p.get("starter")]
                        if len(raw_starters) == 11:
                            raw_starters.sort(key=lambda p: PLACE_ORDER.get(str(p.get("formationPlace", "")), 99))
                            for p in raw_starters:
                                ath = p.get("athlete", {})
                                starters_list.append({
                                    "name": ath.get("displayName") or ath.get("shortName") or "Player",
                                    "short_name": ath.get("lastName") or ath.get("shortName") or ath.get("displayName", "Player").split()[-1],
                                    "jersey": p.get("jersey") or "",
                                    "pos": p.get("position", {}).get("abbreviation") or "M",
                                    "place": str(p.get("formationPlace") or ""),
                                })
                            for p in raw_bench[:7]:
                                ath = p.get("athlete", {})
                                bench_list.append({
                                    "name": ath.get("displayName") or "Sub",
                                    "jersey": p.get("jersey") or "",
                                    "pos": p.get("position", {}).get("abbreviation") or "SUB",
                                })
                            source_note = f"Đội hình xuất phát thực tế ({last_ev.get('date', '')[:10]})"
                        break
                if len(starters_list) == 11:
                    break
            except Exception:
                continue

        # Step B: Fallback to ESPN roster endpoint if summary didn't have 11 starters
        if len(starters_list) < 11:
            for lg in seen_lg:
                try:
                    ros_url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/teams/{espn_id}/roster"
                    ros_data = json.loads(_http_get(ros_url, timeout=8).decode("utf-8"))
                    athletes = ros_data.get("athletes", [])
                    if len(athletes) >= 11:
                        # Pick highest-appearance starters per positional line!
                        def _app_cnt(a_obj: dict) -> float:
                            nm = (a_obj.get("displayName") or "").lower()
                            return float(roster_stats_map.get(nm, {}).get("appearances", 0))

                        athletes_sorted = sorted(athletes, key=_app_cnt, reverse=True)
                        gks = [a for a in athletes_sorted if a.get("position", {}).get("abbreviation") == "G"]
                        defs = [a for a in athletes_sorted if a.get("position", {}).get("abbreviation") == "D"]
                        mids = [a for a in athletes_sorted if a.get("position", {}).get("abbreviation") == "M"]
                        fwds = [a for a in athletes_sorted if a.get("position", {}).get("abbreviation") in ("F", "A")]
                        picked = (gks[:1] + defs[:4] + mids[:3] + fwds[:3])
                        if len(picked) < 11:
                            rem = [a for a in athletes_sorted if a not in picked]
                            picked.extend(rem[: 11 - len(picked)])
                        formation = "4-3-3"
                        starters_list = []
                        for a in picked[:11]:
                            dname = a.get("displayName", "Player")
                            starters_list.append({
                                "name": dname,
                                "short_name": a.get("lastName") or dname.split()[-1],
                                "jersey": a.get("jersey") or "",
                                "pos": a.get("position", {}).get("abbreviation") or "M",
                                "place": "",
                            })
                        source_note = "Đội hình tối ưu theo số trận đá chính mùa này"
                        break
                except Exception:
                    continue

    # Step C: Final safety fallback if offline / unmapped club
    if len(starters_list) < 11:
        formation = "4-2-3-1"
        roles = ["GK", "LB", "CB", "CB", "RB", "CDM", "CDM", "LW", "CAM", "RW", "ST"]
        nums = ["1", "3", "6", "5", "2", "4", "8", "11", "10", "7", "9"]
        starters_list = [
            {
                "name": f"{info['code']} {roles[i]} #{nums[i]}",
                "short_name": f"{roles[i]} #{nums[i]}",
                "jersey": nums[i],
                "pos": roles[i],
                "place": str(i + 1),
            }
            for i in range(11)
        ]
        source_note = "Sơ đồ chiến thuật tiêu chuẩn"

    coords_template = FORMATION_COORDS.get(formation, FORMATION_COORDS["4-2-3-1"])
    enriched_xi = []
    unit_buckets: Dict[str, List[float]] = {"GK": [], "DEF": [], "MID": [], "FWD": []}

    for idx, player in enumerate(starters_list[:11]):
        cx, cy, role = coords_template[idx]
        p_name_key = (player.get("name") or "").strip().lower()
        p_num_key = f"#{player.get('jersey', '')}"
        st = roster_stats_map.get(p_name_key) or roster_stats_map.get(p_num_key) or {}
        profile = _score_and_classify_player(player, role, st)
        unit_buckets[profile["line_unit"]].append(profile["rating"])

        enriched_xi.append({
            **player,
            "tactical_role": role,
            "x": cx,
            "y": cy,
            **profile,
        })

    def _avg(lst: List[float], default: float = 6.85) -> float:
        return round(sum(lst) / len(lst), 2) if lst else default

    unit_ratings = {
        "gk": _avg(unit_buckets["GK"]),
        "defense": _avg(unit_buckets["DEF"]),
        "midfield": _avg(unit_buckets["MID"]),
        "attack": _avg(unit_buckets["FWD"]),
        "overall": round(sum(p["rating"] for p in enriched_xi) / len(enriched_xi), 2),
        "xi_fouls_index": round(sum(p["fouls_per_game"] for p in enriched_xi), 2),
        "xi_drawn_fouls_index": round(sum(p["drawn_fouls_per_game"] for p in enriched_xi), 2),
        "xi_card_risk_sum": round(sum(p["card_risk"] for p in enriched_xi), 2),
        "xi_corner_drive_sum": round(sum(p["corner_drive"] for p in enriched_xi), 2),
    }

    result = {
        "team": canon,
        "team_info": info,
        "formation": formation,
        "source": source_note,
        "unit_ratings": unit_ratings,
        "starters": enriched_xi,
        "bench": bench_list,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    try:
        tmp = cache_file.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        os.replace(str(tmp), str(cache_file))
    except Exception:
        pass

    return result
