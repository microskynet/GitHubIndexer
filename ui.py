"""Main window: group tree on the left, editable repository table on the right."""

from __future__ import annotations

import csv
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QEvent, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QDesktopServices, QKeySequence, QPainter
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QSplitterHandle,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QToolBar,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

import i18n
import storage
from github_api import FetchManager, extract_repo_input, parse_repo_input
from i18n import t, t_list
from storage import Store, now_iso

ALL_KEY = "__ALL__"
UNGROUPED_KEY = ""
MAX_NOTE_LEN = 200
SOFT_NOTE_LEN = 100

DARK_QSS = """
QWidget { background: #1e2024; color: #e4e6eb; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 9pt; }
QMainWindow, QDialog { background: #1e2024; }
QToolBar { background: #25272d; border: 0; border-bottom: 1px solid #363941; spacing: 6px; padding: 6px 8px; }
QToolButton { background: #2f323a; border: 1px solid #3c404a; border-radius: 4px; padding: 5px 10px; color: #e4e6eb; }
QToolButton:hover { background: #3b3f4a; border-color: #5574a8; }
QToolButton:pressed { background: #4a5263; }
QToolButton:disabled { color: #6c7079; background: #26282d; }
QLineEdit, QComboBox, QPlainTextEdit, QTextBrowser {
    background: #292c33; border: 1px solid #3c404a; border-radius: 4px; padding: 5px 8px; color: #e4e6eb;
    selection-background-color: #3d63a3;
}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: #4c8bf5; }
QPushButton { background: #34435e; border: 1px solid #4a6088; border-radius: 4px; padding: 6px 14px; color: #eaf0fb; }
QPushButton:hover { background: #40547a; }
QPushButton:default { background: #3b6fd4; border-color: #4c8bf5; }
QSplitter::handle { background: #30333a; width: 1px; }
QTreeWidget, QTableWidget {
    background: #222429; alternate-background-color: #262930;
    border: 0; gridline-color: #30333b;
    selection-background-color: #354f78; selection-color: #ffffff;
    outline: 0;
}
QHeaderView::section {
    background: #2b2e35; color: #b8bec9; border: 0; border-right: 1px solid #383c45;
    border-bottom: 1px solid #383c45; padding: 7px 8px; font-weight: 600;
}
QHeaderView::section:hover { background: #353942; }
QTableWidget::item { padding: 4px 8px; border-bottom: 1px solid #2c2f36; }
QTreeWidget::item { padding: 7px 8px; border-bottom: 1px solid #2c2f36; }
QTreeWidget::item:selected { background: #354f78; }
QStatusBar { background: #25272d; border-top: 1px solid #363941; color: #a8b0bc; }
QMenu { background: #2b2e35; border: 1px solid #424651; padding: 4px; }
QMenu::item { padding: 6px 22px; border-radius: 3px; }
QMenu::item:selected { background: #3b5b8c; }
QMenu::separator { height: 1px; background: #3e424c; margin: 4px 8px; }
QProgressBar { background: #2a2d34; border: 0; height: 4px; text-align: center; color: transparent; }
QProgressBar::chunk { background: #4c8bf5; }
QLabel#SideTitle { font-weight: 700; color: #c8ced9; padding: 8px 10px 4px; }
QFrame#SidePanel { background: #25272d; border-right: 1px solid #363941; }
QToolButton#ExpandRail { background: #25272d; border: 0; border-right: 1px solid #363941; color: #8fa6cc; font-size: 12pt; }
QToolButton#ExpandRail:hover { background: #32363f; color: #cfe0ff; }
QToolButton#SideCollapseBtn { background: #2b2e35; border: 0; color: #8fa6cc; font-size: 9pt; padding: 0; }
QToolButton#SideCollapseBtn:hover { background: #3b4250; color: #cfe0ff; }
"""

LIGHT_QSS = """
QWidget { background: #f5f6f8; color: #23262c; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 9pt; }
QMainWindow, QDialog { background: #f5f6f8; }
QToolBar { background: #ffffff; border: 0; border-bottom: 1px solid #dfe2e8; spacing: 6px; padding: 6px 8px; }
QToolButton { background: #f0f2f6; border: 1px solid #d8dce4; border-radius: 4px; padding: 5px 10px; color: #23262c; }
QToolButton:hover { background: #e5eaf3; border-color: #8fb0e6; }
QToolButton:pressed { background: #d6e0f0; }
QToolButton:disabled { color: #a3a8b0; }
QLineEdit, QComboBox, QPlainTextEdit, QTextBrowser {
    background: #ffffff; border: 1px solid #d4d9e2; border-radius: 4px; padding: 5px 8px; color: #23262c;
    selection-background-color: #b9d2fb;
}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: #2b6cd4; }
QPushButton { background: #e9eef7; border: 1px solid #c6d4ea; border-radius: 4px; padding: 6px 14px; color: #1e3d70; }
QPushButton:hover { background: #dce6f6; }
QPushButton:default { background: #2b6cd4; border-color: #2b6cd4; color: #ffffff; }
QSplitter::handle { background: #dfe2e8; width: 1px; }
QTreeWidget, QTableWidget {
    background: #ffffff; alternate-background-color: #f7f9fc;
    border: 0; gridline-color: #e6e9ef;
    selection-background-color: #d4e4fc; selection-color: #162944;
    outline: 0;
}
QHeaderView::section {
    background: #eef0f4; color: #4c5462; border: 0; border-right: 1px solid #dfe2e8;
    border-bottom: 1px solid #dfe2e8; padding: 7px 8px; font-weight: 600;
}
QHeaderView::section:hover { background: #e4e8f0; }
QTableWidget::item { padding: 4px 8px; border-bottom: 1px solid #edf0f4; }
QTreeWidget::item { padding: 7px 8px; border-bottom: 1px solid #edf0f4; }
QStatusBar { background: #ffffff; border-top: 1px solid #dfe2e8; color: #606875; }
QMenu { background: #ffffff; border: 1px solid #d4d9e2; padding: 4px; }
QMenu::item { padding: 6px 22px; border-radius: 3px; }
QMenu::item:selected { background: #d4e4fc; }
QMenu::separator { height: 1px; background: #e2e5eb; margin: 4px 8px; }
QProgressBar { background: #e8ecf3; border: 0; height: 4px; text-align: center; color: transparent; }
QProgressBar::chunk { background: #2b6cd4; }
QLabel#SideTitle { font-weight: 700; color: #4c5462; padding: 8px 10px 4px; }
QFrame#SidePanel { background: #f0f2f6; border-right: 1px solid #dfe2e8; }
QToolButton#ExpandRail { background: #f0f2f6; border: 0; border-right: 1px solid #dfe2e8; color: #3b6fd4; font-size: 12pt; }
QToolButton#ExpandRail:hover { background: #e2e8f2; color: #1a4fa8; }
QToolButton#SideCollapseBtn { background: #eef0f4; border: 0; color: #3b6fd4; font-size: 9pt; padding: 0; }
QToolButton#SideCollapseBtn:hover { background: #dce6f6; color: #1a4fa8; }
"""


def _set_button_texts(box: QDialogButtonBox) -> None:
    """Force standard buttons to follow the app's language, not the OS locale."""
    for standard, key in (
        (QDialogButtonBox.StandardButton.Ok, "ok"),
        (QDialogButtonBox.StandardButton.Cancel, "cancel"),
        (QDialogButtonBox.StandardButton.Close, "close"),
        (QDialogButtonBox.StandardButton.Yes, "yes"),
        (QDialogButtonBox.StandardButton.No, "no"),
    ):
        btn = box.button(standard)
        if btn is not None:
            btn.setText(t(key))


def _message_box(
    parent: QWidget | None,
    icon: QMessageBox.Icon,
    title: str,
    text: str,
    buttons: QMessageBox.StandardButton = QMessageBox.StandardButton.Ok,
) -> QMessageBox:
    box = QMessageBox(parent)
    box.setIcon(icon)
    box.setWindowTitle(title)
    box.setText(text)
    box.setStandardButtons(buttons)
    for standard, key in (
        (QMessageBox.StandardButton.Ok, "ok"),
        (QMessageBox.StandardButton.Cancel, "cancel"),
        (QMessageBox.StandardButton.Close, "close"),
        (QMessageBox.StandardButton.Yes, "yes"),
        (QMessageBox.StandardButton.No, "no"),
    ):
        btn = box.button(standard)
        if btn is not None:
            btn.setText(t(key))
    return box


def _warning(parent: QWidget | None, title: str, text: str) -> None:
    _message_box(parent, QMessageBox.Icon.Warning, title, text).exec()


def _info(parent: QWidget | None, title: str, text: str) -> None:
    _message_box(parent, QMessageBox.Icon.Information, title, text).exec()


def _question(parent: QWidget | None, title: str, text: str) -> bool:
    return _message_box(
        parent, QMessageBox.Icon.Question, title, text,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    ).exec() == QMessageBox.StandardButton.Yes


class SortableItem(QTableWidgetItem):
    """允许按数值/日期而不是字符串排序。"""

    def __init__(self, text: str, sort_key: Any = None) -> None:
        super().__init__(text)
        self.sort_key = sort_key

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, SortableItem) and self.sort_key is not None and other.sort_key is not None:
            return self.sort_key < other.sort_key
        return super().__lt__(other)


class LinkDelegate(QStyledItemDelegate):
    def __init__(self, dark: bool = True) -> None:
        super().__init__()
        self.dark = dark

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Any) -> None:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text = opt.text or ""
        opt.text = ""
        # 直接绘制控件背景/选中态，避免 super().paint() 重新从模型取文本造成双重绘制重影
        style = opt.widget.style() if opt.widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        painter.save()
        painter.setPen(QColor("#6aa6ff") if self.dark else QColor("#1a5ec4"))
        rect = opt.rect.adjusted(8, 0, -8, 0)
        elided = painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, rect.width())
        painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter, elided)
        painter.restore()


class NoteDelegate(QStyledItemDelegate):
    def createEditor(self, parent: QWidget, option: QStyleOptionViewItem, index: Any) -> QWidget:
        editor = QLineEdit(parent)
        editor.setMaxLength(MAX_NOTE_LEN)
        editor.setPlaceholderText(t("note_placeholder", soft=SOFT_NOTE_LEN, max=MAX_NOTE_LEN))
        return editor


class SidebarSplitter(QSplitter):
    """分割竖线上带一个收拢按钮，与左侧窄条的展开按钮配对。"""

    collapse_requested = pyqtSignal()

    def __init__(self, orientation: Qt.Orientation) -> None:
        super().__init__(orientation)
        self.collapse_btn: QToolButton | None = None
        i18n.on_language_changed(self._retranslate)

    def _retranslate(self, _lang: str = "") -> None:
        if self.collapse_btn is not None:
            self.collapse_btn.setToolTip(t("collapse_sidebar_tip"))

    def createHandle(self) -> QSplitterHandle:
        handle = super().createHandle()
        btn = QToolButton(handle)
        btn.setObjectName("SideCollapseBtn")
        btn.setText("◂")
        btn.setToolTip(t("collapse_sidebar_tip"))
        self.collapse_btn = btn
        btn.setFixedSize(14, 28)
        btn.clicked.connect(self.collapse_requested.emit)
        layout = QVBoxLayout(handle)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(btn, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch(1)
        return handle


class HoverLinkTable(QTableWidget):
    """鼠标悬停在仓库链接列时显示手型光标。"""

    def mouseMoveEvent(self, event: Any) -> None:  # noqa: ANN401
        col = self.columnAt(event.position().x()) if hasattr(event, "position") else -1
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if col == 0 else Qt.CursorShape.ArrowCursor
        )
        super().mouseMoveEvent(event)


class AddProjectDialog(QDialog):
    def __init__(
        self, groups: list[str], current_group: str = "", parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("add_title"))
        self.setMinimumWidth(480)
        form = QFormLayout(self)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(10)

        self.edit = QLineEdit()
        self.edit.setPlaceholderText(t("repo_placeholder"))
        address_row = QHBoxLayout()
        address_row.setSpacing(6)
        address_row.addWidget(self.edit, 1)
        paste_btn = QPushButton(t("btn_read_clipboard"))
        paste_btn.setToolTip(t("tip_read_clipboard"))
        paste_btn.clicked.connect(self._from_clipboard)
        address_row.addWidget(paste_btn)
        form.addRow(t("repo_address"), address_row)

        self.hint = QLabel()
        self.hint.setWordWrap(True)
        form.addRow("", self.hint)

        self.combo = QComboBox()
        self.combo.addItem(t("ungrouped"), "")
        for g in groups:
            self.combo.addItem(g, g)
        target = "" if current_group in ("", "__ALL__", None) else current_group
        idx = self.combo.findData(target)
        self.combo.setCurrentIndex(idx if idx >= 0 else 0)
        form.addRow(t("group_label"), self.combo)

        tip = QLabel(t("add_tip"))
        tip.setWordWrap(True)
        form.addRow("", tip)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        _set_button_texts(buttons)
        form.addRow(buttons)
        self._from_clipboard()
        self.edit.setFocus()

    def _from_clipboard(self) -> None:
        text = QApplication.clipboard().text().strip()
        repo = extract_repo_input(text) if text else None
        if repo:
            self.edit.setText(repo)
            self.edit.setCursorPosition(len(repo))
            self.hint.setText(t("clipboard_filled", repo=repo))
        elif text:
            self.hint.setText(t("clipboard_no_repo"))
        else:
            self.hint.setText(t("clipboard_empty"))

    def values(self) -> tuple[str | None, str]:
        return parse_repo_input(self.edit.text()), self.combo.currentData()


class NoteEditDialog(QDialog):
    def __init__(self, full_name: str, text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("edit_note_title", full_name=full_name))
        self.setMinimumSize(480, 240)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        self.editor = QPlainTextEdit()
        self.editor.setPlainText(text)
        self.counter = QLabel()
        layout.addWidget(self.editor)
        layout.addWidget(self.counter)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        _set_button_texts(buttons)
        layout.addWidget(buttons)
        self.editor.textChanged.connect(self._update_counter)
        self._update_counter()

    def _update_counter(self) -> None:
        n = len(self.editor.toPlainText().replace("\n", " "))
        self.counter.setText(t("note_counter", n=n, soft=SOFT_NOTE_LEN, max=MAX_NOTE_LEN))
        self.counter.setStyleSheet("color: #e08282;" if n > MAX_NOTE_LEN else "")

    def _on_accept(self) -> None:
        if len(self.editor.toPlainText().replace("\n", " ")) > MAX_NOTE_LEN:
            _warning(self, t("note_too_long_title"), t("note_too_long", max=MAX_NOTE_LEN))
            return
        self.accept()

    def text(self) -> str:
        return self.editor.toPlainText().replace("\n", " ").strip()


class DataDirDialog(QDialog):
    """显示数据存放目录；确定=打开目录，更改目录=迁移并记住新的保存位置。"""

    def __init__(self, current_dir: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("data_dir_title"))
        self.setMinimumWidth(540)
        self.current_dir = current_dir.resolve()
        self.action = "open"
        self.chosen_dir: Path | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(QLabel(t("data_dir_intro")))

        row = QHBoxLayout()
        self.path_edit = QLineEdit(str(self.current_dir))
        self.path_edit.textChanged.connect(self._update_state)
        browse = QPushButton(t("btn_browse"))
        browse.setToolTip(t("tip_browse"))
        browse.clicked.connect(self._browse)
        row.addWidget(self.path_edit, 1)
        row.addWidget(browse)
        layout.addLayout(row)

        self.tip = QLabel()
        self.tip.setWordWrap(True)
        layout.addWidget(self.tip)

        buttons = QHBoxLayout()
        self.change_btn = QPushButton(t("btn_change_dir"))
        self.change_btn.setEnabled(False)
        self.change_btn.setToolTip(t("tip_change_dir"))
        self.change_btn.clicked.connect(self._on_change)
        cancel = QPushButton(t("cancel"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(t("ok"))
        ok.setDefault(True)
        ok.clicked.connect(self._on_open)
        buttons.addWidget(self.change_btn)
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        layout.addLayout(buttons)
        self._update_state()

    def _target(self) -> Path | None:
        text = self.path_edit.text().strip()
        if not text:
            return None
        # Windows 路径非法字符（保留盘符的冒号）
        if "\x00" in text or any(c in text[2:] for c in '<>:"|?*'):
            return None
        raw = Path(text).expanduser()
        if not raw.is_absolute():
            return None
        try:
            return raw.resolve()
        except (OSError, ValueError):
            return None

    def _update_state(self) -> None:
        text = self.path_edit.text().strip()
        target = self._target()
        if text and target is None:
            self.change_btn.setEnabled(False)
            self.tip.setText(t("dir_invalid_abs", example=str(Path.home() / "GitHubData")))
            self.tip.setStyleSheet("color: #e08282;")
            return
        changed = target is not None and target != self.current_dir
        if changed and target.exists() and not target.is_dir():
            self.change_btn.setEnabled(False)
            self.tip.setText(t("dir_is_file"))
            self.tip.setStyleSheet("color: #e08282;")
            return
        self.change_btn.setEnabled(changed)
        if changed and not target.is_dir():
            self.tip.setText(t("dir_will_create", target=target))
            self.tip.setStyleSheet("color: #e0a458;")
        elif changed:
            self.tip.setText(t("dir_changed"))
            self.tip.setStyleSheet("")
        else:
            self.tip.setText(t("dir_same"))
            self.tip.setStyleSheet("")

    def _browse(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, t("dir_picker_title"), str(self._target() or self.current_dir)
        )
        if chosen:
            self.path_edit.setText(chosen)

    def _on_open(self) -> None:
        self.action = "open"
        self.chosen_dir = self._target()
        self.accept()

    def _on_change(self) -> None:
        self.action = "change"
        self.chosen_dir = self._target()
        self.accept()


class LogDialog(QDialog):
    def __init__(self, logs: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("log_title"))
        self.setMinimumSize(620, 380)
        layout = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setPlainText("\n".join(logs) if logs else t("log_empty"))
        layout.addWidget(browser)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        _set_button_texts(buttons)
        layout.addWidget(buttons)


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("dlg_about_title"))
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        label = QLabel(t("about_text"))
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setOpenExternalLinks(True)
        label.setWordWrap(True)
        layout.addWidget(label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        _set_button_texts(buttons)
        layout.addWidget(buttons)


class MainWindow(QMainWindow):
    def __init__(self, store: Store) -> None:
        super().__init__()
        self.store = store
        self.current_group: str = self._saved_group()  # ALL_KEY / UNGROUPED_KEY / 分组名
        self.search_text = ""
        self._busy = False
        self._pending_jobs: list[dict[str, Any]] = []
        self._logs: list[str] = []
        self._rate_text = t("api_unknown")
        self._rate: tuple[int, int] | None = None
        self.store.on_error = self._on_store_error

        self.fetch_manager = FetchManager(self)
        self.fetch_manager.fetched.connect(self._on_fetched)
        self.fetch_manager.failed.connect(self._on_fetch_failed)
        self.fetch_manager.rate_limit.connect(self._on_rate_limit)
        self.fetch_manager.progress.connect(self._on_progress)
        self.fetch_manager.batch_done.connect(self._on_batch_done)

        self.setWindowTitle(t("app_title"))
        self.resize(1180, 720)
        self.setMinimumSize(800, 500)
        self._build_ui()
        self._apply_theme(self.store.settings("theme", "dark"))
        self._populate_groups()
        self.set_sidebar_visible(bool(self.store.settings("sidebar_visible", True)))
        self._populate_table()
        self.status_label.setText(t("status_loaded", n=len(self.store.items)))

        if self.store.settings("startup_refresh", False):
            stale = [i for i in self.store.items if self._is_stale(i.get("last_fetch"))]
            if stale:
                self._start_fetch(stale)

    @staticmethod
    def _is_stale(last_fetch: Any) -> bool:
        if not last_fetch:
            return True
        try:
            t = datetime.fromisoformat(str(last_fetch).replace("Z", "+00:00"))
            return (datetime.now(timezone.utc) - t).total_seconds() > 86400
        except ValueError:
            return True

    def _on_store_error(self, message: str) -> None:
        key = getattr(self.store, "last_error_key", "")
        err = t(key, detail=self.store.last_error_detail) if key else message
        self._logs.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {err}")
        self.status_label.setText(err)

    # ---------- UI 构建 ----------

    def _build_ui(self) -> None:
        self.toolbar = QToolBar(t("main_toolbar"))
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        def action(text: str, tip: str, shortcut: str = "", callback: Any = None) -> QAction:
            act = QAction(text, self)
            act.setToolTip(tip)
            if shortcut:
                act.setShortcut(QKeySequence(shortcut))
            if callback:
                act.triggered.connect(callback)
            self.toolbar.addAction(act)
            return act

        self.act_add = action(t("act_add"), t("tip_add"), "Ctrl+N", self.add_project)
        self.act_del = action(t("act_del"), t("tip_del"), "Del", self.delete_selected)
        self.act_refresh = action(t("act_refresh"), t("tip_refresh"), "F5", self.refresh_selected)
        self.act_refresh_all = action(t("act_refresh_all"), t("tip_refresh_all"), "Ctrl+F5", self.refresh_all)
        self.act_new_group = action(t("act_new_group"), t("tip_new_group"), "Ctrl+Shift+N", self.add_group)
        self.act_sidebar = action(t("act_sidebar"), t("tip_sidebar"), "Ctrl+B")
        self.act_sidebar.setCheckable(True)
        self.act_sidebar.toggled.connect(self.set_sidebar_visible)

        self.toolbar.addSeparator()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(t("search_placeholder"))
        self.search_box.setClearButtonEnabled(True)
        self.search_box.setFixedWidth(300)
        self.search_box.textChanged.connect(self._on_search)
        self.toolbar.addWidget(self.search_box)

        self.act_theme = action(t("act_theme"), t("tip_theme"), callback=self.toggle_theme)
        self.act_lang = action(
            t("act_lang"), t("tip_lang"),
            callback=lambda: self.set_language("en" if i18n.language() == "zh" else "zh"),
        )
        self.menu_btn = QToolButton()
        self.menu_btn.setText(t("more_btn"))
        self.menu_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_btn.setMenu(self._build_more_menu())
        self.toolbar.addWidget(self.menu_btn)

        # Left group tree + right table
        splitter = SidebarSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(14)
        splitter.collapse_requested.connect(lambda: self.set_sidebar_visible(False))
        sidebar = QFrame()
        sidebar.setObjectName("SidePanel")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(0)

        self.side_title = QLabel(t("sidebar_title"))
        self.side_title.setObjectName("SideTitle")
        side_layout.addWidget(self.side_title)

        self.group_tree = QTreeWidget()
        self.group_tree.setHeaderHidden(True)
        self.group_tree.setRootIsDecorated(False)
        self.group_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.group_tree.customContextMenuRequested.connect(self._group_context_menu)
        self.group_tree.currentItemChanged.connect(self._on_group_selected)
        side_layout.addWidget(self.group_tree, 1)

        group_buttons = QHBoxLayout()
        group_buttons.setContentsMargins(8, 8, 8, 8)
        group_buttons.setSpacing(6)
        self.group_buttons: list[tuple[QPushButton, str, str]] = []
        for label_key, tip_key, cb in (
            ("btn_add_group", "tip_add_group", self.add_group),
            ("btn_rename_group", "tip_rename_group", self.rename_group),
            ("btn_delete_group", "tip_delete_group", self.delete_group),
        ):
            btn = QPushButton(t(label_key))
            btn.setToolTip(t(tip_key))
            btn.clicked.connect(cb)
            group_buttons.addWidget(btn)
            self.group_buttons.append((btn, label_key, tip_key))
        side_layout.addLayout(group_buttons)
        self.sidebar = sidebar
        splitter.addWidget(sidebar)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.table = HoverLinkTable(0, len(t_list("columns")))
        self.table.setHorizontalHeaderLabels(t_list("columns"))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.table.horizontalHeader().setSectionsClickable(True)
        for col, width in enumerate((230, 100, 135, 110, 400)):
            self.table.setColumnWidth(col, width)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_context_menu)
        self.table.cellClicked.connect(self._on_cell_clicked)
        self.table.cellChanged.connect(self._on_cell_changed)
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.link_delegate = LinkDelegate(True)
        self.note_delegate = NoteDelegate()
        self.table.setItemDelegateForColumn(0, self.link_delegate)
        self.table.setItemDelegateForColumn(4, self.note_delegate)
        right_layout.addWidget(self.table)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes((220, 960))

        central = QWidget()
        central_layout = QHBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)
        self.expand_rail = QToolButton()
        self.expand_rail.setObjectName("ExpandRail")
        self.expand_rail.setText("▸")
        self.expand_rail.setToolTip(t("expand_sidebar_tip"))
        self.expand_rail.setFixedWidth(26)
        self.expand_rail.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.expand_rail.clicked.connect(lambda: self.set_sidebar_visible(True))
        central_layout.addWidget(self.expand_rail)
        central_layout.addWidget(splitter)
        self.setCentralWidget(central)

        self.status_label = QLabel()
        self.rate_label = QLabel(self._rate_text)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(220)
        self.progress_bar.setVisible(False)
        self.statusBar().addWidget(self.status_label, 1)
        self.statusBar().addPermanentWidget(self.progress_bar)
        self.statusBar().addPermanentWidget(self.rate_label)

        i18n.on_language_changed(self._retranslate)

    def _build_more_menu(self) -> QMenu:
        menu = QMenu(self)
        self.menu_language = menu.addMenu(t("menu_language"))
        self.act_lang_zh = QAction(t("menu_zh"), self)
        self.act_lang_zh.setCheckable(True)
        self.act_lang_zh.setChecked(i18n.language() == "zh")
        self.act_lang_zh.triggered.connect(lambda: self.set_language("zh"))
        self.act_lang_en = QAction(t("menu_en"), self)
        self.act_lang_en.setCheckable(True)
        self.act_lang_en.setChecked(i18n.language() == "en")
        self.act_lang_en.triggered.connect(lambda: self.set_language("en"))
        self.menu_language.addAction(self.act_lang_zh)
        self.menu_language.addAction(self.act_lang_en)
        menu.addSeparator()
        self.act_startup_refresh = QAction(t("act_startup_refresh"), self)
        self.act_startup_refresh.setCheckable(True)
        self.act_startup_refresh.setChecked(bool(self.store.settings("startup_refresh", False)))
        self.act_startup_refresh.toggled.connect(
            lambda checked: self.store.set_setting("startup_refresh", checked)
        )
        menu.addAction(self.act_startup_refresh)
        menu.addSeparator()
        self.act_export_csv = QAction(t("menu_export_csv"), self)
        self.act_export_csv.triggered.connect(self.export_csv)
        self.act_open_data_dir = QAction(t("menu_open_data_dir"), self)
        self.act_open_data_dir.triggered.connect(self.open_data_directory)
        self.act_logs = QAction(t("menu_logs"), self)
        self.act_logs.triggered.connect(self.show_logs)
        menu.addAction(self.act_export_csv)
        menu.addAction(self.act_open_data_dir)
        menu.addAction(self.act_logs)
        menu.addSeparator()
        self.act_about = QAction(t("menu_about"), self)
        self.act_about.triggered.connect(self.show_about)
        menu.addAction(self.act_about)
        return menu

    def set_language(self, lang: str) -> None:
        """Switch the interface language and remember the choice."""
        i18n.set_language(lang)
        self.store.set_setting("language", lang)

    def _retranslate(self, _lang: str = "") -> None:
        self.setWindowTitle(t("app_title"))
        for act, text_key, tip_key in (
            (self.act_add, "act_add", "tip_add"),
            (self.act_del, "act_del", "tip_del"),
            (self.act_refresh, "act_refresh", "tip_refresh"),
            (self.act_refresh_all, "act_refresh_all", "tip_refresh_all"),
            (self.act_new_group, "act_new_group", "tip_new_group"),
            (self.act_sidebar, "act_sidebar", "tip_sidebar"),
            (self.act_theme, "act_theme", "tip_theme"),
            (self.act_lang, "act_lang", "tip_lang"),
        ):
            act.setText(t(text_key))
            act.setToolTip(t(tip_key))
        self.menu_btn.setText(t("more_btn"))
        self.search_box.setPlaceholderText(t("search_placeholder"))
        self.side_title.setText(t("sidebar_title"))
        for btn, text_key, tip_key in self.group_buttons:
            btn.setText(t(text_key))
            btn.setToolTip(t(tip_key))
        self.expand_rail.setToolTip(t("expand_sidebar_tip"))
        self.table.setHorizontalHeaderLabels(t_list("columns"))
        self.menu_language.setTitle(t("menu_language"))
        self.act_lang_zh.setText(t("menu_zh"))
        self.act_lang_en.setText(t("menu_en"))
        self.act_lang_zh.setChecked(i18n.language() == "zh")
        self.act_lang_en.setChecked(i18n.language() == "en")
        self.act_startup_refresh.setText(t("act_startup_refresh"))
        self.act_export_csv.setText(t("menu_export_csv"))
        self.act_open_data_dir.setText(t("menu_open_data_dir"))
        self.act_logs.setText(t("menu_logs"))
        self.act_about.setText(t("menu_about"))
        if self._rate is not None:
            self._rate_text = t("api_remaining", remaining=self._rate[0], limit=self._rate[1])
            self.rate_label.setText(self._rate_text)
        self._populate_groups()
        self._populate_table()
        if not self._busy:
            self.status_label.setText(t("status_loaded", n=len(self.store.items)))

    def _apply_theme(self, theme: str) -> None:
        dark = theme != "light"
        QApplication.instance().setStyleSheet(DARK_QSS if dark else LIGHT_QSS)
        self.link_delegate.dark = dark
        self.store.set_setting("theme", "dark" if dark else "light")
        self._populate_table()

    def set_sidebar_visible(self, visible: bool) -> None:
        """开关左侧分组栏，收起时显示窄条方便再次展开，状态写入设置。"""
        self.sidebar.setVisible(visible)
        self.expand_rail.setVisible(not visible)
        if self.act_sidebar.isChecked() != visible:
            self.act_sidebar.blockSignals(True)
            self.act_sidebar.setChecked(visible)
            self.act_sidebar.blockSignals(False)
        self.store.set_setting("sidebar_visible", visible)

    def _saved_group(self) -> str:
        saved = self.store.settings("current_group", ALL_KEY)
        if saved in (ALL_KEY, UNGROUPED_KEY) or saved in self.store.groups:
            return saved
        return ALL_KEY

    def _set_current_group(self, key: str) -> None:
        self.current_group = key
        self.store.set_setting("current_group", key)

    def toggle_theme(self) -> None:
        self._apply_theme("light" if self.store.settings("theme", "dark") == "dark" else "dark")

    # ---------- 分组 ----------

    def _populate_groups(self) -> None:
        current = self.current_group
        self.group_tree.blockSignals(True)
        self.group_tree.clear()
        counts = self._counts()
        for key, name in [(ALL_KEY, t("all_projects")), (UNGROUPED_KEY, t("ungrouped"))] + [
            (g, g) for g in self.store.groups
        ]:
            count = counts.get(key, 0)
            label = (
                t("group_all_count", n=count) if key == ALL_KEY else
                t("group_ungrouped_count", n=count) if key == UNGROUPED_KEY else
                t("group_count", name=name, n=count)
            )
            item = QTreeWidgetItem([label])
            item.setData(0, Qt.ItemDataRole.UserRole, key)
            self.group_tree.addTopLevelItem(item)
            if key == current:
                self.group_tree.setCurrentItem(item)
        if self.group_tree.currentItem() is None:
            self.group_tree.setCurrentItem(self.group_tree.topLevelItem(0))
            self._set_current_group(ALL_KEY)
        self.group_tree.blockSignals(False)

    def _counts(self) -> dict[str, int]:
        counts: dict[str, int] = {ALL_KEY: len(self.store.items), UNGROUPED_KEY: 0}
        for g in self.store.groups:
            counts[g] = 0
        for item in self.store.items:
            key = item.get("group") or UNGROUPED_KEY
            counts[key] = counts.get(key, 0) + 1
        return counts

    def _on_group_selected(self, current: QTreeWidgetItem | None, _prev: Any) -> None:
        if current is None:
            return
        key = current.data(0, Qt.ItemDataRole.UserRole)
        if key is None:
            return
        self._set_current_group(key)
        self._populate_table()

    def _selected_group_key(self) -> str | None:
        item = self.group_tree.currentItem()
        if item is None:
            return None
        return item.data(0, Qt.ItemDataRole.UserRole)

    def add_group(self) -> None:
        name, ok = QInputDialog.getText(self, t("dlg_new_group"), t("prompt_group_name"))
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        if not self.store.add_group(name):
            _warning(self, t("dlg_cannot_add_group"), t("err_group_invalid"))
            return
        self._set_current_group(name)
        self._populate_groups()
        self._populate_table()
        self.status_label.setText(t("status_group_added", name=name))

    def rename_group(self) -> None:
        key = self._selected_group_key()
        if key in (None, ALL_KEY, UNGROUPED_KEY):
            _info(self, t("dlg_rename_group"), t("info_select_custom_group"))
            return
        name, ok = QInputDialog.getText(self, t("dlg_rename_group"), t("prompt_new_name"), text=str(key))
        if not ok:
            return
        name = name.strip()
        if not self.store.rename_group(str(key), name):
            _warning(self, t("dlg_cannot_rename"), t("err_rename_invalid"))
            return
        self._set_current_group(name)
        self._populate_groups()
        self._populate_table()

    def delete_group(self) -> None:
        key = self._selected_group_key()
        if key in (None, ALL_KEY, UNGROUPED_KEY):
            _info(self, t("dlg_delete_group"), t("info_select_custom_group"))
            return
        count = self._counts().get(key, 0)
        msg = t("confirm_delete_group", name=key)
        if count:
            msg += "\n" + t("confirm_delete_group_moves", n=count)
        if not _question(self, t("dlg_delete_group"), msg):
            return
        self.store.remove_group(str(key))
        self._set_current_group(ALL_KEY)
        self._populate_groups()
        self._populate_table()

    def _group_context_menu(self, pos: Any) -> None:
        item = self.group_tree.itemAt(pos)
        menu = QMenu(self)
        menu.addAction(t("dlg_new_group") + "…", self.add_group)
        key = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if key not in (None, ALL_KEY, UNGROUPED_KEY):
            menu.addSeparator()
            menu.addAction(t("dlg_rename_group") + "…", self.rename_group)
            menu.addAction(t("dlg_delete_group") + "…", self.delete_group)
        menu.exec(self.group_tree.viewport().mapToGlobal(pos))

    # ---------- 表格 ----------

    def _visible_items(self) -> list[dict[str, Any]]:
        q = self.search_text.strip().lower()
        result = []
        for item in self.store.items:
            if self.current_group != ALL_KEY and (item.get("group") or UNGROUPED_KEY) != self.current_group:
                continue
            if q and not (
                q in item["full_name"].lower()
                or q in (item.get("note") or "").lower()
                or q in (item.get("version") or "").lower()
            ):
                continue
            result.append(item)
        return result

    def _row_items(self, item: dict[str, Any]) -> list[SortableItem]:
        full_name = item["full_name"]
        link = SortableItem(full_name, full_name.lower())
        link.setData(Qt.ItemDataRole.UserRole, f"https://github.com/{full_name}")
        link.setToolTip(t("link_tooltip", url=f"https://github.com/{full_name}"))

        stars = item.get("stars")
        pending = item.get("fetch_error") == "__PENDING__"
        star_text = t("fetching") if pending else (
            f"{stars:,}" if isinstance(stars, int) else ("—" if stars is None else str(stars))
        )
        star_item = SortableItem(star_text, stars if isinstance(stars, int) else -1)

        version = item.get("version") or (t("fetching") if pending else "—")
        v_item = SortableItem(version, version)
        if item.get("fetch_error") and not pending:
            v_item.setToolTip(t("fetch_error_tooltip", error=item["fetch_error"]))
            v_item.setForeground(QColor("#e08282") if self.link_delegate.dark else QColor("#c0392b"))

        updated = item.get("updated_at") or ""
        updated_item = SortableItem(updated or "—", updated)

        note = item.get("note") or ""
        note_item = SortableItem(note, note)
        note_item.setFlags(
            note_item.flags() | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsSelectable
        )
        note_item.setToolTip(note or t("note_cell_tooltip"))
        return [link, star_item, v_item, updated_item, note_item]

    def _populate_table(self) -> None:
        selected = self._selected_full_names()
        scroll = self.table.verticalScrollBar().value()
        self.table.blockSignals(True)
        self.table.setSortingEnabled(False)
        self.table.clearContents()
        rows = self._visible_items()
        self.table.setRowCount(len(rows))
        for r, item in enumerate(rows):
            for c, cell in enumerate(self._row_items(item)):
                self.table.setItem(r, c, cell)
        self.table.setSortingEnabled(True)
        self.table.blockSignals(False)
        self.table.verticalScrollBar().setValue(scroll)
        self._restore_selection(selected)
        self._update_selection_status()

    def _refresh_row(self, full_name: str) -> None:
        """单条抓取结果只更新对应行，避免大列表批量刷新时反复重建整表。"""
        key = full_name.lower()
        row = -1
        for r in range(self.table.rowCount()):
            cell = self.table.item(r, 0)
            if cell is not None and cell.text().lower() == key:
                row = r
                break
        item = self.store.find_item(full_name)
        if row < 0 or item is None:
            self._populate_table()
            return
        editing_note = (
            self.table.state() == QAbstractItemView.State.EditingState
            and self.table.currentIndex().row() == row
        )
        self.table.blockSignals(True)
        for c, cell in enumerate(self._row_items(item)):
            # 用户正在编辑这一行的简介时，不要打断编辑器
            if editing_note and c == 4:
                continue
            self.table.setItem(row, c, cell)
        self.table.blockSignals(False)

    def _selected_full_names(self) -> set[str]:
        result = set()
        for row in range(self.table.rowCount()):
            cell = self.table.item(row, 0)
            if cell is not None and self.table.item(row, 0).isSelected():
                result.add(cell.text())
        return result

    def _restore_selection(self, names: set[str]) -> None:
        if not names:
            return
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            cell = self.table.item(row, 0)
            if cell is not None and cell.text() in names:
                self.table.selectRow(row)
        self.table.blockSignals(False)

    def _on_search(self, text: str) -> None:
        self.search_text = text
        self._populate_table()

    def _on_cell_clicked(self, row: int, col: int) -> None:
        if col != 0:
            return
        cell = self.table.item(row, 0)
        if cell is None:
            return
        url = cell.data(Qt.ItemDataRole.UserRole)
        if url and not QDesktopServices.openUrl(QUrl(url)):
            _warning(self, t("err_open_browser"), t("err_open_link", url=url))

    def _on_cell_changed(self, row: int, col: int) -> None:
        if col != 4:
            return
        cell = self.table.item(row, 4)
        link = self.table.item(row, 0)
        if cell is None or link is None:
            return
        item = self.store.find_item(link.text())
        if item is None:
            return
        note = cell.text().strip()[:MAX_NOTE_LEN]
        if note != item.get("note"):
            item["note"] = note
            self.store.save()
        cell.setText(note)
        cell.setToolTip(note or t("note_cell_tooltip"))
        self.table.blockSignals(True)
        self.table.setItem(row, 4, cell)
        self.table.blockSignals(False)
        self.status_label.setText(t("status_note_saved", name=item["full_name"], n=len(note)))

    def _table_context_menu(self, pos: Any) -> None:
        rows = {idx.row() for idx in self.table.selectedIndexes()}
        menu = QMenu(self)
        if rows:
            first = self.table.item(next(iter(rows)), 0)
            full_name = first.text() if first else ""
            menu.addAction(t("ctx_open_repo"), lambda: self._open_repo(full_name))
            menu.addAction(t("ctx_refresh_item"), lambda: self._refresh_names({full_name}))
            menu.addAction(t("ctx_edit_note"), lambda: self._edit_note(full_name))
            move_menu = menu.addMenu(t("ctx_move_to_group"))
            move_menu.addAction(t("ungrouped"), lambda: self._move_items(rows, ""))
            for g in self.store.groups:
                move_menu.addAction(g, lambda g=g: self._move_items(rows, g))
            menu.addSeparator()
            menu.addAction(t("ctx_delete_selected", n=len(rows)), self.delete_selected)
        menu.addAction(t("ctx_add_project"), self.add_project)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _open_repo(self, full_name: str) -> None:
        url = f"https://github.com/{full_name}"
        if not QDesktopServices.openUrl(QUrl(url)):
            _warning(self, t("err_open_browser"), t("err_open_link", url=url))

    def _move_items(self, rows: set[int], group: str) -> None:
        for row in rows:
            cell = self.table.item(row, 0)
            if cell is None:
                continue
            item = self.store.find_item(cell.text())
            if item:
                item["group"] = group
        self.store.save()
        self._populate_groups()
        self._populate_table()

    def _edit_note(self, full_name: str) -> None:
        item = self.store.find_item(full_name)
        if item is None:
            return
        dlg = NoteEditDialog(full_name, item.get("note") or "", self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            item["note"] = dlg.text()
            self.store.save()
            self._populate_table()
            self.status_label.setText(t("status_note_saved", name=full_name, n=len(item["note"])))

    def _update_selection_status(self) -> None:
        rows = {idx.row() for idx in self.table.selectedIndexes()}
        if not rows:
            return
        row = next(iter(rows))
        cell = self.table.item(row, 0)
        note_cell = self.table.item(row, 4)
        if cell and note_cell:
            note = note_cell.text()
            suffix = t("status_selection_suffix", n=len(note)) if note else ""
            self.status_label.setText(t("status_selection", n=len(rows), name=cell.text(), suffix=suffix))

    # ---------- 项目增删改 ----------

    def add_project(self) -> None:
        dlg = AddProjectDialog(self.store.groups, self.current_group, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        full_name, group = dlg.values()
        if not full_name:
            _warning(self, t("dlg_invalid_address"), t("err_invalid_address"))
            return
        target_group = group or ""
        group_label = target_group or t("ungrouped")
        existing = self.store.find_item(full_name)
        if existing is not None:
            if not _question(
                self,
                t("dlg_exists"),
                t("confirm_update_existing", name=full_name, group=group_label),
            ):
                return
            item = existing
            item["group"] = target_group
            self.store.save()
        else:
            item = self.store.add_item(full_name, group=target_group)
            if item is None:
                return
        item["fetch_error"] = "__PENDING__"
        # 若当前正在查看某个具体分组，且项目被放到了别的分组，则切到该项目所在分组以便立刻看到
        if self.current_group not in (ALL_KEY, UNGROUPED_KEY) and target_group != self.current_group:
            self._set_current_group(target_group)
        elif self.current_group == UNGROUPED_KEY and target_group != "":
            self._set_current_group(target_group)
        self._populate_groups()
        self._populate_table()
        self._start_fetch([item], force_version=True)

    def delete_selected(self) -> None:
        # 正在搜索框或行内编辑简介时按 Delete 应编辑文字，而不是删除项目
        if isinstance(QApplication.focusWidget(), (QLineEdit, QPlainTextEdit)):
            return
        names = self._selected_full_names()
        if not names:
            return
        if not _question(
            self, t("dlg_delete_project"), t("confirm_delete_projects", n=len(names))
        ):
            return
        self.store.remove_items(names)
        self._populate_groups()
        self._populate_table()
        self.status_label.setText(t("status_deleted", n=len(names)))

    # ---------- 抓取 ----------

    def _job_for(self, item: dict[str, Any], force_version: bool = False) -> dict[str, Any]:
        return {
            "full_name": item["full_name"],
            "etags": item.get("etags") or {},
            "pushed_at": item.get("pushed_at") or "",
            "version": item.get("version") or "",
            "version_checked_at": item.get("version_checked_at") or "",
            "force_version": force_version,
        }

    def _start_fetch(self, items: list[dict[str, Any]], force_version: bool = False) -> None:
        if not items:
            return
        jobs = [self._job_for(i, force_version) for i in items]
        if self._busy:
            # 抓取途中又添加/刷新时排队，避免条目永远停在「抓取中…」
            self._pending_jobs.extend(jobs)
            self.status_label.setText(t("status_queued", n=len(jobs)))
            return
        self._submit_jobs(jobs)

    def _submit_jobs(self, jobs: list[dict[str, Any]]) -> None:
        self._busy = True
        self.act_refresh.setEnabled(False)
        self.act_refresh_all.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(jobs))
        self.progress_bar.setValue(0)
        self.status_label.setText(t("status_fetching_count", n=len(jobs)))
        self.fetch_manager.submit(jobs)

    def selected_items(self) -> list[dict[str, Any]]:
        names = self._selected_full_names()
        return [i for i in self.store.items if i["full_name"] in names]

    def refresh_selected(self) -> None:
        items = self.selected_items()
        if items:
            self._start_fetch(items, force_version=True)

    def _refresh_names(self, names: set[str]) -> None:
        items = [i for i in self.store.items if i["full_name"] in names]
        if items:
            self._start_fetch(items, force_version=True)

    def refresh_all(self) -> None:
        items = self.store.items
        if not items:
            return
        if len(items) > 25:
            if not _question(self, t("dlg_refresh_all"), t("confirm_refresh_all", n=len(items))):
                return
        self._start_fetch(items)

    def _on_fetched(self, patch: dict[str, Any]) -> None:
        item = self.store.find_item(patch["full_name"])
        if item is None:
            return
        for key in ("stars", "version", "updated_at", "pushed_at", "etags", "version_checked_at", "last_fetch", "fetch_error"):
            if key in patch:
                item[key] = patch[key]
        # 首次抓取时用 GitHub 简介填充空的简介栏，之后不再覆盖用户编辑
        if patch.get("description") and not (item.get("note") or "").strip():
            item["note"] = patch["description"][:MAX_NOTE_LEN]
        self.store.save()
        self._refresh_row(item["full_name"])

    def _on_fetch_failed(self, full_name: str, message: str) -> None:
        item = self.store.find_item(full_name) if full_name else None
        if item:
            item["fetch_error"] = message
            self.store.save()
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        label = full_name or t("system_label")
        self._logs.append(f"[{stamp}] {label}: {message}")
        self._logs = self._logs[-500:]
        if full_name:
            self._refresh_row(full_name)
            self.status_label.setText(t("status_fetch_failed", name=full_name, message=message))
        else:
            self.status_label.setText(message)

    def _on_rate_limit(self, remaining: int, limit: int, _reset: int) -> None:
        self._rate = (remaining, limit)
        self._rate_text = t("api_remaining", remaining=remaining, limit=limit)
        self.rate_label.setText(self._rate_text)

    def _on_progress(self, done: int, total: int, full_name: str) -> None:
        self.progress_bar.setValue(done)
        self.status_label.setText(t("status_progress", done=done, total=total, name=full_name))

    def _on_batch_done(self) -> None:
        if self._pending_jobs:
            queued = self._pending_jobs
            self._pending_jobs = []
            self._submit_jobs(queued)
            return
        self._busy = False
        self.act_refresh.setEnabled(True)
        self.act_refresh_all.setEnabled(True)
        self.progress_bar.setVisible(False)
        header = self.table.horizontalHeader()
        if header.sortIndicatorSection() >= 0:
            self.table.sortItems(header.sortIndicatorSection(), header.sortIndicatorOrder())
        self.status_label.setText(t("status_fetch_done", n=len(self.store.items)))

    # ---------- 其他 ----------

    def export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, t("dlg_export_csv"), "github_projects.csv", t("csv_filter")
        )
        if not path:
            return
        try:
            self.store.export_csv(
                Path(path), headers=t_list("csv_headers"), ungrouped_label=t("ungrouped")
            )
            self.status_label.setText(t("status_exported", path=path))
        except OSError as exc:
            _warning(self, t("dlg_export_failed"), str(exc))

    def open_data_directory(self) -> None:
        if self._busy:
            _info(self, t("dlg_busy"), t("err_busy_change_dir"))
            return
        dlg = DataDirDialog(self.store.path.parent, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        target = dlg.chosen_dir
        if target is None:
            _warning(self, t("dlg_invalid_dir"), t("err_invalid_dir"))
            return
        if dlg.action == "open":
            if not target.is_dir():
                _warning(self, t("dlg_dir_not_exists"), t("err_dir_not_exists", target=target))
                return
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
            return

        if target.exists() and not target.is_dir():
            _warning(self, t("dlg_path_invalid"), t("err_path_is_file", target=target))
            return
        if not target.exists():
            if not _question(self, t("dlg_create_dir"), t("confirm_create_dir", target=target)):
                return

        try:
            target.mkdir(parents=True, exist_ok=True)
            dest = target / "data.json"
            self.store.save()
            if dest.exists():
                overwrite = _question(
                    self, t("dlg_target_has_data"), t("confirm_overwrite_data", dest=dest)
                )
                if overwrite:
                    shutil.copy2(self.store.path, dest)
            else:
                shutil.copy2(self.store.path, dest)
            storage.set_data_dir(target)
            self.store = storage.Store(dest)
            self.store.on_error = self._on_store_error
            self._apply_theme(self.store.settings("theme", "dark"))
            self.act_startup_refresh.setChecked(bool(self.store.settings("startup_refresh", False)))
            self.current_group = self._saved_group()
            self._populate_groups()
            self.set_sidebar_visible(bool(self.store.settings("sidebar_visible", True)))
            self._populate_table()
            self.status_label.setText(t("status_data_dir_changed", path=target))
        except OSError as exc:
            _warning(self, t("dlg_change_dir_failed"), str(exc))

    def show_logs(self) -> None:
        LogDialog(self._logs, self).exec()

    def show_about(self) -> None:
        AboutDialog(self).exec()

    def closeEvent(self, event: Any) -> None:
        self.fetch_manager.shutdown()
        super().closeEvent(event)
