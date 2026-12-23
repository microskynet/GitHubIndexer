"""主界面：左侧分组树（v2rayN 风格）+ 右侧可编辑项目表格。"""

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

import storage
from github_api import FetchManager, extract_repo_input, parse_repo_input
from storage import Store, now_iso

COLUMNS = ["作者/项目名称", "Star", "当前版本", "更新日期", "简介"]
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
        editor.setPlaceholderText(f"输入简介（建议 {SOFT_NOTE_LEN} 字以内，最多 {MAX_NOTE_LEN} 字）")
        return editor


class SidebarSplitter(QSplitter):
    """分割竖线上带一个收拢按钮，与左侧窄条的展开按钮配对。"""

    collapse_requested = pyqtSignal()

    def createHandle(self) -> QSplitterHandle:
        handle = super().createHandle()
        btn = QToolButton(handle)
        btn.setObjectName("SideCollapseBtn")
        btn.setText("◂")
        btn.setToolTip("收起分组栏 (Ctrl+B)")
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
        self.setWindowTitle("添加 GitHub 项目")
        self.setMinimumWidth(480)
        form = QFormLayout(self)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(10)

        self.edit = QLineEdit()
        self.edit.setPlaceholderText("owner/repo 或 https://github.com/owner/repo")
        address_row = QHBoxLayout()
        address_row.setSpacing(6)
        address_row.addWidget(self.edit, 1)
        paste_btn = QPushButton("读取剪贴板")
        paste_btn.setToolTip("重新从剪贴板识别仓库地址")
        paste_btn.clicked.connect(self._from_clipboard)
        address_row.addWidget(paste_btn)
        form.addRow("仓库地址", address_row)

        self.hint = QLabel()
        self.hint.setWordWrap(True)
        form.addRow("", self.hint)

        self.combo = QComboBox()
        self.combo.addItem("未分组", "")
        for g in groups:
            self.combo.addItem(g, g)
        target = "" if current_group in ("", "__ALL__", None) else current_group
        idx = self.combo.findData(target)
        self.combo.setCurrentIndex(idx if idx >= 0 else 0)
        form.addRow("所属分组", self.combo)

        tip = QLabel("添加后会立即从 GitHub 实时抓取 Star、当前版本与更新日期。")
        tip.setWordWrap(True)
        form.addRow("", tip)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self._from_clipboard()
        self.edit.setFocus()

    def _from_clipboard(self) -> None:
        text = QApplication.clipboard().text().strip()
        repo = extract_repo_input(text) if text else None
        if repo:
            self.edit.setText(repo)
            self.edit.setCursorPosition(len(repo))
            self.hint.setText(f"已从剪贴板自动填充：{repo}")
        elif text:
            self.hint.setText("剪贴板中未识别到 GitHub 仓库地址，可手动输入或粘贴完整链接。")
        else:
            self.hint.setText("剪贴板为空，可输入 owner/repo 或粘贴仓库链接。")

    def values(self) -> tuple[str | None, str]:
        return parse_repo_input(self.edit.text()), self.combo.currentData()


class NoteEditDialog(QDialog):
    def __init__(self, full_name: str, text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"编辑简介 · {full_name}")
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
        layout.addWidget(buttons)
        self.editor.textChanged.connect(self._update_counter)
        self._update_counter()

    def _update_counter(self) -> None:
        n = len(self.editor.toPlainText().replace("\n", " "))
        self.counter.setText(f"{n} / 建议 {SOFT_NOTE_LEN} 字，最多 {MAX_NOTE_LEN} 字")
        self.counter.setStyleSheet("color: #e08282;" if n > MAX_NOTE_LEN else "")

    def _on_accept(self) -> None:
        if len(self.editor.toPlainText().replace("\n", " ")) > MAX_NOTE_LEN:
            QMessageBox.warning(self, "超出长度", f"简介最多 {MAX_NOTE_LEN} 个字符。")
            return
        self.accept()

    def text(self) -> str:
        return self.editor.toPlainText().replace("\n", " ").strip()


class DataDirDialog(QDialog):
    """显示数据存放目录；确定=打开目录，更改目录=迁移并记住新的保存位置。"""

    def __init__(self, current_dir: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("数据存放目录")
        self.setMinimumWidth(540)
        self.current_dir = current_dir.resolve()
        self.action = "open"
        self.chosen_dir: Path | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(QLabel("数据文件 data.json 保存在以下目录："))

        row = QHBoxLayout()
        self.path_edit = QLineEdit(str(self.current_dir))
        self.path_edit.textChanged.connect(self._update_state)
        browse = QPushButton("浏览…")
        browse.setToolTip("选择其他文件夹")
        browse.clicked.connect(self._browse)
        row.addWidget(self.path_edit, 1)
        row.addWidget(browse)
        layout.addLayout(row)

        self.tip = QLabel()
        self.tip.setWordWrap(True)
        layout.addWidget(self.tip)

        buttons = QHBoxLayout()
        self.change_btn = QPushButton("更改目录")
        self.change_btn.setEnabled(False)
        self.change_btn.setToolTip("把数据迁移到上方目录，并在下次启动时使用该位置")
        self.change_btn.clicked.connect(self._on_change)
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("确定")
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
            self.tip.setText("请输入完整的绝对路径（例如 D:\\GitHubData）；相对路径不会被当作数据目录。")
            self.tip.setStyleSheet("color: #e08282;")
            return
        changed = target is not None and target != self.current_dir
        if changed and target.exists() and not target.is_dir():
            self.change_btn.setEnabled(False)
            self.tip.setText("该路径指向一个文件而不是文件夹，请重新选择。")
            self.tip.setStyleSheet("color: #e08282;")
            return
        self.change_btn.setEnabled(changed)
        if changed and not target.is_dir():
            self.tip.setText(f"「{target}」尚不存在：点「更改目录」会先创建该文件夹再迁移 data.json；点「确定」仅打开现有目录。")
            self.tip.setStyleSheet("color: #e0a458;")
        elif changed:
            self.tip.setText("点「更改目录」迁移 data.json 并记住该位置；点「确定」直接打开上方目录。")
            self.tip.setStyleSheet("")
        else:
            self.tip.setText("点「确定」在资源管理器中打开该目录；修改路径或点「浏览…」选择新目录后可启用「更改目录」。")
            self.tip.setStyleSheet("")

    def _browse(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "选择数据存放目录", str(self._target() or self.current_dir)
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
        self.setWindowTitle("抓取日志")
        self.setMinimumSize(620, 380)
        layout = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setPlainText("\n".join(logs) if logs else "暂无日志记录。")
        layout.addWidget(browser)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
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
        self._rate_text = "API 额度：未知"
        self.store.on_error = self._on_store_error

        self.fetch_manager = FetchManager(self)
        self.fetch_manager.fetched.connect(self._on_fetched)
        self.fetch_manager.failed.connect(self._on_fetch_failed)
        self.fetch_manager.rate_limit.connect(self._on_rate_limit)
        self.fetch_manager.progress.connect(self._on_progress)
        self.fetch_manager.batch_done.connect(self._on_batch_done)

        self.setWindowTitle("GitHub 项目索引")
        self.resize(1180, 720)
        self.setMinimumSize(800, 500)
        self._build_ui()
        self._apply_theme(self.store.settings("theme", "dark"))
        self._populate_groups()
        self.set_sidebar_visible(bool(self.store.settings("sidebar_visible", True)))
        self._populate_table()
        self.status_label.setText(f"已加载 {len(self.store.items)} 个项目，双击「简介」可直接编辑")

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
        self._logs.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}")
        self.status_label.setText(message)

    # ---------- UI 构建 ----------

    def _build_ui(self) -> None:
        self.toolbar = QToolBar("主工具栏")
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

        self.act_add = action("＋ 添加项目", "添加 GitHub 仓库 (Ctrl+N)", "Ctrl+N", self.add_project)
        self.act_del = action("－ 删除", "删除选中项目 (Delete)", "Del", self.delete_selected)
        self.act_refresh = action("↻ 刷新选中", "实时刷新选中项目 (F5)", "F5", self.refresh_selected)
        self.act_refresh_all = action("↻ 刷新全部", "实时刷新全部项目 (Ctrl+F5)", "Ctrl+F5", self.refresh_all)
        self.act_new_group = action("▤ 新增分组", "新增分组 (Ctrl+Shift+N)", "Ctrl+Shift+N", self.add_group)
        self.act_sidebar = action("◧ 分组栏", "收起 / 展开左侧分组栏 (Ctrl+B)", "Ctrl+B")
        self.act_sidebar.setCheckable(True)
        self.act_sidebar.toggled.connect(self.set_sidebar_visible)

        self.toolbar.addSeparator()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("搜索 作者/项目名称 或 简介…")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.setFixedWidth(300)
        self.search_box.textChanged.connect(self._on_search)
        self.toolbar.addWidget(self.search_box)

        self.act_theme = action("◐ 主题", "切换深色 / 浅色主题", callback=self.toggle_theme)
        menu_btn = QToolButton()
        menu_btn.setText("☰ 更多")
        menu_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu_btn.setMenu(self._build_more_menu())
        self.toolbar.addWidget(menu_btn)

        # 左侧分组 + 右侧表格
        splitter = SidebarSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(14)
        splitter.collapse_requested.connect(lambda: self.set_sidebar_visible(False))
        sidebar = QFrame()
        sidebar.setObjectName("SidePanel")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(0)

        title = QLabel("分组")
        title.setObjectName("SideTitle")
        side_layout.addWidget(title)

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
        for label, tip, cb in (
            ("新增", "新增分组", self.add_group),
            ("重命名", "重命名当前分组", self.rename_group),
            ("删除", "删除当前分组", self.delete_group),
        ):
            btn = QPushButton(label)
            btn.setToolTip(tip)
            btn.clicked.connect(cb)
            group_buttons.addWidget(btn)
        side_layout.addLayout(group_buttons)
        self.sidebar = sidebar
        splitter.addWidget(sidebar)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.table = HoverLinkTable(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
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
        self.expand_rail.setToolTip("展开分组栏 (Ctrl+B)")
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

    def _build_more_menu(self) -> QMenu:
        menu = QMenu(self)
        self.act_startup_refresh = QAction("启动时刷新过期数据（超过 24 小时）", self)
        self.act_startup_refresh.setCheckable(True)
        self.act_startup_refresh.setChecked(bool(self.store.settings("startup_refresh", False)))
        self.act_startup_refresh.toggled.connect(
            lambda checked: self.store.set_setting("startup_refresh", checked)
        )
        menu.addAction(self.act_startup_refresh)
        menu.addSeparator()
        menu.addAction("导出 CSV…", self.export_csv)
        menu.addAction("打开数据目录…", self.open_data_directory)
        menu.addAction("抓取日志…", self.show_logs)
        menu.addSeparator()
        menu.addAction("关于", self.show_about)
        return menu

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
        for key, name in [(ALL_KEY, "全部项目"), (UNGROUPED_KEY, "未分组")] + [
            (g, g) for g in self.store.groups
        ]:
            item = QTreeWidgetItem([f"{name}  ({counts.get(key, 0)})"])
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
        name, ok = QInputDialog.getText(self, "新增分组", "分组名称：")
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        if not self.store.add_group(name):
            QMessageBox.warning(self, "无法新增", "分组名称为空、重复或与系统分组冲突。")
            return
        self._set_current_group(name)
        self._populate_groups()
        self._populate_table()
        self.status_label.setText(f"已新增分组「{name}」")

    def rename_group(self) -> None:
        key = self._selected_group_key()
        if key in (None, ALL_KEY, UNGROUPED_KEY):
            QMessageBox.information(self, "重命名分组", "请先在左侧选中一个自定义分组。")
            return
        name, ok = QInputDialog.getText(self, "重命名分组", "新名称：", text=str(key))
        if not ok:
            return
        name = name.strip()
        if not self.store.rename_group(str(key), name):
            QMessageBox.warning(self, "无法重命名", "新名称为空、重复或与系统分组冲突。")
            return
        self._set_current_group(name)
        self._populate_groups()
        self._populate_table()

    def delete_group(self) -> None:
        key = self._selected_group_key()
        if key in (None, ALL_KEY, UNGROUPED_KEY):
            QMessageBox.information(self, "删除分组", "请先在左侧选中一个自定义分组。")
            return
        count = self._counts().get(key, 0)
        msg = f"确定删除分组「{key}」吗？"
        if count:
            msg += f"\n其中的 {count} 个项目将移至「未分组」，不会被删除。"
        if QMessageBox.question(self, "删除分组", msg) != QMessageBox.StandardButton.Yes:
            return
        self.store.remove_group(str(key))
        self._set_current_group(ALL_KEY)
        self._populate_groups()
        self._populate_table()

    def _group_context_menu(self, pos: Any) -> None:
        item = self.group_tree.itemAt(pos)
        menu = QMenu(self)
        menu.addAction("新增分组…", self.add_group)
        key = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if key not in (None, ALL_KEY, UNGROUPED_KEY):
            menu.addSeparator()
            menu.addAction("重命名分组…", self.rename_group)
            menu.addAction("删除分组…", self.delete_group)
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
        link.setToolTip(f"点击打开 https://github.com/{full_name}")

        stars = item.get("stars")
        pending = item.get("fetch_error") == "__PENDING__"
        star_text = "抓取中…" if pending else (
            f"{stars:,}" if isinstance(stars, int) else ("—" if stars is None else str(stars))
        )
        star_item = SortableItem(star_text, stars if isinstance(stars, int) else -1)

        version = item.get("version") or ("抓取中…" if pending else "—")
        v_item = SortableItem(version, version)
        if item.get("fetch_error") and not pending:
            v_item.setToolTip(f"上次抓取失败：{item['fetch_error']}")
            v_item.setForeground(QColor("#e08282") if self.link_delegate.dark else QColor("#c0392b"))

        updated = item.get("updated_at") or ""
        updated_item = SortableItem(updated or "—", updated)

        note = item.get("note") or ""
        note_item = SortableItem(note, note)
        note_item.setFlags(
            note_item.flags() | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsSelectable
        )
        note_item.setToolTip(note or "双击编辑简介")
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
            QMessageBox.warning(self, "无法打开浏览器", f"无法打开链接：{url}")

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
        cell.setToolTip(note or "双击编辑简介")
        self.table.blockSignals(True)
        self.table.setItem(row, 4, cell)
        self.table.blockSignals(False)
        self.status_label.setText(f"已保存「{item['full_name']}」的简介（{len(note)} 字）")

    def _table_context_menu(self, pos: Any) -> None:
        rows = {idx.row() for idx in self.table.selectedIndexes()}
        menu = QMenu(self)
        if rows:
            first = self.table.item(next(iter(rows)), 0)
            full_name = first.text() if first else ""
            menu.addAction("打开 GitHub 仓库", lambda: self._open_repo(full_name))
            menu.addAction("刷新此项目", lambda: self._refresh_names({full_name}))
            menu.addAction("编辑简介…", lambda: self._edit_note(full_name))
            move_menu = menu.addMenu("移动到分组")
            move_menu.addAction("未分组", lambda: self._move_items(rows, ""))
            for g in self.store.groups:
                move_menu.addAction(g, lambda g=g: self._move_items(rows, g))
            menu.addSeparator()
            menu.addAction(f"删除选中（{len(rows)} 项）", self.delete_selected)
        menu.addAction("添加项目…", self.add_project)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _open_repo(self, full_name: str) -> None:
        url = f"https://github.com/{full_name}"
        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.warning(self, "无法打开浏览器", f"无法打开链接：{url}")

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
            self.status_label.setText(f"已保存「{full_name}」的简介（{len(item['note'])} 字）")

    def _update_selection_status(self) -> None:
        rows = {idx.row() for idx in self.table.selectedIndexes()}
        if not rows:
            return
        row = next(iter(rows))
        cell = self.table.item(row, 0)
        note_cell = self.table.item(row, 4)
        if cell and note_cell:
            note = note_cell.text()
            suffix = f"｜简介 {len(note)} 字" if note else ""
            self.status_label.setText(f"已选 {len(rows)} 项：{cell.text()}{suffix}")

    # ---------- 项目增删改 ----------

    def add_project(self) -> None:
        dlg = AddProjectDialog(self.store.groups, self.current_group, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        full_name, group = dlg.values()
        if not full_name:
            QMessageBox.warning(self, "地址格式不正确", "请输入 owner/repo 或 GitHub 仓库链接。")
            return
        target_group = group or ""
        group_label = target_group or "未分组"
        existing = self.store.find_item(full_name)
        if existing is not None:
            ok = QMessageBox.question(
                self,
                "项目已存在",
                f"「{full_name}」该项目已存在，是否更新该条目？\n"
                f"更新后会归入「{group_label}」并重新抓取实时数据，已编辑的简介会保留。",
            )
            if ok != QMessageBox.StandardButton.Yes:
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
        if QMessageBox.question(
            self, "删除项目", f"确定从索引中删除选中的 {len(names)} 个项目吗？\n（不会删除 GitHub 上的仓库）"
        ) != QMessageBox.StandardButton.Yes:
            return
        self.store.remove_items(names)
        self._populate_groups()
        self._populate_table()
        self.status_label.setText(f"已删除 {len(names)} 个项目")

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
            self.status_label.setText(f"当前正在抓取，已将 {len(jobs)} 项加入队列")
            return
        self._submit_jobs(jobs)

    def _submit_jobs(self, jobs: list[dict[str, Any]]) -> None:
        self._busy = True
        self.act_refresh.setEnabled(False)
        self.act_refresh_all.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(jobs))
        self.progress_bar.setValue(0)
        self.status_label.setText(f"正在从 GitHub 抓取 {len(jobs)} 个项目…")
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
            ok = QMessageBox.question(
                self,
                "刷新全部",
                f"即将检查 {len(items)} 个仓库。未变化的仓库只发 1 次条件请求；\n"
                "匿名 API 额度为 60 次/小时，额度不足时会自动跳过并提示。\n是否继续？",
            )
            if ok != QMessageBox.StandardButton.Yes:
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
        label = full_name or "系统"
        self._logs.append(f"[{stamp}] {label}: {message}")
        self._logs = self._logs[-500:]
        if full_name:
            self._refresh_row(full_name)
            self.status_label.setText(f"抓取失败 {full_name}：{message}")
        else:
            self.status_label.setText(message)

    def _on_rate_limit(self, remaining: int, limit: int, _reset: int) -> None:
        self._rate_text = f"API 剩余 {remaining}/{limit}"
        self.rate_label.setText(self._rate_text)

    def _on_progress(self, done: int, total: int, full_name: str) -> None:
        self.progress_bar.setValue(done)
        self.status_label.setText(f"正在抓取 ({done}/{total})：{full_name}")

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
        self.status_label.setText(f"刷新完成 · 共 {len(self.store.items)} 个项目")

    # ---------- 其他 ----------

    def export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "导出 CSV", "github_projects.csv", "CSV 文件 (*.csv)"
        )
        if not path:
            return
        try:
            self.store.export_csv(Path(path))
            self.status_label.setText(f"已导出到 {path}")
        except OSError as exc:
            QMessageBox.warning(self, "导出失败", str(exc))

    def open_data_directory(self) -> None:
        if self._busy:
            QMessageBox.information(self, "正在抓取", "请等待当前抓取完成后再更改数据目录。")
            return
        dlg = DataDirDialog(self.store.path.parent, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        target = dlg.chosen_dir
        if target is None:
            QMessageBox.warning(self, "目录无效", "请输入有效的目录路径。")
            return
        if dlg.action == "open":
            if not target.is_dir():
                QMessageBox.warning(self, "目录不存在", f"目录不存在或不是文件夹：{target}\n若要新建目录，请点「更改目录」。")
                return
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
            return

        if target.exists() and not target.is_dir():
            QMessageBox.warning(self, "路径无效", f"「{target}」是文件而不是文件夹。")
            return
        if not target.exists():
            ok = QMessageBox.question(
                self,
                "创建目录",
                f"「{target}」不存在，是否创建该目录并把 data.json 迁移过去？",
            )
            if ok != QMessageBox.StandardButton.Yes:
                return

        try:
            target.mkdir(parents=True, exist_ok=True)
            dest = target / "data.json"
            self.store.save()
            if dest.exists():
                ok = QMessageBox.question(
                    self,
                    "目标目录已有数据文件",
                    f"「{dest}」已存在。是否用当前数据覆盖它？\n"
                    "选择「否」将直接加载目标目录中的现有数据。",
                )
                if ok == QMessageBox.StandardButton.Yes:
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
            self.status_label.setText(f"数据目录已改为：{target}")
        except OSError as exc:
            QMessageBox.warning(self, "更改目录失败", str(exc))

    def show_logs(self) -> None:
        LogDialog(self._logs, self).exec()

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "关于 GitHub 项目索引",
            "GitHub 项目索引 v1.0\n\n"
            "• 左侧分组可随时新增 / 重命名 / 删除\n"
            "• 点击「作者/项目名称」直达 GitHub 仓库\n"
            "• Star、当前版本（Release 优先，回退 Tag）、更新日期（最后推送）实时抓取\n"
            "• 双击「简介」直接编辑，搜索框可检索项目名与简介\n"
            "• 数据默认保存在 OneDrive：文档\\GitHubIndexer\\data.json，可在「更多 → 打开数据目录」中打开或更改位置",
        )

    def closeEvent(self, event: Any) -> None:
        self.fetch_manager.shutdown()
        super().closeEvent(event)
