"""
Reputable Football Press & Expert Media Intelligence Aggregator + Bilingual Vietnamese Translator (FootyQuant Pro).

Fetches, caches (`data/press_cache.json`), translates to fluent Vietnamese (`data/press_translations_cache.json`),
and analyzes live football articles & match previews from trusted international & Vietnamese sports outlets:
  1. BBC Sport — Premier League & Champions League (Auto-translated EN -> VI + Full-Article Reader)
  2. Sky Sports Football (Auto-translated EN -> VI + Full-Article Reader)
  3. The Guardian Football (Auto-translated EN -> VI + Full-Article Reader)
  4. ESPN FC — Premier League & Champions League (Auto-translated EN -> VI + Full-Article Reader)
  5. VnExpress Thể Thao (Bóng đá Anh & C1 tiếng Việt bản ngữ)
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from .collector import DATA_DIR, HEADERS
from .teams import normalize_team

PRESS_CACHE_FILE = DATA_DIR / "press_cache.json"
TRANSLATION_CACHE_FILE = DATA_DIR / "press_translations_cache.json"
FULL_ARTICLE_CACHE_FILE = DATA_DIR / "press_full_articles_cache.json"

_TRANS_LOCK = threading.Lock()

PRESS_SOURCES = [
    {
        "outlet": "BBC Sport (Ngoại Hạng Anh)",
        "tier": "Tier 1 • Anh Quốc",
        "kind": "rss",
        "lang": "en",
        "url": "https://feeds.bbci.co.uk/sport/football/premier-league/rss.xml",
    },
    {
        "outlet": "BBC Sport (Cúp C1 Châu Âu)",
        "tier": "Tier 1 • Châu Âu",
        "kind": "rss",
        "lang": "en",
        "url": "https://feeds.bbci.co.uk/sport/football/champions-league/rss.xml",
    },
    {
        "outlet": "Sky Sports Football",
        "tier": "Tier 1 • Chuyên gia Anh",
        "kind": "rss",
        "lang": "en",
        "url": "https://www.skysports.com/rss/12040",
    },
    {
        "outlet": "The Guardian Football",
        "tier": "Tier 1 • Phân tích chiến thuật",
        "kind": "rss",
        "lang": "en",
        "url": "https://www.theguardian.com/football/rss",
    },
    {
        "outlet": "ESPN FC (Ngoại Hạng Anh)",
        "tier": "Tier 1 • Quốc tế",
        "kind": "espn_json",
        "lang": "en",
        "url": "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/news?limit=30",
    },
    {
        "outlet": "ESPN FC (Cúp C1 Châu Âu)",
        "tier": "Tier 1 • Quốc tế",
        "kind": "espn_json",
        "lang": "en",
        "url": "https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/news?limit=30",
    },
    {
        "outlet": "VnExpress Thể Thao",
        "tier": "Báo chí Việt Nam Uy tín",
        "kind": "rss",
        "lang": "vi",
        "url": "https://vnexpress.net/rss/the-thao.rss",
    },
]

CLUB_KEYWORDS: Dict[str, List[str]] = {
    "Arsenal": ["arsenal", "gunners", "arteta", "saka", "odegaard", "havertz", "pháo thủ"],
    "Aston Villa": ["aston villa", "villa", "emery", "watkins"],
    "Bournemouth": ["bournemouth", "cherries", "iraola"],
    "Brentford": ["brentford", "bees", "thomas frank", "mbeumo"],
    "Brighton": ["brighton", "seagulls", "hurzeler", "mitoma"],
    "Chelsea": ["chelsea", "blues", "maresca", "palmer", "caicedo", "the blues"],
    "Coventry": ["coventry", "sky blues"],
    "Crystal Palace": ["crystal palace", "palace", "glasner", "eze"],
    "Everton": ["everton", "toffees", "pickford"],
    "Fulham": ["fulham", "cottagers", "marco silva"],
    "Hull City": ["hull city", "hull"],
    "Ipswich Town": ["ipswich", "tractor boys", "mckenna"],
    "Leeds United": ["leeds", "elland road"],
    "Liverpool": ["liverpool", "arne slot", "salah", "van dijk", "anfield", "lữ đoàn đỏ"],
    "Man City": ["man city", "manchester city", "guardiola", "pep ", "haaland", "etihad"],
    "Man Utd": ["man utd", "man united", "manchester united", "amorim", "old trafford", "bruno fernandes", "quỷ đỏ"],
    "Newcastle": ["newcastle", "magpies", "eddie howe", "isak", "guimaraes", "chích chòe"],
    "Nott'm Forest": ["nottingham forest", "forest", "nuno", "city ground"],
    "Sunderland": ["sunderland", "black cats"],
    "Tottenham": ["tottenham", "spurs", "postecoglou", "son heung", "gà trống"],
    "West Ham": ["west ham", "hammers"],
    "Wolves": ["wolves", "wolverhampton", "bầy sói"],
    "Real Madrid": ["real madrid", "madrid", "ancelotti", "mbappe", "vinicius", "bellingham", "bernabeu", "kền kền"],
    "Barcelona": ["barcelona", "barca", "hansi flick", "yamal", "lewandowski"],
    "Bayern Munich": ["bayern", "munich", "kompany", "harry kane", "musiala", "hùm xám"],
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
    "chấn thương", "treo giò", "vắng mặt", "nghỉ thi đấu", "thể lực",
]


def _clean_html(raw_txt: str) -> str:
    if not raw_txt:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", raw_txt)
    unesc = html.unescape(no_tags)
    return re.sub(r"\s+", " ", unesc).strip()


def _http_fetch(url: str, timeout: int = 9) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml,application/json;q=0.9,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def make_google_translate_web_url(url: str, lang: str = "en") -> str:
    if not url:
        return ""
    if lang == "vi" or "vnexpress.net" in url:
        return url
    encoded = urllib.parse.quote(url, safe="")
    return f"https://translate.google.com/translate?sl=auto&tl=vi&u={encoded}"


def _load_json_dict(path: Path) -> Dict[str, Any]:
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def _save_json_dict(path: Path, data: dict) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(str(tmp), str(path))
    except Exception:
        pass


def _polish_football_vi(txt: str) -> str:
    """Refines machine translation idioms into natural Vietnamese football journalism terms."""
    if not txt:
        return ""
    replacements = [
        ("Giải Ngoại hạng Anh", "Ngoại Hạng Anh"),
        ("giải Ngoại hạng Anh", "Ngoại Hạng Anh"),
        ("bảng sạch", "giữ sạch lưới"),
        ("khăn trải giường sạch", "giữ sạch lưới"),
        ("người quản lý", "HLV"),
        ("Người quản lý", "HLV"),
        ("huấn luyện viên trưởng", "HLV trưởng"),
        ("cửa sổ chuyển nhượng", "kỳ chuyển nhượng"),
        ("mục tiêu kỳ vọng", "bàn thắng kỳ vọng (xG)"),
        ("hình phạt", "phạt đền"),
    ]
    out = txt.strip()
    for src_w, dst_w in replacements:
        out = out.replace(src_w, dst_w)
    return out


def translate_text_to_vietnamese(text: str, cache_dict: Optional[Dict[str, str]] = None) -> str:
    """
    Translates English sports journalism text into natural Vietnamese via Google GTX JSON API,
    backed by persistent MD5 disk cache so already-translated headlines cost 0ms.
    """
    clean = (text or "").strip()
    if not clean:
        return ""
    # Skip if text already contains rich Vietnamese diacritics
    if any(ch in clean.lower() for ch in ("ắ", "ằ", "ẳ", "ẵ", "ặ", "ấ", "ầ", "ẩ", "ẫ", "ậ", "ể", "ễ", "ệ", "ố", "ồ", "ổ", "ỗ", "ộ", "ứ", "ừ", "ử", "ữ", "ự", "đ")):
        return clean

    key = hashlib.md5(clean.encode("utf-8")).hexdigest()
    if cache_dict is not None and key in cache_dict:
        return cache_dict[key]

    try:
        q = urllib.parse.quote(clean[:3800])
        api_url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=vi&dt=t&q={q}"
        raw = _http_fetch(api_url, timeout=7).decode("utf-8", errors="replace")
        parsed = json.loads(raw)
        segs = parsed[0] if isinstance(parsed, list) and parsed else []
        vi = "".join(str(seg[0]) for seg in segs if isinstance(seg, list) and seg and seg[0])
        vi = _polish_football_vi(vi) or clean
        if cache_dict is not None and vi != clean:
            with _TRANS_LOCK:
                cache_dict[key] = vi
        return vi
    except Exception:
        return clean


def _score_article_sentiment(text: str) -> Tuple[float, bool]:
    low = text.lower()
    pos = sum(1 for w in POSITIVE_WORDS if w in low)
    neg = sum(1 for w in NEGATIVE_WORDS if w in low)
    has_inj = any(w in low for w in INJURY_WORDS)
    if pos + neg == 0:
        return 0.0, has_inj
    score = max(-1.0, min(1.0, (pos - neg) / max(2.0, float(pos + neg))))
    return round(score, 2), has_inj


def _tag_matched_clubs(blob_low: str) -> List[str]:
    matched = []
    for club, kws in CLUB_KEYWORDS.items():
        if any(k in blob_low for k in kws):
            matched.append(club)
    return matched


def sync_press_intelligence(force: bool = False) -> dict:
    """
    Downloads, deduplicates, and AUTOMATICALLY TRANSLATES to Vietnamese the latest articles
    from BBC Sport, Sky Sports, The Guardian, ESPN FC & VnExpress!
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if PRESS_CACHE_FILE.exists() and not force:
        age_min = (time.time() - PRESS_CACHE_FILE.stat().st_mtime) / 60.0
        if age_min < 25.0:
            try:
                with open(PRESS_CACHE_FILE, "r", encoding="utf-8") as f:
                    cached_doc = json.load(f)
                # Ensure cached articles already have Vietnamese translations
                arts_c = cached_doc.get("articles", [])
                if arts_c and arts_c[0].get("title_vi"):
                    return cached_doc
            except Exception:
                pass

    raw_articles: List[dict] = []
    seen_titles = set()
    sources_ok = []

    for src in PRESS_SOURCES:
        try:
            raw = _http_fetch(src["url"], timeout=8)
            lang = src.get("lang", "en")
            if src["kind"] == "espn_json":
                doc = json.loads(raw.decode("utf-8", errors="replace"))
                for art in doc.get("articles", [])[:22]:
                    title = _clean_html(art.get("headline", ""))
                    desc = _clean_html(art.get("description", ""))
                    if not title or title.lower() in seen_titles:
                        continue
                    seen_titles.add(title.lower())
                    pub = art.get("published", "")[:16].replace("T", " ")
                    link = ((art.get("links") or {}).get("web") or {}).get("href", "")
                    blob = f"{title} {desc}"
                    sent, inj = _score_article_sentiment(blob)
                    raw_articles.append({
                        "outlet": src["outlet"],
                        "tier": src["tier"],
                        "lang": lang,
                        "title": title,
                        "summary": desc[:320],
                        "published": pub,
                        "url": link,
                        "translate_url": make_google_translate_web_url(link, lang),
                        "sentiment": sent,
                        "injury_alert": inj,
                        "teams": _tag_matched_clubs(blob.lower()),
                    })
                sources_ok.append(src["outlet"])
            else:
                root = ET.fromstring(raw)
                for item in root.findall(".//item")[:26]:
                    title = _clean_html(item.findtext("title") or "")
                    desc = _clean_html(item.findtext("description") or "")
                    link = (item.findtext("link") or "").strip()
                    pub = (item.findtext("pubDate") or "").strip()[:22]
                    if not title or title.lower() in seen_titles:
                        continue
                    if "VnExpress" in src["outlet"]:
                        comb_vn = f"{title} {desc}".lower()
                        if not any(
                            kw in comb_vn for kw in [
                                "ngoại hạng", "premier league", "champions league", "cúp c1", "arsenal", "chelsea",
                                "liverpool", "man city", "man utd", "tottenham", "real madrid", "barca", "bayern",
                                "hlv", "bàn thắng", "cầu thủ", "trọng tài", "châu âu", "aston villa", "newcastle",
                            ]
                        ):
                            continue
                    seen_titles.add(title.lower())
                    blob = f"{title} {desc}"
                    sent, inj = _score_article_sentiment(blob)
                    raw_articles.append({
                        "outlet": src["outlet"],
                        "tier": src["tier"],
                        "lang": lang,
                        "title": title,
                        "summary": desc[:320],
                        "published": pub,
                        "url": link,
                        "translate_url": make_google_translate_web_url(link, lang),
                        "sentiment": sent,
                        "injury_alert": inj,
                        "teams": _tag_matched_clubs(blob.lower()),
                    })
                sources_ok.append(src["outlet"])
        except Exception as exc:
            print(f"[PRESS WARN] {src['outlet']}: {exc}")

    # Prioritize club-matched football articles first, cap at 90 clean articles for fast parallel translation
    raw_articles.sort(key=lambda a: (0 if a.get("teams") else 1, 0 if a.get("lang") == "vi" else 1))
    articles = raw_articles[:85]

    trans_cache: Dict[str, str] = _load_json_dict(TRANSLATION_CACHE_FILE)
    initial_cache_len = len(trans_cache)

    def _translate_article_entry(art: dict) -> dict:
        if art.get("lang") == "vi":
            art["title_vi"] = art["title"]
            art["summary_vi"] = art["summary"]
            return art
        # Combine title ||| summary in a single translation request for 2x speed!
        if art.get("summary"):
            joined = f"{art['title']}\n|||\n{art['summary']}"
            tr = translate_text_to_vietnamese(joined, trans_cache)
            if "|||" in tr:
                parts = tr.split("|||", 1)
                art["title_vi"] = parts[0].strip()
                art["summary_vi"] = parts[1].strip()
            else:
                art["title_vi"] = translate_text_to_vietnamese(art["title"], trans_cache)
                art["summary_vi"] = translate_text_to_vietnamese(art["summary"], trans_cache)
        else:
            art["title_vi"] = translate_text_to_vietnamese(art["title"], trans_cache)
            art["summary_vi"] = ""
        return art

    with ThreadPoolExecutor(max_workers=10) as pool:
        articles = list(pool.map(_translate_article_entry, articles))

    if len(trans_cache) > initial_cache_len:
        # Keep translation cache bounded to latest 1,500 entries
        if len(trans_cache) > 1500:
            keys_keep = list(trans_cache.keys())[-1200:]
            trans_cache = {k: trans_cache[k] for k in keys_keep}
        _save_json_dict(TRANSLATION_CACHE_FILE, trans_cache)

    payload = {
        "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_local": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "sources_count": len(sources_ok),
        "sources_succeeded": sources_ok,
        "total_articles": len(articles),
        "articles": articles,
    }

    if articles:
        _save_json_dict(PRESS_CACHE_FILE, payload)
    elif PRESS_CACHE_FILE.exists():
        return _load_json_dict(PRESS_CACHE_FILE)

    return payload


def _extract_article_paragraphs_from_html(raw_html: str) -> List[str]:
    """Extracts clean journalistic body paragraphs from BBC, Sky Sports, Guardian, ESPN & VnExpress HTML."""
    paragraphs: List[str] = []
    seen_p = set()
    noise_phrases = (
        "cookie", "privacy policy", "all rights reserved", "subscribe to", "sign up for",
        "follow us on", "download the", "terms of use", "copyright", "sky bet", "gambleaware",
        "registered office", "newsletter", "bbc is not responsible",
    )

    def _add_p(candidate: str) -> None:
        txt = _clean_html(candidate)
        if len(txt) < 45 or len(paragraphs) >= 24:
            return
        low = txt.lower()
        if any(np in low for np in noise_phrases) or low in seen_p:
            return
        seen_p.add(low)
        paragraphs.append(txt)

    # 1. Check JSON-LD articleBody if embedded by publisher (Guardian / ESPN / Sky often include full articleBody!)
    for ld_m in re.finditer(r'"articleBody"\s*:\s*"((?:[^"\\]|\\.)+)"', raw_html):
        try:
            body_decoded = json.loads(f'"{ld_m.group(1)}"')
            for chunk in re.split(r"\n+", body_decoded):
                _add_p(chunk)
        except Exception:
            pass

    # 2. Extract <p> tags from <article>, <main>, or full body (strip script/style/nav/footer/header first)
    cleaned = re.sub(
        r"<(script|style|noscript|svg|footer|nav|header|aside|form)[^>]*>.*?</\1>",
        " ",
        raw_html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    art_m = re.search(r"<article[^>]*>(.*?)</article>", cleaned, flags=re.IGNORECASE | re.DOTALL)
    main_m = re.search(r"<main[^>]*>(.*?)</main>", cleaned, flags=re.IGNORECASE | re.DOTALL)
    scopes = [s for s in [art_m.group(1) if art_m else "", main_m.group(1) if main_m else "", cleaned] if len(s) > 300]
    for sc in scopes:
        for p_html in re.findall(r"<p[^>]*>(.*?)</p>", sc, flags=re.IGNORECASE | re.DOTALL):
            _add_p(p_html)
        if len(paragraphs) >= 8:
            break

    return paragraphs


def fetch_and_translate_full_article(article: dict) -> dict:
    """
    Fetches the full original sports article webpage, extracts all journalistic paragraphs,
    and translates the ENTIRE article into fluent Vietnamese (with paragraph-by-paragraph
    bilingual alignment + 3 Vietnamese tactical takeaways). Cached on disk for instant re-reads!
    """
    url = (article.get("url") or "").strip()
    lang = article.get("lang") or ("vi" if "vnexpress" in url else "en")
    title_orig = article.get("title") or ""
    summary_orig = article.get("summary") or ""
    outlet = article.get("outlet") or "Báo Thể Thao Quốc Tế"

    full_cache = _load_json_dict(FULL_ARTICLE_CACHE_FILE)
    cache_key = hashlib.md5((url or title_orig).encode("utf-8")).hexdigest()
    if cache_key in full_cache and full_cache[cache_key].get("paragraphs_vi"):
        return full_cache[cache_key]

    trans_cache = _load_json_dict(TRANSLATION_CACHE_FILE)
    title_vi = article.get("title_vi") or translate_text_to_vietnamese(title_orig, trans_cache)
    summary_vi = article.get("summary_vi") or translate_text_to_vietnamese(summary_orig, trans_cache)

    paragraphs_orig: List[str] = []
    if url:
        try:
            html_bytes = _http_fetch(url, timeout=10)
            html_str = html_bytes.decode("utf-8", errors="replace")
            paragraphs_orig = _extract_article_paragraphs_from_html(html_str)
        except Exception:
            paragraphs_orig = []

    if not paragraphs_orig:
        paragraphs_orig = [p for p in [summary_orig] if p] or [title_orig]

    if lang == "vi":
        paragraphs_vi = list(paragraphs_orig)
    else:
        # Batch paragraphs in chunks of ~2,600 chars separated by '\n@@P@@\n' so a 18-paragraph BBC article
        # translates in ~1.2 seconds total!
        paragraphs_vi = []
        batch: List[str] = []
        batch_len = 0
        batches: List[List[str]] = []
        for p in paragraphs_orig:
            if batch and batch_len + len(p) > 2500:
                batches.append(batch)
                batch = [p]
                batch_len = len(p)
            else:
                batch.append(p)
                batch_len += len(p)
        if batch:
            batches.append(batch)

        def _tr_batch(b_list: List[str]) -> List[str]:
            joined = "\n@@P@@\n".join(b_list)
            tr = translate_text_to_vietnamese(joined, trans_cache)
            split_p = [s.strip() for s in re.split(r"\s*@@P@@\s*", tr) if s.strip()]
            if len(split_p) == len(b_list):
                return split_p
            return [translate_text_to_vietnamese(x, trans_cache) for x in b_list]

        with ThreadPoolExecutor(max_workers=4) as pool:
            for tr_chunk in pool.map(_tr_batch, batches):
                paragraphs_vi.extend(tr_chunk)

    _save_json_dict(TRANSLATION_CACHE_FILE, trans_cache)

    # Extract Vietnamese tactical takeaways
    sent = float(article.get("sentiment", 0.0))
    sent_vi = (
        f"Tích cực ({sent:+.2f}) — Có lợi về phong độ/tinh thần"
        if sent > 0.05
        else (f"Cảnh báo ({sent:+.2f}) — Lưu ý rủi ro chấn thương/áp lực" if sent < -0.05 else "Trung lập / Phân tích khách quan")
    )
    inj_paragraphs = [
        p for p in paragraphs_vi
        if any(kw in p.lower() for kw in ("chấn thương", "thể lực", "vắng mặt", "treo giò", "trở lại", "đội hình", "ra sân"))
    ]
    takeaways_vi = [
        f"📰 Nguồn tin: {outlet} ({article.get('tier', 'Uy tín quốc tế')}) • Đánh giá tín hiệu: {sent_vi}.",
        f"📌 Trọng tâm bài viết: {summary_vi or paragraphs_vi[0][:220]}",
    ]
    if inj_paragraphs:
        takeaways_vi.append(f"🚑 Chi tiết Lực lượng / Nhân sự đáng chú ý: {inj_paragraphs[0][:260]}")

    result = {
        "outlet": outlet,
        "published": article.get("published", ""),
        "lang": lang,
        "url": url,
        "translate_url": make_google_translate_web_url(url, lang),
        "title_orig": title_orig,
        "title_vi": title_vi,
        "summary_orig": summary_orig,
        "summary_vi": summary_vi,
        "paragraphs_orig": paragraphs_orig,
        "paragraphs_vi": paragraphs_vi,
        "takeaways_vi": takeaways_vi,
    }

    if len(full_cache) > 120:
        keep_k = list(full_cache.keys())[-80:]
        full_cache = {k: full_cache[k] for k in keep_k}
    full_cache[cache_key] = result
    _save_json_dict(FULL_ARTICLE_CACHE_FILE, full_cache)
    return result


def load_cached_press() -> dict:
    if PRESS_CACHE_FILE.exists():
        try:
            with open(PRESS_CACHE_FILE, "r", encoding="utf-8") as f:
                doc = json.load(f)
            arts = doc.get("articles", [])
            if arts and arts[0].get("title_vi"):
                return doc
        except Exception:
            pass
    return sync_press_intelligence(force=True)


def _club_keywords(canon_team: str) -> List[str]:
    kws = list(CLUB_KEYWORDS.get(canon_team, []))
    low = canon_team.lower()
    if low not in kws:
        kws.append(low)
    return kws


def get_match_press_digest(home_raw: str, away_raw: str, press_db: Optional[dict] = None) -> dict:
    """
    Matches live BBC / Sky Sports / Guardian / ESPN / VnExpress articles to `(home, away)`,
    returning pre-translated Vietnamese headlines & summaries (`title_vi`, `summary_vi`)!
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
        blob = f"{art.get('title', '')} {art.get('summary', '')} {art.get('title_vi', '')}".lower()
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

    curated = (both_mentions[:4] + home_mentions[:4] + away_mentions[:4])[:10]
    if not curated and all_arts:
        curated = [{**x, "focus": "Tin tổng hợp Giải đấu"} for x in all_arts[:6]]

    if sent_h - sent_a >= 0.20:
        media_lean = f"Truyền thông quốc tế đánh giá tích cực hơn cho {home} (Tín hiệu báo chí {sent_h:+.2f} so với {sent_a:+.2f} của {away})."
    elif sent_a - sent_h >= 0.20:
        media_lean = f"Báo chí nghiêng nhận định tích cực về phía đội khách {away} (Tín hiệu báo chí {sent_a:+.2f} so với {sent_h:+.2f} của {home})."
    else:
        media_lean = f"Luồng nhận định báo chí quốc tế cân bằng giữa {home} ({sent_h:+.2f}) và {away} ({sent_a:+.2f})."

    inj_notes = []
    if inj_h > 0:
        inj_notes.append(f"{home} có {inj_h} bản tin đề cập nhân sự/chấn thương/thẻ phạt")
    if inj_a > 0:
        inj_notes.append(f"{away} có {inj_a} bản tin lưu ý lực lượng/chấn thương")
    inj_text = " • ".join(inj_notes) if inj_notes else "Không có cảnh báo khủng hoảng lực lượng đột biến trên mặt báo."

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
