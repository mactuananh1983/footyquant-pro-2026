"""
Universal Anti-Truncation (`...`) Table Layout Engine for FootyQuant Pro 2026 (PySide6).
Guarantees 100% readable headers, cells, multi-line explanations, and embedded action buttons
across all screen resolutions (1366x768 laptops up to 4K monitors) without Qt '...' eliding.
"""
from __future__ import annotations

import html
from typing import Dict, Iterable, Optional, Set

from PySide6.QtCore import QEvent, QObject, QTimer, Qt
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
)


GITHUB_PAGES_IPHONE_URL = "https://mactuananh1983.github.io/footyquant-pro-2026/"
GITHUB_REPO_URL = "https://github.com/mactuananh1983/footyquant-pro-2026"


class _TableReflowFilter(QObject):
    """Automatically reflows flexible/wrapped columns & row heights when viewport resizes."""

    def __init__(self, tbl: QTableWidget) -> None:
        super().__init__(tbl)
        self._tbl = tbl
        self._pending = False

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.Resize and not self._pending:
            self._pending = True
            QTimer.singleShot(35, self._do_reflow)
        return super().eventFilter(watched, event)

    def _do_reflow(self) -> None:
        self._pending = False
        spec = getattr(self._tbl, "_fq_col_spec", None)
        if spec is not None:
            autofit_table_columns(
                self._tbl,
                wrap_cols=spec["wrap_cols"],
                expand_cols=spec["expand_cols"],
                min_widths=spec["min_widths"],
                max_single_line_width=spec["max_single_line_width"],
            )


def configure_readable_table(
    tbl: QTableWidget,
    *,
    sortable: bool = True,
    wrap_cols: Iterable[int] = (),
    expand_cols: Iterable[int] = (),
    min_widths: Optional[Dict[int, int]] = None,
    max_single_line_width: int = 290,
) -> None:
    """
    Configures a QTableWidget so NO header and NO cell ever truncates with '...':
      • Disables text eliding (`Qt.TextElideMode.ElideNone`) on table & headers
      • Enables word-wrapping + dynamic vertical row height (`ResizeToContents`)
      • Enables smooth pixel-level horizontal & vertical scrolling
      • Keeps all columns Interactive so users can also manually widen/narrow any column
      • Installs a lightweight viewport resize filter so wrapped paragraphs reflow cleanly
    """
    tbl.setAlternatingRowColors(True)
    tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tbl.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    tbl.setWordWrap(True)
    tbl.setTextElideMode(Qt.TextElideMode.ElideNone)
    tbl.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    tbl.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    tbl.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tbl.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    h_hdr = tbl.horizontalHeader()
    h_hdr.setTextElideMode(Qt.TextElideMode.ElideNone)
    h_hdr.setMinimumSectionSize(52)
    h_hdr.setStretchLastSection(False)
    h_hdr.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

    v_hdr = tbl.verticalHeader()
    v_hdr.setVisible(False)
    v_hdr.setMinimumSectionSize(32)
    v_hdr.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

    tbl.setSortingEnabled(sortable)

    tbl._fq_col_spec = {  # type: ignore[attr-defined]
        "wrap_cols": set(wrap_cols),
        "expand_cols": set(expand_cols),
        "min_widths": dict(min_widths or {}),
        "max_single_line_width": max_single_line_width,
    }

    if not getattr(tbl, "_fq_filter_installed", False):
        flt = _TableReflowFilter(tbl)
        tbl.viewport().installEventFilter(flt)
        tbl._fq_reflow_filter = flt  # type: ignore[attr-defined]
        tbl._fq_filter_installed = True  # type: ignore[attr-defined]


def autofit_table_columns(
    tbl: QTableWidget,
    *,
    wrap_cols: Optional[Iterable[int]] = None,
    expand_cols: Optional[Iterable[int]] = None,
    min_widths: Optional[Dict[int, int]] = None,
    max_single_line_width: int = 290,
) -> None:
    """
    Measures exact font pixel widths of every header, cell text, and cell widget,
    eliminates '...' truncation, expands narrative/flexible columns to use extra space,
    attaches full HTML hover tooltips, and resizes multi-line row heights accurately.
    """
    spec = getattr(tbl, "_fq_col_spec", None) or {}
    w_cols: Set[int] = set(wrap_cols) if wrap_cols is not None else set(spec.get("wrap_cols", set()))
    e_cols: Set[int] = set(expand_cols) if expand_cols is not None else set(spec.get("expand_cols", set()))
    mins: Dict[int, int] = dict(spec.get("min_widths", {}))
    if min_widths:
        mins.update(min_widths)
    max_sl = max_single_line_width or int(spec.get("max_single_line_width", 290))

    col_count = tbl.columnCount()
    row_count = tbl.rowCount()
    if col_count == 0:
        return

    base_font = tbl.font()
    hdr_font = QFont(base_font)
    hdr_font.setBold(True)
    fm_hdr = QFontMetrics(hdr_font)
    fm_base = QFontMetrics(base_font)
    sort_pad = 26 if tbl.isSortingEnabled() else 18

    computed_widths: Dict[int, int] = {}

    for c in range(col_count):
        hdr_item = tbl.horizontalHeaderItem(c)
        hdr_txt = hdr_item.text() if hdr_item else ""
        hdr_w = max(
            (fm_hdr.horizontalAdvance(line) for line in hdr_txt.splitlines() or [""]),
            default=0,
        ) + sort_pad

        max_cell_w = 0
        for r in range(row_count):
            widget = tbl.cellWidget(r, c)
            if widget is not None:
                max_cell_w = max(max_cell_w, widget.sizeHint().width() + 20)

            it = tbl.item(r, c)
            if it is None:
                continue
            txt = it.text() or ""
            if txt and not it.toolTip():
                escaped = html.escape(txt).replace("\n", "<br>")
                hdr_prefix = f"<b>{html.escape(hdr_txt)}:</b><br>" if hdr_txt else ""
                it.setToolTip(f"<div style='max-width:440px;'>{hdr_prefix}{escaped}</div>")

            it_font = it.font()
            fm_cell = QFontMetrics(it_font) if it_font != base_font else fm_base
            for line in txt.splitlines() or [""]:
                max_cell_w = max(max_cell_w, fm_cell.horizontalAdvance(line) + 22)

        col_min = mins.get(c, 56)
        if c in w_cols:
            # Multi-line wrapped narrative column: guarantee comfortable reading width
            wrap_floor = max(col_min, hdr_w, 280)
            desired = min(max(wrap_floor, max_cell_w), max(wrap_floor, 480))
            computed_widths[c] = max(wrap_floor, min(desired, 380))
        else:
            # Single-line or short multi-word data column: fit full header & content cleanly
            natural = max(col_min, hdr_w, max_cell_w)
            if natural > max_sl and c not in e_cols:
                # Very long cell in non-wrap column: allow clean 2-line wrap at max_sl
                computed_widths[c] = max(col_min, hdr_w, max_sl)
            else:
                computed_widths[c] = natural

    # Distribute any leftover viewport width across wrap_cols (or expand_cols) so table fills panel cleanly
    vp_w = tbl.viewport().width()
    total_w = sum(computed_widths.values())
    if vp_w > total_w + 8:
        extra = vp_w - total_w - 4
        targets = sorted(w_cols) if w_cols else (sorted(e_cols) if e_cols else [col_count - 1])
        share = extra // max(1, len(targets))
        rem = extra % max(1, len(targets))
        for idx, tc in enumerate(targets):
            if 0 <= tc < col_count:
                computed_widths[tc] += share + (1 if idx < rem else 0)

    for c, w_px in computed_widths.items():
        tbl.setColumnWidth(c, int(w_px))

    # Recompute exact row heights now that final column widths are set
    tbl.resizeRowsToContents()
    for r in range(row_count):
        has_widget = any(tbl.cellWidget(r, cc) is not None for cc in range(col_count))
        min_rh = 38 if has_widget else 32
        if tbl.rowHeight(r) < min_rh:
            tbl.setRowHeight(r, min_rh)
