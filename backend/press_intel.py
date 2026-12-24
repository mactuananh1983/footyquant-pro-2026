"""
Reputable Football Press & Expert Media Intelligence Aggregator (FootyQuant Pro).

Fetches, caches (`data/press_cache.json`), and analyzes live football articles & match previews
from 6 trusted international & Vietnamese sports outlets:
  1. BBC Sport — Premier League & Champions League
  2. Sky Sports Football
  3. The Guardian Football
  4. ESPN FC (Premier League & Champions League JSON API)
  5. VnExpress Thể Thao (Bóng đá Anh & C1 tiếng Việt)

Features:
- Auto-refreshes when opened AND every 30 minutes via background timer!
- Matches articles to any `(home_team, away_team)` club aliases (e.g., Spurs/Tottenham, Gunners/Arsenal,
  Villa/Aston Villa, Blues/Chelsea, Reds/Liverpool, Citizens/Man City, Red Devils/Man Utd...).
- Extracts Injury/Suspension alerts, Tactical/Form sentiment score (-1.0 .. +1.0), and generates
  an integrated Press & Media Briefing for every match!
"""
from __future__ import annotations

import html
import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .collector import DATA_DIR, HEADERS
from .teams import normalize_team

PRESS_CACHE_FILE = DATA_DIR / "press_cache.json"

PRESS_SOURCES = [
    {
        "outlet": "BBC Sport (Premier League)",
        "tier": "Tier 1 • Anh Quốc",
        "kind": "rss",
        "url": "https://feeds.bbci.co.uk/sport/football/premier-league/rss.xml",
    },
    {
        "outlet": "BBC Sport (Champions League)",
        "tier": "Tier 1 • Châu Âu",
        "kind": "rss",
        "url": "https://feeds.bbci.co.uk/sport/football/champions-league/rss.xml",
    },
    {
        "outlet": "Sky Sports Football",
        "tier": "Tier 1 • Chuyên gia Anh",
        "kind": "rss",
        "url": "https://www.skysports.com/rss/12040",
    },
    {
        "outlet": "The Guardian Football",
        "tier": "Tier 1 • Phân tích chiến thuật",
        "kind": "rss",
        "url": "https://www.theguardian.com/football/rss",
    },
    {
        "outlet": "ESPN FC (Premier League)",
        "tier": "Tier 1 • Quốc tế",
        "kind": "espn_json",
        "url": "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/news?limit=35",
    },
    {
        "outlet": "ESPN FC (Champions League)",
        "tier": "Tier 1 • Quốc tế",
        "kind": "espn_json",
        "url": "https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/news?limit=35",
    },
    {
        "outlet": "VnExpress Thể Thao",
        "tier": "Báo chí Việt Nam Uy tín",
        "kind": "rss",
        "url": "https://vnexpress.net/rss/the-thao.rss",
    },
]

# Club nickname & keyword dictionary for high-recall press matching
CLUB_KEYWORDS: Dict[str, List[str]] = {
    "Arsenal": ["arsenal", "gunners", "arteta", "saka", "odegaard", "havertz"],
    "Aston Villa": ["aston villa", "villa", "emery", "watkins"],
    "Bournemouth": ["bournemouth", "cherries", "iraola"],
    "Brentford": ["brentford", "bees", "thomas frank", "mbeumo"],
    "Brighton": ["brighton", "seagulls", "hurzeler", "mitoma"],
    "Chelsea": ["chelsea", "blues", "maresca", "palmer", "caicedo"],
    "Coventry": ["coventry", "sky blues"],
    "Crystal Palace": ["crystal palace", "palace", "glasner", "eze"],
    "Everton": ["everton", "toffees", "pickford"],
    "Fulham": ["fulham", "cottagers", "marco silva"],
    "Hull City": ["hull city", "hull"],
    "Ipswich Town": ["ipswich", "tractor boys", "mckenna"],
    "Leeds United": ["leeds", "elland road"],
    "Liverpool": ["liverpool", "arne slot", "salah", "van dijk", "anfield"],
    "Man City": ["man city", "manchester city", "guardiola", "pep ", "haaland", "etihad"],
    "Man Utd": ["man utd", "man united", "manchester united", "amorim", "old trafford", "bruno fernandes"],
    "Newcastle": ["newcastle", "magpies", "eddie howe", "isak", "guimaraes"],
    "Nott'm Forest": ["nottingham forest", "forest", "nuno", "city ground"],
    "Sunderland": ["sunderland", "black cats"],
    "Tottenham": ["tottenham", "spurs", "de zerbi", "postecoglou", "son heung"],
    "West Ham": ["west ham", "hammers"],
    "Wolves": ["wolves", "wolverhampton"],
    "Real Madrid": ["real madrid", "madrid", "ancelotti", "mbappe", "vinicius", "bellingham", "bernabeu"],
    "Barcelona": ["barcelona", "barca", "hansi flick", "yamal", "lewandowski"],
    "Bayern Munich": ["bayern", "munich", "kompany", "harry kane", "musiala"],
    "PSG": ["paris saint-germain", "psg", "luis enrique", "parc des princes"],
    "Inter Milan": ["inter milan", "internazionale", "inzaghi", "lautaro"],
    "AC Milan": ["ac milan", "rossoneri"],
    "Juventus": ["juventus", "juve"],
    "Atletico Madrid": ["atletico", "simeone", "griezmann", "alvarez"],
    "Borussia Dortmund": ["dortmund", "bvb"],
    "Bayer Leverkusen": ["leverkusen", "xabi alonso", "wirtz"],
    "Napoli": ["napoli", "conte", "lukaku"],
    "AS Roma": ["roma", "giallorossi"],
    "Sporting CP": ["sporting cp", "sporting lisbon"],
    "FC Porto": ["porto"],
    "Benfica": ["benfica"],
    "Galatasaray": ["galatasaray"],
    "Fenerbahce": ["fenerbahce", "mourinho"],
}

POSITIVE_WORDS = [
    "win", "wins", "winning", "unbeaten", "boost", "return", "returns", "fit", "dominant",
    "brilliant", "impressive", "extend", "streak", "confident", "ready", "surge", "top",
    "thắng", "bất bại", "thăng hoa", "trở lại", "sung sức", "áp đảo", "kỷ lục", "tự tin",
]
NEGATIVE_WORDS = [
    "injury", "injured", "out", "doubt", "suspended", "ban", "red card", "crisis", "defeat",
    "lose", "lost", "struggle", "slump", "blow", "miss", "misses", "sacked", "pressure", "wake up",
    "chấn thương", "treo giò", "thẻ đỏ", "khủng hoảng", "thua", "sa sút", "vắng mặt", "áp lực",
]
INJURY_WORDS = [
    "injury", "injured", "hamstring", "knee", "doubt", "ruled out", "suspended", "ban", "miss", "fitness",
    "chấn thương", "treo giò", "vắng mặt", "nghỉ thi đấu",
]


def _clean_html(raw_txt: str) -> str:
    if not raw_txt:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", raw_txt)
    unesc = html.unescape(no_tags)
    return re.sub(r"\s+", " ", unesc).strip()


def _http_fetch(url: str, timeout: int = 9) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _score_article_sentiment(text: str) -> Tuple[float, bool]:
    low = text.lower()
    pos = sum(1 for w in POSITIVE_WORDS if w in low)
    neg = sum(1 for w in NEGATIVE_WORDS if w in low)
    has_inj = any(w in low for w in INJURY_WORDS)
    if pos + neg == 0:
        return 0.0, has_inj
    score = max(-1.0, min(1.0, (pos - neg) / max(2.0, float(pos + neg))))
    return round(score, 2), has_inj


def sync_press_intelligence(force: bool = False) -> dict:
    """
    Downloads and normalizes the latest articles from BBC, Sky Sports, The Guardian, ESPN & VnExpress.
    Uses atomic `.tmp` replacement and respects a 25-minute freshness cache unless `force=True`.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if PRESS_CACHE_FILE.exists() and not force:
        age_min = (time.time() - PRESS_CACHE_FILE.stat().st_mtime) / 60.0
        if age_min < 25.0:
            try:
                with open(PRESS_CACHE_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

    articles: List[dict] = []
    seen_titles = set()
    sources_ok = []

    for src in PRESS_SOURCES:
        try:
            raw = _http_fetch(src["url"], timeout=8)
            if src["kind"] == "espn_json":
                doc = json.loads(raw.decode("utf-8", errors="replace"))
                for art in doc.get("articles", [])[:30]:
                    title = _clean_html(art.get("headline", ""))
                    desc = _clean_html(art.get("description", ""))
                    if not title or title.lower() in seen_titles:
                        continue
                    seen_titles.add(title.lower())
                    pub = art.get("published", "")[:16].replace("T", " ")
                    link = ((art.get("links") or {}).get("web") or {}).get("href", "")
                    sent, inj = _score_article_sentiment(f"{title} {desc}")
                    articles.append({
                        "outlet": src["outlet"],
                        "tier": src["tier"],
                        "title": title,
                        "summary": desc[:260],
                        "published": pub,
                        "url": link,
                        "sentiment": sent,
                        "injury_alert": inj,
                    })
                sources_ok.append(src["outlet"])
            else:
                root = ET.fromstring(raw)
                for item in root.findall(".//item")[:35]:
                    title = _clean_html(item.findtext("title") or "")
                    desc = _clean_html(item.findtext("description") or "")
                    link = (item.findtext("link") or "").strip()
                    pub = (item.findtext("pubDate") or "").strip()[:22]
                    if not title or title.lower() in seen_titles:
                        continue
                    # For VnExpress general sports feed, keep football-related items
                    if "VnExpress" in src["outlet"]:
                        comb_vn = f"{title} {desc}".lower()
                        if not any(
                            kw in comb_vn for kw in [
                                "ngoại hạng", "premier league", "champions league", "cúp c1", "arsenal", "chelsea",
                                "liverpool", "man city", "man utd", "tottenham", "real madrid", "barca", "bayern",
                                "hlv", "bàn thắng", "cầu thủ", "trọng tài",
                            ]
                        ):
                            continue
                    seen_titles.add(title.lower())
                    sent, inj = _score_article_sentiment(f"{title} {desc}")
                    articles.append({
                        "outlet": src["outlet"],
                        "tier": src["tier"],
                        "title": title,
                        "summary": desc[:260],
                        "published": pub,
                        "url": link,
                        "sentiment": sent,
                        "injury_alert": inj,
                    })
                sources_ok.append(src["outlet"])
        except Exception as exc:
            print(f"[PRESS WARN] {src['outlet']}: {exc}")

    payload = {
        "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_local": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "sources_count": len(sources_ok),
        "sources_succeeded": sources_ok,
        "total_articles": len(articles),
        "articles": articles,
    }

    if articles:
        try:
            tmp = PRESS_CACHE_FILE.with_suffix(".json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            os.replace(str(tmp), str(PRESS_CACHE_FILE))
        except Exception:
            pass
    elif PRESS_CACHE_FILE.exists():
        try:
            with open(PRESS_CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    return payload


def load_cached_press() -> dict:
    if PRESS_CACHE_FILE.exists():
        try:
            with open(PRESS_CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return sync_press_intelligence(force=False)


def _club_keywords(canon_team: str) -> List[str]:
    kws = list(CLUB_KEYWORDS.get(canon_team, []))
    low = canon_team.lower()
    if low not in kws:
        kws.append(low)
    return kws


def get_match_press_digest(home_raw: str, away_raw: str, press_db: Optional[dict] = None) -> dict:
    """
    Matches live BBC / Sky Sports / Guardian / ESPN / VnExpress articles to `(home, away)`.
    Computes media sentiment index for Home vs Away, highlights injury/lineup alerts,
    and synthesizes an authoritative Expert Press Consensus summary!
    """
    home = normalize_team(home_raw)
    away = normalize_team(away_raw)
    db = press_db or load_cached_press()
    all_arts = db.get("articles", [])

    kw_h = _club_keywords(home)
    kw_a = _club_keywords(away)

    both_mentions = []
    home_mentions = []
    away_mentions = []

    for art in all_arts:
        blob = f"{art.get('title', '')} {art.get('summary', '')}".lower()
        hit_h = any(k in blob for k in kw_h)
        hit_a = any(k in blob for k in kw_a)
        if hit_h and hit_a:
            both_mentions.append({**art, "focus": f"Trực tiếp {home} vs {away}"})
        elif hit_h:
            home_mentions.append({**art, "focus": home})
        elif hit_a:
            away_mentions.append({**art, "focus": away})

    h_pool = both_mentions + home_mentions
    a_pool = both_mentions + away_mentions

    sent_h = round(sum(x["sentiment"] for x in h_pool) / len(h_pool), 2) if h_pool else 0.0
    sent_a = round(sum(x["sentiment"] for x in a_pool) / len(a_pool), 2) if a_pool else 0.0
    inj_h = sum(1 for x in h_pool if x.get("injury_alert"))
    inj_a = sum(1 for x in a_pool if x.get("injury_alert"))

    curated = (both_mentions[:4] + home_mentions[:4] + away_mentions[:4])[:8]
    # If neither smaller club is in today's headlines, include top general league tactical articles
    if not curated and all_arts:
        curated = [{**x, "focus": "Tin tổng hợp Giải đấu"} for x in all_arts[:5]]

    # Build clear Vietnamese Press Consensus Verdict
    if sent_h - sent_a >= 0.20:
        media_lean = f"Truyền thông quốc tế đang đánh giá tích cực hơn cho {home} (Chỉ số tín hiệu báo chí {sent_h:+.2f} so với {sent_a:+.2f} của {away})."
    elif sent_a - sent_h >= 0.20:
        media_lean = f"Báo chí nghiêng luồng nhận định tích cực về phía đội khách {away} (Tín hiệu báo chí {sent_a:+.2f} so với {sent_h:+.2f} của {home})."
    else:
        media_lean = f"Luồng nhận định báo chí quốc tế cân bằng giữa {home} ({sent_h:+.2f}) và {away} ({sent_a:+.2f})."

    inj_notes = []
    if inj_h > 0:
        inj_notes.append(f"{home} có {inj_h} bản tin đề cập nhân sự/chấn thương/thẻ phạt")
    if inj_a > 0:
        inj_notes.append(f"{away} có {inj_a} bản tin lưu ý lực lượng/chấn thương")
    inj_text = " • ".join(inj_notes) if inj_notes else "Không có cảnh báo khủng hoảng lực lượng đột biến trên mặt báo."

    # Small bounded probability modifier (-3% .. +3%) used by Meta-Consensus
    media_edge_delta = max(-0.03, min(0.03, (sent_h - sent_a) * 0.035 - (inj_h - inj_a) * 0.006))

    return {
        "updated_at_local": db.get("updated_at_local", "--"),
        "outlets_active": db.get("sources_succeeded", []),
        "home_articles_count": len(h_pool),
        "away_articles_count": len(a_pool),
        "direct_preview_count": len(both_mentions),
        "home_sentiment": sent_h,
        "away_sentiment": sent_a,
        "home_injury_mentions": inj_h,
        "away_injury_mentions": inj_a,
        "media_edge_delta": round(media_edge_delta, 4),
        "media_verdict": media_lean,
        "personnel_note": inj_text,
        "articles": curated,
    }
