"""
Zero-Dependency Multi-Threaded REST API + Static SPA Server for FootyQuant Pro.
Runs cleanly on Python 3.10..3.14+ standard library + NumPy, making Desktop (Electron)
and Web/Mobile API hosting instant, lightweight, and rock-solid.

Endpoints:
  GET  /api/status            -> Aggregated JSON repository info, model metrics & backtest accuracy
  POST /api/sync              -> Re-downloads & updates each individual league-season JSON file
  GET  /api/files             -> Lists individual JSON files in `data/seasons/` + metadata
  GET  /api/teams             -> All clubs across EPL & UCL with Elo, Attack/Defense ratings & logos
  GET  /api/matches           -> Daily / round fixtures with instant Ensemble Predictions
                                 Query params: ?date=YYYY-MM-DD&league=ALL|EPL|UCL&mode=day|upcoming|recent
  GET  /api/predict           -> Detailed deep-dive prediction + lineups for ?home=...&away=...&league=EPL|UCL
  GET  /api/simulate          -> Generates a 90-minute live match play-by-play simulation with real players
  GET  /api/standings         -> Current 2026-2027 standings & Elo Power Rankings for EPL & UCL
"""
from __future__ import annotations
import json
import mimetypes
import os
import sys
import traceback
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from .collector import fetch_team_lineup, get_runtime_base_dir, load_aggregated_dataset, sync_all_season_files
from .engine import FootballProbabilityEngine
from .teams import get_team_info, normalize_team

_BUNDLE_DIR = Path(__file__).resolve().parent.parent
_RUNTIME_WEB = get_runtime_base_dir() / "web"
WEB_DIR = _RUNTIME_WEB if (_RUNTIME_WEB / "index.html").exists() else (_BUNDLE_DIR / "web")

# Global State
STATE = {
    "dataset": None,
    "engine": None,
    "backtest": None,
    "last_loaded": None,
}


def reload_engine(force_sync: bool = False) -> dict:
    if force_sync:
        sync_all_season_files(force=True)
    ds = load_aggregated_dataset()
    today_str = datetime.now().strftime("%Y-%m-%d")
    eng = FootballProbabilityEngine(ds["finished_matches"], reference_date=today_str)
    bt = eng.backtest_summary(sample_size=260)
    STATE["dataset"] = ds
    STATE["engine"] = eng
    STATE["backtest"] = bt
    STATE["last_loaded"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return ds


def _utc_to_vn_date_time(dt_utc_str: str) -> tuple[str, str]:
    """Converts ISO UTC string to Vietnam local time (UTC+7) date and HH:MM."""
    if not dt_utc_str:
        return ("", "")
    s = dt_utc_str.strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        vn_dt = dt.astimezone(timezone(timedelta(hours=7)))
        return vn_dt.strftime("%Y-%m-%d"), vn_dt.strftime("%H:%M")
    except Exception:
        return (dt_utc_str[:10], dt_utc_str[11:16] if len(dt_utc_str) >= 16 else "00:00")


def _compute_standings(league_id: str, season: str = "2026-2027") -> List[dict]:
    ds = STATE["dataset"]
    eng: FootballProbabilityEngine = STATE["engine"]
    table: Dict[str, dict] = {}

    for m in ds["all_matches"]:
        if m.get("league_id") != league_id or m.get("season") != season:
            continue
        for t in (m["home_team"], m["away_team"]):
            if t not in table:
                table[t] = {
                    "team": t,
                    "info": get_team_info(t),
                    "played": 0, "won": 0, "drawn": 0, "lost": 0,
                    "gf": 0, "ga": 0, "gd": 0, "points": 0,
                    "elo": round(eng.elo.get(t, 1500.0), 1),
                    "attack_idx": round(eng.attack.get(t, 1.0), 2),
                    "defense_idx": round(eng.defense.get(t, 1.0), 2),
                    "form": eng.get_team_form_metrics(t, last_n=5)["form_list"],
                }
        if m.get("status") != "FINISHED" or m.get("home_goals") is None:
            continue
        h, a = m["home_team"], m["away_team"]
        hg, ag = m["home_goals"], m["away_goals"]
        table[h]["played"] += 1
        table[a]["played"] += 1
        table[h]["gf"] += hg
        table[h]["ga"] += ag
        table[a]["gf"] += ag
        table[a]["ga"] += hg
        if hg > ag:
            table[h]["won"] += 1
            table[h]["points"] += 3
            table[a]["lost"] += 1
        elif hg < ag:
            table[a]["won"] += 1
            table[a]["points"] += 3
            table[h]["lost"] += 1
        else:
            table[h]["drawn"] += 1
            table[a]["drawn"] += 1
            table[h]["points"] += 1
            table[a]["points"] += 1

    rows = list(table.values())
    for r in rows:
        r["gd"] = r["gf"] - r["ga"]
    rows.sort(key=lambda r: (r["points"], r["gd"], r["gf"], r["elo"]), reverse=True)
    for idx, r in enumerate(rows):
        r["rank"] = idx + 1
    return rows


def _build_fixture_card(m: dict, eng: FootballProbabilityEngine) -> dict:
    vn_date, vn_time = _utc_to_vn_date_time(m.get("datetime_utc", ""))
    pred = eng.predict_match(
        m["home_team"],
        m["away_team"],
        league_id=m["league_id"],
        market_odds=m.get("market_odds"),
        n_sims=4000,
    )
    return {
        "match_id": m["match_id"],
        "league_id": m["league_id"],
        "league_name": m["league_name"],
        "season": m["season"],
        "round": m["round"],
        "datetime_utc": m["datetime_utc"],
        "date_utc": m["date"],
        "vn_date": vn_date,
        "vn_time": vn_time,
        "venue": m["venue"],
        "status": m["status"],
        "home_team": m["home_team"],
        "away_team": m["away_team"],
        "home_info": pred["home_info"],
        "away_info": pred["away_info"],
        "actual_score": (
            {"home": m["home_goals"], "away": m["away_goals"]}
            if m["status"] == "FINISHED"
            else None
        ),
        "expected_goals": pred["expected_goals"],
        "probs": pred["ensemble_probs"],
        "fair_odds": pred["fair_odds"],
        "recommendation": pred["recommendation"],
        "narrative_headline": pred["narrative"]["headline"],
        "easy_picks": pred["narrative"]["easy_picks"][:3],
        "markets": pred["markets"],
        "top_scores": pred["top_exact_scores"][:4],
    }


def _query_matches(date_str: str, league: str = "ALL", mode: str = "smart") -> dict:
    """
    Returns matches for a requested date (in Vietnam UTC+7 or UTC date).
    If `mode == 'smart'` and there are 0 matches strictly on `date_str` (e.g., Friday pause before Saturday matchday),
    it automatically surfaces the exact day count (0) AND provides the nearest upcoming matchday slate for BOTH EPL and UCL
    so the user immediately has today/next-matchday predictions ready!
    """
    ds = STATE["dataset"]
    eng: FootballProbabilityEngine = STATE["engine"]

    pool = ds["all_matches"]
    if league in ("EPL", "UCL"):
        pool = [m for m in pool if m["league_id"] == league]

    # Annotate with VN local date
    annotated = []
    for m in pool:
        vn_d, vn_t = _utc_to_vn_date_time(m.get("datetime_utc", ""))
        annotated.append((vn_d, vn_t, m))

    exact_day = [m for vn_d, _, m in annotated if vn_d == date_str or m.get("date") == date_str]

    if mode == "exact":
        selected = exact_day
        banner = f"Lịch thi đấu trong ngày {date_str}"
    elif mode == "upcoming":
        selected = [m for vn_d, _, m in annotated if vn_d >= date_str and m["status"] != "FINISHED"][:18]
        banner = f"Các trận đấu sắp diễn ra từ {date_str}"
    elif mode == "recent":
        fin = [m for vn_d, _, m in annotated if m["status"] == "FINISHED"]
        selected = list(reversed(fin[-16:]))
        banner = "Kết quả gần đây & kiểm chứng độ chính xác mô hình"
    else:
        # smart daily mode
        if exact_day:
            selected = exact_day
            banner = f"Trận đấu trong ngày ({date_str})"
        else:
            # Find next upcoming match window for EPL and UCL separately so both leagues shine
            selected = []
            leagues_check = [league] if league in ("EPL", "UCL") else ["EPL", "UCL"]
            next_dates = []
            for lg in leagues_check:
                lg_up = [
                    (vn_d, m) for vn_d, _, m in annotated
                    if m["league_id"] == lg and vn_d >= date_str and m["status"] != "FINISHED"
                ]
                if lg_up:
                    first_d = lg_up[0][0]
                    # Include entire matchweek window (within 3 days of first upcoming match)
                    dt0 = datetime.strptime(first_d, "%Y-%m-%d")
                    cutoff = (dt0 + timedelta(days=2)).strftime("%Y-%m-%d")
                    batch = [m for vd, m in lg_up if vd <= cutoff][:10]
                    selected.extend(batch)
                    next_dates.append(f"{lg}: {first_d}")
            banner = (
                f"Ngày {date_str} không có trận chính thức — Tự động nạp vòng đấu kế tiếp gần nhất ({' | '.join(next_dates)})"
                if next_dates else f"Lịch thi đấu quanh ngày {date_str}"
            )

    # Also collect available active match dates around this month for the quick date-picker bar
    date_counts = defaultdict(lambda: {"EPL": 0, "UCL": 0, "total": 0})
    for vn_d, _, m in annotated:
        if vn_d:
            date_counts[vn_d][m["league_id"]] += 1
            date_counts[vn_d]["total"] += 1

    nearby_dates = sorted(
        [{"date": d, **cnt} for d, cnt in date_counts.items() if d >= "2026-11-25" and d <= "2027-02-28"],
        key=lambda x: x["date"],
    )

    cards = [_build_fixture_card(m, eng) for m in selected]
    return {
        "requested_date": date_str,
        "exact_day_count": len(exact_day),
        "returned_count": len(cards),
        "banner": banner,
        "nearby_match_dates": nearby_dates[:24],
        "matches": cards,
    }


class FootyQuantRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        # Quiet clean logging
        sys.stdout.write(f"[API] {self.address_string()} - {fmt % args}\n")

    def _send_json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/sync":
            try:
                ds = reload_engine(force_sync=True)
                self._send_json({
                    "ok": True,
                    "message": "Đã cập nhật tất cả file JSON theo từng giải/năm và huấn luyện lại mô hình xác suất!",
                    "total_files": ds["total_files"],
                    "total_matches": ds["total_matches"],
                    "finished_count": ds["finished_count"],
                    "scheduled_count": ds["scheduled_count"],
                    "files": ds["files"],
                })
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=500)
            return
        self._send_json({"error": "Not found"}, status=404)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if path == "/api/status":
                ds = STATE["dataset"]
                eng: FootballProbabilityEngine = STATE["engine"]
                self._send_json({
                    "app": "FootyQuant Pro v3.0 — Hội Đồng 8 Thuật Toán Xác Suất & Mô Phỏng Chiến Thuật",
                    "version": "3.0.0",
                    "algorithms_count": 8,
                    "last_loaded": STATE["last_loaded"],
                    "server_date_vn": datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d"),
                    "repository": {
                        "architecture": "Mỗi giải - mỗi mùa giải lưu 1 file JSON độc lập, tự động hợp nhất khi phân tích",
                        "total_json_files": ds["total_files"],
                        "total_matches": ds["total_matches"],
                        "finished_matches": ds["finished_count"],
                        "scheduled_matches": ds["scheduled_count"],
                        "clubs_tracked": len(ds["teams"]),
                        "files": ds["files"],
                    },
                    "model_parameters": {
                        "dixon_coles_rho": eng.rho,
                        "league_baselines": {
                            "EPL": {"home_xg": round(eng.league_base_home["EPL"], 3), "away_xg": round(eng.league_base_away["EPL"], 3)},
                            "UCL": {"home_xg": round(eng.league_base_home["UCL"], 3), "away_xg": round(eng.league_base_away["UCL"], 3)},
                        },
                        "monte_carlo_iterations": 10000,
                    },
                    "backtest": STATE["backtest"],
                })
                return

            if path == "/api/files":
                ds = STATE["dataset"]
                file_name = qs.get("name", [None])[0]
                if file_name:
                    target = (BASE_DIR / "data" / "seasons" / Path(file_name).name)
                    if target.exists():
                        with open(target, "r", encoding="utf-8") as f:
                            doc = json.load(f)
                        # Return meta + sample 25 latest matches so payload stays snappy
                        self._send_json({
                            "meta": doc.get("meta"),
                            "teams": doc.get("teams"),
                            "sample_matches": doc.get("matches", [])[-25:],
                        })
                        return
                self._send_json({"files": ds["files"], "total_files": ds["total_files"]})
                return

            if path == "/api/teams":
                ds = STATE["dataset"]
                eng: FootballProbabilityEngine = STATE["engine"]
                teams_out = []
                for t in ds["teams"]:
                    info = get_team_info(t)
                    teams_out.append({
                        **info,
                        "elo": round(eng.elo.get(t, 1500.0), 1),
                        "attack": round(eng.attack.get(t, 1.0), 3),
                        "defense": round(eng.defense.get(t, 1.0), 3),
                        "matches_logged": len(eng.team_history.get(t, [])),
                    })
                teams_out.sort(key=lambda x: x["elo"], reverse=True)
                self._send_json({"count": len(teams_out), "teams": teams_out})
                return

            if path == "/api/matches":
                today_vn = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")
                date_q = qs.get("date", [today_vn])[0]
                league_q = qs.get("league", ["ALL"])[0].upper()
                mode_q = qs.get("mode", ["smart"])[0].lower()
                self._send_json(_query_matches(date_q, league=league_q, mode=mode_q))
                return

            if path == "/api/predict":
                home = qs.get("home", ["Man City"])[0]
                away = qs.get("away", ["Chelsea"])[0]
                league = qs.get("league", ["EPL"])[0].upper()
                eng: FootballProbabilityEngine = STATE["engine"]

                # Look up market odds if fixture exists in dataset
                mkt_odds = None
                canon_h, canon_a = normalize_team(home), normalize_team(away)
                for m in reversed(STATE["dataset"]["all_matches"]):
                    if m["home_team"] == canon_h and m["away_team"] == canon_a:
                        if m.get("market_odds") and m["market_odds"].get("home"):
                            mkt_odds = m["market_odds"]
                            break

                home_lineup = fetch_team_lineup(canon_h)
                away_lineup = fetch_team_lineup(canon_a)
                ref_q = qs.get("referee", [None])[0]
                pred = eng.predict_match(
                    canon_h, canon_a, league_id=league, market_odds=mkt_odds, n_sims=10000,
                    home_lineup=home_lineup, away_lineup=away_lineup, referee_name=ref_q,
                )
                pred["lineups"] = {
                    "home": home_lineup,
                    "away": away_lineup,
                }
                self._send_json(pred)
                return

            if path == "/api/simulate":
                home = normalize_team(qs.get("home", ["Man City"])[0])
                away = normalize_team(qs.get("away", ["Chelsea"])[0])
                league = qs.get("league", ["EPL"])[0].upper()
                seed_str = qs.get("seed", [None])[0]
                seed_val = int(seed_str) if seed_str and seed_str.isdigit() else None
                eng: FootballProbabilityEngine = STATE["engine"]
                home_lu = fetch_team_lineup(home)
                away_lu = fetch_team_lineup(away)
                sim = eng.simulate_single_live_match(home, away, home_lu, away_lu, league_id=league, seed=seed_val)
                self._send_json(sim)
                return

            if path == "/api/standings":
                league = qs.get("league", ["EPL"])[0].upper()
                season = qs.get("season", ["2026-2027"])[0]
                rows = _compute_standings(league, season=season)
                self._send_json({"league": league, "season": season, "standings": rows})
                return

            # Static Frontend SPA Serving
            rel = path.lstrip("/")
            if not rel:
                rel = "index.html"
            file_path = (WEB_DIR / rel).resolve()
            if not str(file_path).startswith(str(WEB_DIR.resolve())) or not file_path.is_file():
                file_path = WEB_DIR / "index.html"

            if file_path.is_file():
                ctype, _ = mimetypes.guess_type(str(file_path))
                mime = ctype or "application/octet-stream"
                if mime.startswith("text/") or mime in ("application/javascript", "application/json"):
                    mime = f"{mime}; charset=utf-8"
                data = file_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(data)
                return

            self._send_json({"error": "Not found"}, status=404)

        except Exception as exc:
            traceback.print_exc()
            self._send_json({"error": str(exc)}, status=500)


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    print(f"[INIT] Aggregating JSON files from data/seasons/*.json and fitting probability models...")
    ds = reload_engine(force_sync=False)
    print(
        f"[READY] Loaded {ds['total_files']} JSON season files ({ds['total_matches']} matches: "
        f"{ds['finished_count']} finished, {ds['scheduled_count']} scheduled)."
    )
    server = ThreadingHTTPServer((host, port), FootyQuantRequestHandler)
    print(f"[SERVER] FootyQuant Pro running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[STOP] Shutting down server.")
        server.server_close()


if __name__ == "__main__":
    port_arg = int(os.environ.get("FOOTY_PORT", "8765"))
    host_arg = os.environ.get("FOOTY_HOST", "127.0.0.1")
    run_server(host=host_arg, port=port_arg)
