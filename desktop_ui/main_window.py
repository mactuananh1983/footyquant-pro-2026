"""
Main Native PySide6 Desktop Application Window for FootyQuant Pro 2026.
100% Pure Native Desktop GUI (NO HTML / NO Browser Window) modeled directly after
the user's 'XSMB & Vietlott Predictor 2026' desktop application!
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QDate, Qt, QThread, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QImage,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPixmap,
    QPolygonF,
    QShortcut,
)
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDateEdit,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from backend.collector import (
    BASE_DIR,
    SEASONS_DIR,
    fetch_team_lineup,
    load_aggregated_dataset,
    sync_all_season_files,
)
from backend.engine import FootballProbabilityEngine
from backend.press_intel import load_cached_press, make_google_translate_web_url, sync_press_intelligence
from backend.teams import get_team_info, normalize_team

from .dialogs import (
    HelpDialog,
    MatchDeepPopupDialog,
    MobileQRInstallerDialog,
    MobileWifiBridgeServer,
    PressArticleReaderDialog,
)
from .table_utils import autofit_table_columns, configure_readable_table
from .widgets import (
    AlgorithmCouncilChartWidget,
    PeriodGoalIntensityWidget,
    PositionalDuelAndSetPieceWidget,
    ScoreHeatmap6x6Widget,
    TacticalPitch2DWidget,
    TacticalRadar5Widget,
)


def create_app_icon() -> QIcon:
    """Render a crisp vector desktop icon matching the lottery app's signature badge aesthetic."""
    img = QImage(128, 128, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    grad = QLinearGradient(0, 0, 128, 128)
    grad.setColorAt(0.0, QColor("#059669"))
    grad.setColorAt(0.55, QColor("#0284C7"))
    grad.setColorAt(1.0, QColor("#1D4ED8"))

    p.setBrush(grad)
    p.setPen(QColor("#FACC15"))
    p.drawRoundedRect(6, 6, 116, 116, 28, 28)

    p.setBrush(QColor("#0B1120"))
    p.drawEllipse(18, 18, 92, 92)

    p.setFont(QFont("Segoe UI", 26, QFont.Weight.Black))
    p.setPen(QColor("#10B981"))
    p.drawText(img.rect().adjusted(0, -10, 0, -10), Qt.AlignmentFlag.AlignCenter, "xG")

    p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
    p.setPen(QColor("#FACC15"))
    p.drawText(img.rect().adjusted(0, 48, 0, 0), Qt.AlignmentFlag.AlignCenter, "EPL•C1")
    p.end()
    return QIcon(QPixmap.fromImage(img))


DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0B1120;
    color: #E2E8F0;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QFrame#HeaderBar {
    background-color: #111827;
    border-bottom: 1px solid #1E293B;
    border-radius: 0px;
}
QFrame#Card {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 10px;
}
QFrame#HeroCardPrimary {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #064E3B, stop:1 #1E1B4B);
    border: 1.5px solid #10B981;
    border-radius: 12px;
}
QFrame#HeroCard {
    background-color: #111827;
    border: 1px solid #334155;
    border-radius: 12px;
}
QFrame#NarrativeCard {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0F2922, stop:1 #111827);
    border: 1px solid #10B981;
    border-radius: 10px;
}
QTabWidget::pane {
    border: 1px solid #1E293B;
    background-color: #0B1120;
    border-radius: 8px;
}
QTabBar::tab {
    background-color: #111827;
    color: #94A3B8;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    border: 1px solid #1E293B;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #1D4ED8;
    color: #FFFFFF;
    border-color: #3B82F6;
}
QTabBar::tab:hover:!selected {
    background-color: #1E293B;
    color: #F8FAFC;
}
QPushButton {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 7px 13px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #334155;
    border-color: #475569;
}
QPushButton:disabled {
    background-color: #0F172A;
    color: #475569;
}
QPushButton#PrimaryBtn {
    background-color: #2563EB;
    border-color: #3B82F6;
    color: #FFFFFF;
}
QPushButton#PrimaryBtn:hover {
    background-color: #1D4ED8;
}
QPushButton#EmeraldBtn {
    background-color: #059669;
    border-color: #10B981;
    color: #FFFFFF;
    font-weight: 700;
}
QPushButton#EmeraldBtn:hover {
    background-color: #047857;
}
QPushButton#AccentBtn {
    background-color: #D97706;
    border-color: #F59E0B;
    color: #FFFFFF;
    font-weight: 700;
}
QPushButton#AccentBtn:hover {
    background-color: #B45309;
}
QPushButton#HelpBtn {
    background-color: #0369A1;
    border: 1px solid #38BDF8;
    color: #FFFFFF;
}
QPushButton#HelpBtn:hover {
    background-color: #0284C7;
}
QComboBox, QDateEdit {
    background-color: #0F172A;
    color: #F8FAFC;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 10px;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QTableWidget {
    background-color: #0F172A;
    alternate-background-color: #111827;
    gridline-color: #1E293B;
    border: 1px solid #1E293B;
    border-radius: 8px;
    color: #E2E8F0;
    selection-background-color: #1E3A8A;
    selection-color: #FFFFFF;
}
QHeaderView::section {
    background-color: #1E293B;
    color: #CBD5E1;
    font-weight: 700;
    padding: 7px 8px;
    border: none;
    border-right: 1px solid #334155;
    border-bottom: 1px solid #334155;
}
QHeaderView::section:hover {
    background-color: #273549;
    color: #FFFFFF;
}
QPlainTextEdit {
    background-color: #090D16;
    color: #A5F3FC;
    border: 1px solid #1E293B;
    border-radius: 8px;
    font-family: "Consolas", monospace;
    font-size: 12px;
}
QStatusBar {
    background-color: #111827;
    color: #94A3B8;
    border-top: 1px solid #1E293B;
}
QToolTip {
    background-color: #0F172A;
    color: #F8FAFC;
    border: 1px solid #38BDF8;
    padding: 6px;
}
"""


class NumericSortItem(QTableWidgetItem):
    def __init__(self, text: str, sort_val: float) -> None:
        super().__init__(text)
        self._sort_val = sort_val

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, NumericSortItem):
            return self._sort_val < other._sort_val
        return super().__lt__(other)


class SyncSeasonsWorker(QThread):
    """Background QThread downloading/updating EPL & UCL JSON files AND Reputable Press Articles safely."""

    finishedSync = Signal(list, dict, bool)
    failedSync = Signal(str, bool)

    def __init__(self, current_only: bool = False, silent: bool = False) -> None:
        super().__init__()
        self._current_only = current_only
        self._silent = silent

    def run(self) -> None:
        try:
            metas = sync_all_season_files(force=True, current_only=self._current_only)
            press_payload = sync_press_intelligence(force=True)
            try:
                from backend.export_iphone_pwa import export_iphone_bundle
                export_iphone_bundle(sync_online=False)
            except Exception:
                pass
            self.finishedSync.emit(metas, press_payload, self._silent)
        except Exception as exc:
            self.failedSync.emit(str(exc), self._silent)


class LineupAndPredictionWorker(QThread):
    """
    Crash-proof Background QThread fetching starting XI lineups + 10,000x Monte Carlo prediction.
    Tagged with `request_id` so rapid user clicks never force-quit/orphan a running QThread!
    """

    finishedPrediction = Signal(int, dict)
    failedPrediction = Signal(int, str)

    def __init__(
        self,
        request_id: int,
        engine: FootballProbabilityEngine,
        home: str,
        away: str,
        league_id: str,
        market_odds: Optional[dict] = None,
        referee_name: Optional[str] = None,
    ) -> None:
        super().__init__()
        self.request_id = request_id
        self._engine = engine
        self._home = home
        self._away = away
        self._league = league_id
        self._odds = market_odds
        self._referee = referee_name

    def run(self) -> None:
        try:
            home_lu = fetch_team_lineup(self._home)
            away_lu = fetch_team_lineup(self._away)
            pred = self._engine.predict_match(
                self._home,
                self._away,
                league_id=self._league,
                market_odds=self._odds,
                n_sims=10000,
                home_lineup=home_lu,
                away_lineup=away_lu,
                referee_name=self._referee,
            )
            pred["lineups"] = {
                "home": home_lu,
                "away": away_lu,
            }
            self.finishedPrediction.emit(self.request_id, pred)
        except Exception as exc:
            self.failedPrediction.emit(self.request_id, str(exc))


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


def _setup_table(tbl: QTableWidget) -> None:
    tbl.setAlternatingRowColors(True)
    tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tbl.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    tbl.verticalHeader().setVisible(False)
    tbl.setSortingEnabled(True)


class MainWindow(QMainWindow):
    """Primary Native Desktop Window for FootyQuant Pro 2026."""

    ROLE_VI = {
        "GK": "Thủ môn", "LB": "Hậu vệ trái", "RB": "Hậu vệ phải", "CB": "Trung vệ",
        "LWB": "Chạy cánh trái", "RWB": "Chạy cánh phải", "CDM": "Tiền vệ trụ",
        "CM": "Tiền vệ trung tâm", "LM": "Tiền vệ trái", "RM": "Tiền vệ phải",
        "CAM": "Hộ công", "AM": "Hộ công", "LW": "Tiền đạo trái", "RW": "Tiền đạo phải", "ST": "Trung phong",
    }

    def __init__(self, auto_sync: bool = False) -> None:
        super().__init__()
        self.setWindowTitle(
            "⚽ FootyQuant Pro 2026 — Phần Mềm Dự Báo Xác Suất Bóng Đá Ngoại Hạng Anh & C1 Châu Âu (JSON DB)"
        )
        self.setWindowIcon(create_app_icon())
        self.resize(1420, 890)
        self.setMinimumSize(1160, 740)

        self.dataset: dict = {}
        self.engine: Optional[FootballProbabilityEngine] = None
        self.historical_engines_cache: Dict[str, FootballProbabilityEngine] = {}
        self.available_match_dates: List[str] = []
        self.backtest: dict = {}
        self.current_prediction: Optional[dict] = None
        self.current_matches_cards: List[dict] = []
        self.current_ui_mode: str = "standard"
        self.sync_worker: Optional[SyncSeasonsWorker] = None
        self.pred_worker: Optional[LineupAndPredictionWorker] = None
        self._active_workers: List[QThread] = []
        self._pred_req_seq: int = 0
        self._pending_actual_matches: Dict[int, Optional[dict]] = {}
        self._active_actual_match: Optional[dict] = None
        self.mobile_server: Optional[MobileWifiBridgeServer] = None
        self._auto_sync_remaining_sec: int = 1800  # 30 minutes = 1800 seconds

        self._build_ui()
        self._setup_shortcuts()
        self._reload_local_database()

        # 30-Minute Periodic Auto-Sync Scheduler (Ticks every 1s to update live countdown badge)
        self._auto_sync_timer = QTimer(self)
        self._auto_sync_timer.timeout.connect(self._on_auto_sync_tick)
        if auto_sync:
            self._auto_sync_timer.start(1000)
            # Immediate silent sync of scores + reputable press upon launching the app!
            self._start_online_sync(current_only=True, silent=True)

    def _setup_shortcuts(self) -> None:
        self._sc_help = QShortcut(QKeySequence("F1"), self)
        self._sc_help.activated.connect(lambda: self.open_help_dialog(0))
        self._sc_pro = QShortcut(QKeySequence("F2"), self)
        self._sc_pro.activated.connect(self._toggle_pro_cockpit)

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        if hasattr(self, "_auto_sync_timer") and self._auto_sync_timer.isActive():
            self._auto_sync_timer.stop()
        if hasattr(self, "pitch_2d"):
            self.pitch_2d.stop_simulation()
        if hasattr(self, "pro_pitch_2d"):
            self.pro_pitch_2d.stop_simulation()
        if self.mobile_server is not None:
            self.mobile_server.stop()
        # Wait cleanly for any active background workers so QThread destructor never aborts
        for w in list(self._active_workers):
            if w.isRunning():
                w.wait(4000)
        if self.sync_worker and self.sync_worker.isRunning():
            self.sync_worker.wait(4000)
        super().closeEvent(event)

    # ==========================================================================
    # UI CONSTRUCTION (MATCHING XSMB PREDICTOR 2026 NATIVE LAYOUT)
    # ==========================================================================
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 1. TOP HEADER BAR
        header = QFrame()
        header.setObjectName("HeaderBar")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(14, 10, 14, 10)
        h_lay.setSpacing(8)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        lbl_app = QLabel("⚽ DỰ BÁO XÁC SUẤT BÓNG ĐÁ NGOẠI HẠNG ANH & CÚP C1 CHÂU ÂU 2026")
        lbl_app.setStyleSheet("font-size: 14.5px; font-weight: 800; color: #F8FAFC;")
        self.lbl_subtitle = QLabel("Đang tổng hợp kho cơ sở dữ liệu 6 tệp JSON đa mùa giải (2024–2027)...")
        self.lbl_subtitle.setStyleSheet("font-size: 11px; color: #38BDF8; font-weight: 600;")
        title_col.addWidget(lbl_app)
        title_col.addWidget(self.lbl_subtitle)
        h_lay.addLayout(title_col, stretch=1)

        lbl_lg = QLabel("Giải đấu:")
        lbl_lg.setStyleSheet("color: #CBD5E1; font-weight: 600;")
        h_lay.addWidget(lbl_lg)

        self.cmb_league = QComboBox()
        self.cmb_league.addItem("🌍 Tất cả giải (EPL + C1 Châu Âu)", "ALL")
        self.cmb_league.addItem("🦁 Ngoại Hạng Anh (Premier League)", "EPL")
        self.cmb_league.addItem("⭐ Cúp C1 Châu Âu (Champions League)", "UCL")
        self.cmb_league.setMinimumWidth(225)
        self.cmb_league.currentIndexChanged.connect(self._refresh_daily_matches)
        h_lay.addWidget(self.cmb_league)

        self.btn_pro_mode = QPushButton("⚡ Giao diện PRO (F2)")
        self.btn_pro_mode.setCheckable(True)
        self.btn_pro_mode.setToolTip(
            "<b>Chuyển đổi Giao Diện Tiêu Chuẩn ⇄ ⚡ PRO STUDIO COCKPIT (Phím tắt: F2)</b><br>"
            "Mở bàn điều hành toàn cảnh: Sân 2D + Ma trận tỉ số 6×6 + Hội đồng 12 thuật toán + Radar trên cùng 1 màn hình."
        )
        self.btn_pro_mode.clicked.connect(self._toggle_pro_cockpit)
        h_lay.addWidget(self.btn_pro_mode)

        self.lbl_auto_30m = QLabel("⏱️ Auto 30': 30:00")
        self.lbl_auto_30m.setStyleSheet(
            "background-color: #064E3B; color: #A7F3D0; border: 1px solid #10B981; "
            "border-radius: 6px; padding: 5px 9px; font-size: 11.5px; font-weight: 800;"
        )
        self.lbl_auto_30m.setToolTip(
            "<b>Tự Động Cập Nhật Kết Quả & Báo Chí Mỗi 30 Phút</b><br>"
            "Phần mềm tự động tải tỉ số mới nhất (ESPN Live + FixtureDownload) và nhận định báo chí quốc tế "
            "(BBC Sport, Sky Sports, The Guardian, ESPN, VnExpress) ngay khi mở máy và sau mỗi 30 phút."
        )
        h_lay.addWidget(self.lbl_auto_30m)

        self.btn_sync = QPushButton("🔄 Cập nhật KQ & JSON")
        self.btn_sync.setObjectName("EmeraldBtn")
        self.btn_sync.setToolTip("Tải ngay kết quả các trận vừa đá xong (ESPN Real-Time + FixtureDownload) vào kho JSON")
        self.btn_sync.clicked.connect(lambda: self._start_online_sync(current_only=False, silent=False))
        h_lay.addWidget(self.btn_sync)

        self.btn_open_db = QPushButton("📂 Thư mục JSON")
        self.btn_open_db.setToolTip("Mở thư mục chứa các tệp JSON mùa giải (data/seasons/)")
        self.btn_open_db.clicked.connect(self._open_json_folder)
        h_lay.addWidget(self.btn_open_db)

        self.btn_mobile_qr = QPushButton("📱 iPhone / Mobile")
        self.btn_mobile_qr.setToolTip("Mở mã QR cài đặt ứng dụng lên iPhone / iPad (GitHub Cloud 4G/5G) và Android / Wi-Fi")
        self.btn_mobile_qr.clicked.connect(self._open_mobile_qr)
        h_lay.addWidget(self.btn_mobile_qr)

        self.btn_help = QPushButton("❓ Trợ giúp (F1)")
        self.btn_help.setObjectName("HelpBtn")
        self.btn_help.clicked.connect(lambda: self.open_help_dialog(0))
        h_lay.addWidget(self.btn_help)

        root.addWidget(header)

        # 2. MAIN WORKSPACE STACK (Standard 7-Tab Desktop vs ⚡ PRO STUDIO Cockpit)
        body_wrap = QWidget()
        body_lay = QVBoxLayout(body_wrap)
        body_lay.setContentsMargins(12, 8, 12, 8)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tab_daily(), "🎯 Dự Báo Trong Ngày")
        self.tabs.addTab(self._build_tab_pitch_simulator(), "🏟️ Sân 2D && Đội Hình 90'")
        self.tabs.addTab(self._build_tab_players_corners_cards(), "🧤 Cầu Thủ • Góc • Thẻ && Trọng Tài")
        self.tabs.addTab(self._build_tab_8_algorithms(), "⚖️ Hội Đồng 14 Thuật Toán")
        self.tabs.addTab(self._build_tab_press_news(), "📰 Báo Chí Quốc Tế (Dịch Việt)")
        self.tabs.addTab(self._build_tab_score_matrix(), "🔥 Ma Trận Tỉ Số && Kèo")
        self.tabs.addTab(self._build_tab_standings(), "🏆 BXH && Sức Mạnh Elo")
        self.tabs.addTab(self._build_tab_backtest(), "🧪 Kiểm Định Backtest")
        self.tabs.addTab(self._build_tab_json_db(), "🗄️ Kho CSDL JSON")

        self.pro_cockpit = self._build_pro_cockpit_workspace()

        self.ui_stack = QStackedWidget()
        self.ui_stack.addWidget(self.tabs)         # 0: Standard Tabs
        self.ui_stack.addWidget(self.pro_cockpit)  # 1: PRO Studio All-in-One Cockpit
        body_lay.addWidget(self.ui_stack)
        root.addWidget(body_wrap, stretch=1)

        # 3. STATUS BAR
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(190)
        self.progress_bar.setMaximumHeight(13)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.hide()
        self.status_bar.addPermanentWidget(self.progress_bar)

        lbl_note = QLabel("Hội đồng 14 Thuật Toán Tự Hiệu Chỉnh & Báo Chí Dịch Tiếng Việt • Tổng hợp 6 tệp JSON (EPL & C1 2024–2027)")
        lbl_note.setStyleSheet("color: #64748B; font-size: 11px; padding-right: 8px;")
        self.status_bar.addPermanentWidget(lbl_note)

    # --------------------------------------------------------------------------
    # TAB 1: DỰ BÁO TRONG NGÀY
    # --------------------------------------------------------------------------
    def _build_tab_daily(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        # Filter & Historical Date Time-Machine Bar (2 clean rows so every date control stands out)
        ctrl_card = QFrame()
        ctrl_card.setObjectName("Card")
        ctrl_outer = QVBoxLayout(ctrl_card)
        ctrl_outer.setContentsMargins(12, 8, 12, 8)
        ctrl_outer.setSpacing(7)

        # ROW 1: PROMINENT DATE NAVIGATION & PAST PREDICTION REVIEW SELECTOR
        date_row = QHBoxLayout()
        date_row.setSpacing(7)

        lbl_cal = QLabel("📅 Xem dự đoán theo Ngày:")
        lbl_cal.setStyleSheet("color: #38BDF8; font-weight: 800; font-size: 12.5px;")
        date_row.addWidget(lbl_cal)

        self.btn_prev_matchday = QPushButton("◀ Ngày có trận trước")
        self.btn_prev_matchday.setToolTip("Lùi về ngày có trận đấu trước đó để xem lại dự đoán quá khứ & đối chiếu kết quả thực tế")
        self.btn_prev_matchday.clicked.connect(lambda: self._step_matchday(-1))
        date_row.addWidget(self.btn_prev_matchday)

        self.date_picker = QDateEdit()
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("dd/MM/yyyy")
        self.date_picker.setMinimumDate(QDate(2024, 8, 1))
        self.date_picker.setMaximumDate(QDate(2027, 6, 30))
        self.date_picker.setDate(QDate.currentDate())
        self.date_picker.setToolTip("Bấm mũi tên để mở Bảng Lịch Tháng chọn bất kỳ ngày quá khứ / hiện tại / tương lai nào")
        self.date_picker.dateChanged.connect(self._on_calendar_date_picked)
        date_row.addWidget(self.date_picker)

        self.btn_next_matchday = QPushButton("Ngày kế tiếp ▶")
        self.btn_next_matchday.setToolTip("Tiến tới ngày có trận đấu tiếp theo")
        self.btn_next_matchday.clicked.connect(lambda: self._step_matchday(1))
        date_row.addWidget(self.btn_next_matchday)

        self.btn_today = QPushButton("📍 Hôm nay")
        self.btn_today.setObjectName("PrimaryBtn")
        self.btn_today.setToolTip("Quay về ngày hiện tại và lịch sắp đá gần nhất")
        self.btn_today.clicked.connect(self._jump_to_today)
        date_row.addWidget(self.btn_today)

        date_row.addSpacing(8)
        lbl_hist = QLabel("⏪ Chọn nhanh Ngày đã đá (Xem lại dự đoán cũ):")
        lbl_hist.setStyleSheet("color: #FACC15; font-weight: 800;")
        date_row.addWidget(lbl_hist)

        self.cmb_history_dates = QComboBox()
        self.cmb_history_dates.setMinimumWidth(250)
        self.cmb_history_dates.setToolTip(
            "Danh sách tất cả các ngày đã thi đấu trong 2+ năm qua.\n"
            "Khi chọn một ngày cũ, AI chỉ học dữ liệu TRƯỚC ngày đó để tái hiện chính xác dự đoán tại thời điểm ấy và chấm ĐÚNG / SAI!"
        )
        self.cmb_history_dates.currentIndexChanged.connect(self._on_history_combo_selected)
        date_row.addWidget(self.cmb_history_dates)
        date_row.addStretch(1)
        ctrl_outer.addLayout(date_row)

        # ROW 2: QUERY MODE + CUSTOM MATCHUP ANALYZER
        c_lay = QHBoxLayout()
        c_lay.setSpacing(8)

        c_lay.addWidget(QLabel("Chế độ lọc:"))
        self.cmb_query_mode = QComboBox()
        self.cmb_query_mode.addItem("Thông minh (Đúng ngày hoặc Vòng kế tiếp)", "smart")
        self.cmb_query_mode.addItem("Chỉ hiển thị đúng ngày đang chọn", "exact")
        self.cmb_query_mode.addItem("Lịch 20 trận sắp diễn ra", "upcoming")
        self.cmb_query_mode.addItem("20 trận vừa qua gần nhất (Đối chiếu Đúng/Sai)", "recent")
        self.cmb_query_mode.currentIndexChanged.connect(self._refresh_daily_matches)
        c_lay.addWidget(self.cmb_query_mode)

        c_lay.addSpacing(14)
        lbl_duel = QLabel("⚔️ Ghép cặp đấu bất kỳ:")
        lbl_duel.setStyleSheet("color: #A7F3D0; font-weight: 700;")
        c_lay.addWidget(lbl_duel)

        self.cmb_custom_home = QComboBox()
        self.cmb_custom_home.setMinimumWidth(145)
        c_lay.addWidget(self.cmb_custom_home)

        c_lay.addWidget(QLabel("VS"))

        self.cmb_custom_away = QComboBox()
        self.cmb_custom_away.setMinimumWidth(145)
        c_lay.addWidget(self.cmb_custom_away)

        self.cmb_custom_lg = QComboBox()
        self.cmb_custom_lg.addItem("EPL", "EPL")
        self.cmb_custom_lg.addItem("C1", "UCL")
        c_lay.addWidget(self.cmb_custom_lg)

        btn_analyze_pair = QPushButton("🔍 Soi Trận & Mở Sân 2D")
        btn_analyze_pair.setObjectName("EmeraldBtn")
        btn_analyze_pair.clicked.connect(self._analyze_custom_duel)
        c_lay.addWidget(btn_analyze_pair)
        c_lay.addStretch(1)
        ctrl_outer.addLayout(c_lay)
        lay.addWidget(ctrl_card)

        # 4 Hero KPI Cards
        hero_row = QHBoxLayout()
        hero_row.setSpacing(10)
        self.kpi_cards: List[Tuple[QLabel, QLabel, QLabel]] = []
        kpi_titles = [
            ("🔥 TÂM ĐIỂM ĐỒNG THUẬN CAO NHẤT", True),
            ("⚽ TRẬN DỄ NỔ TÀI 2.5 NHẤT (≥3 BÀN)", False),
            ("📊 TỔNG QUAN LỊCH ĐẤU ĐANG SOI", False),
            ("🎯 HIỆU NĂNG KIỂM ĐỊNH BACKTEST", False),
        ]
        for title_txt, is_primary in kpi_titles:
            f = QFrame()
            f.setObjectName("HeroCardPrimary" if is_primary else "HeroCard")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(12, 10, 12, 10)
            fl.setSpacing(3)
            l_t = QLabel(title_txt)
            l_t.setWordWrap(True)
            l_t.setStyleSheet("font-size: 10.5px; font-weight: 800; color: #94A3B8;")
            l_v = QLabel("--")
            l_v.setWordWrap(True)
            l_v.setStyleSheet("font-size: 16px; font-weight: 900; color: #FACC15;" if is_primary else "font-size: 15px; font-weight: 800; color: #F8FAFC;")
            l_s = QLabel("Đang tính toán...")
            l_s.setWordWrap(True)
            l_s.setStyleSheet("font-size: 11.5px; color: #6EE7B7;")
            fl.addWidget(l_t)
            fl.addWidget(l_v)
            fl.addWidget(l_s)
            hero_row.addWidget(f, stretch=1)
            self.kpi_cards.append((l_t, l_v, l_s))
        lay.addLayout(hero_row)

        # Main Splitter: Left = Daily Fixtures Table | Right = Plain-Vietnamese Executive Briefing
        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_card = QFrame()
        left_card.setObjectName("Card")
        l_lay = QVBoxLayout(left_card)
        l_lay.setContentsMargins(10, 10, 10, 10)
        self.lbl_daily_banner = QLabel("📋 Danh sách trận đấu (Chọn 1 trận để xem Thống kê nhanh bên phải • Click đúp vào trận để mở Popup Phân Tích Toàn Diện!)")
        self.lbl_daily_banner.setStyleSheet("font-weight: 800; color: #38BDF8; font-size: 12.5px;")
        self.lbl_daily_banner.setWordWrap(True)
        l_lay.addWidget(self.lbl_daily_banner)

        self.tbl_matches = QTableWidget(0, 14)
        self.tbl_matches.setHorizontalHeaderLabels([
            "Giải", "Ngày Giờ VN", "Chủ Nhà", "Tỉ Số Thực / xG", "Đội Khách",
            "Chủ %", "Hòa %", "Khách %", "Tài 2.5", "Dự Báo Góc", "Dự Báo Thẻ",
            "Dự Đoán Của AI", "Đồng Thuận", "Đối Chiếu KQ"
        ])
        configure_readable_table(
            self.tbl_matches,
            sortable=True,
            expand_cols=(2, 4, 11),
            min_widths={
                0: 118, 1: 104, 2: 132, 3: 155, 4: 132,
                5: 68, 6: 68, 7: 72, 8: 68, 9: 136, 10: 136,
                11: 185, 12: 104, 13: 118,
            },
            max_single_line_width=270,
        )
        self.tbl_matches.itemSelectionChanged.connect(self._on_daily_table_selected)
        self.tbl_matches.cellDoubleClicked.connect(self._on_daily_table_double_clicked)
        l_lay.addWidget(self.tbl_matches, stretch=1)
        splitter.addWidget(left_card)

        # Right side: ONE-STOP ALL-IN-ONE MATCH SNAPSHOT + POPUP LAUNCHER!
        right_card = QFrame()
        right_card.setObjectName("NarrativeCard")
        r_lay = QVBoxLayout(right_card)
        r_lay.setContentsMargins(14, 10, 14, 10)
        r_lay.setSpacing(7)

        self.lbl_brief_match = QLabel("🧠 THỐNG KÊ NHANH TOÀN DIỆN TRẬN ĐANG CHỌN")
        self.lbl_brief_match.setStyleSheet("font-size: 14px; font-weight: 900; color: #FACC15;")
        self.lbl_brief_match.setWordWrap(True)
        r_lay.addWidget(self.lbl_brief_match)

        self.lbl_brief_headline = QLabel("Chọn 1 trận bên trái để xem ngay Kết quả, Tỉ số, Phạt góc, Thẻ phạt, 4 Tuyến & Báo chí...")
        self.lbl_brief_headline.setStyleSheet("font-size: 12.5px; font-weight: 700; color: #FFFFFF;")
        self.lbl_brief_headline.setWordWrap(True)
        r_lay.addWidget(self.lbl_brief_headline)

        self.lbl_brief_risk = QLabel("Mức độ rủi ro: --")
        self.lbl_brief_risk.setStyleSheet("font-size: 11.5px; font-weight: 800; color: #6EE7B7;")
        r_lay.addWidget(self.lbl_brief_risk)

        # BIG PROMINENT POPUP BUTTON (1-Click All Predictions & Deep Analytics Popup)
        self.btn_open_deep_popup = QPushButton("🔍 MỞ POPUP PHÂN TÍCH CHI TIẾT (TẤT CẢ KÈO • CẦU THỦ • GÓC/THẺ • BÁO CHÍ)")
        self.btn_open_deep_popup.setObjectName("AccentBtn")
        self.btn_open_deep_popup.setStyleSheet(
            "background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #D97706, stop:1 #059669); "
            "color: #FFFFFF; font-weight: 900; font-size: 12px; padding: 9px 10px; border-radius: 8px; border: 1px solid #FACC15;"
        )
        self.btn_open_deep_popup.clicked.connect(lambda: self.open_match_deep_popup(0))
        r_lay.addWidget(self.btn_open_deep_popup)

        # 6 Unified Quick-Stat Cards (1: Kết quả, 2: Bàn thắng, 3: Đôi công & Tỉ số, 4: Phạt Góc, 5: Thẻ & Trọng tài, 6: 4 Tuyến & Báo chí)
        picks_grid = QGridLayout()
        picks_grid.setSpacing(6)
        self.easy_pick_labels: List[Tuple[QLabel, QLabel]] = []
        quick_cats = [
            "1. Dự đoán Kết quả & Kèo Kép",
            "2. Bàn thắng (Tài/Xỉu & xG)",
            "3. Đôi công (BTTS) & Tỉ số",
            "4. Dự báo Phạt Góc (Corners)",
            "5. Dự báo Thẻ Phạt & Trọng tài",
            "6. Phong độ 4 Tuyến & Báo chí",
        ]
        for idx, cat in enumerate(quick_cats):
            box = QFrame()
            box.setObjectName("Card")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(8, 5, 8, 5)
            bl.setSpacing(1)
            lc = QLabel(cat.upper())
            lc.setStyleSheet("font-size: 9.5px; color: #94A3B8; font-weight: 800;")
            lv = QLabel("--")
            lv.setStyleSheet("font-size: 11.5px; color: #38BDF8; font-weight: 800;")
            lv.setWordWrap(True)
            bl.addWidget(lc)
            bl.addWidget(lv)
            picks_grid.addWidget(box, idx // 2, idx % 2)
            self.easy_pick_labels.append((lc, lv))
        r_lay.addLayout(picks_grid)

        lbl_r_hdr = QLabel("📌 Tóm tắt Phân tích Chuyên sâu & Nhận định Báo chí Quốc tế:")
        lbl_r_hdr.setStyleSheet("font-weight: 800; color: #A7F3D0; font-size: 12px;")
        r_lay.addWidget(lbl_r_hdr)

        self.txt_brief_reasons = QPlainTextEdit()
        self.txt_brief_reasons.setReadOnly(True)
        self.txt_brief_reasons.setStyleSheet(
            "background-color: #0B1120; color: #E2E8F0; border: 1px solid #1E293B; "
            "border-radius: 7px; font-family: 'Segoe UI'; font-size: 12px; padding: 6px;"
        )
        r_lay.addWidget(self.txt_brief_reasons, stretch=1)

        btn_jump_row = QHBoxLayout()
        btn_pop_players = QPushButton("🧤 Popup Cầu Thủ • Góc • Thẻ")
        btn_pop_players.setObjectName("EmeraldBtn")
        btn_pop_players.clicked.connect(lambda: self.open_match_deep_popup(1))
        btn_jump_row.addWidget(btn_pop_players)

        btn_pop_press = QPushButton("📰 Popup Báo Chí Quốc Tế")
        btn_pop_press.setObjectName("PrimaryBtn")
        btn_pop_press.clicked.connect(lambda: self.open_match_deep_popup(3))
        btn_jump_row.addWidget(btn_pop_press)

        btn_pop_sim = QPushButton("🏟️ Popup Sân 2D 90'")
        btn_pop_sim.clicked.connect(lambda: self.open_match_deep_popup(4))
        btn_jump_row.addWidget(btn_pop_sim)
        r_lay.addLayout(btn_jump_row)

        splitter.addWidget(right_card)
        splitter.setStretchFactor(0, 18)
        splitter.setStretchFactor(1, 10)
        lay.addWidget(splitter, stretch=1)
        return page

    # --------------------------------------------------------------------------
    # TAB 2: SÂN CHIẾN THUẬT 2D, ĐỘI HÌNH DỰ KIẾN & MÔ PHỎNG 90 PHÚT
    # --------------------------------------------------------------------------
    def _build_tab_pitch_simulator(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        # Match Control & Live Ticker Bar
        top_bar = QFrame()
        top_bar.setObjectName("Card")
        tb_lay = QHBoxLayout(top_bar)
        tb_lay.setContentsMargins(12, 8, 12, 8)
        tb_lay.setSpacing(10)

        self.lbl_pitch_title = QLabel("🏟️ Man City vs Chelsea")
        self.lbl_pitch_title.setStyleSheet("font-size: 15px; font-weight: 900; color: #F8FAFC;")
        tb_lay.addWidget(self.lbl_pitch_title)

        self.lbl_live_clock = QLabel("CHỜ KHỞI TRANH (00')")
        self.lbl_live_clock.setStyleSheet("background: #064E3B; color: #6EE7B7; font-weight: 800; padding: 5px 10px; border-radius: 6px;")
        tb_lay.addWidget(self.lbl_live_clock)

        self.lbl_live_score = QLabel("0 - 0")
        self.lbl_live_score.setStyleSheet("background: #1E293B; color: #FACC15; font-size: 17px; font-weight: 900; padding: 4px 14px; border-radius: 7px;")
        tb_lay.addWidget(self.lbl_live_score)

        self.lbl_live_toast = QLabel("Bấm '▶ Chạy Mô Phỏng 90 Phút' để xem cầu thủ & đường bóng trực tiếp")
        self.lbl_live_toast.setStyleSheet("color: #CBD5E1; font-weight: 600;")
        tb_lay.addWidget(self.lbl_live_toast, stretch=1)

        self.cmb_sim_speed = QComboBox()
        self.cmb_sim_speed.addItem("Tốc độ 1x (Chi tiết)", 125)
        self.cmb_sim_speed.addItem("Tốc độ 2x (Mượt)", 65)
        self.cmb_sim_speed.addItem("Tốc độ 5x (Nhanh)", 25)
        self.cmb_sim_speed.setCurrentIndex(1)
        self.cmb_sim_speed.currentIndexChanged.connect(
            lambda: self.pitch_2d.set_speed(int(self.cmb_sim_speed.currentData()))
        )
        tb_lay.addWidget(self.cmb_sim_speed)

        self.btn_play_sim = QPushButton("▶ Chạy Mô Phỏng 90 Phút")
        self.btn_play_sim.setObjectName("EmeraldBtn")
        self.btn_play_sim.clicked.connect(lambda: self._trigger_live_simulation(new_seed=False))
        tb_lay.addWidget(self.btn_play_sim)

        btn_reseed = QPushButton("↻ Kịch bản khác")
        btn_reseed.setObjectName("AccentBtn")
        btn_reseed.clicked.connect(lambda: self._trigger_live_simulation(new_seed=True))
        tb_lay.addWidget(btn_reseed)

        lay.addWidget(top_bar)

        # Center 3-way splitter: Home XI | 2D Pitch + Commentary | Away XI
        mid_split = QSplitter(Qt.Orientation.Horizontal)

        # Home Starting XI Table
        home_box = QFrame()
        home_box.setObjectName("Card")
        hb_lay = QVBoxLayout(home_box)
        hb_lay.setContentsMargins(8, 8, 8, 8)
        self.lbl_home_xi_hdr = QLabel("🏠 ĐỘI HÌNH CHỦ NHÀ")
        self.lbl_home_xi_hdr.setStyleSheet("font-weight: 800; color: #10B981; font-size: 12.5px;")
        hb_lay.addWidget(self.lbl_home_xi_hdr)
        self.tbl_home_xi = QTableWidget(11, 4)
        self.tbl_home_xi.setHorizontalHeaderLabels(["Số", "Cầu thủ", "Vị trí", "Phong độ"])
        configure_readable_table(
            self.tbl_home_xi,
            sortable=False,
            expand_cols=(1,),
            min_widths={0: 44, 1: 135, 2: 92, 3: 72},
            max_single_line_width=190,
        )
        hb_lay.addWidget(self.tbl_home_xi, stretch=1)
        mid_split.addWidget(home_box)

        # Center 2D Pitch + Live Play-by-Play Feed
        pitch_center = QFrame()
        pitch_center.setObjectName("Card")
        pc_lay = QVBoxLayout(pitch_center)
        pc_lay.setContentsMargins(10, 8, 10, 8)
        pc_lay.setSpacing(8)

        self.pitch_2d = TacticalPitch2DWidget()
        self.pitch_2d.minuteTick.connect(self._on_pitch_minute_tick)
        self.pitch_2d.eventOccurred.connect(self._on_pitch_event)
        self.pitch_2d.simulationFinished.connect(self._on_pitch_finished)
        pc_lay.addWidget(self.pitch_2d, stretch=4)

        bot_row = QHBoxLayout()
        self.lbl_proj_stats = QLabel("Thống kê thế trận dự kiến: Kiểm soát bóng --% vs --% | Sút: -- vs --")
        self.lbl_proj_stats.setStyleSheet("color: #38BDF8; font-weight: 700; font-size: 12px;")
        bot_row.addWidget(self.lbl_proj_stats, stretch=1)
        pc_lay.addLayout(bot_row)

        self.txt_commentary = QPlainTextEdit()
        self.txt_commentary.setReadOnly(True)
        self.txt_commentary.setMaximumHeight(130)
        self.txt_commentary.setPlainText("🎙️ Bình luận trực tiếp 90 phút sẽ hiển thị tại đây khi bạn bấm '▶ Chạy Mô Phỏng 90 Phút'...")
        pc_lay.addWidget(self.txt_commentary, stretch=1)
        mid_split.addWidget(pitch_center)

        # Away Starting XI Table
        away_box = QFrame()
        away_box.setObjectName("Card")
        ab_lay = QVBoxLayout(away_box)
        ab_lay.setContentsMargins(8, 8, 8, 8)
        self.lbl_away_xi_hdr = QLabel("✈️ ĐỘI HÌNH ĐỘI KHÁCH")
        self.lbl_away_xi_hdr.setStyleSheet("font-weight: 800; color: #38BDF8; font-size: 12.5px;")
        ab_lay.addWidget(self.lbl_away_xi_hdr)
        self.tbl_away_xi = QTableWidget(11, 4)
        self.tbl_away_xi.setHorizontalHeaderLabels(["Số", "Cầu thủ", "Vị trí", "Phong độ"])
        configure_readable_table(
            self.tbl_away_xi,
            sortable=False,
            expand_cols=(1,),
            min_widths={0: 44, 1: 135, 2: 92, 3: 72},
            max_single_line_width=190,
        )
        ab_lay.addWidget(self.tbl_away_xi, stretch=1)
        mid_split.addWidget(away_box)

        mid_split.setStretchFactor(0, 6)
        mid_split.setStretchFactor(1, 12)
        mid_split.setStretchFactor(2, 6)
        lay.addWidget(mid_split, stretch=1)
        return page

    # --------------------------------------------------------------------------
    # TAB 3: PHÂN TÍCH TỪNG CẦU THỦ (4 TUYẾN) • PHẠT GÓC • THẺ PHẠT & TRỌNG TÀI
    # --------------------------------------------------------------------------
    def _build_tab_players_corners_cards(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        # Top Referee Selector & Tactical Duel Summary Bar
        ref_bar = QFrame()
        ref_bar.setObjectName("HeroCardPrimary")
        rb_lay = QHBoxLayout(ref_bar)
        rb_lay.setContentsMargins(12, 8, 12, 8)
        rb_lay.setSpacing(10)

        self.lbl_players_tab_title = QLabel("🧤 PHÂN TÍCH PHONG ĐỘ 4 TUYẾN CẦU THỦ • TỶ LỆ PHẠT GÓC • THẺ PHẠT & TRỌNG TÀI")
        self.lbl_players_tab_title.setStyleSheet("font-size: 13.5px; font-weight: 900; color: #FACC15;")
        rb_lay.addWidget(self.lbl_players_tab_title)

        rb_lay.addStretch(1)
        lbl_ref = QLabel("⚖️ Trọng tài bắt chính:")
        lbl_ref.setStyleSheet("color: #A7F3D0; font-weight: 800;")
        rb_lay.addWidget(lbl_ref)

        self.cmb_referee = QComboBox()
        self.cmb_referee.setMinimumWidth(250)
        self.cmb_referee.addItem("Tự động (Theo hồ sơ trận / TB Giải đấu)", "")
        self.cmb_referee.currentIndexChanged.connect(self._on_referee_changed)
        rb_lay.addWidget(self.cmb_referee)
        lay.addWidget(ref_bar)

        # Upper Half Splitter: Left = 4-Unit Duel & Corners/Cards Visual Gauge | Right = Corners, Cards & Referee Table
        upper_split = QSplitter(Qt.Orientation.Horizontal)

        duel_card = QFrame()
        duel_card.setObjectName("Card")
        dc_lay = QVBoxLayout(duel_card)
        dc_lay.setContentsMargins(10, 8, 10, 8)
        dc_lay.addWidget(QLabel("⚔️ Đối đầu trực diện 4 Tuyến Cầu Thủ (Thủ môn • Hậu vệ • Tiền vệ • Tiền đạo) + Phạt Góc & Thẻ:"))
        self.unit_duel_widget = PositionalDuelAndSetPieceWidget()
        dc_lay.addWidget(self.unit_duel_widget, stretch=1)
        self.lbl_unit_verdict = QLabel("")
        self.lbl_unit_verdict.setWordWrap(True)
        self.lbl_unit_verdict.setStyleSheet("color: #6EE7B7; font-size: 12px; font-weight: 700;")
        dc_lay.addWidget(self.lbl_unit_verdict)
        upper_split.addWidget(duel_card)

        cc_card = QFrame()
        cc_card.setObjectName("Card")
        cc_lay = QVBoxLayout(cc_card)
        cc_lay.setContentsMargins(10, 8, 10, 8)
        self.lbl_ref_profile = QLabel("⚖️ Hồ sơ Trọng tài & Tác động Lối chơi:")
        self.lbl_ref_profile.setWordWrap(True)
        self.lbl_ref_profile.setStyleSheet("color: #FDE047; font-weight: 800; font-size: 12.5px;")
        cc_lay.addWidget(self.lbl_ref_profile)

        self.tbl_corners_cards = QTableWidget(10, 3)
        self.tbl_corners_cards.setHorizontalHeaderLabels(["Hạng Mục Phạt Góc & Thẻ Phạt", "Dự Báo / Xác Suất", "Phân Tích Từ Lối Chơi Cầu Thủ & Trọng Tài"])
        configure_readable_table(
            self.tbl_corners_cards,
            sortable=False,
            wrap_cols=(2,),
            min_widths={0: 235, 1: 185, 2: 300},
            max_single_line_width=290,
        )
        cc_lay.addWidget(self.tbl_corners_cards, stretch=1)
        upper_split.addWidget(cc_card)

        upper_split.setStretchFactor(0, 11)
        upper_split.setStretchFactor(1, 13)
        lay.addWidget(upper_split, stretch=5)

        # Lower Half: Full 22-Player Positional Form, Stats, Discipline & Playing Style Table
        players_card = QFrame()
        players_card.setObjectName("Card")
        pl_lay = QVBoxLayout(players_card)
        pl_lay.setContentsMargins(10, 8, 10, 8)

        hdr_row = QHBoxLayout()
        hdr_row.addWidget(QLabel("📋 Bảng Phân Tích Phong Độ Chi Tiết 22 Cầu Thủ Đá Chính (Thủ môn • Hậu vệ • Tiền vệ • Tiền đạo):"))
        hdr_row.addStretch(1)
        self.cmb_player_line_filter = QComboBox()
        self.cmb_player_line_filter.addItem("Tất cả 4 tuyến (22 cầu thủ)", "ALL")
        self.cmb_player_line_filter.addItem("🧤 Chỉ Tuyến Thủ Môn (GK)", "GK")
        self.cmb_player_line_filter.addItem("🛡️ Chỉ Tuyến Hậu Vệ (LB/CB/RB)", "DEF")
        self.cmb_player_line_filter.addItem("⚙️ Chỉ Tuyến Tiền Vệ (CDM/CM/CAM)", "MID")
        self.cmb_player_line_filter.addItem("⚡ Chỉ Tuyến Tiền Đạo (LW/RW/ST)", "FWD")
        self.cmb_player_line_filter.addItem("🟨 Nhóm Cầu Thủ Nguy Cơ Dính Thẻ Cao Nhất", "CARD_RISK")
        self.cmb_player_line_filter.currentIndexChanged.connect(self._refresh_22_players_table)
        hdr_row.addWidget(self.cmb_player_line_filter)
        pl_lay.addLayout(hdr_row)

        self.tbl_players_22 = QTableWidget(0, 9)
        self.tbl_players_22.setHorizontalHeaderLabels([
            "CLB", "Tuyến", "Vị Trí", "Cầu Thủ", "Điểm P.Độ", "Trạng Thái",
            "Thống Kê Thực Tế Mùa Này", "Nguy Cơ Thẻ", "Cách Thi Đấu & Ảnh Hưởng Góc / Thẻ / Bàn Thắng"
        ])
        configure_readable_table(
            self.tbl_players_22,
            sortable=True,
            wrap_cols=(8,),
            min_widths={0: 115, 1: 95, 2: 145, 3: 165, 4: 95, 5: 112, 6: 210, 7: 95, 8: 330},
            max_single_line_width=285,
        )
        pl_lay.addWidget(self.tbl_players_22, stretch=1)
        lay.addWidget(players_card, stretch=6)
        return page

    # --------------------------------------------------------------------------
    # TAB 3: HỘI ĐỒNG 8 THUẬT TOÁN XÁC SUẤT & RADAR SO SÁNH
    # --------------------------------------------------------------------------
    def _build_tab_8_algorithms(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        self.lbl_algo_header = QLabel("⚖️ CHI TIẾT HỘI ĐỒNG 14 THUẬT TOÁN XÁC SUẤT, DÒNG TIỀN & TỰ HIỆU CHỈNH BRIER")
        self.lbl_algo_header.setStyleSheet("font-size: 14px; font-weight: 900; color: #FACC15;")
        lay.addWidget(self.lbl_algo_header)

        top_split = QSplitter(Qt.Orientation.Horizontal)

        chart_card = QFrame()
        chart_card.setObjectName("Card")
        cc_lay = QVBoxLayout(chart_card)
        cc_lay.setContentsMargins(10, 8, 10, 8)
        cc_lay.addWidget(QLabel("📊 Biểu đồ so sánh phân phối Thắng (Xanh lá) - Hòa (Xám) - Thua (Xanh dương) của 14 mô hình:"))
        self.algo_chart_widget = AlgorithmCouncilChartWidget()
        cc_lay.addWidget(self.algo_chart_widget, stretch=1)
        top_split.addWidget(chart_card)

        radar_card = QFrame()
        radar_card.setObjectName("Card")
        rc_lay = QVBoxLayout(radar_card)
        rc_lay.setContentsMargins(10, 8, 10, 8)
        rc_lay.addWidget(QLabel("🛡️ Biểu đồ Radar 5 trục sức mạnh & Lịch sử đối đầu (H2H):"))
        self.radar_widget = TacticalRadar5Widget()
        rc_lay.addWidget(self.radar_widget, stretch=1)
        self.lbl_h2h_summary = QLabel("")
        self.lbl_h2h_summary.setWordWrap(True)
        self.lbl_h2h_summary.setStyleSheet("color: #CBD5E1; font-size: 12px;")
        rc_lay.addWidget(self.lbl_h2h_summary)
        top_split.addWidget(radar_card)

        top_split.setStretchFactor(0, 14)
        top_split.setStretchFactor(1, 9)
        lay.addWidget(top_split, stretch=1)

        # Detailed 8-Algorithm Explanation Table
        tbl_card = QFrame()
        tbl_card.setObjectName("Card")
        tl = QVBoxLayout(tbl_card)
        tl.setContentsMargins(10, 8, 10, 8)
        self.tbl_algos = QTableWidget(14, 7)
        self.tbl_algos.setHorizontalHeaderLabels([
            "Thuật Toán / Mô Hình Quốc Tế", "Trọng Số", "Chủ Thắng", "Hòa", "Khách Thắng",
            "Trạng Thái", "Giải Thích Ý Nghĩa Dễ Hiểu & Thông Số"
        ])
        configure_readable_table(
            self.tbl_algos,
            sortable=False,
            wrap_cols=(6,),
            min_widths={0: 235, 1: 82, 2: 86, 3: 70, 4: 92, 5: 112, 6: 390},
            max_single_line_width=310,
        )
        tl.addWidget(self.tbl_algos)
        lay.addWidget(tbl_card, stretch=1)
        return page

    # --------------------------------------------------------------------------
    # TAB 5: NHẬN ĐỊNH BÁO CHÍ UY TÍN QUỐC TẾ & VIỆT NAM (DỊCH TIẾNG VIỆT & ĐỌC TOÀN BÀI)
    # --------------------------------------------------------------------------
    def _build_tab_press_news(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        top = QFrame()
        top.setObjectName("HeroCardPrimary")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(14, 10, 14, 10)
        self.lbl_press_tab_hdr = QLabel("📰 BÁO CHÍ UY TÍN ĐÃ DỊCH TIẾNG VIỆT: BBC SPORT • SKY SPORTS • THE GUARDIAN • ESPN • VNEXPRESS")
        self.lbl_press_tab_hdr.setStyleSheet("font-size: 13.5px; font-weight: 900; color: #FACC15;")
        tl.addWidget(self.lbl_press_tab_hdr, stretch=1)

        tl.addWidget(QLabel("Ngôn ngữ:"))
        self.cmb_press_lang = QComboBox()
        self.cmb_press_lang.addItem("🇻🇳 Bản dịch Tiếng Việt", "vi")
        self.cmb_press_lang.addItem("🇻🇳 + 🇬🇧 Song ngữ Việt - Anh", "bi")
        self.cmb_press_lang.addItem("🇬🇧 Nguyên bản Tiếng Anh", "orig")
        self.cmb_press_lang.currentIndexChanged.connect(
            lambda: self._populate_press_news_tab(self.current_prediction) if self.current_prediction else None
        )
        tl.addWidget(self.cmb_press_lang)

        btn_refresh_press = QPushButton("🔄 Tải & Dịch Tin Mới Ngay")
        btn_refresh_press.setObjectName("EmeraldBtn")
        btn_refresh_press.clicked.connect(lambda: self._start_online_sync(current_only=True, silent=False))
        tl.addWidget(btn_refresh_press)
        lay.addWidget(top)

        self.lbl_press_match_summary = QLabel("Đang tải và dịch luồng nhận định báo chí cho cặp đấu đang chọn...")
        self.lbl_press_match_summary.setWordWrap(True)
        self.lbl_press_match_summary.setStyleSheet("color: #A7F3D0; font-weight: 700; font-size: 12.5px; padding: 4px 6px;")
        lay.addWidget(self.lbl_press_match_summary)

        self._curated_press_rows: List[dict] = []
        self.tbl_press_main = QTableWidget(0, 7)
        self.tbl_press_main.setHorizontalHeaderLabels([
            "Nguồn Báo Uy Tín", "Phân Hạng", "Liên Quan", "Tín Hiệu Chuyên Gia",
            "Tiêu Đề & Tóm Tắt Đã Dịch Tiếng Việt", "Đọc Toàn Bài (Dịch Việt)", "Mở Web Dịch Việt"
        ])
        configure_readable_table(
            self.tbl_press_main,
            sortable=False,
            wrap_cols=(4,),
            min_widths={0: 145, 1: 112, 2: 132, 3: 145, 4: 410, 5: 152, 6: 136},
            max_single_line_width=285,
        )
        self.tbl_press_main.cellDoubleClicked.connect(self._on_main_press_double_clicked)
        lay.addWidget(self.tbl_press_main, stretch=1)
        return page

    def _on_main_press_double_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._curated_press_rows):
            dlg = PressArticleReaderDialog(self._curated_press_rows[row], self)
            dlg.exec()

    # --------------------------------------------------------------------------
    # TAB 4: MA TRẬN TỈ SỐ 6x6 & THỊ TRƯỜNG BÀN THẮNG
    # --------------------------------------------------------------------------
    def _build_tab_score_matrix(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(10)

        # Left: 6x6 Exact Score Heatmap
        hm_card = QFrame()
        hm_card.setObjectName("Card")
        hl = QVBoxLayout(hm_card)
        hl.setContentsMargins(12, 10, 12, 10)
        self.lbl_hm_title = QLabel("🔥 Ma Trận Xác Suất 36 Tỉ Số Chính Xác (0–5 Bàn • Di chuột vào từng ô để xem chi tiết)")
        self.lbl_hm_title.setStyleSheet("font-weight: 800; color: #FACC15; font-size: 13px;")
        hl.addWidget(self.lbl_hm_title)
        self.heatmap_6x6 = ScoreHeatmap6x6Widget()
        hl.addWidget(self.heatmap_6x6, stretch=1)
        self.lbl_top_scores = QLabel("")
        self.lbl_top_scores.setStyleSheet("color: #6EE7B7; font-weight: 800; font-size: 12.5px; padding-top: 4px;")
        hl.addWidget(self.lbl_top_scores)
        lay.addWidget(hm_card, stretch=12)

        # Right: Secondary Markets Table + 15-min Period Scoring Chart
        mkt_card = QFrame()
        mkt_card.setObjectName("Card")
        ml = QVBoxLayout(mkt_card)
        ml.setContentsMargins(12, 10, 12, 10)
        ml.addWidget(QLabel("📈 Bảng Xác Suất Bàn Thắng (Tài/Xỉu), Kèo Kép An Toàn & Kèo Chấp:"))

        self.tbl_markets = QTableWidget(9, 3)
        self.tbl_markets.setHorizontalHeaderLabels(["Hạng Mục Dự Báo", "Xác Suất AI", "Nhận Định Dễ Hiểu"])
        configure_readable_table(
            self.tbl_markets,
            sortable=False,
            wrap_cols=(0, 2),
            min_widths={0: 235, 1: 110, 2: 230},
            max_single_line_width=290,
        )
        ml.addWidget(self.tbl_markets, stretch=1)

        self.period_chart = PeriodGoalIntensityWidget()
        ml.addWidget(self.period_chart)
        lay.addWidget(mkt_card, stretch=11)
        return page

    # --------------------------------------------------------------------------
    # TAB 5: BẢNG XẾP HẠNG & SỨC MẠNH ELO
    # --------------------------------------------------------------------------
    def _build_tab_standings(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        top = QFrame()
        top.setObjectName("Card")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        tl.addWidget(QLabel("🏆 Chọn bảng xếp hạng mùa giải 2026/27:"))
        self.cmb_standings_lg = QComboBox()
        self.cmb_standings_lg.addItem("🦁 Ngoại Hạng Anh — Premier League (20 CLB)", "EPL")
        self.cmb_standings_lg.addItem("⭐ Cúp C1 Châu Âu — League Phase (36 CLB)", "UCL")
        self.cmb_standings_lg.currentIndexChanged.connect(self._refresh_standings_table)
        tl.addWidget(self.cmb_standings_lg)
        tl.addWidget(QLabel("   💡 Công (α > 1.0) = Tấn công mạnh hơn TB giải • Thủ (β < 1.0) = Phòng ngự chắc hơn TB giải"))
        tl.addStretch(1)
        lay.addWidget(top)

        self.tbl_standings = QTableWidget(0, 12)
        self.tbl_standings.setHorizontalHeaderLabels([
            "Hạng", "Câu Lạc Bộ", "Trận", "Thắng", "Hòa", "Thua",
            "Bàn Thắng/Bại", "Hiệu Số", "Điểm", "Điểm Elo", "Sức Công (α)", "Độ Kín Thủ (β)"
        ])
        configure_readable_table(
            self.tbl_standings,
            sortable=True,
            expand_cols=(1,),
            min_widths={0: 62, 1: 185, 2: 64, 3: 68, 4: 62, 5: 64, 6: 120, 7: 78, 8: 68, 9: 95, 10: 108, 11: 116},
        )
        lay.addWidget(self.tbl_standings, stretch=1)
        return page

    # --------------------------------------------------------------------------
    # TAB 6: KIỂM ĐỊNH WALK-FORWARD BACKTEST
    # --------------------------------------------------------------------------
    def _build_tab_backtest(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        bar = QFrame()
        bar.setObjectName("Card")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 8, 12, 8)
        bl.addWidget(QLabel("🧪 Số trận lịch sử gần nhất dùng để kiểm định độc lập:"))
        self.cmb_bt_size = QComboBox()
        for n in (100, 200, 260, 400, 600):
            self.cmb_bt_size.addItem(f"{n} trận đã kết thúc gần nhất", n)
        self.cmb_bt_size.setCurrentIndex(2)
        bl.addWidget(self.cmb_bt_size)

        btn_run_bt = QPushButton("▶ Chạy Kiểm Định Mô Hình")
        btn_run_bt.setObjectName("EmeraldBtn")
        btn_run_bt.clicked.connect(self._run_backtest_evaluation)
        bl.addWidget(btn_run_bt)

        self.lbl_bt_metrics = QLabel("")
        self.lbl_bt_metrics.setStyleSheet("color: #FACC15; font-weight: 800; margin-left: 12px;")
        bl.addWidget(self.lbl_bt_metrics, stretch=1)
        lay.addWidget(bar)

        self.tbl_backtest = QTableWidget(0, 8)
        self.tbl_backtest.setHorizontalHeaderLabels([
            "Ngày", "Giải", "Chủ Nhà", "Tỉ Số Thực", "Đội Khách",
            "Xác Suất AI (1-X-2)", "Cửa AI Chọn", "Đánh Giá Kèo Kép"
        ])
        configure_readable_table(
            self.tbl_backtest,
            sortable=True,
            expand_cols=(2, 4, 6),
            min_widths={0: 104, 1: 72, 2: 145, 3: 96, 4: 145, 5: 175, 6: 170, 7: 140},
        )
        lay.addWidget(self.tbl_backtest, stretch=1)
        return page

    # --------------------------------------------------------------------------
    # TAB 7: KHO CƠ SỞ DỮ LIỆU JSON (1 GIẢI 1 NĂM = 1 FILE JSON)
    # --------------------------------------------------------------------------
    def _build_tab_json_db(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(10)

        left = QFrame()
        left.setObjectName("Card")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(10, 10, 10, 10)
        ll.addWidget(QLabel("🗄️ Danh sách các tệp JSON độc lập theo Giải & Mùa giải (data/seasons/*.json):"))

        self.tbl_json_files = QTableWidget(0, 6)
        self.tbl_json_files.setHorizontalHeaderLabels(["Tệp JSON", "Giải", "Mùa Giải", "Đã Đấu", "Sắp Đấu", "Dung Lượng"])
        configure_readable_table(
            self.tbl_json_files,
            sortable=True,
            expand_cols=(0,),
            min_widths={0: 175, 1: 68, 2: 102, 3: 78, 4: 82, 5: 105},
        )
        self.tbl_json_files.itemSelectionChanged.connect(self._on_json_file_selected)
        ll.addWidget(self.tbl_json_files, stretch=1)
        lay.addWidget(left, stretch=11)

        right = QFrame()
        right.setObjectName("Card")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(10, 10, 10, 10)
        self.lbl_json_preview = QLabel("📄 Cấu trúc nội dung tệp JSON:")
        self.lbl_json_preview.setStyleSheet("font-weight: 800; color: #38BDF8;")
        rl.addWidget(self.lbl_json_preview)
        self.txt_json_viewer = QPlainTextEdit()
        self.txt_json_viewer.setReadOnly(True)
        rl.addWidget(self.txt_json_viewer, stretch=1)
        lay.addWidget(right, stretch=11)
        return page

    # --------------------------------------------------------------------------
    # ⚡ PRO STUDIO ALL-IN-ONE COMMAND COCKPIT (F2)
    # --------------------------------------------------------------------------
    def _build_pro_cockpit_workspace(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(8)

        ribbon = QFrame()
        ribbon.setObjectName("HeroCardPrimary")
        rl = QHBoxLayout(ribbon)
        rl.setContentsMargins(14, 8, 14, 8)
        self.lbl_pro_banner = QLabel("⚡ BÀN ĐIỀU HÀNH ĐỊNH LƯỢNG PRO STUDIO — TOÀN CẢNH SÂN 2D • MA TRẬN 6×6 • 14 THUẬT TOÁN")
        self.lbl_pro_banner.setStyleSheet("font-size: 13.5px; font-weight: 900; color: #FACC15;")
        rl.addWidget(self.lbl_pro_banner, stretch=1)

        btn_pro_sim = QPushButton("▶ Mô Phỏng Trận Này (90')")
        btn_pro_sim.setObjectName("EmeraldBtn")
        btn_pro_sim.clicked.connect(lambda: self._trigger_live_simulation(new_seed=True, on_pro=True))
        rl.addWidget(btn_pro_sim)

        btn_back_std = QPushButton("↩ Quay về Giao diện Tab Tiêu Chuẩn (F2)")
        btn_back_std.clicked.connect(self._toggle_pro_cockpit)
        rl.addWidget(btn_back_std)
        lay.addWidget(ribbon)

        grid = QSplitter(Qt.Orientation.Horizontal)

        self.pro_pitch_2d = TacticalPitch2DWidget()
        grid.addWidget(self.pro_pitch_2d)

        right_split = QSplitter(Qt.Orientation.Vertical)
        self.pro_algo_chart = AlgorithmCouncilChartWidget()
        self.pro_heatmap = ScoreHeatmap6x6Widget()
        right_split.addWidget(self.pro_algo_chart)
        right_split.addWidget(self.pro_heatmap)
        grid.addWidget(right_split)

        grid.setStretchFactor(0, 13)
        grid.setStretchFactor(1, 10)
        lay.addWidget(grid, stretch=1)
        return page

    # ==========================================================================
    # DATA LOADING, AGGREGATION & ENGINE EXECUTION
    # ==========================================================================
    def _reload_local_database(self) -> None:
        self.dataset = load_aggregated_dataset()
        self.historical_engines_cache.clear()
        today_iso = datetime.now().strftime("%Y-%m-%d")
        self.engine = FootballProbabilityEngine(self.dataset["finished_matches"], reference_date=today_iso)
        self.backtest = self.engine.backtest_summary(sample_size=260)

        self.lbl_subtitle.setText(
            f"Đã hợp nhất {self.dataset['total_files']} tệp JSON ({self.dataset['total_matches']:,} trận • "
            f"{len(self.dataset['teams'])} CLB) | Kiểm định Kèo Kép: {self.backtest.get('double_chance_accuracy', 0)*100:.1f}%"
        )

        # Build sorted index of all dates that have matches (past & upcoming) + past-dates quick dropdown
        date_stats: Dict[str, dict] = defaultdict(lambda: {"EPL": 0, "UCL": 0, "finished": 0, "total": 0})
        for m in self.dataset["all_matches"]:
            vd, _ = _utc_to_vn(m.get("datetime_utc", ""))
            if vd:
                date_stats[vd][m["league_id"]] += 1
                date_stats[vd]["total"] += 1
                if m.get("status") == "FINISHED":
                    date_stats[vd]["finished"] += 1

        self.available_match_dates = sorted(date_stats.keys())

        self.cmb_history_dates.blockSignals(True)
        self.cmb_history_dates.clear()
        self.cmb_history_dates.addItem("— Chọn ngày đã thi đấu để xem lại dự đoán cũ —", "")
        past_dates = [d for d in reversed(self.available_match_dates) if date_stats[d]["finished"] > 0]
        for d in past_dates:
            st = date_stats[d]
            yyyy, mm, dd = d.split("-")
            parts = []
            if st["EPL"]:
                parts.append(f"{st['EPL']} trận EPL")
            if st["UCL"]:
                parts.append(f"{st['UCL']} trận C1")
            self.cmb_history_dates.addItem(f"📅 {dd}/{mm}/{yyyy}  ({' + '.join(parts)})", d)
        self.cmb_history_dates.blockSignals(False)

        # Populate custom team selectors sorted by Elo
        teams_sorted = sorted(self.dataset["teams"], key=lambda t: self.engine.elo.get(t, 1500.0), reverse=True)
        self.cmb_custom_home.blockSignals(True)
        self.cmb_custom_away.blockSignals(True)
        self.cmb_custom_home.clear()
        self.cmb_custom_away.clear()
        for t in teams_sorted:
            elo_v = int(round(self.engine.elo.get(t, 1500.0)))
            self.cmb_custom_home.addItem(f"{t} (Elo {elo_v})", t)
            self.cmb_custom_away.addItem(f"{t} (Elo {elo_v})", t)
        idx_h = self.cmb_custom_home.findData("Arsenal")
        idx_a = self.cmb_custom_away.findData("Real Madrid")
        if idx_h >= 0:
            self.cmb_custom_home.setCurrentIndex(idx_h)
        if idx_a >= 0:
            self.cmb_custom_away.setCurrentIndex(idx_a)
        self.cmb_custom_home.blockSignals(False)
        self.cmb_custom_away.blockSignals(False)

        # Populate Referee selector from empirical referee profiles in JSON DB
        self.cmb_referee.blockSignals(True)
        cur_ref = self.cmb_referee.currentData() or ""
        self.cmb_referee.clear()
        self.cmb_referee.addItem("Tự động (Theo hồ sơ trận / TB Giải đấu)", "")
        refs_sorted = sorted(
            self.engine.referee_profiles.values(),
            key=lambda r: (0 if r["competition"] == "EPL" else 1, -r["matches"]),
        )
        for r in refs_sorted:
            self.cmb_referee.addItem(
                f"[{r['competition']}] {r['name']} — TB {r['avg_yellow']} thẻ vàng/trận ({r['style'].split('—')[0].strip()})",
                r["name"],
            )
        idx_r = self.cmb_referee.findData(cur_ref)
        if idx_r >= 0:
            self.cmb_referee.setCurrentIndex(idx_r)
        self.cmb_referee.blockSignals(False)

        self._refresh_daily_matches()
        self._refresh_standings_table()
        self._refresh_json_files_table()
        self._run_backtest_evaluation()

    def _get_engine_as_of(self, target_vn_date: str) -> FootballProbabilityEngine:
        """
        Causal Walk-Forward Time-Machine Engine:
        If `target_vn_date` has already-played matches in the past, trains an engine strictly on
        matches BEFORE `target_vn_date` so the user sees the TRUE historical pre-match prediction
        without future data leakage! Cached in memory for instant switching.
        """
        assert self.engine is not None
        today_iso = datetime.now().strftime("%Y-%m-%d")
        if target_vn_date >= today_iso:
            return self.engine
        if target_vn_date in self.historical_engines_cache:
            return self.historical_engines_cache[target_vn_date]

        prior_matches = []
        for m in self.dataset.get("finished_matches", []):
            vd, _ = _utc_to_vn(m.get("datetime_utc", ""))
            if (vd and vd < target_vn_date) or (not vd and m.get("date", "") < target_vn_date):
                prior_matches.append(m)

        if len(prior_matches) < 40:
            # Very early 2024 season start fallback
            return self.engine

        hist_eng = FootballProbabilityEngine(prior_matches, reference_date=target_vn_date)
        if len(self.historical_engines_cache) > 24:
            self.historical_engines_cache.clear()
        self.historical_engines_cache[target_vn_date] = hist_eng
        return hist_eng

    def _on_calendar_date_picked(self) -> None:
        """When user picks a date on the QDateEdit calendar, switch to exact-day view if that date has matches."""
        qdate = self.date_picker.date().toString("yyyy-MM-dd")
        today_iso = datetime.now().strftime("%Y-%m-%d")
        if qdate < today_iso and self.cmb_query_mode.currentData() == "smart":
            self.cmb_query_mode.blockSignals(True)
            idx_ex = self.cmb_query_mode.findData("exact")
            if idx_ex >= 0:
                self.cmb_query_mode.setCurrentIndex(idx_ex)
            self.cmb_query_mode.blockSignals(False)
        # Populate Referee selector from empirical referee profiles in JSON DB
        self.cmb_referee.blockSignals(True)
        cur_ref = self.cmb_referee.currentData() or ""
        self.cmb_referee.clear()
        self.cmb_referee.addItem("Tự động (Theo hồ sơ trận / TB Giải đấu)", "")
        refs_sorted = sorted(
            self.engine.referee_profiles.values(),
            key=lambda r: (0 if r["competition"] == "EPL" else 1, -r["matches"]),
        )
        for r in refs_sorted:
            self.cmb_referee.addItem(
                f"[{r['competition']}] {r['name']} — TB {r['avg_yellow']} thẻ vàng/trận ({r['style'].split('—')[0].strip()})",
                r["name"],
            )
        idx_r = self.cmb_referee.findData(cur_ref)
        if idx_r >= 0:
            self.cmb_referee.setCurrentIndex(idx_r)
        self.cmb_referee.blockSignals(False)

        self._refresh_daily_matches()

    def _on_history_combo_selected(self) -> None:
        d_str = str(self.cmb_history_dates.currentData() or "")
        if not d_str:
            return
        yyyy, mm, dd = [int(x) for x in d_str.split("-")]
        self.cmb_query_mode.blockSignals(True)
        idx_ex = self.cmb_query_mode.findData("exact")
        if idx_ex >= 0:
            self.cmb_query_mode.setCurrentIndex(idx_ex)
        self.cmb_query_mode.blockSignals(False)
        self.date_picker.setDate(QDate(yyyy, mm, dd))

    def _step_matchday(self, direction: int) -> None:
        """Jumps backward (-1) or forward (+1) to the nearest date that actually has EPL/UCL matches!"""
        if not self.available_match_dates:
            return
        league = str(self.cmb_league.currentData() or "ALL")
        pool = self.dataset.get("all_matches", [])
        if league in ("EPL", "UCL"):
            pool = [m for m in pool if m["league_id"] == league]
        active_dates = sorted({
            _utc_to_vn(m.get("datetime_utc", ""))[0]
            for m in pool
            if _utc_to_vn(m.get("datetime_utc", ""))[0]
        })
        if not active_dates:
            return

        cur = self.date_picker.date().toString("yyyy-MM-dd")
        target = None
        if direction < 0:
            prevs = [d for d in active_dates if d < cur]
            target = prevs[-1] if prevs else active_dates[0]
        else:
            nexts = [d for d in active_dates if d > cur]
            target = nexts[0] if nexts else active_dates[-1]

        if target:
            yyyy, mm, dd = [int(x) for x in target.split("-")]
            self.cmb_query_mode.blockSignals(True)
            idx_ex = self.cmb_query_mode.findData("exact")
            if idx_ex >= 0:
                self.cmb_query_mode.setCurrentIndex(idx_ex)
            self.cmb_query_mode.blockSignals(False)
            self.date_picker.setDate(QDate(yyyy, mm, dd))

    def _jump_to_today(self) -> None:
        self.cmb_history_dates.blockSignals(True)
        self.cmb_history_dates.setCurrentIndex(0)
        self.cmb_history_dates.blockSignals(False)
        self.cmb_query_mode.blockSignals(True)
        self.cmb_query_mode.setCurrentIndex(0)  # smart mode
        self.cmb_query_mode.blockSignals(False)
        self.date_picker.blockSignals(True)
        self.date_picker.setDate(QDate.currentDate())
        self.date_picker.blockSignals(False)
        # Populate Referee selector from empirical referee profiles in JSON DB
        self.cmb_referee.blockSignals(True)
        cur_ref = self.cmb_referee.currentData() or ""
        self.cmb_referee.clear()
        self.cmb_referee.addItem("Tự động (Theo hồ sơ trận / TB Giải đấu)", "")
        refs_sorted = sorted(
            self.engine.referee_profiles.values(),
            key=lambda r: (0 if r["competition"] == "EPL" else 1, -r["matches"]),
        )
        for r in refs_sorted:
            self.cmb_referee.addItem(
                f"[{r['competition']}] {r['name']} — TB {r['avg_yellow']} thẻ vàng/trận ({r['style'].split('—')[0].strip()})",
                r["name"],
            )
        idx_r = self.cmb_referee.findData(cur_ref)
        if idx_r >= 0:
            self.cmb_referee.setCurrentIndex(idx_r)
        self.cmb_referee.blockSignals(False)

        self._refresh_daily_matches()

    def _refresh_daily_matches(self) -> None:
        if not self.engine:
            return
        qdate = self.date_picker.date().toString("yyyy-MM-dd")
        league = str(self.cmb_league.currentData() or "ALL")
        mode = str(self.cmb_query_mode.currentData() or "smart")

        pool = self.dataset["all_matches"]
        if league in ("EPL", "UCL"):
            pool = [m for m in pool if m["league_id"] == league]

        annotated = []
        for m in pool:
            vd, vt = _utc_to_vn(m.get("datetime_utc", ""))
            annotated.append((vd, vt, m))

        exact_day = [(vd, vt, m) for vd, vt, m in annotated if vd == qdate or m.get("date") == qdate]

        if mode == "exact":
            selected = exact_day
            banner = f"📋 Lịch thi đấu đúng ngày {qdate} ({len(selected)} trận)"
        elif mode == "upcoming":
            selected = [(vd, vt, m) for vd, vt, m in annotated if vd >= qdate and m["status"] != "FINISHED"][:20]
            banner = f"📋 20 trận sắp khởi tranh tính từ {qdate}"
        elif mode == "recent":
            fin = [(vd, vt, m) for vd, vt, m in annotated if m["status"] == "FINISHED"]
            selected = list(reversed(fin[-20:]))
            banner = "📋 20 trận vừa kết thúc gần nhất (Đối chiếu dự đoán AI với tỉ số thực tế)"
        else:
            if exact_day:
                selected = exact_day
                banner = f"📋 Trận đấu diễn ra trong ngày {qdate} ({len(selected)} trận)"
            else:
                selected = []
                lgs = [league] if league in ("EPL", "UCL") else ["EPL", "UCL"]
                next_info = []
                for lg in lgs:
                    up = [(vd, vt, m) for vd, vt, m in annotated if m["league_id"] == lg and vd >= qdate and m["status"] != "FINISHED"]
                    if up:
                        d0 = up[0][0]
                        cutoff = (datetime.strptime(d0, "%Y-%m-%d") + timedelta(days=2)).strftime("%Y-%m-%d")
                        batch = [x for x in up if x[0] <= cutoff][:10]
                        selected.extend(batch)
                        next_info.append(f"{lg}: {d0}")
                banner = f"📋 Ngày {qdate} tạm nghỉ — Tự động nạp vòng đấu kế tiếp ({' | '.join(next_info)})"

        # Determine causal pre-match engine if reviewing a historical date!
        today_iso = datetime.now().strftime("%Y-%m-%d")
        is_historical_review = (qdate < today_iso and mode == "exact") or (mode == "recent")

        if mode == "exact" and qdate < today_iso:
            active_eng = self._get_engine_as_of(qdate)
            n_prior = len(active_eng.matches)
            banner = (
                f"⏪ XEM LẠI DỰ ĐOÁN QUÁ KHỨ NGÀY {qdate} ({len(selected)} trận) — "
                f"AI chỉ học {n_prior:,} trận TRƯỚC ngày {qdate} để đối chiếu khách quan với kết quả thực!"
            )

        self.lbl_daily_banner.setText(banner)
        self.current_matches_cards.clear()

        self.tbl_matches.setSortingEnabled(False)
        self.tbl_matches.setRowCount(len(selected))

        finished_in_view = 0
        exact_1x2_hits = 0
        safe_dc_hits = 0

        for row_idx, (vd, vt, m) in enumerate(selected):
            # Use causal pre-match engine for each historical match date!
            row_eng = self._get_engine_as_of(vd) if (m["status"] == "FINISHED" and vd < today_iso) else self.engine
            pred = row_eng.predict_match(
                m["home_team"], m["away_team"], league_id=m["league_id"], market_odds=m.get("market_odds"), n_sims=3000
            )
            card = {"match": m, "vn_date": vd, "vn_time": vt, "pred": pred, "engine": row_eng}
            self.current_matches_cards.append(card)

            lg_item = QTableWidgetItem("Ngoại Hạng Anh" if m["league_id"] == "EPL" else "C1 Châu Âu")
            lg_item.setForeground(QColor("#D8B4FE") if m["league_id"] == "EPL" else QColor("#7DD3FC"))
            lg_item.setData(Qt.ItemDataRole.UserRole, row_idx)

            yyyy_s, mm_s, dd_s = vd.split("-") if len(vd) == 10 else ("", "", vd)
            time_item = QTableWidgetItem(f"{dd_s}/{mm_s} {vt}" if mm_s else f"{vd} {vt}")
            home_item = QTableWidgetItem(m["home_team"])
            home_item.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

            is_fin = m["status"] == "FINISHED" and m.get("home_goals") is not None
            if is_fin:
                sc_txt = f"KQ: {m['home_goals']} - {m['away_goals']} (xG {pred['expected_goals']['home']}-{pred['expected_goals']['away']})"
                sc_col = QColor("#FACC15")
            else:
                sc_txt = f"xG {pred['expected_goals']['home']:.2f} - {pred['expected_goals']['away']:.2f}"
                sc_col = QColor("#38BDF8")
            sc_item = NumericSortItem(sc_txt, pred["expected_goals"]["total"])
            sc_item.setForeground(sc_col)
            sc_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            away_item = QTableWidgetItem(m["away_team"])
            away_item.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

            ph = pred["ensemble_probs"]["home"] * 100
            pd = pred["ensemble_probs"]["draw"] * 100
            pa = pred["ensemble_probs"]["away"] * 100

            it_ph = NumericSortItem(f"{ph:.1f}%", ph)
            it_pd = NumericSortItem(f"{pd:.1f}%", pd)
            it_pa = NumericSortItem(f"{pa:.1f}%", pa)
            it_ph.setForeground(QColor("#6EE7B7"))
            it_pa.setForeground(QColor("#7DD3FC"))
            for it in (it_ph, it_pd, it_pa):
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            o25 = pred["markets"]["over_25"] * 100
            it_o25 = NumericSortItem(f"{o25:.0f}%", o25)
            it_o25.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # Inline Corners & Cards right in the daily match table so user NEVER has to switch tabs!
            td_row = pred.get("tactical_deep", {})
            cn_row = td_row.get("corners", {})
            cd_row = td_row.get("cards_and_fouls", {})
            c_tot = float(cn_row.get("expected_total", 10.0))
            c_o95 = float(cn_row.get("over_95", 0.5)) * 100
            it_corners = NumericSortItem(f"🚩 {c_tot:.1f} (T9.5: {c_o95:.0f}%)", c_tot)
            it_corners.setForeground(QColor("#A7F3D0"))
            it_corners.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            y_tot = float(cd_row.get("expected_yellow_total", 4.1))
            y_o35 = float(cd_row.get("over_35_cards", 0.5)) * 100
            it_cards = NumericSortItem(f"🟨 {y_tot:.1f} (T3.5: {y_o35:.0f}%)", y_tot)
            it_cards.setForeground(QColor("#FDBA74"))
            it_cards.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            pick_txt = f"★ {pred['recommendation']['pick_label']} ({pred['recommendation']['top_score']})"
            it_pick = QTableWidgetItem(pick_txt)
            it_pick.setForeground(QColor("#FDE047"))

            cons_txt = f"{pred['recommendation']['consensus']} ({pred['recommendation']['confidence']}%)"
            it_cons = NumericSortItem(cons_txt, pred["recommendation"]["confidence"])
            it_cons.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # Column 11: Actual vs Predicted Audit Badge ("Đối Chiếu KQ")
            if is_fin:
                finished_in_view += 1
                hg_act, ag_act = int(m["home_goals"]), int(m["away_goals"])
                act_idx = 0 if hg_act > ag_act else (1 if hg_act == ag_act else 2)
                probs_3 = [ph, pd, pa]
                top1_idx = int(max(range(3), key=lambda k: probs_3[k]))
                top2_idx = sorted(range(3), key=lambda k: probs_3[k], reverse=True)[:2]

                # Check whether AI primary recommendation (including 1X/X2/Draw-Zone) won!
                pick_lbl_m = pred["recommendation"]["pick_label"]
                act_ch = "H" if hg_act > ag_act else ("D" if hg_act == ag_act else "A")
                if "1X" in pick_lbl_m:
                    pick_won = act_ch in ("H", "D")
                elif "X2" in pick_lbl_m:
                    pick_won = act_ch in ("A", "D")
                elif "Hòa" in pick_lbl_m:
                    pick_won = act_ch == "D"
                elif m["home_team"] in pick_lbl_m:
                    pick_won = act_ch == "H"
                else:
                    pick_won = act_ch == "A"

                exact_score_str = f"{hg_act}-{ag_act}"
                if exact_score_str == pred["recommendation"]["top_score"]:
                    audit_txt = "🏆 TRÚNG TỈ SỐ!"
                    audit_col = QColor("#FACC15")
                    audit_val = 3.0
                    exact_1x2_hits += 1
                    safe_dc_hits += 1
                elif act_idx == top1_idx or pick_won:
                    audit_txt = "✔ ĐÚNG KÈO CHỐT"
                    audit_col = QColor("#10B981")
                    audit_val = 2.0
                    if act_idx == top1_idx:
                        exact_1x2_hits += 1
                    safe_dc_hits += 1
                elif act_idx in top2_idx:
                    audit_txt = "✔ Ăn Kèo Kép"
                    audit_col = QColor("#38BDF8")
                    audit_val = 1.0
                    safe_dc_hits += 1
                else:
                    audit_txt = "✘ Ngược kèo"
                    audit_col = QColor("#FDA4AF")
                    audit_val = 0.0
                it_audit = NumericSortItem(audit_txt, audit_val)
                it_audit.setForeground(audit_col)
                it_audit.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            else:
                it_audit = NumericSortItem("⏳ Chưa đá", -1.0)
                it_audit.setForeground(QColor("#94A3B8"))
            it_audit.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            for col_i, item in enumerate([
                lg_item, time_item, home_item, sc_item, away_item,
                it_ph, it_pd, it_pa, it_o25, it_corners, it_cards, it_pick, it_cons, it_audit
            ]):
                self.tbl_matches.setItem(row_idx, col_i, item)

        self.tbl_matches.setSortingEnabled(True)
        autofit_table_columns(self.tbl_matches)
        self._update_daily_kpis(finished_in_view, exact_1x2_hits, safe_dc_hits)

        if self.current_matches_cards:
            self.tbl_matches.selectRow(0)

    def _update_daily_kpis(self, finished_in_view: int = 0, exact_1x2_hits: int = 0, safe_dc_hits: int = 0) -> None:
        cards = self.current_matches_cards
        bt = self.backtest
        if finished_in_view > 0:
            self.kpi_cards[3][0].setText("🎯 ĐỐI CHIẾU NGÀY ĐANG XEM LẠI")
            self.kpi_cards[3][1].setText(f"Đúng {safe_dc_hits}/{finished_in_view} trận ({safe_dc_hits/finished_in_view*100:.0f}%)")
            self.kpi_cards[3][2].setText(f"Đúng thẳng 1X2: {exact_1x2_hits}/{finished_in_view} trận ({exact_1x2_hits/finished_in_view*100:.0f}%)")
        else:
            self.kpi_cards[3][0].setText("🎯 HIỆU NĂNG KIỂM ĐỊNH BACKTEST")
            self.kpi_cards[3][1].setText(f"{bt.get('double_chance_accuracy', 0)*100:.1f}% (Kèo 1X/X2)")
            self.kpi_cards[3][2].setText(f"1X2 thẳng: {bt.get('accuracy_1x2', 0)*100:.1f}% • Brier: {bt.get('brier_score', 0)}")

        if not cards:
            self.kpi_cards[0][1].setText("Không có trận")
            self.kpi_cards[1][1].setText("--")
            self.kpi_cards[2][1].setText("0 trận")
            return

        best_conf = max(cards, key=lambda c: c["pred"]["recommendation"]["confidence"])
        best_o25 = max(cards, key=lambda c: c["pred"]["markets"]["over_25"])
        avg_xg = sum(c["pred"]["expected_goals"]["total"] for c in cards) / len(cards)

        p0 = best_conf["pred"]
        self.kpi_cards[0][1].setText(f"{p0['home_team']} vs {p0['away_team']}")
        self.kpi_cards[0][2].setText(f"{p0['recommendation']['pick_label']} • Đồng thuận {p0['recommendation']['consensus']} ({p0['recommendation']['confidence']}%)")

        p1 = best_o25["pred"]
        self.kpi_cards[1][1].setText(f"{p1['home_team']} vs {p1['away_team']}")
        self.kpi_cards[1][2].setText(f"Tài 2.5: {p1['markets']['over_25']*100:.1f}% • Tổng xG dự kiến: {p1['expected_goals']['total']:.2f} bàn")

        self.kpi_cards[2][1].setText(f"{len(cards)} trận đấu")
        self.kpi_cards[2][2].setText(f"Kỳ vọng bàn thắng TB: {avg_xg:.2f} bàn/trận")

    def _on_daily_table_selected(self) -> None:
        items = self.tbl_matches.selectedItems()
        if not items:
            return
        row = items[0].row()
        first_cell = self.tbl_matches.item(row, 0)
        if not first_cell:
            return
        idx = int(first_cell.data(Qt.ItemDataRole.UserRole))
        if 0 <= idx < len(self.current_matches_cards):
            card = self.current_matches_cards[idx]
            self._populate_quick_briefing(card["pred"], card.get("match"))
            self._start_full_match_load(
                card["pred"]["home_team"],
                card["pred"]["away_team"],
                card["pred"]["league_id"],
                card["match"].get("market_odds"),
                custom_engine=card.get("engine"),
                actual_match=card.get("match"),
            )

    def _on_daily_table_double_clicked(self, _row: int, _col: int) -> None:
        self.open_match_deep_popup(0)

    def open_match_deep_popup(self, initial_tab: int = 0) -> None:
        """Opens the comprehensive All-in-One Match Analytics Popup Window!"""
        if not self.engine:
            return
        pred = self.current_prediction
        if not pred and self.current_matches_cards:
            c0 = self.current_matches_cards[0]
            pred = c0["pred"]
            self._active_actual_match = c0.get("match")
        if not pred:
            return
        # Ensure lineups exist on pred before opening popup
        if "lineups" not in pred:
            pred["lineups"] = {
                "home": fetch_team_lineup(pred["home_team"]),
                "away": fetch_team_lineup(pred["away_team"]),
            }
        dlg = MatchDeepPopupDialog(
            pred=pred,
            engine=self.engine,
            actual_match=self._active_actual_match,
            parent=self,
            initial_tab=initial_tab,
        )
        dlg.exec()

    def _analyze_custom_duel(self) -> None:
        h = str(self.cmb_custom_home.currentData() or "Arsenal")
        a = str(self.cmb_custom_away.currentData() or "Real Madrid")
        lg = str(self.cmb_custom_lg.currentData() or "UCL")
        if h == a:
            QMessageBox.information(self, "Chọn 2 đội khác nhau", "Vui lòng chọn Đội Chủ nhà và Đội Khách khác nhau để phân tích!")
            return
        self._start_full_match_load(h, a, lg)
        self.tabs.setCurrentIndex(1)

    def _populate_quick_briefing(self, pred: dict, actual_match: Optional[dict] = None) -> None:
        self._active_actual_match = actual_match
        nar = pred.get("narrative", {})
        if actual_match and actual_match.get("status") == "FINISHED" and actual_match.get("home_goals") is not None:
            hg_a, ag_a = actual_match["home_goals"], actual_match["away_goals"]
            self.lbl_brief_match.setText(
                f"⏪ XEM LẠI: {pred['home_team']} {hg_a} - {ag_a} {pred['away_team']} (Dự kiến trước trận: xG {pred['expected_goals']['home']}-{pred['expected_goals']['away']})"
            )
        else:
            self.lbl_brief_match.setText(f"⚡ THỐNG KÊ NHANH: {pred['home_team']} vs {pred['away_team']} ({pred['league_id']})")
        self.lbl_brief_headline.setText(nar.get("headline", ""))
        rec = pred["recommendation"]
        best_bet = rec.get("best_market_bet", rec["pick_label"])
        best_prob = rec.get("best_market_prob", 0.72)
        self.lbl_brief_risk.setText(
            f"💎 Kèo Sáng Nhất Trận: {best_bet} ({best_prob*100:.1f}%)  |  Đồng thuận: {rec['consensus']} ({rec['confidence']}%)"
        )

        # Populate ALL 6 One-Stop Quick Cards (Result, Goals, BTTS/Score, Corners, Cards/Ref, 4-Lines/Press)
        eps = nar.get("easy_picks", [])
        td = pred.get("tactical_deep", {})
        cn = td.get("corners", {})
        cd = td.get("cards_and_fouls", {})
        ur_h = td.get("home_unit_ratings", {})
        ur_a = td.get("away_unit_ratings", {})
        pd = pred.get("press_digest", {})

        ep0 = f"{eps[0]['label']} ({eps[0]['prob']*100:.1f}%)" if len(eps) > 0 else pred["recommendation"]["pick_label"]
        ep1 = f"{eps[1]['label']} ({eps[1]['prob']*100:.0f}%) • xG: {pred['expected_goals']['home']}-{pred['expected_goals']['away']}" if len(eps) > 1 else "--"
        ep2 = f"{pred['recommendation']['btts_pick']} ({pred['markets']['btts_yes']*100:.0f}%) • Tỉ số: {eps[3]['label'] if len(eps)>3 else pred['recommendation']['top_score']}"
        ep3 = f"🚩 {cn.get('expected_total', 10.0):.1f} góc ({cn.get('expected_home', 5.2):.1f}-{cn.get('expected_away', 4.8):.1f}) • Tài 9.5: {cn.get('over_95', 0.5)*100:.0f}%"
        ep4 = f"🟨 {cd.get('expected_yellow_total', 4.1):.2f} thẻ • Tài 3.5: {cd.get('over_35_cards', 0.5)*100:.0f}% • Đỏ: {cd.get('red_card_prob', 0.12)*100:.0f}%"
        ep5 = (
            f"4 Tuyến: {ur_h.get('overall', 7.0):.2f} vs {ur_a.get('overall', 6.9):.2f} đ • "
            f"Báo chí: {pd.get('home_articles_count', 0)+pd.get('away_articles_count', 0)} bài ({pd.get('home_sentiment', 0):+.2f}/{pd.get('away_sentiment', 0):+.2f})"
        )

        six_values = [
            ("1. DỰ ĐOÁN KẾT QUẢ & KÈO KÉP", ep0, "#FACC15"),
            ("2. BÀN THẮNG (TÀI/XỈU & xG)", ep1, "#38BDF8"),
            ("3. ĐÔI CÔNG (BTTS) & TỈ SỐ", ep2, "#6EE7B7"),
            ("4. DỰ BÁO PHẠT GÓC (CORNERS)", ep3, "#A7F3D0"),
            ("5. DỰ BÁO THẺ PHẠT & TRỌNG TÀI", ep4, "#FDBA74"),
            ("6. ĐIỂM 4 TUYẾN & BÁO CHÍ UY TÍN", ep5, "#DDD6FE"),
        ]
        for idx, (cat_txt, val_txt, col_hex) in enumerate(six_values):
            self.easy_pick_labels[idx][0].setText(cat_txt)
            self.easy_pick_labels[idx][1].setText(val_txt)
            self.easy_pick_labels[idx][1].setStyleSheet(f"font-size: 11.5px; color: {col_hex}; font-weight: 800;")

        lines = [f"✔ {r}" for r in nar.get("reasons", [])]
        arts = pd.get("articles", [])[:4]
        if arts:
            lines.append("\n📰 ĐIỂM TIN BÁO CHÍ QUỐC TẾ (ĐÃ DỊCH TIẾNG VIỆT):")
            for a in arts:
                t_vi = a.get("title_vi") or a.get("title", "")
                lines.append(f"  • 🇻🇳 [{a.get('outlet', '')}] {t_vi}")
        self.txt_brief_reasons.setPlainText("\n".join(lines))

    def _start_full_match_load(
        self,
        home: str,
        away: str,
        league_id: str,
        odds: Optional[dict] = None,
        custom_engine: Optional[FootballProbabilityEngine] = None,
        actual_match: Optional[dict] = None,
    ) -> None:
        target_eng = custom_engine or self.engine
        if not target_eng:
            return

        # Determine referee: user override in dropdown -> or actual match referee from JSON DB!
        selected_ref = str(self.cmb_referee.currentData() or "") if hasattr(self, "cmb_referee") else ""
        if not selected_ref and actual_match and actual_match.get("referee"):
            selected_ref = str(actual_match["referee"])

        self._pred_req_seq += 1
        req_id = self._pred_req_seq
        self._pending_actual_matches[req_id] = actual_match

        self.status_bar.showMessage(f"Đang phân tích 22 cầu thủ, phạt góc, thẻ phạt & 10.000 kịch bản cho {home} vs {away}...", 4000)
        worker = LineupAndPredictionWorker(req_id, target_eng, home, away, league_id, odds, referee_name=selected_ref or None)
        self._active_workers.append(worker)
        self.pred_worker = worker

        def _cleanup_worker() -> None:
            if worker in self._active_workers:
                self._active_workers.remove(worker)
            worker.deleteLater()

        worker.finishedPrediction.connect(self._on_prediction_worker_done)
        worker.failedPrediction.connect(self._on_prediction_worker_failed)
        worker.finished.connect(_cleanup_worker)
        worker.start()

    def _on_prediction_worker_done(self, req_id: int, pred: dict) -> None:
        actual_m = self._pending_actual_matches.pop(req_id, None)
        # Ignore stale responses if the user already clicked another match!
        if req_id != self._pred_req_seq:
            return
        self._apply_deep_prediction(pred, actual_m)

    def _on_prediction_worker_failed(self, req_id: int, err: str) -> None:
        self._pending_actual_matches.pop(req_id, None)
        if req_id == self._pred_req_seq:
            self.status_bar.showMessage(f"Lưu ý nạp đội hình: {err}", 5000)

    def _apply_deep_prediction(self, pred: dict, actual_match: Optional[dict] = None) -> None:
        self.current_prediction = pred
        self._populate_quick_briefing(pred, actual_match)

        # Update Tab 2: 2D Pitch & Starting XI tables
        h_lu = pred["lineups"]["home"]
        a_lu = pred["lineups"]["away"]
        self.lbl_pitch_title.setText(
            f"🏟️ {pred['home_team']} ({pred['expected_goals']['home']} xG) vs "
            f"{pred['away_team']} ({pred['expected_goals']['away']} xG)"
        )
        self.lbl_live_clock.setText("CHỜ KHỞI TRANH (00')")
        self.lbl_live_score.setText("0 - 0")
        self.btn_play_sim.setText("▶ Chạy Mô Phỏng 90 Phút")

        ps = pred["projected_stats"]
        self.lbl_proj_stats.setText(
            f"📊 Thế trận dự kiến 90': Kiểm soát bóng {ps['possession_home']}% - {ps['possession_away']}%  |  "
            f"Tổng cú sút: {ps['shots_home']} - {ps['shots_away']}  |  "
            f"Trúng đích: {ps['sot_home']} - {ps['sot_away']}  |  Phạt góc: {ps['corners_home']} - {ps['corners_away']}"
        )

        self.pitch_2d.set_match_lineups(pred)
        self.pro_pitch_2d.set_match_lineups(pred)

        self.lbl_home_xi_hdr.setText(f"🏠 {pred['home_team']} ({h_lu['formation']})")
        self.lbl_away_xi_hdr.setText(f"✈️ {pred['away_team']} ({a_lu['formation']})")

        for tbl, starters in ((self.tbl_home_xi, h_lu["starters"]), (self.tbl_away_xi, a_lu["starters"])):
            tbl.setRowCount(len(starters))
            for i, pl in enumerate(starters):
                tbl.setItem(i, 0, QTableWidgetItem(str(pl.get("jersey", ""))))
                tbl.setItem(i, 1, QTableWidgetItem(str(pl.get("name", ""))))
                role_code = str(pl.get("tactical_role", ""))
                tbl.setItem(i, 2, QTableWidgetItem(self.ROLE_VI.get(role_code, role_code)))
                rt_val = pl.get("rating", 7.0)
                rt_it = QTableWidgetItem(f"{rt_val:.2f}")
                rt_it.setForeground(QColor("#6EE7B7") if rt_val >= 7.25 else (QColor("#FDE047") if rt_val >= 6.75 else QColor("#FDA4AF")))
                rt_it.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                rt_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                tbl.setItem(i, 3, rt_it)
            autofit_table_columns(tbl)

        # Update Tab 3: Players (GK/DEF/MID/FWD) • Corners • Cards & Referee
        self._populate_players_corners_cards_tab(pred)

        # Update Tab 4: 14 Algorithms Council & Radar
        self.lbl_algo_header.setText(
            f"⚖️ HỘI ĐỒNG 14 THUẬT TOÁN TỰ HIỆU CHỈNH: {pred['home_team']} ({pred['ensemble_probs']['home']*100:.1f}%) — "
            f"HÒA ({pred['ensemble_probs']['draw']*100:.1f}%) — {pred['away_team']} ({pred['ensemble_probs']['away']*100:.1f}%)"
        )
        self.algo_chart_widget.set_prediction(pred)
        self.pro_algo_chart.set_prediction(pred)
        self.radar_widget.set_prediction(pred)

        h2h = pred["h2h"]
        fh = pred["team_metrics"]["home"]["form"]
        fa = pred["team_metrics"]["away"]["form"]
        self.lbl_h2h_summary.setText(
            f"• Phong độ 8 trận: {pred['home_team']} ({fh['ppg']} đ/trận, ghi {fh['gf_avg']} bàn) vs "
            f"{pred['away_team']} ({fa['ppg']} đ/trận, ghi {fa['gf_avg']} bàn)\n"
            f"• Đối đầu trực tiếp 2+ năm ({h2h['total']} trận): {pred['home_team']} thắng {h2h['home_wins']} • "
            f"Hòa {h2h['draws']} • {pred['away_team']} thắng {h2h['away_wins']}"
        )

        algos = pred["algorithms_breakdown"]
        self.tbl_algos.setRowCount(len(algos))
        for i, alg in enumerate(algos):
            self.tbl_algos.setItem(i, 0, QTableWidgetItem(alg["name"]))
            self.tbl_algos.setItem(i, 1, QTableWidgetItem(f"{int(round(alg['weight']*100))}%"))
            self.tbl_algos.setItem(i, 2, QTableWidgetItem(f"{alg['home']*100:.1f}%"))
            self.tbl_algos.setItem(i, 3, QTableWidgetItem(f"{alg['draw']*100:.1f}%"))
            self.tbl_algos.setItem(i, 4, QTableWidgetItem(f"{alg['away']*100:.1f}%"))
            st_it = QTableWidgetItem("✔ Đồng thuận" if alg.get("agrees") else "⚠ Phản biện")
            st_it.setForeground(QColor("#6EE7B7") if alg.get("agrees") else QColor("#FCD34D"))
            self.tbl_algos.setItem(i, 5, st_it)
            self.tbl_algos.setItem(i, 6, QTableWidgetItem(f"{alg.get('short_explain', '')} [{alg.get('tech_detail', '')}]"))
        autofit_table_columns(self.tbl_algos)

        # Update Tab 4: 6x6 Score Heatmap & Markets
        self.heatmap_6x6.set_prediction(pred)
        self.pro_heatmap.set_prediction(pred)
        self.period_chart.set_prediction(pred)
        top6 = "   |   ".join(f"#{i+1}: {s['score']} ({s['prob']*100:.1f}%)" for i, s in enumerate(pred["top_exact_scores"][:6]))
        self.lbl_top_scores.setText(f"🏆 Top 6 tỉ số khả dĩ nhất:   {top6}")

        m = pred["markets"]
        mkt_rows = [
            ("Có từ 2 bàn trở lên (Tài 1.5)", m["over_15"], "Rất sáng cửa nổ" if m["over_15"] >= 0.72 else "Nhịp độ vừa phải"),
            ("Có từ 3 bàn trở lên (Tài 2.5)", m["over_25"], "Nghiêng về Tài 2.5" if m["over_25"] >= 0.52 else "Nghiêng về Xỉu 2.5"),
            ("Mưa bàn thắng ≥ 4 bàn (Tài 3.5)", m["over_35"], "Dễ bùng nổ tỉ số cao" if m["over_35"] >= 0.35 else "Khó vượt mốc 3 bàn"),
            ("Cả 2 đội cùng ghi bàn (BTTS - Có)", m["btts_yes"], "Hai đội đôi công cởi mở" if m["btts_yes"] >= 0.52 else "Dễ có đội giữ sạch lưới"),
            (f"Kèo Kép 1X ({pred['home_team']} Thắng/Hòa)", m["double_chance_1x"], "Phương án an toàn sân nhà"),
            (f"Kèo Kép X2 ({pred['away_team']} Thắng/Hòa)", m["double_chance_x2"], "Phương án an toàn đội khách"),
            (f"{pred['home_team']} thắng cách biệt ≥ 1 bàn (-0.5)", m["ah_home_minus_05"], "Kèo chấp Châu Á -0.5"),
            (f"{pred['home_team']} thắng cách biệt ≥ 2 bàn (-1.5)", m["ah_home_minus_15"], "Kèo chấp sâu -1.5"),
            ("Tỉ lệ chuẩn công bằng (Fair Odds 1 / X / 2)", -1.0, f"{pred['fair_odds']['home']}  /  {pred['fair_odds']['draw']}  /  {pred['fair_odds']['away']}"),
        ]
        self.tbl_markets.setRowCount(len(mkt_rows))
        for i, (name, prob_v, note) in enumerate(mkt_rows):
            self.tbl_markets.setItem(i, 0, QTableWidgetItem(name))
            p_txt = f"{prob_v*100:.1f}%" if prob_v >= 0 else "Odds Chuẩn"
            p_it = QTableWidgetItem(p_txt)
            p_it.setForeground(QColor("#6EE7B7"))
            p_it.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            self.tbl_markets.setItem(i, 1, p_it)
            self.tbl_markets.setItem(i, 2, QTableWidgetItem(note))
        autofit_table_columns(self.tbl_markets)

        self.lbl_pro_banner.setText(
            f"⚡ PRO STUDIO: {pred['home_team']} vs {pred['away_team']}  |  "
            f"Chốt: {pred['recommendation']['pick_label']} ({pred['recommendation']['confidence']}%)  |  "
            f"Đồng thuận {pred['recommendation']['consensus']}"
        )
        self._populate_press_news_tab(pred)

    def _populate_press_news_tab(self, pred: dict) -> None:
        pd = pred.get("press_digest", {})
        if not pd or not hasattr(self, "tbl_press_main"):
            return
        self.lbl_press_tab_hdr.setText(
            f"📰 BÁO CHÍ QUỐC TẾ & VN — ĐÃ DỊCH TIẾNG VIỆT (Cập nhật: {pd.get('updated_at_local', '--')} • {len(pd.get('outlets_active', []))} hãng tin)"
        )
        self.lbl_press_match_summary.setText(
            f"⚽ Cặp đấu {pred['home_team']} vs {pred['away_team']}: {pd.get('media_verdict', '')}\n"
            f"🚑 Điểm tin lực lượng / nhân sự: {pd.get('personnel_note', '')}  |  💡 Nháy đúp vào bài báo bất kỳ để Dịch & Đọc Toàn Văn ngay trong App!"
        )

        full_db = load_cached_press()
        curated = list(pd.get("articles", []))
        seen_t = {x.get("title") for x in curated}
        for extra_art in full_db.get("articles", [])[:28]:
            if extra_art.get("title") not in seen_t:
                curated.append({**extra_art, "focus": "Toàn cảnh Giải đấu"})
                seen_t.add(extra_art.get("title"))
            if len(curated) >= 24:
                break

        self._curated_press_rows = curated
        lang_mode = str(self.cmb_press_lang.currentData() or "vi") if hasattr(self, "cmb_press_lang") else "vi"

        self.tbl_press_main.setRowCount(len(curated))
        for i, art in enumerate(curated):
            self.tbl_press_main.setItem(i, 0, QTableWidgetItem(art.get("outlet", "")))
            self.tbl_press_main.setItem(i, 1, QTableWidgetItem(art.get("tier", "")))
            it_foc = QTableWidgetItem(art.get("focus", ""))
            it_foc.setForeground(QColor("#FACC15") if art.get("focus") != "Toàn cảnh Giải đấu" else QColor("#94A3B8"))
            self.tbl_press_main.setItem(i, 2, it_foc)

            s = float(art.get("sentiment", 0.0))
            inj_tag = " 🚑Lực lượng" if art.get("injury_alert") else ""
            s_txt = f"Tích cực ({s:+.2f}){inj_tag}" if s > 0.05 else (f"Cảnh báo ({s:+.2f}){inj_tag}" if s < -0.05 else f"Trung lập{inj_tag}")
            it_s = QTableWidgetItem(s_txt)
            it_s.setForeground(QColor("#6EE7B7") if s > 0.05 else (QColor("#FDA4AF") if s < -0.05 else QColor("#CBD5E1")))
            self.tbl_press_main.setItem(i, 3, it_s)

            t_orig = art.get("title", "")
            s_orig = art.get("summary", "")
            t_vi = art.get("title_vi") or t_orig
            s_vi = art.get("summary_vi") or s_orig

            if lang_mode == "orig":
                txt_disp = f"{t_orig}" + (f" — {s_orig}" if s_orig else "")
            elif lang_mode == "bi" and art.get("lang") != "vi":
                txt_disp = f"🇻🇳 {t_vi}" + (f" — {s_vi}" if s_vi else "") + f"\n🇬🇧 [Gốc] {t_orig}"
            else:
                prefix = "🇻🇳 " if art.get("lang") != "vi" else ""
                txt_disp = f"{prefix}{t_vi}" + (f" — {s_vi}" if s_vi else "")

            self.tbl_press_main.setItem(i, 4, QTableWidgetItem(txt_disp))

            btn_read = QPushButton("📖 Dịch & Đọc Bài")
            btn_read.setObjectName("EmeraldBtn")
            btn_read.clicked.connect(lambda _=False, a_obj=art: PressArticleReaderDialog(a_obj, self).exec())
            self.tbl_press_main.setCellWidget(i, 5, btn_read)

            url = art.get("url", "")
            tr_url = art.get("translate_url") or make_google_translate_web_url(url, art.get("lang", "en"))
            btn_open = QPushButton("🌐 Web Tiếng Việt")
            if tr_url:
                import webbrowser
                btn_open.clicked.connect(lambda _=False, u=tr_url: webbrowser.open(u))
            else:
                btn_open.setEnabled(False)
            self.tbl_press_main.setCellWidget(i, 6, btn_open)
        autofit_table_columns(self.tbl_press_main)

    def _on_referee_changed(self) -> None:
        """Instantly recalculates Cards, Fouls & Player Card Risks when user changes the assigned Referee!"""
        if not self.engine or not self.current_prediction:
            return
        pred = self.current_prediction
        ref_nm = str(self.cmb_referee.currentData() or "") or None
        td = self.engine.analyze_players_corners_cards_referee(
            home=pred["home_team"],
            away=pred["away_team"],
            league_id=pred["league_id"],
            home_lineup=pred["lineups"]["home"],
            away_lineup=pred["lineups"]["away"],
            referee_name=ref_nm,
        )
        pred["tactical_deep"] = td
        self._populate_players_corners_cards_tab(pred)

    def _populate_players_corners_cards_tab(self, pred: dict) -> None:
        td = pred.get("tactical_deep", {})
        if not td:
            return

        self.lbl_players_tab_title.setText(
            f"🧤 {pred['home_team']} vs {pred['away_team']} — ĐỐI ĐẦU 4 TUYẾN CẦU THỦ • PHẠT GÓC • THẺ PHẠT & TRỌNG TÀI"
        )
        self.unit_duel_widget.set_prediction(pred)
        self.lbl_unit_verdict.setText(td.get("tactical_verdict", ""))

        ref = td.get("referee", {})
        self.lbl_ref_profile.setText(
            f"⚖️ Trọng tài: {ref.get('name', '--')} ({ref.get('matches', 0)} trận)  |  "
            f"TB rút {ref.get('avg_yellow', 0)} thẻ vàng & {ref.get('avg_red', 0)} thẻ đỏ/trận ({ref.get('avg_fouls', 0)} lỗi)  |  "
            f"Phong cách: {ref.get('style', '')} (Hệ số thẻ: ×{ref.get('strictness_mult', 1.0):.2f})"
        )

        cn = td.get("corners", {})
        cd = td.get("cards_and_fouls", {})
        more_c_team = pred["home_team"] if cn["home_more_corners_prob"] >= cn["away_more_corners_prob"] else pred["away_team"]
        more_c_prob = max(cn["home_more_corners_prob"], cn["away_more_corners_prob"])

        cc_rows = [
            ("🚩 Tổng số Phạt Góc dự kiến cả trận", f"{cn['expected_total']:.2f} quả ({pred['home_info']['code']} {cn['expected_home']:.1f} - {cn['expected_away']:.1f} {pred['away_info']['code']})", cn["verdict"]),
            ("🚩 Tài Góc 8.5 (Từ 9 quả góc trở lên)", f"{cn['over_85']*100:.1f}%", "Rất sáng nếu hai biên liên tục chồng cánh" if cn["over_85"] >= 0.62 else "Mức an toàn cơ sở"),
            ("🚩 Tài Góc 9.5 (Từ 10 quả góc trở lên)", f"{cn['over_95']*100:.1f}%", "Kèo góc chính — Nghiêng Tài 9.5" if cn["over_95"] >= 0.52 else "Kèo góc chính — Nghiêng Xỉu 9.5"),
            ("🚩 Tài Góc 10.5 (Từ 11 quả góc trở lên)", f"{cn['over_105']*100:.1f}%", "Kịch bản ép sân dồn dập cuối trận" if cn["over_105"] >= 0.45 else "Khó vượt mốc 11 góc"),
            ("🚩 Đội hưởng nhiều Phạt Góc hơn", f"{more_c_team} ({more_c_prob*100:.1f}%)", "Tính từ tần suất leo biên của hậu vệ cánh & tiền đạo cánh"),
            ("🟨 Tổng số Lỗi va chạm dự kiến", f"{cd['expected_fouls_total']:.1f} lỗi ({cd['expected_fouls_home']:.1f} - {cd['expected_fouls_away']:.1f})", "Dựa trên chỉ số tranh chấp của cặp tiền vệ trụ & hậu vệ"),
            ("🟨 Tổng Thẻ Vàng dự kiến cả trận", f"{cd['expected_yellow_total']:.2f} thẻ ({pred['home_info']['code']} {cd['expected_yellow_home']:.2f} - {cd['expected_yellow_away']:.2f} {pred['away_info']['code']})", cd["verdict"]),
            ("🟨 Tài Thẻ 3.5 (Từ 4 thẻ trở lên)", f"{cd['over_35_cards']*100:.1f}%", "Nghiêng Tài 3.5 thẻ" if cd["over_35_cards"] >= 0.52 else "Nghiêng Xỉu 3.5 thẻ"),
            ("🟨 Tài Thẻ 4.5 (Từ 5 thẻ trở lên)", f"{cd['over_45_cards']*100:.1f}%", "Trận cầu căng thẳng nhiều pha cắt còi" if cd["over_45_cards"] >= 0.45 else "Mức thẻ vừa phải"),
            ("🟥 Xác suất xuất hiện Thẻ Đỏ / Truất quyền", f"{cd['red_card_prob']*100:.1f}%", "Cảnh báo va chạm nóng!" if cd["red_card_prob"] >= 0.20 else "Rủi ro thẻ đỏ ở mức bình thường"),
        ]
        self.tbl_corners_cards.setRowCount(len(cc_rows))
        for i, (col0, col1, col2) in enumerate(cc_rows):
            self.tbl_corners_cards.setItem(i, 0, QTableWidgetItem(col0))
            it1 = QTableWidgetItem(col1)
            it1.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            it1.setForeground(QColor("#FACC15") if "Thẻ" in col0 or "Lỗi" in col0 else QColor("#38BDF8"))
            self.tbl_corners_cards.setItem(i, 1, it1)
            self.tbl_corners_cards.setItem(i, 2, QTableWidgetItem(col2))
        autofit_table_columns(self.tbl_corners_cards)

        self._refresh_22_players_table()

    def _refresh_22_players_table(self) -> None:
        if not self.current_prediction:
            return
        pred = self.current_prediction
        td = pred.get("tactical_deep", {})
        ref_mult = float((td.get("referee") or {}).get("strictness_mult", 1.0))

        flt = str(self.cmb_player_line_filter.currentData() or "ALL")
        rows_data = []
        for side_team, is_home, lu in [
            (pred["home_team"], True, pred["lineups"]["home"]),
            (pred["away_team"], False, pred["lineups"]["away"]),
        ]:
            for pl in lu.get("starters", []):
                if flt in ("GK", "DEF", "MID", "FWD") and pl.get("line_unit") != flt:
                    continue
                c_prob = min(0.68, float(pl.get("card_risk", 0.14)) * ref_mult)
                rows_data.append((side_team, is_home, pl, c_prob))

        if flt == "CARD_RISK":
            rows_data.sort(key=lambda x: x[3], reverse=True)
            rows_data = rows_data[:12]

        self.tbl_players_22.setSortingEnabled(False)
        self.tbl_players_22.setRowCount(len(rows_data))

        for i, (team_nm, is_home, pl, c_prob) in enumerate(rows_data):
            it_club = QTableWidgetItem(team_nm)
            it_club.setForeground(QColor("#6EE7B7") if is_home else QColor("#7DD3FC"))
            it_club.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

            it_line = QTableWidgetItem(pl.get("line_vi", ""))
            role_c = pl.get("tactical_role", "")
            it_pos = QTableWidgetItem(f"{self.ROLE_VI.get(role_c, role_c)} ({role_c})")
            it_name = QTableWidgetItem(f"#{pl.get('jersey', '')} {pl.get('name', '')}")
            it_name.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

            rt = float(pl.get("rating", 7.0))
            it_rt = NumericSortItem(f"{rt:.2f} / 10", rt)
            it_rt.setForeground(QColor("#10B981") if rt >= 7.3 else (QColor("#FACC15") if rt >= 6.8 else QColor("#FDA4AF")))
            it_rt.setFont(QFont("Segoe UI", 9, QFont.Weight.Black))
            it_rt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            it_badge = QTableWidgetItem(pl.get("form_badge", ""))
            it_badge.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            it_stat = QTableWidgetItem(pl.get("key_stat_text", ""))

            it_card = NumericSortItem(f"{c_prob*100:.0f}%", c_prob)
            it_card.setForeground(QColor("#F87171") if c_prob >= 0.28 else (QColor("#FBBF24") if c_prob >= 0.18 else QColor("#94A3B8")))
            it_card.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            it_card.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            it_style = QTableWidgetItem(pl.get("style_note", ""))

            for col_i, item in enumerate([it_club, it_line, it_pos, it_name, it_rt, it_badge, it_stat, it_card, it_style]):
                self.tbl_players_22.setItem(i, col_i, item)

        self.tbl_players_22.setSortingEnabled(True)
        autofit_table_columns(self.tbl_players_22)

    # ==========================================================================
    # LIVE 90-MINUTE VISUAL SIMULATION HANDLERS
    # ==========================================================================
    def _trigger_live_simulation(self, new_seed: bool = False, on_pro: bool = False) -> None:
        if not self.engine or not self.current_prediction:
            return
        target_pitch = self.pro_pitch_2d if on_pro else self.pitch_2d

        if target_pitch.is_running() and not new_seed:
            target_pitch.stop_simulation()
            self.btn_play_sim.setText("▶ Chạy Mô Phỏng 90 Phút")
            return

        pred = self.current_prediction
        sim = self.engine.simulate_single_live_match(
            pred["home_team"],
            pred["away_team"],
            pred["lineups"]["home"],
            pred["lineups"]["away"],
            league_id=pred["league_id"],
            seed=random.randint(10000, 999999),
        )
        self.txt_commentary.clear()
        self.txt_commentary.appendPlainText(
            f"⏱️ 00' — Trọng tài nổi còi khai cuộc trận {pred['home_team']} vs {pred['away_team']}!"
        )
        speed_ms = int(self.cmb_sim_speed.currentData() or 65)
        target_pitch.start_simulation(sim, interval_ms=speed_ms)
        if not on_pro:
            self.btn_play_sim.setText("⏹ Dừng Mô Phỏng")

    def _on_pitch_minute_tick(self, minute: int, score_str: str, toast: str) -> None:
        half = "HIỆP 1" if minute <= 45 else ("HIỆP 2" if minute <= 90 else "BÙ GIỜ")
        self.lbl_live_clock.setText(f"🔴 {half} • {minute:02d}'")
        self.lbl_live_score.setText(score_str)
        self.lbl_live_toast.setText(toast)

    def _on_pitch_event(self, ev: dict) -> None:
        icon = "⚽" if ev["type"] == "GOAL" else ("🟨" if ev["type"] == "YELLOW_CARD" else ("🧤" if ev["type"] == "SAVE" else "🎯"))
        self.txt_commentary.appendPlainText(f"Phút {ev['minute']:02d}' {icon} [{ev['score']}] {ev['text']}")

    def _on_pitch_finished(self, sim_data: dict) -> None:
        fs = sim_data["final_score"]
        st = sim_data["sim_stats"]
        self.lbl_live_clock.setText("🏁 KẾT THÚC (90+4')")
        self.btn_play_sim.setText("▶ Chạy Lại Mô Phỏng 90'")
        self.lbl_proj_stats.setText(
            f"🏁 Thống kê kịch bản vừa mô phỏng: Kiểm soát {st['possession_home']}% - {st['possession_away']}% | "
            f"Sút: {st['shots_home']} - {st['shots_away']} | Trúng đích: {st['sot_home']} - {st['sot_away']} | "
            f"Phạt góc: {st['corners_home']} - {st['corners_away']} | Thẻ vàng: {st['yellow_home']} - {st['yellow_away']}"
        )
        self.txt_commentary.appendPlainText(
            f"🏁 90+4' — HẾT GIỜ! Tỉ số chung cuộc kịch bản mô phỏng: {sim_data['home_team']} {fs['home']} - {fs['away']} {sim_data['away_team']}."
        )

    # ==========================================================================
    # STANDINGS, BACKTEST, JSON DB & TOOLBAR ACTIONS
    # ==========================================================================
    def _refresh_standings_table(self) -> None:
        if not self.engine:
            return
        lg = str(self.cmb_standings_lg.currentData() or "EPL")
        table: Dict[str, dict] = {}
        for m in self.dataset["all_matches"]:
            if m.get("league_id") != lg or m.get("season") != "2026-2027":
                continue
            for t in (m["home_team"], m["away_team"]):
                if t not in table:
                    table[t] = {"team": t, "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0}
            if m.get("status") != "FINISHED" or m.get("home_goals") is None:
                continue
            h, a = m["home_team"], m["away_team"]
            hg, ag = m["home_goals"], m["away_goals"]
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
        rows.sort(key=lambda r: (r["pts"], r["gf"] - r["ga"], r["gf"], self.engine.elo.get(r["team"], 1500.0)), reverse=True)

        self.tbl_standings.setSortingEnabled(False)
        self.tbl_standings.setRowCount(len(rows))
        for idx, r in enumerate(rows):
            t = r["team"]
            gd = r["gf"] - r["ga"]
            elo_v = round(self.engine.elo.get(t, 1500.0), 1)
            att_v = round(self.engine.attack.get(t, 1.0), 2)
            dfn_v = round(self.engine.defense.get(t, 1.0), 2)

            vals = [
                NumericSortItem(str(idx + 1), idx + 1),
                QTableWidgetItem(t),
                NumericSortItem(str(r["p"]), r["p"]),
                NumericSortItem(str(r["w"]), r["w"]),
                NumericSortItem(str(r["d"]), r["d"]),
                NumericSortItem(str(r["l"]), r["l"]),
                QTableWidgetItem(f"{r['gf']} - {r['ga']}"),
                NumericSortItem(f"{gd:+d}", gd),
                NumericSortItem(str(r["pts"]), r["pts"]),
                NumericSortItem(f"{elo_v}", elo_v),
                NumericSortItem(f"{att_v:.2f}", att_v),
                NumericSortItem(f"{dfn_v:.2f}", dfn_v),
            ]
            vals[8].setForeground(QColor("#10B981"))
            vals[8].setFont(QFont("Segoe UI", 10, QFont.Weight.Black))
            vals[9].setForeground(QColor("#38BDF8"))
            for c, it in enumerate(vals):
                if c != 1:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tbl_standings.setItem(idx, c, it)
        self.tbl_standings.setSortingEnabled(True)
        autofit_table_columns(self.tbl_standings)

    def _run_backtest_evaluation(self) -> None:
        if not self.engine:
            return
        n_eval = int(self.cmb_bt_size.currentData() or 260)
        bt = self.engine.backtest_summary(sample_size=n_eval)
        self.lbl_bt_metrics.setText(
            f"Kết quả trên {bt['evaluated_matches']} trận:  Kèo Kép An Toàn (1X/X2) trúng {bt['double_chance_accuracy']*100:.1f}%  |  "
            f"Đoán thẳng 1X2 trúng {bt['accuracy_1x2']*100:.1f}%  |  Brier Score: {bt['brier_score']}"
        )

        recent = [m for m in self.dataset["finished_matches"] if m.get("home_goals") is not None][-min(80, n_eval):]
        recent = list(reversed(recent))
        self.tbl_backtest.setSortingEnabled(False)
        self.tbl_backtest.setRowCount(len(recent))

        for i, m in enumerate(recent):
            pred = self.engine.predict_match(m["home_team"], m["away_team"], league_id=m["league_id"], n_sims=1000)
            p = pred["ensemble_probs"]
            probs_tuple = (p["home"], p["draw"], p["away"])
            top2 = sorted(range(3), key=lambda k: probs_tuple[k], reverse=True)[:2]
            act_idx = {"H": 0, "D": 1, "A": 2}[m["result"]]
            hit_dc = act_idx in top2

            self.tbl_backtest.setItem(i, 0, QTableWidgetItem(m.get("date", "")))
            self.tbl_backtest.setItem(i, 1, QTableWidgetItem(m["league_id"]))
            self.tbl_backtest.setItem(i, 2, QTableWidgetItem(m["home_team"]))
            sc_it = QTableWidgetItem(f"{m['home_goals']} - {m['away_goals']}")
            sc_it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            sc_it.setForeground(QColor("#FACC15"))
            self.tbl_backtest.setItem(i, 3, sc_it)
            self.tbl_backtest.setItem(i, 4, QTableWidgetItem(m["away_team"]))
            self.tbl_backtest.setItem(i, 5, QTableWidgetItem(f"{p['home']*100:.0f}% - {p['draw']*100:.0f}% - {p['away']*100:.0f}%"))
            self.tbl_backtest.setItem(i, 6, QTableWidgetItem(pred["recommendation"]["pick_label"]))
            verdict = QTableWidgetItem("✔ TRÚNG" if hit_dc else "✘ Lệch")
            verdict.setForeground(QColor("#6EE7B7") if hit_dc else QColor("#FDA4AF"))
            verdict.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_backtest.setItem(i, 7, verdict)
        self.tbl_backtest.setSortingEnabled(True)
        autofit_table_columns(self.tbl_backtest)

    def _refresh_json_files_table(self) -> None:
        files = self.dataset.get("files", [])
        self.tbl_json_files.setRowCount(len(files))
        for i, f in enumerate(files):
            self.tbl_json_files.setItem(i, 0, QTableWidgetItem(f.get("file", "")))
            self.tbl_json_files.setItem(i, 1, QTableWidgetItem(f.get("league_id", "")))
            self.tbl_json_files.setItem(i, 2, QTableWidgetItem(f.get("season", "")))
            self.tbl_json_files.setItem(i, 3, QTableWidgetItem(str(f.get("finished_matches", 0))))
            self.tbl_json_files.setItem(i, 4, QTableWidgetItem(str(f.get("scheduled_matches", 0))))
            self.tbl_json_files.setItem(i, 5, QTableWidgetItem(f"{f.get('size_kb', 0)} KB"))
        autofit_table_columns(self.tbl_json_files)
        if files:
            self.tbl_json_files.selectRow(0)

    def _on_json_file_selected(self) -> None:
        items = self.tbl_json_files.selectedItems()
        if not items:
            return
        fname = self.tbl_json_files.item(items[0].row(), 0).text()
        fpath = SEASONS_DIR / fname
        if fpath.exists():
            try:
                doc = json.loads(fpath.read_text(encoding="utf-8"))
                preview = {
                    "meta": doc.get("meta"),
                    "teams": doc.get("teams"),
                    "sample_latest_10_matches": doc.get("matches", [])[-10:],
                }
                self.lbl_json_preview.setText(f"📄 Nội dung tệp: data/seasons/{fname}")
                self.txt_json_viewer.setPlainText(json.dumps(preview, ensure_ascii=False, indent=2))
            except Exception as exc:
                self.txt_json_viewer.setPlainText(str(exc))

    def _toggle_pro_cockpit(self) -> None:
        if self.ui_stack.currentIndex() == 0:
            self.ui_stack.setCurrentIndex(1)
            self.btn_pro_mode.setChecked(True)
        else:
            self.pro_pitch_2d.stop_simulation()
            self.ui_stack.setCurrentIndex(0)
            self.btn_pro_mode.setChecked(False)

    def _on_auto_sync_tick(self) -> None:
        """1-second countdown driving automatic 30-minute refresh of Match Scores & Press Intelligence."""
        if self.sync_worker and self.sync_worker.isRunning():
            self.lbl_auto_30m.setText("⏱️ Auto 30': Đang đồng bộ...")
            return
        self._auto_sync_remaining_sec -= 1
        if self._auto_sync_remaining_sec <= 0:
            self._auto_sync_remaining_sec = 1800
            self._start_online_sync(current_only=True, silent=True)
            return
        mm = self._auto_sync_remaining_sec // 60
        ss = self._auto_sync_remaining_sec % 60
        self.lbl_auto_30m.setText(f"⏱️ Auto 30': {mm:02d}:{ss:02d}")

    def _start_online_sync(self, current_only: bool = False, silent: bool = False) -> None:
        if self.sync_worker and self.sync_worker.isRunning():
            return
        self._auto_sync_remaining_sec = 1800
        self.btn_sync.setEnabled(False)
        self.btn_sync.setText("⏳ Đang tải KQ & Báo...")
        self.progress_bar.show()
        self.status_bar.showMessage("Đang đồng bộ Kết quả trực tuyến (ESPN Live) & Báo chí Quốc tế (BBC, Sky, Guardian, ESPN, VnExpress)...")

        worker = SyncSeasonsWorker(current_only=current_only, silent=silent)
        self._active_workers.append(worker)
        self.sync_worker = worker

        def _cleanup_sync() -> None:
            if worker in self._active_workers:
                self._active_workers.remove(worker)
            worker.deleteLater()

        worker.finishedSync.connect(self._on_sync_done)
        worker.failedSync.connect(self._on_sync_failed)
        worker.finished.connect(_cleanup_sync)
        worker.start()

    def _on_sync_done(self, metas: list, press_payload: dict, silent: bool) -> None:
        self.btn_sync.setEnabled(True)
        self.btn_sync.setText("🔄 Cập nhật KQ & Báo")
        self.progress_bar.hide()
        self._auto_sync_remaining_sec = 1800
        self._reload_local_database()

        newly_list = []
        for m in metas:
            newly_list.extend(m.get("newly_finished") or [])
        n_arts = press_payload.get("total_articles", 0)
        n_srcs = press_payload.get("sources_count", 0)

        if newly_list:
            msg_short = f"✔ Đã cập nhật {len(newly_list)} trận mới & {n_arts} bài báo quốc tế ({n_srcs} hãng tin)!"
            self.status_bar.showMessage(msg_short, 10000)
            if not silent:
                sample_txt = "\n• ".join(newly_list[-12:])
                QMessageBox.information(
                    self,
                    "Cập nhật Kết quả & Báo Chí Thành công",
                    f"Đã cập nhật {len(newly_list)} trận đấu mới có kết quả vào JSON:\n\n• {sample_txt}\n\n"
                    f"📰 Đồng thời làm mới {n_arts} bài nhận định từ {n_srcs} trang báo uy tín (BBC, Sky Sports, Guardian, ESPN, VnExpress)!",
                )
        else:
            now_hm = datetime.now().strftime("%H:%M:%S")
            self.status_bar.showMessage(
                f"✔ [{now_hm}] Đã đồng bộ mới nhất: 6 tệp JSON + {n_arts} bài nhận định từ {n_srcs} báo uy tín (Tự động sau 30 phút)",
                9000,
            )
            if not silent:
                tot_fin = self.dataset.get("finished_count", 0)
                QMessageBox.information(
                    self,
                    "Đồng bộ JSON & Báo Chí Hoàn tất",
                    f"Đã kiểm tra trực tuyến lúc {now_hm}:\n"
                    f"• Kho 6 tệp JSON đã đầy đủ kết quả mới nhất ({tot_fin:,} trận đã kết thúc).\n"
                    f"• Báo chí uy tín: Đã tải {n_arts} bài phân tích mới từ {', '.join(press_payload.get('sources_succeeded', []))}.\n"
                    f"• Chu kỳ tự động cập nhật kế tiếp: sau 30 phút.",
                )

    def _on_sync_failed(self, err: str, silent: bool) -> None:
        self.btn_sync.setEnabled(True)
        self.btn_sync.setText("🔄 Cập nhật KQ & Báo")
        self.progress_bar.hide()
        if not silent:
            QMessageBox.warning(
                self,
                "Lỗi đồng bộ mạng",
                f"Không thể kết nối tải dữ liệu mới: {err}\nPhần mềm vẫn hoạt động bình thường trên kho JSON ngoại tuyến.",
            )

    def _open_json_folder(self) -> None:
        SEASONS_DIR.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(SEASONS_DIR))
        else:
            subprocess.Popen(["xdg-open", str(SEASONS_DIR)])

    def _open_mobile_qr(self) -> None:
        if self.mobile_server is None:
            self.mobile_server = MobileWifiBridgeServer(port=8765)
        dlg = MobileQRInstallerDialog(self.mobile_server, self)
        dlg.exec()

    def open_help_dialog(self, initial_tab: int = 0) -> None:
        dlg = HelpDialog(self, initial_tab=initial_tab)
        dlg.exec()


def run_desktop_app() -> int:
    # Global exception hook so an unexpected Python error never silently kills the GUI
    def _excepthook(exc_type, exc_value, exc_tb):
        import traceback
        traceback.print_exception(exc_type, exc_value, exc_tb)

    sys.excepthook = _excepthook
    app = QApplication(sys.argv)
    app.setApplicationName("FootyQuant Pro 2026")
    app.setQuitOnLastWindowClosed(True)
    app.setStyleSheet(DARK_STYLESHEET)
    win = MainWindow(auto_sync=True)
    win.show()
    return app.exec()
