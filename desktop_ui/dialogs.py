"""
Native PySide6 Dialogs for FootyQuant Pro 2026:
  1. MatchDeepPopupDialog — All-in-One Popup Command Center when clicking/double-clicking any match!
     Consolidates ALL predictions & deep analytics in one dedicated popup window:
       • Executive Summary (1X2, Exact Score, Over/Under, BTTS, Asian Handicap, Corners, Cards, Referee)
       • 4-Line Positional Player Form (GK • Defenders • Midfielders • Forwards) + Interactive Referee Picker
       • 12 World-Class Probabilistic & ML Algorithms Council + 6x6 Exact Score Heatmap + Radar
       • Reputable Press & Expert Media Intelligence (BBC Sport, Sky Sports, The Guardian, ESPN, VnExpress)
       • Interactive 2D Tactical Pitch & Live 90-Minute Match Simulator
  2. HelpDialog (F1) — Comprehensive Guide to all 12 World-Class Algorithms & Press Intelligence.
  3. MobileQRInstallerDialog — Local Wi-Fi QR Installer for Android & iOS.
"""
from __future__ import annotations

import html as _html
import random
import socket
import threading
import webbrowser
from http.server import ThreadingHTTPServer
from typing import Any, Dict, List, Optional

import qrcode
from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from backend.engine import FootballProbabilityEngine
from backend.press_intel import fetch_and_translate_full_article, make_google_translate_web_url
from backend.server import FootyQuantRequestHandler, reload_engine

from .table_utils import (
    GITHUB_PAGES_IPHONE_URL,
    GITHUB_REPO_URL,
    autofit_table_columns,
    configure_readable_table,
)
from .widgets import (
    AlgorithmCouncilChartWidget,
    PeriodGoalIntensityWidget,
    PositionalDuelAndSetPieceWidget,
    ScoreHeatmap6x6Widget,
    TacticalPitch2DWidget,
    TacticalRadar5Widget,
)


ROLE_VI = {
    "GK": "Thủ môn", "LB": "Hậu vệ trái", "RB": "Hậu vệ phải", "CB": "Trung vệ",
    "LWB": "Chạy cánh trái", "RWB": "Chạy cánh phải", "CDM": "Tiền vệ trụ",
    "CM": "Tiền vệ trung tâm", "LM": "Tiền vệ trái", "RM": "Tiền vệ phải",
    "CAM": "Hộ công", "AM": "Hộ công", "LW": "Tiền đạo trái", "RW": "Tiền đạo phải", "ST": "Trung phong",
}


# ==============================================================================
# 1. ALL-IN-ONE MATCH DEEP ANALYTICS POPUP WINDOW
# ==============================================================================
class MatchDeepPopupDialog(QDialog):
    """
    Dedicated Pro Popup Window triggered when clicking '🔍 Mở Popup Phân Tích Chi Tiết'
    or double-clicking any match row in the daily table.
    """

    def __init__(
        self,
        pred: dict,
        engine: FootballProbabilityEngine,
        actual_match: Optional[dict] = None,
        parent: QWidget | None = None,
        initial_tab: int = 0,
    ) -> None:
        super().__init__(parent)
        self.pred = pred
        self.engine = engine
        self.actual_match = actual_match

        home = pred["home_team"]
        away = pred["away_team"]
        lg_name = "Ngoại Hạng Anh" if pred["league_id"] == "EPL" else "Cúp C1 Châu Âu"
        self.setWindowTitle(f"📊 Phân Tích Chuyên Sâu Toàn Diện: {home} vs {away} ({lg_name})")
        self.resize(1320, 840)
        self.setMinimumSize(1060, 680)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # 1. TOP BROADCAST HERO HEADER (Shows 1X2, xG, Corners, Cards, Consensus & Risk at a glance!)
        hero = QFrame()
        hero.setObjectName("HeroCardPrimary")
        h_lay = QVBoxLayout(hero)
        h_lay.setContentsMargins(16, 12, 16, 12)
        h_lay.setSpacing(8)

        top_row = QHBoxLayout()
        score_prefix = ""
        if actual_match and actual_match.get("status") == "FINISHED" and actual_match.get("home_goals") is not None:
            score_prefix = f" [KQ THỰC: {actual_match['home_goals']} - {actual_match['away_goals']}] "

        self.lbl_hero_title = QLabel(
            f"⚽ {home.upper()}  vs  {away.upper()}{score_prefix}   •   {lg_name.upper()}"
        )
        self.lbl_hero_title.setStyleSheet("font-size: 17px; font-weight: 900; color: #FACC15;")
        top_row.addWidget(self.lbl_hero_title)
        top_row.addStretch(1)

        rec = pred["recommendation"]
        best_mkt = rec.get("best_market_bet", rec["pick_label"])
        lbl_badge = QLabel(
            f"★ CHỐT: {rec['pick_label'].upper()}  |  💎 SÁNG NHẤT: {best_mkt}  |  ĐỒNG THUẬN: {rec['consensus']} ({rec['confidence']}%)"
        )
        lbl_badge.setStyleSheet(
            "background-color: #059669; color: #FFFFFF; font-weight: 900; font-size: 12px; "
            "padding: 5px 12px; border-radius: 6px;"
        )
        top_row.addWidget(lbl_badge)
        h_lay.addLayout(top_row)

        # 6 Instant Pill Metrics across the Hero Header (1X2, xG, Top Score, O/U & BTTS, Corners, Cards)
        td = pred.get("tactical_deep", {})
        cn = td.get("corners", {})
        cd = td.get("cards_and_fouls", {})
        p = pred["ensemble_probs"]
        m = pred["markets"]

        pills_grid = QGridLayout()
        pills_grid.setSpacing(8)
        quick_metrics = [
            ("XÁC SUẤT THẮNG - HÒA - THUA", f"{pred['home_info']['code']} {p['home']*100:.1f}%  •  Hòa {p['draw']*100:.1f}%  •  {pred['away_info']['code']} {p['away']*100:.1f}%", "#6EE7B7"),
            ("BÀN THẮNG KỲ VỌNG (xG) & TÀI XỈU", f"xG: {pred['expected_goals']['home']:.2f} - {pred['expected_goals']['away']:.2f} (Tổng {pred['expected_goals']['total']:.2f})  •  Tài 2.5: {m['over_25']*100:.0f}%", "#38BDF8"),
            ("TỈ SỐ SÁNG NHẤT & KÈO KÉP", f"Tỉ số: {rec['top_score']} ({rec['top_score_prob']*100:.1f}%)  •  1X: {m['double_chance_1x']*100:.0f}% | X2: {m['double_chance_x2']*100:.0f}%", "#FDE047"),
            ("DỰ BÁO PHẠT GÓC (CORNERS)", f"{cn.get('expected_total', 10.0):.1f} góc ({cn.get('expected_home', 5.2):.1f} - {cn.get('expected_away', 4.8):.1f})  •  Tài 9.5 góc: {cn.get('over_95', 0.5)*100:.0f}%", "#A7F3D0"),
            ("DỰ BÁO THẺ PHẠT & TRỌNG TÀI", f"{cd.get('expected_yellow_total', 4.1):.2f} thẻ vàng  •  Tài 3.5 thẻ: {cd.get('over_35_cards', 0.5)*100:.0f}%  •  Thẻ đỏ: {cd.get('red_card_prob', 0.12)*100:.0f}%", "#FDBA74"),
            ("TÍN HIỆU BÁO CHÍ QUỐC TẾ", f"{pred.get('press_digest', {}).get('home_articles_count', 0) + pred.get('press_digest', {}).get('away_articles_count', 0)} bài phân tích (Chủ {pred.get('press_digest', {}).get('home_sentiment', 0):+.2f} vs Khách {pred.get('press_digest', {}).get('away_sentiment', 0):+.2f})", "#DDD6FE"),
        ]
        for idx, (k_lbl, v_lbl, col_hex) in enumerate(quick_metrics):
            box = QFrame()
            box.setObjectName("Card")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(10, 6, 10, 6)
            bl.setSpacing(1)
            lk = QLabel(k_lbl)
            lk.setWordWrap(True)
            lk.setStyleSheet("font-size: 9.5px; color: #94A3B8; font-weight: 800;")
            lv = QLabel(v_lbl)
            lv.setWordWrap(True)
            lv.setStyleSheet(f"font-size: 12px; color: {col_hex}; font-weight: 800;")
            bl.addWidget(lk)
            bl.addWidget(lv)
            pills_grid.addWidget(box, idx // 3, idx % 3)
        h_lay.addLayout(pills_grid)
        root.addWidget(hero)

        # 2. POPUP SUB-TABS (5 Deep Views inside the single Popup!)
        self.sub_tabs = QTabWidget()
        self.sub_tabs.addTab(self._build_subtab_all_markets(), "🎯 Tổng Hợp Mọi Kèo & Tỉ Số 6×6")
        self.sub_tabs.addTab(self._build_subtab_players_corners_cards(), "🧤 22 Cầu Thủ (4 Tuyến) • Góc • Thẻ & Trọng Tài")
        self.sub_tabs.addTab(self._build_subtab_12_algorithms(), "⚖️ Hội Đồng 14 Thuật Toán Tự Hiệu Chỉnh")
        self.sub_tabs.addTab(self._build_subtab_press_media(), "📰 Báo Chí Quốc Tế (Đã Dịch Tiếng Việt)")
        self.sub_tabs.addTab(self._build_subtab_2d_simulator(), "🏟️ Sân 2D & Mô Phỏng 90 Phút")
        self.sub_tabs.setCurrentIndex(initial_tab)
        root.addWidget(self.sub_tabs, stretch=1)

        # Footer close button
        foot = QHBoxLayout()
        lbl_tip = QLabel("💡 Dữ liệu kết hợp 6 tệp JSON đa mùa + Thống kê 22 cầu thủ đá chính + BBC/Sky/Guardian/ESPN/VnExpress")
        lbl_tip.setStyleSheet("color: #94A3B8; font-size: 11.5px;")
        foot.addWidget(lbl_tip)
        foot.addStretch(1)
        btn_close = QPushButton("✖ Đóng Cửa Sổ Chi Tiết")
        btn_close.setObjectName("PrimaryBtn")
        btn_close.clicked.connect(self.accept)
        foot.addWidget(btn_close)
        root.addLayout(foot)

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        if hasattr(self, "popup_pitch"):
            self.popup_pitch.stop_simulation()
        super().closeEvent(event)

    # ------------------------------------------------------------------
    # SUB-TAB 1: ALL PREDICTION MARKETS, REASONS & 6x6 HEATMAP
    # ------------------------------------------------------------------
    def _build_subtab_all_markets(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(10)

        # Left: Executive Narrative + Unified Table of ALL Predictions (Result, O/U, Handicap, Corners, Cards)
        left = QFrame()
        left.setObjectName("Card")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(12, 10, 12, 10)

        nar = self.pred.get("narrative", {})
        lbl_h = QLabel(f"🧠 Kết luận tổng hợp: {nar.get('headline', '')}")
        lbl_h.setWordWrap(True)
        lbl_h.setStyleSheet("font-size: 13.5px; font-weight: 800; color: #FACC15;")
        ll.addWidget(lbl_h)

        reasons_txt = "\n".join(f"✔ {r}" for r in nar.get("reasons", []))
        txt_r = QPlainTextEdit()
        txt_r.setReadOnly(True)
        txt_r.setMaximumHeight(125)
        txt_r.setStyleSheet("background: #0B1120; color: #E2E8F0; font-family: 'Segoe UI'; font-size: 12px;")
        txt_r.setPlainText(reasons_txt)
        ll.addWidget(txt_r)

        tbl = QTableWidget(14, 3)
        tbl.setHorizontalHeaderLabels(["Danh Mục Dự Đoán", "Xác Suất / Mốc Dự Báo", "Khuyến Nghị Chuyên Môn"])
        configure_readable_table(
            tbl,
            sortable=False,
            wrap_cols=(2,),
            min_widths={0: 235, 1: 230, 2: 300},
            max_single_line_width=320,
        )

        m = self.pred["markets"]
        td = self.pred.get("tactical_deep", {})
        cn = td.get("corners", {})
        cd = td.get("cards_and_fouls", {})
        p = self.pred["ensemble_probs"]
        fo = self.pred["fair_odds"]

        rows = [
            ("🏆 Kết quả Thắng - Hòa - Thua (1X2)", f"{p['home']*100:.1f}% - {p['draw']*100:.1f}% - {p['away']*100:.1f}%", self.pred["recommendation"]["pick_label"]),
            ("🛡️ Kèo Kép An Toàn (1X / X2)", f"1X: {m['double_chance_1x']*100:.1f}%  |  X2: {m['double_chance_x2']*100:.1f}%", "Kèo an toàn tỷ lệ thắng lịch sử ~79%"),
            ("⚖️ Kèo Chấp Châu Á (Handicap)", f"Chủ -0.5: {m['ah_home_minus_05']*100:.1f}%  |  Chủ -1.5: {m['ah_home_minus_15']*100:.1f}%", "Xác suất thắng cách biệt bàn thắng"),
            ("⚽ Bàn thắng Tài/Xỉu 1.5", f"Tài 1.5: {m['over_15']*100:.1f}%  |  Xỉu 1.5: {m['under_15']*100:.1f}%", "Từ 2 bàn trở lên" if m["over_15"] >= 0.70 else "Thế trận chặt"),
            ("⚽ Bàn thắng Tài/Xỉu 2.5 (Kèo chính)", f"Tài 2.5: {m['over_25']*100:.1f}%  |  Xỉu 2.5: {m['under_25']*100:.1f}%", self.pred["recommendation"]["ou_pick"]),
            ("⚽ Bàn thắng Tài/Xỉu 3.5", f"Tài 3.5: {m['over_35']*100:.1f}%  |  Xỉu 3.5: {m['under_35']*100:.1f}%", "Kịch bản mưa bàn thắng ≥4 bàn"),
            ("🔁 Cả 2 đội cùng ghi bàn (BTTS)", f"Có: {m['btts_yes']*100:.1f}%  |  Không: {m['btts_no']*100:.1f}%", self.pred["recommendation"]["btts_pick"]),
            ("🚩 Tổng Phạt Góc Dự Kiến", f"{cn.get('expected_total', 10):.2f} góc ({cn.get('expected_home', 5.2):.1f} - {cn.get('expected_away', 4.8):.1f})", cn.get("verdict", "")),
            ("🚩 Kèo Tài Góc 8.5 • 9.5 • 10.5", f"O8.5: {cn.get('over_85',0)*100:.0f}% • O9.5: {cn.get('over_95',0)*100:.0f}% • O10.5: {cn.get('over_105',0)*100:.0f}%", "Tính từ tần suất leo biên của hậu vệ & tiền đạo cánh"),
            ("🚩 Đội Nhiều Phạt Góc Hơn", f"Chủ: {cn.get('home_more_corners_prob',0.5)*100:.1f}%  |  Khách: {cn.get('away_more_corners_prob',0.4)*100:.1f}%", "Ưu thế ép biên & dứt điểm bị cản phá"),
            ("🟨 Tổng Thẻ Vàng Dự Kiến", f"{cd.get('expected_yellow_total', 4.1):.2f} thẻ ({cd.get('expected_yellow_home', 1.9):.2f} - {cd.get('expected_yellow_away', 2.2):.2f})", cd.get("verdict", "")),
            ("🟨 Kèo Tài Thẻ 3.5 • 4.5 • 5.5", f"O3.5: {cd.get('over_35_cards',0)*100:.0f}% • O4.5: {cd.get('over_45_cards',0)*100:.0f}% • O5.5: {cd.get('over_55_cards',0)*100:.0f}%", f"Trọng tài: {td.get('referee', {}).get('name', 'Tiêu chuẩn')}"),
            ("🟥 Nguy Cơ Xuất Hiện Thẻ Đỏ", f"{cd.get('red_card_prob', 0.12)*100:.1f}%", "Cảnh báo va chạm nóng!" if cd.get("red_card_prob", 0) >= 0.18 else "Mức rủi ro bình thường"),
            ("💹 Tỉ Lệ Odds Chuẩn Công Bằng (Fair Odds)", f"1: {fo['home']}   |   X: {fo['draw']}   |   2: {fo['away']}", "Nếu nhà cái ra Odds cao hơn mức này là Kèo Thơm (Value Bet)"),
        ]
        for r_i, (c0, c1, c2) in enumerate(rows):
            tbl.setItem(r_i, 0, QTableWidgetItem(c0))
            it1 = QTableWidgetItem(c1)
            it1.setForeground(QColor("#6EE7B7"))
            it1.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            tbl.setItem(r_i, 1, it1)
            tbl.setItem(r_i, 2, QTableWidgetItem(c2))
        autofit_table_columns(tbl)
        ll.addWidget(tbl, stretch=1)
        lay.addWidget(left, stretch=13)

        # Right: 6x6 Scoreline Heatmap + 15-Min Period Goal Intensity
        right = QFrame()
        right.setObjectName("Card")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(10, 10, 10, 10)
        top6 = "  |  ".join(f"{s['score']} ({s['prob']*100:.1f}%)" for s in self.pred["top_exact_scores"][:5])
        lbl_ts = QLabel(f"🎯 Ma Trận 36 Tỉ Số Chính Xác (Top 5: {top6})")
        lbl_ts.setStyleSheet("color: #38BDF8; font-weight: 800;")
        rl.addWidget(lbl_ts)

        hm = ScoreHeatmap6x6Widget()
        hm.set_prediction(self.pred)
        rl.addWidget(hm, stretch=3)

        pc = PeriodGoalIntensityWidget()
        pc.set_prediction(self.pred)
        rl.addWidget(pc, stretch=2)
        lay.addWidget(right, stretch=10)
        return w

    # ------------------------------------------------------------------
    # SUB-TAB 2: 22 PLAYERS (GK / DEF / MID / FWD), CORNERS, CARDS & REFEREE
    # ------------------------------------------------------------------
    def _build_subtab_players_corners_cards(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        top_bar = QHBoxLayout()
        self.lbl_pop_ref = QLabel("")
        self.lbl_pop_ref.setStyleSheet("color: #FACC15; font-weight: 800;")
        top_bar.addWidget(self.lbl_pop_ref, stretch=1)

        top_bar.addWidget(QLabel("⚖️ Đổi Trọng tài bắt chính:"))
        self.cmb_pop_ref = QComboBox()
        self.cmb_pop_ref.setMinimumWidth(240)
        self.cmb_pop_ref.addItem("Tự động (Theo trận / TB Giải)", "")
        for r_nm, r_obj in sorted(self.engine.referee_profiles.items(), key=lambda kv: -kv[1]["matches"]):
            self.cmb_pop_ref.addItem(f"[{r_obj['competition']}] {r_nm} ({r_obj['avg_yellow']} thẻ/trận)", r_nm)
        self.cmb_pop_ref.currentIndexChanged.connect(self._recalc_popup_referee)
        top_bar.addWidget(self.cmb_pop_ref)

        top_bar.addWidget(QLabel("Lọc tuyến:"))
        self.cmb_pop_line = QComboBox()
        self.cmb_pop_line.addItem("Tất cả 22 cầu thủ", "ALL")
        self.cmb_pop_line.addItem("🧤 Tuyến Thủ Môn", "GK")
        self.cmb_pop_line.addItem("🛡️ Tuyến Hậu Vệ", "DEF")
        self.cmb_pop_line.addItem("⚙️ Tuyến Tiền Vệ", "MID")
        self.cmb_pop_line.addItem("⚡ Tuyến Tiền Đạo", "FWD")
        self.cmb_pop_line.addItem("🟨 Nguy cơ nhận thẻ cao nhất", "CARD")
        self.cmb_pop_line.currentIndexChanged.connect(self._populate_popup_players_table)
        top_bar.addWidget(self.cmb_pop_line)
        lay.addLayout(top_bar)

        self.pop_duel_widget = PositionalDuelAndSetPieceWidget()
        self.pop_duel_widget.setMaximumHeight(215)
        lay.addWidget(self.pop_duel_widget)

        self.tbl_pop_players = QTableWidget(0, 8)
        self.tbl_pop_players.setHorizontalHeaderLabels([
            "CLB", "Tuyến", "Vị Trí", "Cầu Thủ", "Điểm P.Độ", "Thống Kê Mùa Này", "Nguy Cơ Thẻ", "Cách Thi Đấu & Tác Động Góc / Thẻ / Bàn"
        ])
        configure_readable_table(
            self.tbl_pop_players,
            sortable=False,
            wrap_cols=(7,),
            min_widths={0: 115, 1: 95, 2: 145, 3: 165, 4: 115, 5: 200, 6: 92, 7: 320},
            max_single_line_width=280,
        )
        lay.addWidget(self.tbl_pop_players, stretch=1)

        self._refresh_popup_referee_view()
        return w

    def _recalc_popup_referee(self) -> None:
        ref_nm = str(self.cmb_pop_ref.currentData() or "") or None
        self.pred["tactical_deep"] = self.engine.analyze_players_corners_cards_referee(
            home=self.pred["home_team"],
            away=self.pred["away_team"],
            league_id=self.pred["league_id"],
            home_lineup=self.pred["lineups"]["home"],
            away_lineup=self.pred["lineups"]["away"],
            referee_name=ref_nm,
        )
        self._refresh_popup_referee_view()

    def _refresh_popup_referee_view(self) -> None:
        td = self.pred.get("tactical_deep", {})
        ref = td.get("referee", {})
        cd = td.get("cards_and_fouls", {})
        cn = td.get("corners", {})
        self.lbl_pop_ref.setText(
            f"⚖️ {ref.get('name', '')} ({ref.get('style', '')})  •  "
            f"Dự kiến: {cn.get('expected_total', 0):.1f} Phạt góc | {cd.get('expected_yellow_total', 0):.2f} Thẻ vàng | "
            f"Thẻ đỏ: {cd.get('red_card_prob', 0)*100:.0f}%"
        )
        self.pop_duel_widget.set_prediction(self.pred)
        self._populate_popup_players_table()

    def _populate_popup_players_table(self) -> None:
        td = self.pred.get("tactical_deep", {})
        ref_mult = float((td.get("referee") or {}).get("strictness_mult", 1.0))
        flt = str(self.cmb_pop_line.currentData() or "ALL")

        rows = []
        for team_nm, is_h, lu in [
            (self.pred["home_team"], True, self.pred["lineups"]["home"]),
            (self.pred["away_team"], False, self.pred["lineups"]["away"]),
        ]:
            for pl in lu.get("starters", []):
                if flt in ("GK", "DEF", "MID", "FWD") and pl.get("line_unit") != flt:
                    continue
                cp = min(0.68, float(pl.get("card_risk", 0.14)) * ref_mult)
                rows.append((team_nm, is_h, pl, cp))

        if flt == "CARD":
            rows.sort(key=lambda x: x[3], reverse=True)
            rows = rows[:12]

        self.tbl_pop_players.setRowCount(len(rows))
        for i, (team_nm, is_h, pl, cp) in enumerate(rows):
            it_c = QTableWidgetItem(team_nm)
            it_c.setForeground(QColor("#6EE7B7") if is_h else QColor("#7DD3FC"))
            self.tbl_pop_players.setItem(i, 0, it_c)
            self.tbl_pop_players.setItem(i, 1, QTableWidgetItem(pl.get("line_vi", "")))
            rc = pl.get("tactical_role", "")
            self.tbl_pop_players.setItem(i, 2, QTableWidgetItem(f"{ROLE_VI.get(rc, rc)} ({rc})"))
            self.tbl_pop_players.setItem(i, 3, QTableWidgetItem(f"#{pl.get('jersey', '')} {pl.get('name', '')}"))
            rt = float(pl.get("rating", 7.0))
            it_r = QTableWidgetItem(f"{rt:.2f} ({pl.get('form_badge', '')})")
            it_r.setForeground(QColor("#10B981") if rt >= 7.3 else QColor("#FACC15"))
            self.tbl_pop_players.setItem(i, 4, it_r)
            self.tbl_pop_players.setItem(i, 5, QTableWidgetItem(pl.get("key_stat_text", "")))
            it_cp = QTableWidgetItem(f"{cp*100:.0f}%")
            it_cp.setForeground(QColor("#F87171") if cp >= 0.28 else QColor("#FBBF24"))
            self.tbl_pop_players.setItem(i, 6, it_cp)
            self.tbl_pop_players.setItem(i, 7, QTableWidgetItem(pl.get("style_note", "")))
        autofit_table_columns(self.tbl_pop_players)

    # ------------------------------------------------------------------
    # SUB-TAB 3: 12 WORLD-CLASS ALGORITHMS & RADAR
    # ------------------------------------------------------------------
    def _build_subtab_12_algorithms(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        top = QSplitter(Qt.Orientation.Horizontal)
        ac = AlgorithmCouncilChartWidget()
        ac.set_prediction(self.pred)
        top.addWidget(ac)

        rd = TacticalRadar5Widget()
        rd.set_prediction(self.pred)
        top.addWidget(rd)
        top.setStretchFactor(0, 15)
        top.setStretchFactor(1, 9)
        lay.addWidget(top, stretch=1)

        algos = self.pred.get("algorithms_breakdown", [])
        tbl = QTableWidget(len(algos), 6)
        tbl.setHorizontalHeaderLabels(["Mô Hình Toán Học / AI Quốc Tế", "Trọng Số", "Chủ", "Hòa", "Khách", "Nguyên Lý & Thông Số"])
        configure_readable_table(
            tbl,
            sortable=False,
            wrap_cols=(5,),
            min_widths={0: 235, 1: 78, 2: 68, 3: 68, 4: 68, 5: 380},
            max_single_line_width=310,
        )
        for i, a in enumerate(algos):
            tbl.setItem(i, 0, QTableWidgetItem(a["name"]))
            tbl.setItem(i, 1, QTableWidgetItem(f"{int(round(a['weight']*100))}%"))
            tbl.setItem(i, 2, QTableWidgetItem(f"{a['home']*100:.1f}%"))
            tbl.setItem(i, 3, QTableWidgetItem(f"{a['draw']*100:.1f}%"))
            tbl.setItem(i, 4, QTableWidgetItem(f"{a['away']*100:.1f}%"))
            tbl.setItem(i, 5, QTableWidgetItem(f"{a.get('short_explain', '')} [{a.get('tech_detail', '')}]"))
        autofit_table_columns(tbl)
        lay.addWidget(tbl, stretch=1)
        return w

    # ------------------------------------------------------------------
    # SUB-TAB 4: REPUTABLE INTERNATIONAL & VN PRESS INTELLIGENCE (AUTO-TRANSLATED TO VIETNAMESE!)
    # ------------------------------------------------------------------
    def _build_subtab_press_media(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(10)

        pd = self.pred.get("press_digest", {})
        hdr = QFrame()
        hdr.setObjectName("Card")
        hl = QVBoxLayout(hdr)
        hl.setContentsMargins(14, 10, 14, 10)

        top_hdr_row = QHBoxLayout()
        lbl1 = QLabel(
            f"📰 BÁO CHÍ QUỐC TẾ & VN — ĐÃ TỰ ĐỘNG DỊCH TIẾNG VIỆT (Cập nhật: {pd.get('updated_at_local', '--')})"
        )
        lbl1.setStyleSheet("color: #38BDF8; font-weight: 900; font-size: 13px;")
        top_hdr_row.addWidget(lbl1, stretch=1)

        top_hdr_row.addWidget(QLabel("Chế độ ngôn ngữ:"))
        self.cmb_pop_press_lang = QComboBox()
        self.cmb_pop_press_lang.addItem("🇻🇳 Bản dịch Tiếng Việt (Mặc định)", "vi")
        self.cmb_pop_press_lang.addItem("🇻🇳 + 🇬🇧 Song ngữ Việt - Anh", "bi")
        self.cmb_pop_press_lang.addItem("🇬🇧 Nguyên bản Tiếng Anh", "orig")
        self.cmb_pop_press_lang.currentIndexChanged.connect(self._populate_popup_press_rows)
        top_hdr_row.addWidget(self.cmb_pop_press_lang)
        hl.addLayout(top_hdr_row)

        lbl2 = QLabel(
            f"• {pd.get('media_verdict', '')}\n"
            f"• Tình hình lực lượng: {pd.get('personnel_note', '')}\n"
            f"💡 Nháy đúp vào dòng bất kỳ hoặc bấm '📖 Dịch & Đọc Toàn Bài' để đọc trọn vẹn bài báo bằng Tiếng Việt ngay trong phần mềm!"
        )
        lbl2.setWordWrap(True)
        lbl2.setStyleSheet("color: #E2E8F0; font-size: 12.2px;")
        hl.addWidget(lbl2)
        lay.addWidget(hdr)

        self._pop_press_articles = pd.get("articles", [])
        self.tbl_press = QTableWidget(len(self._pop_press_articles), 6)
        self.tbl_press.setHorizontalHeaderLabels([
            "Tờ Báo Uy Tín", "Trọng Tâm", "Tín Hiệu", "Tiêu Đề & Tóm Tắt (Tiếng Việt)", "Đọc Toàn Bài (Dịch Việt)", "Mở Web Dịch Việt"
        ])
        configure_readable_table(
            self.tbl_press,
            sortable=False,
            wrap_cols=(3,),
            min_widths={0: 145, 1: 120, 2: 140, 3: 390, 4: 150, 5: 135},
            max_single_line_width=280,
        )
        self.tbl_press.cellDoubleClicked.connect(self._on_pop_press_double_clicked)
        self._populate_popup_press_rows()
        lay.addWidget(self.tbl_press, stretch=1)
        return w

    def _populate_popup_press_rows(self) -> None:
        arts = self._pop_press_articles
        lang_mode = str(self.cmb_pop_press_lang.currentData() or "vi")
        self.tbl_press.setRowCount(len(arts))

        for i, art in enumerate(arts):
            self.tbl_press.setItem(i, 0, QTableWidgetItem(f"{art.get('outlet', '')}"))
            self.tbl_press.setItem(i, 1, QTableWidgetItem(art.get("focus", "")))
            s = float(art.get("sentiment", 0.0))
            inj_tag = " 🚑Lực lượng" if art.get("injury_alert") else ""
            s_txt = f"Tích cực ({s:+.2f}){inj_tag}" if s > 0.05 else (f"Cảnh báo ({s:+.2f}){inj_tag}" if s < -0.05 else f"Trung lập{inj_tag}")
            it_s = QTableWidgetItem(s_txt)
            it_s.setForeground(QColor("#6EE7B7") if s > 0.05 else (QColor("#FDA4AF") if s < -0.05 else QColor("#CBD5E1")))
            self.tbl_press.setItem(i, 2, it_s)

            t_orig = art.get("title", "")
            s_orig = art.get("summary", "")
            t_vi = art.get("title_vi") or t_orig
            s_vi = art.get("summary_vi") or s_orig

            if lang_mode == "orig":
                full_t = f"{t_orig}" + (f" — {s_orig}" if s_orig else "")
            elif lang_mode == "bi" and art.get("lang") != "vi":
                full_t = f"🇻🇳 {t_vi}" + (f" — {s_vi}" if s_vi else "") + f"\n🇬🇧 [Gốc] {t_orig}"
            else:
                prefix = "🇻🇳 " if art.get("lang") != "vi" else ""
                full_t = f"{prefix}{t_vi}" + (f" — {s_vi}" if s_vi else "")

            it_txt = QTableWidgetItem(full_t)
            it_txt.setToolTip(
                f"<div style='max-width:460px;'><b>🇻🇳 Tiếng Việt:</b> {_html.escape(t_vi)}<br>{_html.escape(s_vi)}"
                f"<hr><b>🇬🇧 Nguyên bản:</b> {_html.escape(t_orig)}</div>"
            )
            self.tbl_press.setItem(i, 3, it_txt)

            btn_read = QPushButton("📖 Dịch & Đọc Bài")
            btn_read.setObjectName("EmeraldBtn")
            btn_read.clicked.connect(lambda _=False, a_obj=art: self._open_in_app_article_reader(a_obj))
            self.tbl_press.setCellWidget(i, 4, btn_read)

            url = art.get("url", "")
            tr_url = art.get("translate_url") or make_google_translate_web_url(url, art.get("lang", "en"))
            btn_open = QPushButton("🌐 Web Tiếng Việt")
            if tr_url:
                btn_open.clicked.connect(lambda _=False, u=tr_url: webbrowser.open(u))
            else:
                btn_open.setEnabled(False)
            self.tbl_press.setCellWidget(i, 5, btn_open)

        autofit_table_columns(self.tbl_press)

    def _on_pop_press_double_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._pop_press_articles):
            self._open_in_app_article_reader(self._pop_press_articles[row])

    def _open_in_app_article_reader(self, art: dict) -> None:
        dlg = PressArticleReaderDialog(art, self)
        dlg.exec()

    # ------------------------------------------------------------------
    # SUB-TAB 5: INTERACTIVE 2D PITCH & 90-MIN MATCH SIMULATOR
    # ------------------------------------------------------------------
    def _build_subtab_2d_simulator(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        ctrl = QHBoxLayout()
        self.lbl_pop_sim_score = QLabel("⏱️ CHỜ KHỞI TRANH (00')  •  TỈ SỐ: 0 - 0")
        self.lbl_pop_sim_score.setStyleSheet("font-size: 14px; font-weight: 900; color: #FACC15;")
        ctrl.addWidget(self.lbl_pop_sim_score, stretch=1)

        btn_sim = QPushButton("▶ Chạy Mô Phỏng 90 Phút Ngay")
        btn_sim.setObjectName("EmeraldBtn")
        btn_sim.clicked.connect(self._run_popup_sim)
        ctrl.addWidget(btn_sim)
        lay.addLayout(ctrl)

        self.popup_pitch = TacticalPitch2DWidget()
        self.popup_pitch.set_match_lineups(self.pred)
        lay.addWidget(self.popup_pitch, stretch=4)

        self.txt_pop_feed = QPlainTextEdit()
        self.txt_pop_feed.setReadOnly(True)
        self.txt_pop_feed.setMaximumHeight(115)
        self.txt_pop_feed.setPlainText("Bấm '▶ Chạy Mô Phỏng 90 Phút Ngay' để xem diễn biến trực quan trên sân 2D...")
        lay.addWidget(self.txt_pop_feed, stretch=1)

        self.popup_pitch.minuteTick.connect(
            lambda m, sc, toast: self.lbl_pop_sim_score.setText(f"🔴 PHÚT {m:02d}'  •  TỈ SỐ: {sc}  |  {toast}")
        )
        self.popup_pitch.eventOccurred.connect(
            lambda ev: self.txt_pop_feed.appendPlainText(f"Phút {ev['minute']:02d}' [{ev['score']}] {ev['text']}")
        )
        return w

    def _run_popup_sim(self) -> None:
        sim = self.engine.simulate_single_live_match(
            self.pred["home_team"],
            self.pred["away_team"],
            self.pred["lineups"]["home"],
            self.pred["lineups"]["away"],
            league_id=self.pred["league_id"],
            seed=random.randint(10000, 999999),
        )
        self.txt_pop_feed.clear()
        self.popup_pitch.start_simulation(sim, interval_ms=55)


# ==============================================================================
# 1B. IN-APP BILINGUAL VIETNAMESE PRESS ARTICLE READER & LIVE TRANSLATOR DIALOG
# ==============================================================================
class _FullArticleTranslateWorker(QThread):
    finishedDoc = Signal(dict)
    failedDoc = Signal(str)

    def __init__(self, article: dict) -> None:
        super().__init__()
        self._article = article

    def run(self) -> None:
        try:
            doc = fetch_and_translate_full_article(self._article)
            self.finishedDoc.emit(doc)
        except Exception as exc:
            self.failedDoc.emit(str(exc))


class PressArticleReaderDialog(QDialog):
    """
    Dedicated In-App Vietnamese Sports Press Reader & Full-Text Translator.
    Scrapes the full article from BBC Sport / Sky Sports / The Guardian / ESPN / VnExpress
    and displays a clean, ad-free Vietnamese translation (or Bilingual Vietnamese-English comparison).
    """

    def __init__(self, article: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._article = article
        self._doc: Optional[dict] = None
        self._mode: str = "vi"  # 'vi', 'bi', 'orig'
        self._font_px: int = 14
        self._worker: Optional[_FullArticleTranslateWorker] = None

        outlet = article.get("outlet", "Báo Thể Thao Quốc Tế")
        self.setWindowTitle(f"📖 Đọc & Dịch Toàn Văn Bài Báo Tiếng Việt — {outlet}")
        self.resize(940, 720)
        self.setMinimumSize(680, 520)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        # Header & Language Mode Switcher
        top_card = QFrame()
        top_card.setObjectName("HeroCardPrimary")
        tl = QVBoxLayout(top_card)
        tl.setContentsMargins(14, 10, 14, 10)
        tl.setSpacing(6)

        t_vi = article.get("title_vi") or article.get("title", "")
        self.lbl_title = QLabel(f"🇻🇳 {t_vi}")
        self.lbl_title.setWordWrap(True)
        self.lbl_title.setStyleSheet("font-size: 15.5px; font-weight: 900; color: #FACC15;")
        tl.addWidget(self.lbl_title)

        ctrl_row = QHBoxLayout()
        self.lbl_meta = QLabel(f"📰 {outlet}  •  🕒 Đang tải & dịch toàn bộ nội dung bài báo sang Tiếng Việt...")
        self.lbl_meta.setStyleSheet("color: #A7F3D0; font-weight: 700; font-size: 12px;")
        ctrl_row.addWidget(self.lbl_meta, stretch=1)

        self.btn_mode_vi = QPushButton("🇻🇳 Tiếng Việt Đầy Đủ")
        self.btn_mode_vi.setObjectName("EmeraldBtn")
        self.btn_mode_vi.clicked.connect(lambda: self._set_mode("vi"))
        ctrl_row.addWidget(self.btn_mode_vi)

        self.btn_mode_bi = QPushButton("🇻🇳 + 🇬🇧 Song Ngữ")
        self.btn_mode_bi.clicked.connect(lambda: self._set_mode("bi"))
        ctrl_row.addWidget(self.btn_mode_bi)

        self.btn_mode_orig = QPushButton("🇬🇧 Bản Gốc")
        self.btn_mode_orig.clicked.connect(lambda: self._set_mode("orig"))
        ctrl_row.addWidget(self.btn_mode_orig)

        btn_zoom_out = QPushButton("A-")
        btn_zoom_out.setMaximumWidth(38)
        btn_zoom_out.clicked.connect(lambda: self._change_font(-1))
        ctrl_row.addWidget(btn_zoom_out)

        btn_zoom_in = QPushButton("A+")
        btn_zoom_in.setMaximumWidth(38)
        btn_zoom_in.clicked.connect(lambda: self._change_font(1))
        ctrl_row.addWidget(btn_zoom_in)

        tl.addLayout(ctrl_row)
        lay.addWidget(top_card)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setStyleSheet(
            "background-color: #0F172A; color: #F1F5F9; border: 1px solid #1E293B; "
            "border-radius: 10px; padding: 14px;"
        )
        s_vi = article.get("summary_vi") or article.get("summary", "")
        self.browser.setHtml(
            f"<p style='color:#38BDF8;font-weight:700;'>⏳ Đang trích xuất và dịch toàn văn từ { _html.escape(outlet) }...</p>"
            f"<p style='font-size:14px;line-height:1.6;'>{ _html.escape(s_vi) }</p>"
        )
        lay.addWidget(self.browser, stretch=1)

        foot = QHBoxLayout()
        btn_copy = QPushButton("📋 Sao chép Bản Dịch Tiếng Việt")
        btn_copy.clicked.connect(self._copy_vi_text)
        foot.addWidget(btn_copy)

        url = article.get("url", "")
        tr_url = article.get("translate_url") or make_google_translate_web_url(url, article.get("lang", "en"))
        btn_web_vi = QPushButton("🌐 Mở Trang Web Đã Dịch Tiếng Việt Trên Trình Duyệt")
        if tr_url:
            btn_web_vi.clicked.connect(lambda: webbrowser.open(tr_url))
        else:
            btn_web_vi.setEnabled(False)
        foot.addWidget(btn_web_vi)

        if url and article.get("lang") != "vi":
            btn_web_en = QPushButton("🔗 Trang Gốc (EN)")
            btn_web_en.clicked.connect(lambda: webbrowser.open(url))
            foot.addWidget(btn_web_en)

        foot.addStretch(1)
        btn_close = QPushButton("✖ Đóng Trình Đọc Báo")
        btn_close.setObjectName("PrimaryBtn")
        btn_close.clicked.connect(self.accept)
        foot.addWidget(btn_close)
        lay.addLayout(foot)

        self._start_translation()

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        if self._worker and self._worker.isRunning():
            self._worker.wait(3500)
        super().closeEvent(event)

    def _start_translation(self) -> None:
        w = _FullArticleTranslateWorker(self._article)
        self._worker = w
        w.finishedDoc.connect(self._on_doc_ready)
        w.failedDoc.connect(self._on_doc_failed)
        w.start()

    def _on_doc_ready(self, doc: dict) -> None:
        self._doc = doc
        n_p = len(doc.get("paragraphs_vi", []))
        self.lbl_title.setText(f"🇻🇳 {doc.get('title_vi') or self._article.get('title', '')}")
        self.lbl_meta.setText(
            f"📰 {doc.get('outlet', '')}  •  ✔ Đã dịch đầy đủ {n_p} đoạn văn sang Tiếng Việt"
        )
        self._render_doc()

    def _on_doc_failed(self, err: str) -> None:
        self.lbl_meta.setText(f"⚠ Lưu ý tải toàn văn ({err}) — Hiển thị bản dịch tóm tắt có sẵn")

    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        for b, m in ((self.btn_mode_vi, "vi"), (self.btn_mode_bi, "bi"), (self.btn_mode_orig, "orig")):
            b.setObjectName("EmeraldBtn" if mode == m else "")
            b.style().unpolish(b)
            b.style().polish(b)
        self._render_doc()

    def _change_font(self, delta: int) -> None:
        self._font_px = max(12, min(22, self._font_px + delta))
        self._render_doc()

    def _copy_vi_text(self) -> None:
        if not self._doc:
            return
        lines = [self._doc.get("title_vi", ""), ""] + list(self._doc.get("paragraphs_vi", []))
        QGuiApplication.clipboard().setText("\n\n".join(lines))

    def _render_doc(self) -> None:
        if not self._doc:
            return
        doc = self._doc
        fpx = self._font_px
        takeaways = doc.get("takeaways_vi", [])
        tk_html = "".join(f"<li style='margin-bottom:5px;'>{_html.escape(t)}</li>" for t in takeaways)
        box_html = (
            f"<div style='background:#064E3B;border:1px solid #10B981;border-radius:8px;padding:10px 14px;margin-bottom:14px;'>"
            f"<div style='color:#FACC15;font-weight:800;font-size:{fpx}px;margin-bottom:4px;'>⚡ Tóm Tắt Điểm Nóng Chiến Thuật & Lực Lượng (Tiếng Việt):</div>"
            f"<ul style='margin:4px 0 0 16px;color:#ECFDF5;font-size:{max(12, fpx-1)}px;'>{tk_html}</ul></div>"
        )

        p_vi = doc.get("paragraphs_vi", [])
        p_or = doc.get("paragraphs_orig", [])

        body_parts = [box_html]
        if self._mode == "orig":
            body_parts.append(f"<h2 style='color:#38BDF8;font-size:{fpx+3}px;'>{_html.escape(doc.get('title_orig', ''))}</h2>")
            for p in p_or:
                body_parts.append(f"<p style='font-size:{fpx}px;line-height:1.65;color:#E2E8F0;margin-bottom:12px;'>{_html.escape(p)}</p>")
        elif self._mode == "bi":
            body_parts.append(
                f"<h2 style='color:#FACC15;font-size:{fpx+3}px;margin-bottom:2px;'>🇻🇳 {_html.escape(doc.get('title_vi', ''))}</h2>"
                f"<div style='color:#94A3B8;font-style:italic;font-size:{fpx-1}px;margin-bottom:14px;'>🇬🇧 {_html.escape(doc.get('title_orig', ''))}</div>"
            )
            for idx, pv in enumerate(p_vi):
                po = p_or[idx] if idx < len(p_or) else ""
                body_parts.append(
                    f"<div style='margin-bottom:14px;padding-bottom:10px;border-bottom:1px solid #1E293B;'>"
                    f"<div style='font-size:{fpx}px;line-height:1.65;color:#F8FAFC;font-weight:500;'>🇻🇳 {_html.escape(pv)}</div>"
                    + (f"<div style='font-size:{max(11, fpx-2)}px;line-height:1.5;color:#94A3B8;font-style:italic;margin-top:4px;'>🇬🇧 {_html.escape(po)}</div>" if po and po != pv else "")
                    + "</div>"
                )
        else:
            body_parts.append(f"<h2 style='color:#FACC15;font-size:{fpx+3}px;'>🇻🇳 {_html.escape(doc.get('title_vi', ''))}</h2>")
            if doc.get("lang") != "vi" and doc.get("title_orig"):
                body_parts.append(
                    f"<div style='color:#94A3B8;font-size:{max(11, fpx-2)}px;margin-bottom:12px;'>Tiêu đề gốc ({_html.escape(doc.get('outlet', ''))}): <i>{_html.escape(doc.get('title_orig', ''))}</i></div>"
                )
            for pv in p_vi:
                body_parts.append(f"<p style='font-size:{fpx}px;line-height:1.7;color:#F8FAFC;margin-bottom:12px;'>{_html.escape(pv)}</p>")

        self.browser.setHtml("".join(body_parts))


# ==============================================================================
# 2. LOCAL WI-FI MOBILE QR SERVER & DIALOG
# ==============================================================================
def _get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def _make_qr_pixmap(url: str, size: int = 230) -> QPixmap:
    qr = qrcode.QRCode(border=2, box_size=8)
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)

    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(QColor("#FFFFFF"))
    p = QPainter(img)
    cell = size / max(1, n)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#0B1120"))
    for r in range(n):
        for c in range(n):
            if matrix[r][c]:
                p.drawRect(int(c * cell), int(r * cell), int(cell) + 1, int(cell) + 1)
    p.end()
    return QPixmap.fromImage(img)


class MobileWifiBridgeServer:
    def __init__(self, port: int = 8765) -> None:
        self.port = port
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> str:
        if self._httpd is None:
            reload_engine(force_sync=False)
            for p_try in (self.port, 8766, 8788):
                try:
                    self._httpd = ThreadingHTTPServer(("0.0.0.0", p_try), FootyQuantRequestHandler)
                    self.port = p_try
                    break
                except OSError:
                    continue
            if self._httpd is not None:
                self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
                self._thread.start()
        return f"http://{_get_lan_ip()}:{self.port}"

    def stop(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass
            self._httpd = None


class MobileQRInstallerDialog(QDialog):
    def __init__(self, server: MobileWifiBridgeServer, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("📱 Cài Đặt Trên iPhone / iPad (GitHub Cloud 4G/5G) & Wi-Fi Nội Bộ")
        self.setMinimumWidth(780)
        self._lan_url = server.start()
        self._cloud_url = GITHUB_PAGES_IPHONE_URL

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)

        title = QLabel("📱 DÙNG TRÊN iPHONE / iPAD MỌI LÚC MỌI NƠI (GITHUB CLOUD 4G/5G & WI-FI)")
        title.setStyleSheet("font-size: 14.5px; font-weight: 900; color: #FACC15;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(title)

        desc = QLabel(
            "• <b>Khuyên dùng cho iPhone / iPad (Bên trái — GitHub Cloud HTTPS):</b> Mở Camera iPhone quét mã QR → mở trong <b>Safari</b> → bấm nút <b>Chia sẻ (Share ⬆️)</b> → chọn <b>Thêm vào MH chính (Add to Home Screen)</b>. Hoạt động độc lập qua 4G/5G/Wi-Fi ngay cả khi tắt máy tính!\n"
            "• <b>Mạng Wi-Fi Nội Bộ (Bên phải — LAN):</b> Kết nối trực tiếp vào máy tính đang mở khi cùng mạng Wi-Fi."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #E2E8F0; font-size: 12.5px;")
        lay.addWidget(desc)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)

        # Card 1: GitHub Pages iPhone Cloud App (Primary)
        cloud_card = QFrame()
        cloud_card.setObjectName("HeroCardPrimary")
        cc_lay = QVBoxLayout(cloud_card)
        cc_lay.setContentsMargins(14, 14, 14, 14)
        cc_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_c_hdr = QLabel("☁️ BẢN iPHONE TRÊN GITHUB (4G / 5G / MỌI NƠI)")
        lbl_c_hdr.setStyleSheet("color: #FACC15; font-weight: 900; font-size: 12.5px;")
        lbl_c_hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cc_lay.addWidget(lbl_c_hdr)

        lbl_qr_cloud = QLabel()
        lbl_qr_cloud.setPixmap(_make_qr_pixmap(self._cloud_url, 215))
        lbl_qr_cloud.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cc_lay.addWidget(lbl_qr_cloud)

        lbl_cloud_url = QLabel(self._cloud_url)
        lbl_cloud_url.setWordWrap(True)
        lbl_cloud_url.setStyleSheet("color: #6EE7B7; font-weight: 800; font-size: 12px; margin-top: 6px;")
        lbl_cloud_url.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cc_lay.addWidget(lbl_cloud_url)

        c_btns = QHBoxLayout()
        btn_copy_cloud = QPushButton("📋 Chép Link iPhone")
        btn_copy_cloud.setObjectName("EmeraldBtn")
        btn_copy_cloud.clicked.connect(lambda: QGuiApplication.clipboard().setText(self._cloud_url))
        c_btns.addWidget(btn_copy_cloud)

        btn_open_cloud = QPushButton("🌐 Mở GitHub Web")
        btn_open_cloud.clicked.connect(lambda: webbrowser.open(self._cloud_url))
        c_btns.addWidget(btn_open_cloud)
        cc_lay.addLayout(c_btns)
        cards_row.addWidget(cloud_card, stretch=1)

        # Card 2: Local LAN Wi-Fi Bridge
        qr_card = QFrame()
        qr_card.setObjectName("Card")
        qc_lay = QVBoxLayout(qr_card)
        qc_lay.setContentsMargins(14, 14, 14, 14)
        qc_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_l_hdr = QLabel("📶 MẠNG WI-FI NỘI BỘ (CÙNG WI-FI VỚI PC)")
        lbl_l_hdr.setStyleSheet("color: #38BDF8; font-weight: 900; font-size: 12.5px;")
        lbl_l_hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qc_lay.addWidget(lbl_l_hdr)

        lbl_qr = QLabel()
        lbl_qr.setPixmap(_make_qr_pixmap(self._lan_url, 215))
        lbl_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qc_lay.addWidget(lbl_qr)

        lbl_url = QLabel(self._lan_url)
        lbl_url.setStyleSheet("color: #38BDF8; font-weight: 800; font-size: 12px; margin-top: 6px;")
        lbl_url.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qc_lay.addWidget(lbl_url)

        l_btns = QHBoxLayout()
        btn_copy = QPushButton("📋 Chép Link LAN")
        btn_copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self._lan_url))
        l_btns.addWidget(btn_copy)

        btn_repo = QPushButton("🐙 Mở GitHub Repo")
        btn_repo.clicked.connect(lambda: webbrowser.open(GITHUB_REPO_URL))
        l_btns.addWidget(btn_repo)
        qc_lay.addLayout(l_btns)
        cards_row.addWidget(qr_card, stretch=1)

        lay.addLayout(cards_row)

        btn_close = QPushButton("Đóng cửa sổ")
        btn_close.setObjectName("PrimaryBtn")
        btn_close.clicked.connect(self.accept)
        lay.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)


# ==============================================================================
# 3. HELP & 12 WORLD-CLASS ALGORITHMS GUIDE DIALOG (F1)
# ==============================================================================
class HelpDialog(QDialog):
    def __init__(self, parent: QWidget | None = None, initial_tab: int = 0) -> None:
        super().__init__(parent)
        self.setWindowTitle("❓ Hướng Dẫn 14 Thuật Toán Tự Hiệu Chỉnh & Dịch Báo Chí Tiếng Việt (F1)")
        self.resize(880, 640)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        hdr = QLabel("📘 CẨM NANG 14 THUẬT TOÁN XÁC SUẤT TỰ HIỆU CHỈNH • DỊCH BÁO QUỐC TẾ TIẾNG VIỆT")
        hdr.setStyleSheet("font-size: 15px; font-weight: 800; color: #FACC15;")
        lay.addWidget(hdr)

        tabs = QTabWidget()
        tabs.addTab(self._make_browser(self._guide_workflow()), "1. Thao Tác 1 Chạm & Đọc Báo Tiếng Việt")
        tabs.addTab(self._make_browser(self._guide_12_algorithms()), "2. Hội Đồng 14 Thuật Toán Tự Hiệu Chỉnh")
        tabs.addTab(self._make_browser(self._guide_micro_and_press()), "3. Cầu Thủ • Góc • Thẻ • Trọng Tài & Báo Chí")
        tabs.setCurrentIndex(initial_tab)
        lay.addWidget(tabs, stretch=1)

        btn_ok = QPushButton("Đã hiểu — Quay lại Phần mềm")
        btn_ok.setObjectName("PrimaryBtn")
        btn_ok.clicked.connect(self.accept)
        lay.addWidget(btn_ok, alignment=Qt.AlignmentFlag.AlignRight)

    def _make_browser(self, html_body: str) -> QTextBrowser:
        tb = QTextBrowser()
        tb.setStyleSheet(
            "background-color: #0F172A; color: #E2E8F0; border: 1px solid #1E293B; "
            "border-radius: 8px; padding: 12px; font-size: 13px;"
        )
        tb.setHtml(html_body)
        return tb

    def _guide_workflow(self) -> str:
        return """
        <h3 style='color:#38BDF8'>⚡ Quy trình Xem Nhanh 1 Trạm & Popup Phân Tích Chi Tiết</h3>
        <ul>
          <li><b>Chọn 1 trận ở bảng bên trái:</b> Ngay lập tức khung bên phải hiển thị <b>Thống kê nhanh toàn diện của trận đó</b> (Kết quả 1X2, Kèo Kép, Tỉ số, Tài/Xỉu bàn thắng, <b>Dự báo Phạt góc</b>, <b>Dự báo Thẻ vàng/Thẻ đỏ</b>, <b>Điểm 4 tuyến cầu thủ</b> và <b>Tóm tắt Báo chí Quốc tế</b>) — không cần phải chuyển qua lại nhiều Tab!</li>
          <li><b>Click đúp vào trận đấu (hoặc bấm nút "🔍 Mở Popup Phân Tích Toàn Diện"):</b> Mở ngay cửa sổ Popup độc lập gom trọn mọi bảng kèo chi tiết, ma trận 36 tỉ số, bảng 22 cầu thủ, đổi trọng tài, đọc bài báo gốc và mô phỏng sân 2D.</li>
          <li><b>Tự động cập nhật khi mở App & mỗi 30 phút/lần:</b> Ngay khi bật phần mềm và cứ mỗi <b>30 phút</b>, hệ thống tự động tải ngầm tỉ số mới nhất (ESPN Live + FixtureDownload) và bài viết mới nhất từ BBC Sport, Sky Sports, The Guardian, ESPN FC & VnExpress.</li>
        </ul>
        """

    def _guide_12_algorithms(self) -> str:
        return """
        <h3 style='color:#10B981'>⚖️ Hội Đồng 14 Thuật Toán Xác Suất, Dòng Tiền Thị Trường & Tự Học Sửa Sai (v4.0)</h3>
        <ol>
          <li><b>Dixon-Coles xG-Regressed Poisson:</b> Hồi quy bàn thắng may mắn về chất lượng cơ hội xG/SOT thực chất, chặn nhiễu thắng đậm & tính hệ số mệt mỏi ngày nghỉ.</li>
          <li><b>Berrar Pi-Rating (Vô địch Thế giới):</b> Tách sức mạnh Sân nhà và Sân khách theo hàm Log sai số.</li>
          <li><b>UEFA-Tiered Dynamic Elo + Davidson Draw:</b> Khởi tạo phân tầng chuẩn hệ số UEFA (chống đội mới lên hạng/vòng loại nhảy vọt ảo).</li>
          <li><b>Phân phối Hiệu số Skellam Bessel I_k:</b> Tính trực tiếp phân phối hiệu số bàn thắng (Chủ - Khách).</li>
          <li><b>Karlis-Ntzoufras Diagonal-Inflated Bivariate Poisson:</b> Mô hình đồng phương sai bắt tâm lý ghìm tỉ số Hòa.</li>
          <li><b>Negative Binomial Overdispersion:</b> Bắt các trận cầu phương sai lớn / mưa bàn thắng.</li>
          <li><b>Glicko-2 Rating & Độ bất định RD:</b> Chiết khấu độ tự tin với đội phong độ thất thường.</li>
          <li><b>Schedule-Adjusted Bayesian EWMA Form & H2H:</b> Chuẩn hóa phong độ 8 trận theo sức mạnh đối thủ đã gặp.</li>
          <li><b>Chuỗi Markov 5 Vùng chiến thuật:</b> Mô phỏng xác suất luân chuyển bóng vào 1/3 cuối sân → dứt điểm → bàn thắng.</li>
          <li><b>Đối sánh 45 Trận Song Sinh Lịch Sử k-NN:</b> Tìm 45 trận quá khứ có bối cảnh giống hệt trận này nhất.</li>
          <li><b>Học máy Multinomial Softmax L2:</b> Phân lớp AI học có giám sát từ kho JSON đa mùa.</li>
          <li><b>Mô phỏng Monte Carlo 10.000 Kịch bản:</b> Giả lập 90 phút theo từng 15 phút & biến cố thẻ đỏ.</li>
          <li><b>Shin (1993) De-Vigged Market & Smart-Money Consensus:</b> Khử biên lợi nhuận nhà cái từ Odds trực tiếp & bắt dòng tiền thông minh biến động từ lúc mở kèo đến sát giờ bóng lăn.</li>
          <li><b>Walk-Forward Brier Self-Calibrating Meta-Stacker:</b> Tự chấm điểm sai số Brier trên 220 trận gần nhất để tăng trọng số mô hình đang chính xác nhất & phát hiện <b>Vùng Nhạy Cảm Dễ Hòa (Draw-Zone)</b>.</li>
        </ol>
        """

    def _guide_micro_and_press(self) -> str:
        return """
        <h3 style='color:#FACC15'>🧤 Phân Tích 4 Tuyến Cầu Thủ • Phạt Góc • Thẻ Phạt • Trọng Tài & Báo Chí</h3>
        <ul>
          <li><b>4 Tuyến Cầu Thủ:</b> Chấm điểm từng vị trí <code>Thủ môn (tỷ lệ cứu thua)</code>, <code>Hậu vệ (leo biên tạt góc / phạm lỗi)</code>, <code>Tiền vệ (kiến thiết / máy quét cắt lỗi)</code>, <code>Tiền đạo (sút trúng đích / rê bóng câu thẻ)</code>.</li>
          <li><b>Phạt Góc & Thẻ Phạt:</b> Tính từ lịch sử 900+ trận có thống kê chi tiết kết hợp lối đá biên của đội hình ra sân và <b>Hệ số nghiêm khắc của Trọng tài bắt chính</b>.</li>
          <li><b>Báo chí Quốc tế Uy tín:</b> Tự động đọc RSS/API chính thức từ <b>BBC Sport, Sky Sports, The Guardian, ESPN FC và VnExpress</b> để nhận diện tin chấn thương, treo giò và luồng đánh giá chuyên gia trước trận.</li>
        </ul>
        """
