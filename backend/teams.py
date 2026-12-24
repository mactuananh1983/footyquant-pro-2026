"""
Canonical Team Registry & Name Normalizer for EPL and UEFA Champions League (2024-2027).
Unifies team names across FixtureDownload JSON, Football-Data.co.uk CSV, and ESPN APIs.
"""
from __future__ import annotations
import re
import unicodedata
from typing import Dict, Optional, Tuple


def _slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return text


# Canonical Name -> Metadata (espn_id, short_code, primary_color, secondary_color, country, default_league)
TEAM_META: Dict[str, dict] = {
    # English Premier League (2024-2027)
    "Arsenal": {"espn_id": "359", "code": "ARS", "color": "#EF0107", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Aston Villa": {"espn_id": "362", "code": "AVL", "color": "#670E36", "alt": "#95BFE5", "country": "ENG", "league": "eng.1"},
    "Bournemouth": {"espn_id": "349", "code": "BOU", "color": "#DA291C", "alt": "#000000", "country": "ENG", "league": "eng.1"},
    "Brentford": {"espn_id": "337", "code": "BRE", "color": "#E30613", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Brighton": {"espn_id": "331", "code": "BHA", "color": "#0057B8", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Burnley": {"espn_id": "379", "code": "BUR", "color": "#6C1D45", "alt": "#99D6EA", "country": "ENG", "league": "eng.1"},
    "Chelsea": {"espn_id": "363", "code": "CHE", "color": "#034694", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Coventry": {"espn_id": "388", "code": "COV", "color": "#59CBE8", "alt": "#1D2939", "country": "ENG", "league": "eng.1"},
    "Crystal Palace": {"espn_id": "384", "code": "CRY", "color": "#1B458F", "alt": "#C4122E", "country": "ENG", "league": "eng.1"},
    "Everton": {"espn_id": "368", "code": "EVE", "color": "#003399", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Fulham": {"espn_id": "370", "code": "FUL", "color": "#1E293B", "alt": "#CC0000", "country": "ENG", "league": "eng.1"},
    "Hull City": {"espn_id": "306", "code": "HUL", "color": "#F5A12D", "alt": "#111827", "country": "ENG", "league": "eng.1"},
    "Ipswich Town": {"espn_id": "373", "code": "IPS", "color": "#0044AA", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Leeds United": {"espn_id": "357", "code": "LEE", "color": "#1D428A", "alt": "#FFCD00", "country": "ENG", "league": "eng.1"},
    "Leicester City": {"espn_id": "375", "code": "LEI", "color": "#003090", "alt": "#FDBE11", "country": "ENG", "league": "eng.1"},
    "Liverpool": {"espn_id": "364", "code": "LIV", "color": "#C8102E", "alt": "#00B2A9", "country": "ENG", "league": "eng.1"},
    "Man City": {"espn_id": "382", "code": "MCI", "color": "#6CABDD", "alt": "#1C2C5B", "country": "ENG", "league": "eng.1"},
    "Man Utd": {"espn_id": "360", "code": "MUN", "color": "#DA291C", "alt": "#FBE122", "country": "ENG", "league": "eng.1"},
    "Newcastle": {"espn_id": "361", "code": "NEW", "color": "#241F20", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Nott'm Forest": {"espn_id": "393", "code": "NFO", "color": "#DD0000", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Southampton": {"espn_id": "376", "code": "SOU", "color": "#D71920", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Sunderland": {"espn_id": "366", "code": "SUN", "color": "#EB172B", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "Tottenham": {"espn_id": "367", "code": "TOT", "color": "#132257", "alt": "#FFFFFF", "country": "ENG", "league": "eng.1"},
    "West Ham": {"espn_id": "371", "code": "WHU", "color": "#7A263A", "alt": "#1BB1E7", "country": "ENG", "league": "eng.1"},
    "Wolves": {"espn_id": "380", "code": "WOL", "color": "#FDB913", "alt": "#231F20", "country": "ENG", "league": "eng.1"},

    # UEFA Champions League Clubs (2024-2027)
    "AEK Athens": {"espn_id": "887", "code": "AEK", "color": "#F5C400", "alt": "#111111", "country": "GRE", "league": "uefa.champions"},
    "AS Roma": {"espn_id": "104", "code": "ROM", "color": "#8E1F2F", "alt": "#F0BC42", "country": "ITA", "league": "uefa.champions"},
    "Ajax": {"espn_id": "139", "code": "AJA", "color": "#D2122E", "alt": "#FFFFFF", "country": "NED", "league": "uefa.champions"},
    "Atalanta": {"espn_id": "105", "code": "ATA", "color": "#1E71B8", "alt": "#000000", "country": "ITA", "league": "uefa.champions"},
    "Athletic Club": {"espn_id": "93", "code": "ATH", "color": "#EE2523", "alt": "#FFFFFF", "country": "ESP", "league": "uefa.champions"},
    "Atletico Madrid": {"espn_id": "1068", "code": "ATM", "color": "#CB3524", "alt": "#272E61", "country": "ESP", "league": "uefa.champions"},
    "Barcelona": {"espn_id": "83", "code": "BAR", "color": "#A50044", "alt": "#004D98", "country": "ESP", "league": "uefa.champions"},
    "Bayern Munich": {"espn_id": "132", "code": "BAY", "color": "#DC052D", "alt": "#0066B2", "country": "GER", "league": "uefa.champions"},
    "Benfica": {"espn_id": "1929", "code": "BEN", "color": "#E83030", "alt": "#FFFFFF", "country": "POR", "league": "uefa.champions"},
    "Bodo/Glimt": {"espn_id": "2980", "code": "BOD", "color": "#FFD700", "alt": "#111111", "country": "NOR", "league": "uefa.champions"},
    "Bologna": {"espn_id": "107", "code": "BOL", "color": "#1A2F48", "alt": "#A21C26", "country": "ITA", "league": "uefa.champions"},
    "Borussia Dortmund": {"espn_id": "124", "code": "BVB", "color": "#FDE100", "alt": "#111111", "country": "GER", "league": "uefa.champions"},
    "Brest": {"espn_id": "6997", "code": "BRS", "color": "#E30613", "alt": "#FFFFFF", "country": "FRA", "league": "uefa.champions"},
    "Celtic": {"espn_id": "256", "code": "CEL", "color": "#018749", "alt": "#FFFFFF", "country": "SCO", "league": "uefa.champions"},
    "Club Brugge": {"espn_id": "570", "code": "BRU", "color": "#0074D9", "alt": "#000000", "country": "BEL", "league": "uefa.champions"},
    "Como": {"espn_id": "2572", "code": "COM", "color": "#005BAC", "alt": "#FFFFFF", "country": "ITA", "league": "uefa.champions"},
    "Copenhagen": {"espn_id": "909", "code": "FCK", "color": "#0046AD", "alt": "#FFFFFF", "country": "DEN", "league": "uefa.champions"},
    "Crvena Zvezda": {"espn_id": "2222", "code": "CZV", "color": "#D71920", "alt": "#FFFFFF", "country": "SRB", "league": "uefa.champions"},
    "Dinamo Zagreb": {"espn_id": "597", "code": "DIN", "color": "#00529F", "alt": "#FFFFFF", "country": "CRO", "league": "uefa.champions"},
    "Eintracht Frankfurt": {"espn_id": "125", "code": "SGE", "color": "#E1000F", "alt": "#000000", "country": "GER", "league": "uefa.champions"},
    "FC Porto": {"espn_id": "437", "code": "POR", "color": "#00428C", "alt": "#FFFFFF", "country": "POR", "league": "uefa.champions"},
    "Fenerbahce": {"espn_id": "436", "code": "FEN", "color": "#002D72", "alt": "#FFED00", "country": "TUR", "league": "uefa.champions"},
    "Feyenoord": {"espn_id": "142", "code": "FEY", "color": "#EE242C", "alt": "#FFFFFF", "country": "NED", "league": "uefa.champions"},
    "Galatasaray": {"espn_id": "432", "code": "GAL", "color": "#A90432", "alt": "#FDB912", "country": "TUR", "league": "uefa.champions"},
    "Girona": {"espn_id": "9812", "code": "GIR", "color": "#CD2534", "alt": "#FFFFFF", "country": "ESP", "league": "uefa.champions"},
    "Inter Milan": {"espn_id": "110", "code": "INT", "color": "#010E80", "alt": "#000000", "country": "ITA", "league": "uefa.champions"},
    "Juventus": {"espn_id": "111", "code": "JUV", "color": "#1E293B", "alt": "#FFFFFF", "country": "ITA", "league": "uefa.champions"},
    "Kairat Almaty": {"espn_id": "10945", "code": "KAI", "color": "#F5C400", "alt": "#000000", "country": "KAZ", "league": "uefa.champions"},
    "LASK": {"espn_id": "4411", "code": "LSK", "color": "#1E293B", "alt": "#FFFFFF", "country": "AUT", "league": "uefa.champions"},
    "Lens": {"espn_id": "175", "code": "LEN", "color": "#EC1C24", "alt": "#FFF200", "country": "FRA", "league": "uefa.champions"},
    "Bayer Leverkusen": {"espn_id": "131", "code": "B04", "color": "#E32221", "alt": "#000000", "country": "GER", "league": "uefa.champions"},
    "Lille": {"espn_id": "166", "code": "LIL", "color": "#E01E13", "alt": "#1D2440", "country": "FRA", "league": "uefa.champions"},
    "Marseille": {"espn_id": "176", "code": "OM", "color": "#2FAEE0", "alt": "#FFFFFF", "country": "FRA", "league": "uefa.champions"},
    "AC Milan": {"espn_id": "103", "code": "MIL", "color": "#FB090B", "alt": "#000000", "country": "ITA", "league": "uefa.champions"},
    "Monaco": {"espn_id": "174", "code": "MON", "color": "#E51B22", "alt": "#FFFFFF", "country": "FRA", "league": "uefa.champions"},
    "Napoli": {"espn_id": "114", "code": "NAP", "color": "#12A0D7", "alt": "#003C82", "country": "ITA", "league": "uefa.champions"},
    "Olympiacos": {"espn_id": "435", "code": "OLY", "color": "#D00027", "alt": "#FFFFFF", "country": "GRE", "league": "uefa.champions"},
    "PSV Eindhoven": {"espn_id": "148", "code": "PSV", "color": "#ED1C24", "alt": "#FFFFFF", "country": "NED", "league": "uefa.champions"},
    "Pafos": {"espn_id": "19572", "code": "PAF", "color": "#004B87", "alt": "#FFFFFF", "country": "CYP", "league": "uefa.champions"},
    "PSG": {"espn_id": "160", "code": "PSG", "color": "#004170", "alt": "#DA291C", "country": "FRA", "league": "uefa.champions"},
    "Qarabag": {"espn_id": "10414", "code": "QAR", "color": "#1C2434", "alt": "#FFFFFF", "country": "AZE", "league": "uefa.champions"},
    "RB Leipzig": {"espn_id": "11420", "code": "RBL", "color": "#DD0741", "alt": "#001E3E", "country": "GER", "league": "uefa.champions"},
    "Real Betis": {"espn_id": "244", "code": "BET", "color": "#0BB363", "alt": "#FFFFFF", "country": "ESP", "league": "uefa.champions"},
    "Real Madrid": {"espn_id": "86", "code": "RMA", "color": "#3B429F", "alt": "#FEBE10", "country": "ESP", "league": "uefa.champions"},
    "RB Salzburg": {"espn_id": "2790", "code": "SAL", "color": "#D40529", "alt": "#FFFFFF", "country": "AUT", "league": "uefa.champions"},
    "Sabah FK": {"espn_id": "21922", "code": "SAB", "color": "#312783", "alt": "#E5007D", "country": "AZE", "league": "uefa.champions"},
    "Shakhtar Donetsk": {"espn_id": "493", "code": "SHA", "color": "#F58220", "alt": "#111111", "country": "UKR", "league": "uefa.champions"},
    "Slavia Praha": {"espn_id": "494", "code": "SLA", "color": "#E30613", "alt": "#FFFFFF", "country": "CZE", "league": "uefa.champions"},
    "Slovan Bratislava": {"espn_id": "521", "code": "SLO", "color": "#0095DA", "alt": "#FFFFFF", "country": "SVK", "league": "uefa.champions"},
    "Sparta Praha": {"espn_id": "495", "code": "SPA", "color": "#A30C2B", "alt": "#F7D117", "country": "CZE", "league": "uefa.champions"},
    "Sporting CP": {"espn_id": "2250", "code": "SCP", "color": "#008057", "alt": "#FFFFFF", "country": "POR", "league": "uefa.champions"},
    "Sturm Graz": {"espn_id": "2793", "code": "STU", "color": "#1E293B", "alt": "#FFFFFF", "country": "AUT", "league": "uefa.champions"},
    "VfB Stuttgart": {"espn_id": "134", "code": "VFB", "color": "#E32219", "alt": "#FFFFFF", "country": "GER", "league": "uefa.champions"},
    "Union SG": {"espn_id": "5807", "code": "USG", "color": "#F7D117", "alt": "#0046AD", "country": "BEL", "league": "uefa.champions"},
    "Viking FK": {"espn_id": "510", "code": "VIK", "color": "#002B5C", "alt": "#FFFFFF", "country": "NOR", "league": "uefa.champions"},
    "Villarreal": {"espn_id": "102", "code": "VIL", "color": "#F5C400", "alt": "#005187", "country": "ESP", "league": "uefa.champions"},
    "Young Boys": {"espn_id": "2722", "code": "YB", "color": "#FFCC00", "alt": "#000000", "country": "SUI", "league": "uefa.champions"},
}


ALIASES: Dict[str, str] = {
    # EPL variations
    "afc bournemouth": "Bournemouth",
    "bournemouth": "Bournemouth",
    "brighton hove albion": "Brighton",
    "brighton and hove albion": "Brighton",
    "brighton": "Brighton",
    "coventry": "Coventry",
    "coventry city": "Coventry",
    "c palace": "Crystal Palace",
    "crystal palace": "Crystal Palace",
    "hull": "Hull City",
    "hull city": "Hull City",
    "ipswich": "Ipswich Town",
    "ipswich town": "Ipswich Town",
    "leeds": "Leeds United",
    "leeds united": "Leeds United",
    "leicester": "Leicester City",
    "leicester city": "Leicester City",
    "man city": "Man City",
    "manchester city": "Man City",
    "man utd": "Man Utd",
    "man united": "Man Utd",
    "manchester united": "Man Utd",
    "newcastle": "Newcastle",
    "newcastle united": "Newcastle",
    "nott m forest": "Nott'm Forest",
    "nottm forest": "Nott'm Forest",
    "nottingham forest": "Nott'm Forest",
    "spurs": "Tottenham",
    "tottenham": "Tottenham",
    "tottenham hotspur": "Tottenham",
    "west ham": "West Ham",
    "west ham united": "West Ham",
    "wolves": "Wolves",
    "wolverhampton": "Wolves",
    "wolverhampton wanderers": "Wolves",

    # UCL variations
    "roma": "AS Roma",
    "as roma": "AS Roma",
    "atleti": "Atletico Madrid",
    "atletico": "Atletico Madrid",
    "atletico madrid": "Atletico Madrid",
    "club atletico de madrid": "Atletico Madrid",
    "bayern": "Bayern Munich",
    "bayern munchen": "Bayern Munich",
    "bayern munich": "Bayern Munich",
    "fc bayern munchen": "Bayern Munich",
    "bodo glimt": "Bodo/Glimt",
    "bod glimt": "Bodo/Glimt",
    "b dortmund": "Borussia Dortmund",
    "dortmund": "Borussia Dortmund",
    "borussia dortmund": "Borussia Dortmund",
    "gnk dinamo": "Dinamo Zagreb",
    "dinamo zagreb": "Dinamo Zagreb",
    "frankfurt": "Eintracht Frankfurt",
    "eintracht frankfurt": "Eintracht Frankfurt",
    "porto": "FC Porto",
    "fc porto": "FC Porto",
    "fenerbahce": "Fenerbahce",
    "feyenoord": "Feyenoord",
    "feyenoord rotterdam": "Feyenoord",
    "inter": "Inter Milan",
    "internazionale": "Inter Milan",
    "inter milan": "Inter Milan",
    "fc internazionale milano": "Inter Milan",
    "lask": "LASK",
    "lask linz": "LASK",
    "leverkusen": "Bayer Leverkusen",
    "bayer leverkusen": "Bayer Leverkusen",
    "bayer 04 leverkusen": "Bayer Leverkusen",
    "milan": "AC Milan",
    "ac milan": "AC Milan",
    "psv": "PSV Eindhoven",
    "psv eindhoven": "PSV Eindhoven",
    "paris": "PSG",
    "psg": "PSG",
    "paris saint germain": "PSG",
    "paris sg": "PSG",
    "leipzig": "RB Leipzig",
    "rb leipzig": "RB Leipzig",
    "betis": "Real Betis",
    "real betis": "Real Betis",
    "salzburg": "RB Salzburg",
    "rb salzburg": "RB Salzburg",
    "fc salzburg": "RB Salzburg",
    "sabah": "Sabah FK",
    "sabah fk": "Sabah FK",
    "shakhtar": "Shakhtar Donetsk",
    "shakhtar donetsk": "Shakhtar Donetsk",
    "slavia prague": "Slavia Praha",
    "slavia praha": "Slavia Praha",
    "s bratislava": "Slovan Bratislava",
    "slovan bratislava": "Slovan Bratislava",
    "sparta prague": "Sparta Praha",
    "sparta praha": "Sparta Praha",
    "sporting": "Sporting CP",
    "sporting cp": "Sporting CP",
    "sporting lisbon": "Sporting CP",
    "stuttgart": "VfB Stuttgart",
    "vfb stuttgart": "VfB Stuttgart",
    "viking": "Viking FK",
    "viking fk": "Viking FK",
}

for canonical in TEAM_META:
    ALIASES[_slug(canonical)] = canonical


def normalize_team(raw_name: str) -> str:
    if not raw_name:
        return ""
    s = _slug(raw_name)
    if s in ALIASES:
        return ALIASES[s]
    # Handle Norwegian ø -> o explicitly
    s_alt = _slug(raw_name.replace("ø", "o").replace("Ø", "O"))
    if s_alt in ALIASES:
        return ALIASES[s_alt]
    return raw_name.strip()


def get_team_info(team_name: str) -> dict:
    canon = normalize_team(team_name)
    meta = TEAM_META.get(canon)
    if meta:
        espn_id = meta.get("espn_id", "")
        logo = f"https://a.espncdn.com/i/teamlogos/soccer/500/{espn_id}.png" if espn_id else ""
        return {
            "name": canon,
            "code": meta["code"],
            "espn_id": espn_id,
            "color": meta["color"],
            "alt_color": meta["alt"],
            "country": meta["country"],
            "default_league": meta["league"],
            "logo": logo,
        }
    code = "".join(w[0] for w in canon.split()[:3]).upper() or canon[:3].upper()
    if len(code) < 3:
        code = canon[:3].upper()
    return {
        "name": canon,
        "code": code,
        "espn_id": "",
        "color": "#3B82F6",
        "alt_color": "#FFFFFF",
        "country": "EUR",
        "default_league": "uefa.champions",
        "logo": "",
    }
