"""GitHub 项目索引 · 程序入口。"""

from __future__ import annotations

import getpass
import re
import sys
import traceback
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QMessageBox

import i18n
from i18n import t
from storage import Store
from ui import MainWindow

_server: QLocalServer | None = None
_server_name = ""
_active_window: MainWindow | None = None


def _excepthook(exc_type, exc, tb) -> None:
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    sys.stderr.write(text)
    try:
        box = QMessageBox()
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle(t("app_error"))
        box.setText(f"{exc_type.__name__}: {exc}")
        box.setDetailedText(text)
        box.exec()
    except Exception:
        pass


def _acquire_single_instance() -> bool:
    """只保留一个实例；重复双击 exe 时激活已有窗口，避免两个进程同时写同一份 data.json。"""
    global _server, _server_name
    user = re.sub(r"[^A-Za-z0-9_]", "_", getpass.getuser())
    _server_name = f"GitHubIndexer_{user}"

    probe = QLocalSocket()
    probe.connectToServer(_server_name)
    if probe.waitForConnected(300):
        probe.writeData(b"activate")
        probe.flush()
        probe.waitForBytesWritten(300)
        probe.disconnectFromServer()
        return False

    QLocalServer.removeServer(_server_name)
    server = QLocalServer()

    def on_connection() -> None:
        conn = server.nextPendingConnection()
        if conn is None:
            return

        def handle() -> None:
            conn.readAll()
            if _active_window is not None:
                _active_window.showNormal()
                _active_window.raise_()
                _active_window.activateWindow()

        conn.readyRead.connect(handle)
        conn.disconnected.connect(conn.deleteLater)

    server.newConnection.connect(on_connection)
    if not server.listen(_server_name):
        return True  # 监听失败时仍允许运行，不影响主功能
    _server = server
    return True


def main() -> None:
    global _active_window
    sys.excepthook = _excepthook
    app = QApplication(sys.argv)
    app.setApplicationName("GitHubIndexer")
    app.setOrganizationName("GitHubIndexer")
    icon = Path(__file__).with_name("icon.ico")
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))

    if not _acquire_single_instance():
        return

    store = Store()
    i18n.set_language(store.settings("language", "") or i18n.system_language(), notify=False)
    window = MainWindow(store)
    _active_window = window
    window.show()
    code = app.exec()
    if _server is not None:
        _server.close()
        QLocalServer.removeServer(_server_name)
    sys.exit(code)


if __name__ == "__main__":
    main()
