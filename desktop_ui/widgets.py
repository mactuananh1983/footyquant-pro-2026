"""Native High-DPI Vector Charts, 2D Tactical Pitch Simulator, 6x6 Score Heatmap & Radar using PySide6 QPainter.

Zero HTML/WebView — 100% pure native Qt6 GPU/CPU vector rendering matching XSMB Predictor 2026!
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget


def _lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(
        int(c1.red() + (c2.red() - c1.red()) * t),
        int(c1.green() + (c2.green() - c1.green()) * t),
        int(c1.blue() + (c2.blue() - c1.blue()) * t),
    )


# ==============================================================================
# 1. NATIVE 2D TACTICAL PITCH & LIVE 90-MINUTE VISUAL MATCH SIMULATOR WIDGET
# ==============================================================================
class TacticalPitch2DWidget(QWidget):
    """
    Pure QPainter 2D Football Stadium Pitch rendering:
      - Lush striped turf, penalty boxes, center circle, goals & attack direction guides
      - 22 Interactive Player Nodes (11 Home + 11 Away) with jersey numbers, names & hover tooltips
      - Tactical passing network dashed links between nearby teammates
      - Live 90-minute animated ball movement, shot vectors, goal flashes & player tactical shifts
    """

    minuteTick = Signal(int, str, str)  # (minute, score_str, latest_commentary)
    eventOccurred = Signal(dict)        # emits match event dict (GOAL, SAVE, SHOT, YELLOW_CARD)
    simulationFinished = Signal(dict)   # emits final sim_stats dict

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(580, 370)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._home_team = "Man City"
        self._away_team = "Chelsea"
        self._home_code = "MCI"
        self._away_code = "CHE"
        self._home_color = QColor("#EF0107")
        self._away_color = QColor("#38BDF8")
        self._home_formation = "4-2-3-1"
        self._away_formation = "4-2-3-1"

        self._home_players: List[dict] = []
        self._away_players: List[dict] = []
        self._player_hitboxes: List[Tuple[QRectF, dict, str]] = []
        self._hovered_player: Optional[Tuple[str, int]] = None

        # Simulation state
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_sim_step)
        self._sim_data: Optional[dict] = None
        self._events_by_min: Dict[int, List[dict]] = {}
        self._sim_minute: int = 0
        self._hg: int = 0
        self._ag: int = 0
        self._ball_pct: Tuple[float, float] = (50.0, 50.0)
        self._team_shift_x: float = 0.0
        self._active_action: Optional[dict] = None

    def is_running(self) -> bool:
        return self._timer.isActive()

    def stop_simulation(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
        self._active_action = None
        self._team_shift_x = 0.0
        self._ball_pct = (50.0, 50.0)
        self.update()

    def set_match_lineups(self, pred: dict) -> None:
        self.stop_simulation()
        self._home_team = pred.get("home_team", "Home")
        self._away_team = pred.get("away_team", "Away")
        h_info = pred.get("home_info", {})
        a_info = pred.get("away_info", {})
        self._home_code = h_info.get("code", "HOM")
        self._away_code = a_info.get("code", "AWY")

        hc = QColor(h_info.get("color", "#EF0107"))
        ac = QColor(a_info.get("color", "#034694"))
        if abs(hc.red() - ac.red()) + abs(hc.green() - ac.green()) + abs(hc.blue() - ac.blue()) < 90:
            ac = QColor("#38BDF8")
        self._home_color = hc
        self._away_color = ac

        lineups = pred.get("lineups", {})
        h_lu = lineups.get("home", {})
        a_lu = lineups.get("away", {})
        self._home_formation = h_lu.get("formation", "4-2-3-1")
        self._away_formation = a_lu.get("formation", "4-2-3-1")
        self._home_players = list(h_lu.get("starters", []))
        self._away_players = list(a_lu.get("starters", []))
        self._hg = 0
        self._ag = 0
        self._sim_minute = 0
        self.update()

    def start_simulation(self, sim_data: dict, interval_ms: int = 70) -> None:
        self.stop_simulation()
        self._sim_data = sim_data
        self._events_by_min.clear()
        for ev in sim_data.get("events", []):
            m = int(ev.get("minute", 1))
            self._events_by_min.setdefault(m, []).append(ev)
        self._sim_minute = 0
        self._hg = 0
        self._ag = 0
        self._timer.start(max(20, interval_ms))

    def set_speed(self, interval_ms: int) -> None:
        if self._timer.isActive():
            self._timer.setInterval(max(20, interval_ms))

    def _on_sim_step(self) -> None:
        self._sim_minute += 1
        m = self._sim_minute
        evs = self._events_by_min.get(m, [])

        if evs:
            for ev in evs:
                if ev.get("type") == "GOAL":
                    parts = str(ev.get("score", "0-0")).split("-")
                    if len(parts) == 2:
                        self._hg, self._ag = int(parts[0]), int(parts[1])
                bx = float(ev.get("ball_x", 50.0))
                by = float(ev.get("ball_y", 50.0))
                self._ball_pct = (bx, by)
                self._team_shift_x = ((bx - 50.0) / 50.0) * 4.5
                self._active_action = ev
                self.eventOccurred.emit(ev)
                self.minuteTick.emit(m, f"{self._hg} - {self._ag}", f"[{m}'] {ev.get('text', '')}")
        else:
            self._active_action = None
            bx = 50.0 + math.sin(m * 0.68) * 24.0 + math.cos(m * 1.35) * 7.0
            by = 50.0 + math.cos(m * 0.92) * 27.0
            self._ball_pct = (max(8.0, min(92.0, bx)), max(10.0, min(90.0, by)))
            self._team_shift_x = ((bx - 50.0) / 50.0) * 3.8
            half_txt = "HIỆP 1" if m <= 45 else ("HIỆP 2" if m <= 90 else "BÙ GIỜ")
            self.minuteTick.emit(m, f"{self._hg} - {self._ag}", f"{half_txt} • Phút {m:02d}' — Hai đội đang triển khai thế trận...")

        self.update()

        if m >= 94:
            self._timer.stop()
            if self._sim_data:
                self.simulationFinished.emit(self._sim_data)

    def _pct_to_xy(self, pitch_rect: QRectF, x_pct: float, y_pct: float) -> QPointF:
        return QPointF(
            pitch_rect.left() + (x_pct / 100.0) * pitch_rect.width(),
            pitch_rect.top() + (y_pct / 100.0) * pitch_rect.height(),
        )

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        found = None
        for rect, p_data, side in self._player_hitboxes:
            if rect.contains(pos):
                found = (side, p_data.get("idx", -1))
                team_lbl = self._home_team if side == "home" else self._away_team
                rt = p_data.get("rating", "")
                rt_txt = f" — Điểm phong độ: <b>{rt}/10</b> ({p_data.get('form_badge', '')})" if rt else ""
                stat_txt = f"<br>Thống kê mùa: {p_data.get('key_stat_text', '')}" if p_data.get("key_stat_text") else ""
                note_txt = f"<br>Lối chơi: <i>{p_data.get('style_note', '')}</i>" if p_data.get("style_note") else ""
                QToolTip.showText(
                    event.globalPosition().toPoint(),
                    f"<b>#{p_data.get('jersey', '')} {p_data.get('name', '')}</b>{rt_txt}<br>"
                    f"CLB: {team_lbl} • Tuyến: <b>{p_data.get('line_vi', p_data.get('tactical_role', ''))} ({p_data.get('tactical_role', '')})</b>"
                    f"{stat_txt}{note_txt}",
                    self,
                )
                break
        if found != self._hovered_player:
            self._hovered_player = found
            self.update()

    def paintEvent(self, _event: Any) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        p.fillRect(QRectF(0, 0, w, h), QColor("#061A11"))

        pad = 16.0
        pr = QRectF(pad, pad + 20.0, max(200.0, w - 2 * pad), max(160.0, h - 2 * pad - 22.0))

        # Top formation banner strip above turf
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        p.setPen(QColor("#A7F3D0"))
        p.drawText(
            QRectF(pr.left(), 4, pr.width() * 0.48, 18),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"🏠 {self._home_team} ({self._home_formation}) — TẤN CÔNG ➔",
        )
        p.setPen(QColor("#BAE6FD"))
        p.drawText(
            QRectF(pr.left() + pr.width() * 0.52, 4, pr.width() * 0.48, 18),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            f"⬅ TẤN CÔNG — {self._away_team} ({self._away_formation}) ✈️",
        )

        # Draw 8 vertical turf grass stripes
        stripe_w = pr.width() / 8.0
        for i in range(8):
            col = QColor("#0B3D24") if i % 2 == 0 else QColor("#0E4A2C")
            p.fillRect(QRectF(pr.left() + i * stripe_w, pr.top(), stripe_w + 0.5, pr.height()), col)

        # Pitch lines
        line_pen = QPen(QColor(255, 255, 255, 105), 1.8)
        p.setPen(line_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(pr, 6.0, 6.0)

        mid_x = pr.center().x()
        mid_y = pr.center().y()
        p.drawLine(QPointF(mid_x, pr.top()), QPointF(mid_x, pr.bottom()))

        circ_r = min(pr.width(), pr.height()) * 0.135
        p.drawEllipse(QPointF(mid_x, mid_y), circ_r, circ_r)
        p.setBrush(QColor(255, 255, 255, 160))
        p.drawEllipse(QPointF(mid_x, mid_y), 3.2, 3.2)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # Left & Right Penalty Boxes
        pen_w = pr.width() * 0.155
        pen_h = pr.height() * 0.58
        six_w = pr.width() * 0.055
        six_h = pr.height() * 0.30
        goal_h = pr.height() * 0.145

        p.drawRect(QRectF(pr.left(), mid_y - pen_h / 2, pen_w, pen_h))
        p.drawRect(QRectF(pr.left(), mid_y - six_h / 2, six_w, six_h))
        p.drawRect(QRectF(pr.right() - pen_w, mid_y - pen_h / 2, pen_w, pen_h))
        p.drawRect(QRectF(pr.right() - six_w, mid_y - six_h / 2, six_w, six_h))

        # Goal nets
        p.setBrush(QColor(255, 255, 255, 45))
        p.drawRect(QRectF(pr.left() - 7, mid_y - goal_h / 2, 7, goal_h))
        p.drawRect(QRectF(pr.right(), mid_y - goal_h / 2, 7, goal_h))

        # Compute player screen positions
        self._player_hitboxes.clear()
        home_pts: List[Tuple[QPointF, dict]] = []
        away_pts: List[Tuple[QPointF, dict]] = []

        for idx, pl in enumerate(self._home_players):
            shift = 0.0 if idx == 0 else self._team_shift_x
            jitter_y = 0.0 if idx == 0 or self._sim_minute == 0 else math.sin(self._sim_minute + idx * 1.7) * 1.4
            pt = self._pct_to_xy(pr, max(4.0, min(92.0, float(pl.get("x", 25)) + shift)), max(8.0, min(92.0, float(pl.get("y", 50)) + jitter_y)))
            home_pts.append((pt, {**pl, "idx": idx}))

        for idx, pl in enumerate(self._away_players):
            shift = 0.0 if idx == 0 else self._team_shift_x
            jitter_y = 0.0 if idx == 0 or self._sim_minute == 0 else math.cos(self._sim_minute + idx * 1.5) * 1.4
            ax = 100.0 - float(pl.get("x", 25)) + shift
            ay = 100.0 - float(pl.get("y", 50)) + jitter_y
            pt = self._pct_to_xy(pr, max(8.0, min(96.0, ax)), max(8.0, min(92.0, ay)))
            away_pts.append((pt, {**pl, "idx": idx}))

        # Tactical Passing Network Dashed Lines
        max_link_dist = pr.width() * 0.19
        for pts_group, col in ((home_pts, self._home_color), (away_pts, self._away_color)):
            link_col = QColor(col)
            link_col.setAlpha(75)
            p.setPen(QPen(link_col, 1.3, Qt.PenStyle.DashLine))
            for i in range(len(pts_group)):
                for j in range(i + 1, len(pts_group)):
                    p1, p2 = pts_group[i][0], pts_group[j][0]
                    if math.hypot(p1.x() - p2.x(), p1.y() - p2.y()) < max_link_dist:
                        p.drawLine(p1, p2)

        # Active Shot / Goal Laser Vector
        if self._active_action:
            ev_type = self._active_action.get("type", "")
            if ev_type in ("GOAL", "SAVE", "SHOT"):
                b_pt = self._pct_to_xy(pr, *self._ball_pct)
                g_pt = QPointF(pr.right(), mid_y) if self._active_action.get("team") == "home" else QPointF(pr.left(), mid_y)
                v_col = QColor("#FACC15") if ev_type == "GOAL" else (QColor("#38BDF8") if ev_type == "SAVE" else QColor("#94A3B8"))
                pen_style = Qt.PenStyle.SolidLine if ev_type == "GOAL" else Qt.PenStyle.DashLine
                p.setPen(QPen(v_col, 3.0, pen_style))
                p.drawLine(b_pt, g_pt)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(b_pt, 16.0, 16.0)
                if ev_type == "GOAL":
                    p.setFont(QFont("Segoe UI", 12, QFont.Weight.Black))
                    p.setPen(QColor("#FACC15"))
                    mid_shot = QPointF((b_pt.x() + g_pt.x()) * 0.5, (b_pt.y() + g_pt.y()) * 0.5 - 12)
                    p.drawText(QRectF(mid_shot.x() - 65, mid_shot.y() - 12, 130, 24), Qt.AlignmentFlag.AlignCenter, "⚽ VÀOOO!")

        # Draw 22 Player Tokens
        token_r = max(11.5, min(15.5, pr.height() * 0.036))
        num_font = QFont("Segoe UI", 8, QFont.Weight.Black)
        lbl_font = QFont("Segoe UI", 8, QFont.Weight.Bold)

        for side, pts_group, fill_col, ring_col in (
            ("home", home_pts, self._home_color, QColor("#FFFFFF")),
            ("away", away_pts, self._away_color, QColor("#FACC15")),
        ):
            for pt, pl in pts_group:
                is_hov = self._hovered_player == (side, pl["idx"])
                r = token_r * (1.18 if is_hov else 1.0)

                # Drop shadow
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(0, 0, 0, 120))
                p.drawEllipse(QPointF(pt.x(), pt.y() + 2.5), r + 1.0, r + 1.0)

                # Jersey circle
                p.setBrush(QBrush(fill_col))
                p.setPen(QPen(QColor("#38BDF8") if is_hov else ring_col, 2.5 if is_hov else 1.9))
                p.drawEllipse(pt, r, r)

                # Jersey number
                p.setFont(num_font)
                p.setPen(QColor("#FFFFFF"))
                p.drawText(QRectF(pt.x() - r, pt.y() - r, 2 * r, 2 * r), Qt.AlignmentFlag.AlignCenter, str(pl.get("jersey", "")))

                # Name pill underneath
                sname = str(pl.get("short_name", ""))[:12]
                p.setFont(lbl_font)
                lbl_rect = QRectF(pt.x() - 44, pt.y() + r + 1.5, 88, 15)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(5, 10, 20, 168))
                p.drawRoundedRect(QRectF(pt.x() - 36, pt.y() + r + 2, 72, 14), 4.0, 4.0)
                p.setPen(QColor("#F8FAFC"))
                p.drawText(lbl_rect, Qt.AlignmentFlag.AlignCenter, sname)

                self._player_hitboxes.append((QRectF(pt.x() - r - 4, pt.y() - r - 4, 2 * r + 8, 2 * r + 20), pl, side))

        # Draw Glowing Match Ball
        ball_pt = self._pct_to_xy(pr, *self._ball_pct)
        glow = QRadialGradient(ball_pt, 16.0)
        glow.setColorAt(0.0, QColor(250, 204, 21, 220))
        glow.setColorAt(1.0, QColor(250, 204, 21, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(glow))
        p.drawEllipse(ball_pt, 16.0, 16.0)

        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor("#0F172A"), 1.8))
        p.drawEllipse(ball_pt, 6.2, 6.2)


# ==============================================================================
# 2. INTERACTIVE 6x6 EXACT SCORELINE PROBABILITY HEATMAP (QPAINTER)
# ==============================================================================
class ScoreHeatmap6x6Widget(QWidget):
    """Native 6x6 Bivariate Dixon-Coles Scoreline Matrix (0..5 Home Goals x 0..5 Away Goals)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(360, 270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._matrix: List[List[float]] = [[0.0] * 6 for _ in range(6)]
        self._home_code = "CHỦ"
        self._away_code = "KHÁCH"
        self._home_name = "Chủ nhà"
        self._away_name = "Đội khách"
        self._top_score = (1, 1)
        self._cells: List[Tuple[QRectF, int, int, float]] = []

    def set_prediction(self, pred: dict) -> None:
        self._matrix = pred.get("score_matrix_6x6", [[0.0] * 6 for _ in range(6)])
        self._home_code = pred.get("home_info", {}).get("code", "CHỦ")
        self._away_code = pred.get("away_info", {}).get("code", "KHÁCH")
        self._home_name = pred.get("home_team", "Chủ nhà")
        self._away_name = pred.get("away_team", "Đội khách")
        best_v = -1.0
        for i in range(6):
            for j in range(6):
                if self._matrix[i][j] > best_v:
                    best_v = self._matrix[i][j]
                    self._top_score = (i, j)
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        for rect, i, j, prob in self._cells:
            if rect.contains(pos):
                outcome = f"{self._home_name} thắng" if i > j else ("Hòa" if i == j else f"{self._away_name} thắng")
                QToolTip.showText(
                    event.globalPosition().toPoint(),
                    f"<b>Tỉ số chính xác: {self._home_name} {i} - {j} {self._away_name}</b><br>"
                    f"Kết quả: {outcome}<br>Xác suất hội đồng 8 mô hình: <b>{prob * 100:.2f}%</b>",
                    self,
                )
                return

    def paintEvent(self, _event: Any) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        p.fillRect(QRectF(0, 0, w, h), QColor("#0F172A"))

        left_hdr = 64.0
        top_hdr = 28.0
        pad = 8.0
        gw = max(120.0, w - left_hdr - pad)
        gh = max(120.0, h - top_hdr - pad)
        cw = gw / 6.0
        ch = gh / 6.0
        gap = 3.5

        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.setPen(QColor("#38BDF8"))
        p.drawText(QRectF(2, 3, left_hdr - 4, top_hdr - 4), Qt.AlignmentFlag.AlignCenter, f"{self._home_code}\\{self._away_code}")

        p.setPen(QColor("#94A3B8"))
        for j in range(6):
            p.drawText(QRectF(left_hdr + j * cw, 3, cw, top_hdr - 4), Qt.AlignmentFlag.AlignCenter, f"{self._away_code} {j}")
        for i in range(6):
            p.drawText(QRectF(2, top_hdr + i * ch, left_hdr - 6, ch), Qt.AlignmentFlag.AlignCenter, f"{self._home_code} {i}")

        max_v = max(0.01, max(max(r) for r in self._matrix))
        self._cells.clear()

        for i in range(6):
            for j in range(6):
                val = float(self._matrix[i][j])
                norm = min(1.0, val / max_v)
                rect = QRectF(left_hdr + j * cw + gap * 0.5, top_hdr + i * ch + gap * 0.5, cw - gap, ch - gap)
                self._cells.append((rect, i, j, val))

                if i > j:
                    bg = _lerp_color(QColor("#0F2922"), QColor("#10B981"), norm * 0.88)
                elif i == j:
                    bg = _lerp_color(QColor("#1E293B"), QColor("#64748B"), norm * 0.88)
                else:
                    bg = _lerp_color(QColor("#0F2438"), QColor("#0284C7"), norm * 0.88)

                is_top = (i, j) == self._top_score
                p.setBrush(QBrush(bg))
                p.setPen(QPen(QColor("#FACC15") if is_top else QColor("#334155"), 2.2 if is_top else 0.9))
                p.drawRoundedRect(rect, 5.5, 5.5)

                p.setFont(QFont("Segoe UI", 8, QFont.Weight.Black if is_top else QFont.Weight.Bold))
                p.setPen(QColor("#FEF08A") if is_top else QColor("#F8FAFC"))
                p.drawText(rect.adjusted(0, -5, 0, -5), Qt.AlignmentFlag.AlignCenter, f"{i}-{j}")

                p.setFont(QFont("Segoe UI", 7))
                p.setPen(QColor("#E2E8F0"))
                p.drawText(rect.adjusted(0, 9, 0, 2), Qt.AlignmentFlag.AlignCenter, f"{val * 100:.1f}%")


# ==============================================================================
# 3. 5-AXIS TACTICAL POLAR RADAR CHART WIDGET
# ==============================================================================
class TacticalRadar5Widget(QWidget):
    """5-Axis Polar Spider Chart comparing Home vs Away club across Attack, Defense, Elo, Form, Pressing."""

    AXES = [
        ("attack", "Sức Công"),
        ("defense", "Độ Kín Thủ"),
        ("elo_power", "Đẳng Cấp Elo"),
        ("recent_form", "Phong Độ"),
        ("pressing", "Áp Đặt Thế Trận"),
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(270, 235)
        self._home_radar = {k: 65 for k, _ in self.AXES}
        self._away_radar = {k: 60 for k, _ in self.AXES}
        self._home_name = "Chủ nhà"
        self._away_name = "Đội khách"

    def set_prediction(self, pred: dict) -> None:
        tm = pred.get("team_metrics", {})
        self._home_radar = tm.get("home", {}).get("radar", self._home_radar)
        self._away_radar = tm.get("away", {}).get("radar", self._away_radar)
        self._home_name = pred.get("home_team", "Chủ nhà")
        self._away_name = pred.get("away_team", "Đội khách")
        self.update()

    def paintEvent(self, _event: Any) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        p.fillRect(QRectF(0, 0, w, h), QColor("#0F172A"))

        cx, cy = w * 0.5, h * 0.49
        radius = min(w * 0.30, h * 0.33)
        n = len(self.AXES)

        for lvl in (0.33, 0.66, 1.0):
            poly = QPolygonF()
            for i in range(n):
                ang = -math.pi / 2 + (2 * math.pi * i) / n
                poly.append(QPointF(cx + radius * lvl * math.cos(ang), cy + radius * lvl * math.sin(ang)))
            p.setPen(QPen(QColor("#334155"), 1.0, Qt.PenStyle.DashLine if lvl < 1.0 else Qt.PenStyle.SolidLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolygon(poly)

        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        for i, (_, label) in enumerate(self.AXES):
            ang = -math.pi / 2 + (2 * math.pi * i) / n
            p.setPen(QPen(QColor("#1E293B"), 1.0))
            p.drawLine(QPointF(cx, cy), QPointF(cx + radius * math.cos(ang), cy + radius * math.sin(ang)))
            lx = cx + (radius + 32) * math.cos(ang)
            ly = cy + (radius + 16) * math.sin(ang)
            p.setPen(QColor("#CBD5E1"))
            p.drawText(QRectF(lx - 48, ly - 9, 96, 18), Qt.AlignmentFlag.AlignCenter, label)

        for data, stroke_hex, fill_rgba in (
            (self._home_radar, "#10B981", QColor(16, 185, 129, 72)),
            (self._away_radar, "#38BDF8", QColor(56, 189, 248, 68)),
        ):
            poly = QPolygonF()
            for i, (k, _) in enumerate(self.AXES):
                val = max(10.0, min(100.0, float(data.get(k, 50)))) / 100.0
                ang = -math.pi / 2 + (2 * math.pi * i) / n
                poly.append(QPointF(cx + radius * val * math.cos(ang), cy + radius * val * math.sin(ang)))
            p.setPen(QPen(QColor(stroke_hex), 2.2))
            p.setBrush(QBrush(fill_rgba))
            p.drawPolygon(poly)

        # Bottom legend
        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.setPen(QColor("#10B981"))
        p.drawText(QRectF(8, h - 22, w * 0.48, 18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"● {self._home_name}  ")
        p.setPen(QColor("#38BDF8"))
        p.drawText(QRectF(w * 0.52, h - 22, w * 0.46, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"  ● {self._away_name}")


# ==============================================================================
# 4. 14-ALGORITHM STACKED 1X2 PROBABILITY BARS WIDGET
# ==============================================================================
class AlgorithmCouncilChartWidget(QWidget):
    """Visual horizontal 1X2 stacked comparison across all 14 Self-Calibrating Probabilistic & Market Algorithms."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(420, 412)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._algos: List[dict] = []
        self._home_code = "CHỦ"
        self._away_code = "KHÁCH"

    def set_prediction(self, pred: dict) -> None:
        self._algos = pred.get("algorithms_breakdown", [])
        self._home_code = pred.get("home_info", {}).get("code", "CHỦ")
        self._away_code = pred.get("away_info", {}).get("code", "KHÁCH")
        self.update()

    def paintEvent(self, _event: Any) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        p.fillRect(QRectF(0, 0, w, h), QColor("#0F172A"))

        if not self._algos:
            return

        n = len(self._algos)
        row_h = max(25.0, (h - 14.0) / n)
        bar_left = min(238.0, w * 0.45)
        bar_w = max(120.0, w - bar_left - 14.0)
        compact = row_h < 29.0

        for idx, alg in enumerate(self._algos):
            y = 7.0 + idx * row_h
            agrees = bool(alg.get("agrees", True))

            # Title & weight
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.setPen(QColor("#F8FAFC"))
            name_txt = str(alg.get("name", ""))
            p.drawText(
                QRectF(10, y + (0 if compact else 1), bar_left - 16, 14 if compact else 16),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                name_txt,
            )

            p.setFont(QFont("Segoe UI", 7))
            p.setPen(QColor("#6EE7B7") if agrees else QColor("#FCD34D"))
            tag = (
                f"✔ Đồng thuận • Trọng số {int(round(alg.get('weight', 0)*100))}%"
                if agrees
                else f"⚠ Phản biện • Trọng số {int(round(alg.get('weight', 0)*100))}%"
            )
            p.drawText(
                QRectF(10, y + (12 if compact else 15), bar_left - 16, 12 if compact else 14),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                tag,
            )

            # Stacked 1 - X - 2 bar
            ph = float(alg.get("home", 0.33))
            pd = float(alg.get("draw", 0.33))
            pa = float(alg.get("away", 0.34))
            tot = max(1e-6, ph + pd + pa)
            wh = bar_w * (ph / tot)
            wd = bar_w * (pd / tot)
            wa = bar_w - wh - wd

            bh = max(14.0, min(19.0, row_h - 9.0))
            by = y + (row_h - bh) * 0.5

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#10B981"))
            p.drawRoundedRect(QRectF(bar_left, by, wh, bh), 3.0, 3.0)
            p.setBrush(QColor("#475569"))
            p.drawRect(QRectF(bar_left + wh, by, wd, bh))
            p.setBrush(QColor("#0284C7"))
            p.drawRoundedRect(QRectF(bar_left + wh + wd, by, wa, bh), 3.0, 3.0)

            p.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            p.setPen(QColor("#04130C"))
            if wh > 34:
                p.drawText(QRectF(bar_left, by, wh, bh), Qt.AlignmentFlag.AlignCenter, f"{ph*100:.0f}%")
            p.setPen(QColor("#F8FAFC"))
            if wd > 30:
                p.drawText(QRectF(bar_left + wh, by, wd, bh), Qt.AlignmentFlag.AlignCenter, f"{pd*100:.0f}%")
            if wa > 34:
                p.drawText(QRectF(bar_left + wh + wd, by, wa, bh), Qt.AlignmentFlag.AlignCenter, f"{pa*100:.0f}%")


# ==============================================================================
# 5. MONTE CARLO 15-MINUTE PERIOD GOAL INTENSITY CHART
# ==============================================================================
class PeriodGoalIntensityWidget(QWidget):
    """Paired vertical bar chart showing 15-minute goal scoring probability from 10,000 Monte Carlo runs."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(320, 175)
        self._labels = ["0-15'", "16-30'", "31-45'", "46-60'", "61-75'", "76-90+'"]
        self._ph = [0.18, 0.21, 0.24, 0.24, 0.26, 0.31]
        self._pa = [0.13, 0.15, 0.17, 0.17, 0.19, 0.23]
        self._home_code = "CHỦ"
        self._away_code = "KHÁCH"

    def set_prediction(self, pred: dict) -> None:
        mc = pred.get("monte_carlo", {})
        self._labels = mc.get("period_labels", self._labels)
        self._ph = mc.get("period_scoring_prob_home", self._ph)
        self._pa = mc.get("period_scoring_prob_away", self._pa)
        self._home_code = pred.get("home_info", {}).get("code", "CHỦ")
        self._away_code = pred.get("away_info", {}).get("code", "KHÁCH")
        self.update()

    def paintEvent(self, _event: Any) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        p.fillRect(QRectF(0, 0, w, h), QColor("#0F172A"))

        n = len(self._labels)
        if n == 0:
            return
        top_pad = 24.0
        bot_pad = 26.0
        usable_h = max(60.0, h - top_pad - bot_pad)
        col_w = (w - 20.0) / n
        max_p = max(0.25, max(self._ph + self._pa))

        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.setPen(QColor("#94A3B8"))
        p.drawText(QRectF(10, 3, w - 20, 18), Qt.AlignmentFlag.AlignLeft, f"⏱️ Thời điểm dễ nổ bàn nhất (Monte Carlo 10.000x) — Xanh lá: {self._home_code} | Xanh dương: {self._away_code}")

        for i, lbl in enumerate(self._labels):
            cx = 10.0 + i * col_w + col_w * 0.5
            bw = min(16.0, col_w * 0.30)
            hh = (self._ph[i] / max_p) * usable_h
            ha = (self._pa[i] / max_p) * usable_h
            base_y = h - bot_pad

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#10B981"))
            p.drawRoundedRect(QRectF(cx - bw - 2, base_y - hh, bw, hh), 3.0, 3.0)
            p.setBrush(QColor("#38BDF8"))
            p.drawRoundedRect(QRectF(cx + 2, base_y - ha, bw, ha), 3.0, 3.0)

            p.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            p.setPen(QColor("#CBD5E1"))
            p.drawText(QRectF(cx - col_w * 0.48, base_y + 4, col_w * 0.96, 18), Qt.AlignmentFlag.AlignCenter, lbl)


# ==============================================================================
# 6. 4-LINE POSITIONAL UNIT DUEL & CORNERS / CARDS GAUGE WIDGET (QPAINTER)
# ==============================================================================
class PositionalDuelAndSetPieceWidget(QWidget):
    """
    Visual Head-to-Head Bar Comparison across all 4 Player Positional Units:
      1. Thủ môn (Goalkeeper)
      2. Tuyến Hậu vệ (Defense)
      3. Tuyến Tiền vệ (Midfield)
      4. Tuyến Tiền đạo (Attack)
      + Expected Corners & Expected Yellow Cards Tug-of-War Bars!
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(420, 250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._home_name = "Chủ nhà"
        self._away_name = "Đội khách"
        self._rows: List[Tuple[str, float, float, str]] = [
            ("1. Tuyến Thủ Môn (Khung gỗ)", 7.1, 6.9, " đ"),
            ("2. Tuyến Hậu Vệ (Bọc lót & Leo biên)", 7.0, 6.9, " đ"),
            ("3. Tuyến Tiền Vệ (Kiểm soát & Đánh chặn)", 7.4, 7.1, " đ"),
            ("4. Tuyến Tiền Đạo (Săn bàn & Đột phá)", 7.5, 7.2, " đ"),
            ("🚩 Dự kiến Phạt Góc 90 phút", 5.6, 4.8, " góc"),
            ("🟨 Dự kiến Thẻ Vàng 90 phút", 1.9, 2.3, " thẻ"),
        ]

    def set_prediction(self, pred: dict) -> None:
        self._home_name = pred.get("home_team", "Chủ nhà")
        self._away_name = pred.get("away_team", "Đội khách")
        td = pred.get("tactical_deep", {})
        units = td.get("unit_comparisons", [])
        cn = td.get("corners", {})
        cd = td.get("cards_and_fouls", {})

        rows = []
        for u in units:
            rows.append((u.get("title", ""), float(u.get("home_rating", 7.0)), float(u.get("away_rating", 7.0)), " đ"))
        rows.append(("🚩 Số quả Phạt Góc dự kiến", float(cn.get("expected_home", 5.2)), float(cn.get("expected_away", 4.8)), " góc"))
        rows.append(("🟨 Số Thẻ Vàng dự kiến (kèm Trọng tài)", float(cd.get("expected_yellow_home", 1.9)), float(cd.get("expected_yellow_away", 2.1)), " thẻ"))
        self._rows = rows
        self.update()

    def paintEvent(self, _event: Any) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        p.fillRect(QRectF(0, 0, w, h), QColor("#0F172A"))

        if not self._rows:
            return

        # Header legend
        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Black))
        p.setPen(QColor("#10B981"))
        p.drawText(QRectF(12, 4, w * 0.45, 18), Qt.AlignmentFlag.AlignLeft, f"🏠 {self._home_name}")
        p.setPen(QColor("#38BDF8"))
        p.drawText(QRectF(w * 0.55, 4, w * 0.45 - 12, 18), Qt.AlignmentFlag.AlignRight, f"{self._away_name} ✈️")

        top_y = 26.0
        row_h = max(32.0, (h - top_y - 8.0) / len(self._rows))
        pad_x = 14.0
        bar_w_tot = max(140.0, w - 2 * pad_x)

        for idx, (title, vh, va, unit_sfx) in enumerate(self._rows):
            ry = top_y + idx * row_h
            is_cards = "Thẻ Vàng" in title

            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.setPen(QColor("#6EE7B7") if not is_cards else QColor("#FDE047"))
            p.drawText(QRectF(pad_x, ry, 90, 15), Qt.AlignmentFlag.AlignLeft, f"{vh:.2f}{unit_sfx}")

            p.setPen(QColor("#E2E8F0"))
            p.drawText(QRectF(pad_x + 70, ry, bar_w_tot - 140, 15), Qt.AlignmentFlag.AlignCenter, title)

            p.setPen(QColor("#7DD3FC") if not is_cards else QColor("#FDBA74"))
            p.drawText(QRectF(w - pad_x - 90, ry, 90, 15), Qt.AlignmentFlag.AlignRight, f"{va:.2f}{unit_sfx}")

            # Tug-of-war bar
            tot = max(0.01, vh + va)
            # Amplify visual contrast for 5..10 positional ratings so differences are obvious
            if unit_sfx == " đ":
                adj_h = max(0.2, vh - 5.2)
                adj_a = max(0.2, va - 5.2)
                share_h = adj_h / (adj_h + adj_a)
            else:
                share_h = vh / tot

            wh = bar_w_tot * share_h
            wa = bar_w_tot - wh
            by = ry + 17.0
            bh = 9.5

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#F59E0B") if is_cards else QColor("#10B981"))
            p.drawRoundedRect(QRectF(pad_x, by, max(4.0, wh - 1.5), bh), 4.0, 4.0)
            p.setBrush(QColor("#EF4444") if is_cards else QColor("#0284C7"))
            p.drawRoundedRect(QRectF(pad_x + wh + 1.5, by, max(4.0, wa - 1.5), bh), 4.0, 4.0)

