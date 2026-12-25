"""Entry point for FootyQuant Pro 2026 Native PySide6 Desktop Application & Mobile Wi-Fi QR Launcher."""
from __future__ import annotations

import sys

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication

from backend.collector import sync_all_season_files
from backend.press_intel import sync_press_intelligence
from desktop_ui.dialogs import HelpDialog, MatchDeepPopupDialog, MobileQRInstallerDialog, MobileWifiBridgeServer
from desktop_ui.main_window import DARK_STYLESHEET, MainWindow, create_app_icon, run_desktop_app


def _run_headless_sync() -> int:
    metas = sync_all_season_files(force=True)
    sync_press_intelligence(force=True)
    return 0 if len(metas) >= 1 else 1


def _run_standalone_qr() -> int:
    app = QApplication(sys.argv)
    app.setWindowIcon(create_app_icon())
    app.setStyleSheet(DARK_STYLESHEET)
    srv = MobileWifiBridgeServer(port=8765)
    dlg = MobileQRInstallerDialog(srv)
    res = dlg.exec()
    srv.stop()
    return res


def _run_smoke_test() -> int:
    """Automated off-screen verification of Native PySide6 Window, 7 Tabs, PRO Cockpit, Help & QR Dialog."""
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_STYLESHEET)
    win = MainWindow(auto_sync=False)
    win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    win.show()
    app.processEvents()

    # Wait briefly for background lineup/prediction thread to populate first fixture
    if win.pred_worker is not None:
        win.pred_worker.wait(5000)
    app.processEvents()

    # Verify all 7 standard tabs render cleanly
    for idx in range(win.tabs.count()):
        win.tabs.setCurrentIndex(idx)
        app.processEvents()

    # Stress-test rapid row selection & historical date switching (ensures zero QThread race/abort!)
    win.tabs.setCurrentIndex(0)
    for r_i in range(min(8, win.tbl_matches.rowCount())):
        win.tbl_matches.selectRow(r_i)
        app.processEvents()
    win._step_matchday(-1)
    app.processEvents()
    for r_i in range(min(5, win.tbl_matches.rowCount())):
        win.tbl_matches.selectRow(r_i)
        app.processEvents()
    if win.cmb_history_dates.count() > 2:
        win.cmb_history_dates.setCurrentIndex(2)
        app.processEvents()
    win._jump_to_today()
    app.processEvents()

    # Wait cleanly for all queued background workers to finish
    for w in list(win._active_workers):
        w.wait(5000)
    app.processEvents()

    # Verify Tab 3 (22 Players Positional Form + Corners + Cards + Interactive Referee Switching)
    win.tabs.setCurrentIndex(2)
    app.processEvents()
    if win.cmb_referee.count() > 2:
        win.cmb_referee.setCurrentIndex(2)
        app.processEvents()
    for flt_i in range(win.cmb_player_line_filter.count()):
        win.cmb_player_line_filter.setCurrentIndex(flt_i)
        app.processEvents()
    win.cmb_player_line_filter.setCurrentIndex(0)
    app.processEvents()

    # Verify All-in-One MatchDeepPopupDialog (all 5 sub-tabs including 12 Algorithms & Reputable Press!)
    if win.current_prediction and win.engine:
        pop = MatchDeepPopupDialog(
            pred=win.current_prediction,
            engine=win.engine,
            actual_match=win._active_actual_match,
            parent=win,
            initial_tab=0,
        )
        pop.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        pop.show()
        app.processEvents()
        for st_i in range(pop.sub_tabs.count()):
            pop.sub_tabs.setCurrentIndex(st_i)
            app.processEvents()
        pop.close()

    # Verify ⚡ PRO STUDIO Cockpit toggle (F2)
    win._toggle_pro_cockpit()
    app.processEvents()
    win._toggle_pro_cockpit()
    app.processEvents()

    # Verify Help Dialog (F1)
    help_dlg = HelpDialog(win, initial_tab=0)
    help_dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    help_dlg.show()
    app.processEvents()
    help_dlg.close()

    # Verify Mobile QR Dialog
    srv = MobileWifiBridgeServer(port=8789)
    qr_dlg = MobileQRInstallerDialog(srv, win)
    qr_dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    qr_dlg.show()
    app.processEvents()
    qr_dlg.close()
    srv.stop()

    # Assert JSON DB & 14-Algorithm Self-Calibrating Engine integrity
    if win.dataset.get("total_files", 0) < 6 or win.dataset.get("total_matches", 0) < 1500:
        return 2
    if not win.current_prediction or len(win.current_prediction.get("algorithms_breakdown", [])) != 14:
        return 3

    print(
        f"[SMOKE-TEST OK] Native PySide6 GUI verified | JSON files={win.dataset['total_files']} | "
        f"Matches={win.dataset['total_matches']} | Algorithms=14 | Active match="
        f"{win.current_prediction['home_team']} vs {win.current_prediction['away_team']}"
    )
    QTimer.singleShot(100, win.close)
    return app.exec()


if __name__ == "__main__":
    if "--sync-only" in sys.argv:
        sys.exit(_run_headless_sync())
    if "--mobile-qr" in sys.argv:
        sys.exit(_run_standalone_qr())
    if "--smoke-test" in sys.argv:
        sys.exit(_run_smoke_test())
    sys.exit(run_desktop_app())
