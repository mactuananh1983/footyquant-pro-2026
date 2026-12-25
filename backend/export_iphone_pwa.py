"""
Exports the Standalone iPhone / iPad PWA Data Bundle (`web/data/app_bundle.json` + Apple Touch Icons)
so FootyQuant Pro 2026 runs 100% standalone on GitHub Pages (4G/5G/Wi-Fi on iPhone without needing a PC server),
while staying 100% synchronized with the 6 League-Season JSON files, 12 World-Class Algorithms,
22-Player 4-Line Analysis, Corners/Cards/Referee models, and Reputable Press Intelligence.
"""
from __future__ import annotations

import json
import shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

from backend.collector import (
    BASE_DIR,
    FORMATION_COORDS,
    SQUADS_DIR,
    _score_and_classify_player,
    _team_slug,
    fetch_team_lineup,
    load_aggregated_dataset,
    sync_all_season_files,
)
from backend.engine import FootballProbabilityEngine
from backend.press_intel import fetch_and_translate_full_article, load_cached_press, sync_press_intelligence
from backend.teams import get_team_info


WEB_DIR = BASE_DIR / "web"
WEB_DATA_DIR = WEB_DIR / "data"


def _utc_to_vn(dt_utc_str: str) -> tuple[str, str]:
    if not dt_utc_str:
        return ("", "")
    s = dt_utc_str.strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        vn = dt.astimezone(timezone(timedelta(hours=7)))
        return vn.strftime("%Y-%m-%d"), vn.strftime("%H:%M")
    except Exception:
        return (dt_utc_str[:10], dt_utc_str[11:16] if len(dt_utc_str) >= 16 else "00:00")


def _build_radar(att_val: float, dfn_val: float, elo_val: float, fm: dict) -> dict:
    atk_score = min(98, max(38, round(50 + (att_val - 1.0) * 42)))
    def_score = min(98, max(38, round(55 + (1.0 - dfn_val) * 45)))
    elo_score = min(98, max(40, round(50 + (elo_val - 1500.0) / 7.5)))
    form_score = min(98, max(30, round(32 + (fm["ppg"] / 3.0) * 64)))
    stamina_press = min(96, max(42, round(0.5 * atk_score + 0.5 * form_score)))
    return {
        "attack": atk_score,
        "defense": def_score,
        "elo_power": elo_score,
        "recent_form": form_score,
        "pressing": stamina_press,
    }


def _instant_fallback_lineup(team_name: str) -> dict:
    info = get_team_info(team_name)
    formation = "4-2-3-1"
    coords = FORMATION_COORDS["4-2-3-1"]
    nums = ["1", "3", "6", "5", "2", "4", "8", "11", "10", "7", "9"]
    starters = []
    for idx, (x, y, role) in enumerate(coords):
        raw_p = {
            "name": f"{info['code']} {role} #{nums[idx]}",
            "short_name": f"{role} #{nums[idx]}",
            "jersey": nums[idx],
            "pos": role,
        }
        eval_p = _score_and_classify_player(raw_p, role, {})
        starters.append({
            **raw_p,
            "x": x,
            "y": y,
            "tactical_role": role,
            **eval_p,
        })
    return {
        "team": team_name,
        "team_info": info,
        "formation": formation,
        "source": "Sơ đồ chiến thuật tiêu chuẩn",
        "unit_ratings": {"gk": 7.0, "defense": 7.0, "midfield": 7.0, "attack": 7.0, "overall": 7.0},
        "starters": starters,
        "bench": [],
    }


def _load_or_fetch_lineup(team_name: str, allow_network: bool = False) -> dict:
    cache_file = SQUADS_DIR / f"{_team_slug(team_name)}_v2.json"
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    if allow_network:
        try:
            return fetch_team_lineup(team_name)
        except Exception:
            pass
    return _instant_fallback_lineup(team_name)


def _build_standings(all_matches: List[dict], engine: FootballProbabilityEngine, lg: str) -> List[dict]:
    table: Dict[str, dict] = {}
    for m in all_matches:
        if m.get("league_id") != lg or m.get("season") != "2026-2027":
            continue
        for t in (m["home_team"], m["away_team"]):
            if t not in table:
                info = get_team_info(t)
                table[t] = {
                    "team": t,
                    "code": info.get("code", t[:3].upper()),
                    "color": info.get("color", "#10B981"),
                    "logo": info.get("logo", ""),
                    "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0,
                }
        if m.get("status") != "FINISHED" or m.get("home_goals") is None:
            continue
        h, a = m["home_team"], m["away_team"]
        hg, ag = int(m["home_goals"]), int(m["away_goals"])
        table[h]["p"] += 1
        table[a]["p"] += 1
        table[h]["gf"] += hg
        table[h]["ga"] += ag
        table[a]["gf"] += ag
        table[a]["ga"] += hg
        if hg > ag:
            table[h]["w"] += 1
            table[h]["pts"] += 3
            table[a]["l"] += 1
        elif hg < ag:
            table[a]["w"] += 1
            table[a]["pts"] += 3
            table[h]["l"] += 1
        else:
            table[h]["d"] += 1
            table[a]["d"] += 1
            table[h]["pts"] += 1
            table[a]["pts"] += 1

    rows = list(table.values())
    rows.sort(
        key=lambda r: (r["pts"], r["gf"] - r["ga"], r["gf"], engine.elo.get(r["team"], 1500.0)),
        reverse=True,
    )
    for idx, r in enumerate(rows):
        t = r["team"]
        r["rank"] = idx + 1
        r["gd"] = r["gf"] - r["ga"]
        r["elo"] = round(engine.elo.get(t, 1500.0), 1)
        r["attack"] = round(engine.attack.get(t, 1.0), 2)
        r["defense"] = round(engine.defense.get(t, 1.0), 2)
    return rows


def generate_apple_icons() -> None:
    """Generates crisp PNG icons (180x180 Apple Touch Icon, 192x192, 512x512) if PySide6 is available."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter

        _app = QGuiApplication.instance() or QGuiApplication([])
        WEB_DIR.mkdir(parents=True, exist_ok=True)
        for sz, fname in ((180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png")):
            img = QImage(sz, sz, QImage.Format.Format_ARGB32)
            img.fill(QColor("#0B1120"))
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)

            pad = int(sz * 0.04)
            grad = QLinearGradient(0, 0, sz, sz)
            grad.setColorAt(0.0, QColor("#059669"))
            grad.setColorAt(0.55, QColor("#0284C7"))
            grad.setColorAt(1.0, QColor("#1D4ED8"))

            p.setBrush(grad)
            p.setPen(QColor("#FACC15"))
            p.drawRoundedRect(pad, pad, sz - 2 * pad, sz - 2 * pad, int(sz * 0.22), int(sz * 0.22))

            in_pad = int(sz * 0.14)
            p.setBrush(QColor("#0B1120"))
            p.drawEllipse(in_pad, in_pad, sz - 2 * in_pad, sz - 2 * in_pad)

            p.setFont(QFont("Segoe UI", int(sz * 0.22), QFont.Weight.Black))
            p.setPen(QColor("#10B981"))
            p.drawText(img.rect().adjusted(0, -int(sz * 0.07), 0, -int(sz * 0.07)), Qt.AlignmentFlag.AlignCenter, "xG")

            p.setFont(QFont("Segoe UI", int(sz * 0.085), QFont.Weight.Bold))
            p.setPen(QColor("#FACC15"))
            p.drawText(img.rect().adjusted(0, int(sz * 0.36), 0, 0), Qt.AlignmentFlag.AlignCenter, "EPL•C1")
            p.end()
            img.save(str(WEB_DIR / fname))
    except Exception:
        pass


def export_iphone_bundle(sync_online: bool = False) -> Path:
    """
    Exports `web/data/app_bundle.json` and copies `data/seasons/*.json` to `web/data/seasons/`
    for GitHub Pages iPhone / iPad standalone deployment.
    """
    if sync_online:
        sync_all_season_files(force=True, current_only=True)
        sync_press_intelligence(force=True)

    dataset = load_aggregated_dataset()
    now_vn = datetime.now(timezone(timedelta(hours=7)))
    today_vn = now_vn.strftime("%Y-%m-%d")
    engine = FootballProbabilityEngine(dataset["finished_matches"], reference_date=today_vn)
    backtest = engine.backtest_summary(sample_size=260)
    press_db = load_cached_press()

    # Pre-translate full article paragraphs for top 18 club-matched articles so iPhone opens full VI articles in 0ms!
    top_press_arts = press_db.get("articles", [])[:45]

    def _enrich_full_vi(idx_art: tuple[int, dict]) -> dict:
        idx, a = idx_art
        if idx < 18 and a.get("url"):
            try:
                full_doc = fetch_and_translate_full_article(a)
                return {
                    **a,
                    "paragraphs_vi": full_doc.get("paragraphs_vi", [])[:16],
                    "paragraphs_orig": full_doc.get("paragraphs_orig", [])[:16],
                    "takeaways_vi": full_doc.get("takeaways_vi", []),
                }
            except Exception:
                return a
        return a

    with ThreadPoolExecutor(max_workers=6) as p_exec:
        top_press_arts = list(p_exec.map(_enrich_full_vi, enumerate(top_press_arts)))
    full_by_url = {a.get("url"): a for a in top_press_arts if a.get("url")}

    WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)
    seasons_out = WEB_DATA_DIR / "seasons"
    seasons_out.mkdir(parents=True, exist_ok=True)
    for fmeta in dataset.get("files", []):
        src = BASE_DIR / "data" / "seasons" / fmeta["file"]
        if src.exists():
            shutil.copy2(src, seasons_out / fmeta["file"])

    all_matches = dataset["all_matches"]
    finished = [m for m in all_matches if m.get("status") == "FINISHED"]
    scheduled = [m for m in all_matches if m.get("status") != "FINISHED"]
    priority_matches = finished[-32:] + scheduled[:36]
    priority_teams = {m["home_team"] for m in priority_matches} | {m["away_team"] for m in priority_matches}

    all_teams = sorted(dataset["teams"])
    lineups_map: Dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = {t: pool.submit(_load_or_fetch_lineup, t, t in priority_teams) for t in all_teams}
        for t, fut in futs.items():
            lineups_map[t] = fut.result()

    hist_cache: Dict[str, FootballProbabilityEngine] = {}

    def _eng_for(vd: str, is_fin: bool) -> FootballProbabilityEngine:
        if not is_fin or not vd or vd >= today_vn:
            return engine
        if vd not in hist_cache:
            prior = [
                x for x in dataset["finished_matches"]
                if (_utc_to_vn(x.get("datetime_utc", ""))[0] or x.get("date", "")) < vd
            ]
            hist_cache[vd] = FootballProbabilityEngine(prior, reference_date=vd) if len(prior) >= 40 else engine
        return hist_cache[vd]

    precomputed_preds: Dict[str, dict] = {}
    for m in priority_matches:
        vd, _ = _utc_to_vn(m.get("datetime_utc", ""))
        key = f"{m['league_id']}|{vd}|{m['home_team']}|{m['away_team']}"
        eng_m = _eng_for(vd, m.get("status") == "FINISHED")
        h_lu = lineups_map.get(m["home_team"])
        a_lu = lineups_map.get(m["away_team"])
        pred = eng_m.predict_match(
            m["home_team"],
            m["away_team"],
            league_id=m["league_id"],
            market_odds=m.get("market_odds"),
            n_sims=3500,
            home_lineup=h_lu,
            away_lineup=a_lu,
            referee_name=m.get("referee") or None,
        )
        # Attach pre-translated full paragraphs to match press digest articles when available
        pd_arts = (pred.get("press_digest") or {}).get("articles") or []
        for idx_pa, pa in enumerate(pd_arts):
            rich = full_by_url.get(pa.get("url"))
            if rich and rich.get("paragraphs_vi"):
                pd_arts[idx_pa] = {**pa, "paragraphs_vi": rich["paragraphs_vi"], "takeaways_vi": rich.get("takeaways_vi", [])}
        precomputed_preds[key] = pred

    clubs_export: Dict[str, dict] = {}
    for t in all_teams:
        info = get_team_info(t)
        form = engine.get_team_form_metrics(t)
        att_v = engine.attack.get(t, 1.0)
        dfn_v = engine.defense.get(t, 1.0)
        elo_v = engine.elo.get(t, 1500.0)
        radar = _build_radar(att_v, dfn_v, elo_v, form)
        mp = engine.team_setpiece_discipline.get(t, {})
        clubs_export[t] = {
            "name": t,
            "info": info,
            "elo": round(elo_v, 1),
            "attack": round(att_v, 3),
            "defense": round(dfn_v, 3),
            "pi_home": round(engine.pi_home.get(t, 0.0), 3),
            "pi_away": round(engine.pi_away.get(t, 0.0), 3),
            "glicko_mu": round(engine.glicko_mu.get(t, 1500.0), 1),
            "glicko_rd": round(engine.glicko_rd.get(t, 120.0), 1),
            "form": form,
            "radar": radar,
            "micro": mp,
            "lineup": lineups_map.get(t, {}),
        }

    matches_export: List[dict] = []
    date_counts: Dict[str, dict] = defaultdict(lambda: {"EPL": 0, "UCL": 0, "finished": 0, "total": 0})
    for m in all_matches:
        vd, vt = _utc_to_vn(m.get("datetime_utc", ""))
        if vd:
            date_counts[vd][m["league_id"]] += 1
            date_counts[vd]["total"] += 1
            if m.get("status") == "FINISHED":
                date_counts[vd]["finished"] += 1
        mo_m = m.get("market_odds") or {}
        matches_export.append({
            "id": m.get("match_id", ""),
            "lg": m["league_id"],
            "s": m.get("season", ""),
            "d": vd or m.get("date", ""),
            "t": vt or "00:00",
            "h": m["home_team"],
            "a": m["away_team"],
            "st": m.get("status", "SCHEDULED"),
            "hg": m.get("home_goals"),
            "ag": m.get("away_goals"),
            "ref": m.get("referee") or "",
            "mo": {"h": mo_m.get("home"), "d": mo_m.get("draw"), "a": mo_m.get("away")} if mo_m.get("home") else None,
        })

    bundle: Dict[str, Any] = {
        "meta": {
            "app": "FootyQuant Pro 2026 — iPhone & iPad Edition",
            "updated_at_vn": now_vn.strftime("%d/%m/%Y %H:%M:%S"),
            "today_vn": today_vn,
            "total_files": dataset["total_files"],
            "total_matches": dataset["total_matches"],
            "finished_count": dataset["finished_count"],
            "scheduled_count": dataset["scheduled_count"],
            "total_teams": len(all_teams),
            "files": dataset["files"],
            "backtest": backtest,
        },
        "standings": {
            "EPL": _build_standings(all_matches, engine, "EPL"),
            "UCL": _build_standings(all_matches, engine, "UCL"),
        },
        "referees": engine.referee_profiles,
        "press": {
            "updated_at_local": press_db.get("updated_at_local", now_vn.strftime("%d/%m/%Y %H:%M")),
            "sources_succeeded": press_db.get("sources_succeeded", []),
            "articles": top_press_arts,
        },
        "clubs": clubs_export,
        "dates": dict(sorted(date_counts.items())),
        "matches": matches_export,
        "precomputed": precomputed_preds,
    }

    generate_apple_icons()
    out_path = WEB_DATA_DIR / "app_bundle.json"
    tmp_path = WEB_DATA_DIR / "app_bundle.json.tmp"
    tmp_path.write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp_path.replace(out_path)
    print(
        f"[IPHONE BUNDLE OK] {out_path} ({out_path.stat().st_size / 1024:.1f} KB) | "
        f"Matches={len(matches_export)} | Precomputed={len(precomputed_preds)} | Clubs={len(clubs_export)}"
    )
    return out_path


if __name__ == "__main__":
    import sys
    do_sync = "--sync" in sys.argv
    export_iphone_bundle(sync_online=do_sync)
