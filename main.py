"""InfaPutty — tabbed PuTTY session manager."""

import sys
import os
import subprocess
import urllib.parse
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout,
    QTabWidget, QTabBar, QMessageBox, QLabel, QPushButton,
    QVBoxLayout, QSplitter,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPalette, QColor, QAction, QFont, QIcon

from models import Connection, AppConfig, load_data, save_data, delete_password
from dialogs import AboutDialog, ConnectionDialog, ConnectionDefaultsDialog, OpsWebConnectionsDialog, SettingsDialog
from sidebar import Sidebar
from putty_embed import PuttyWidget


DARK_STYLE = """
QMainWindow, QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
}
QTabWidget::pane {
    border: 1px solid #313244;
    background: #1e1e2e;
}
QTabBar::tab {
    background: #313244;
    color: #cdd6f4;
    padding: 6px 16px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background: #45475a;
    color: #cba6f7;
}
QTabBar::tab:hover {
    background: #585b70;
}
QTreeWidget {
    background-color: #181825;
    border: 1px solid #313244;
    color: #cdd6f4;
}
QTreeWidget::item:selected {
    background-color: #313244;
    color: #cba6f7;
}
QTreeWidget::item:hover {
    background-color: #2a2a3e;
}
QLineEdit, QSpinBox, QComboBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 4px 6px;
}
QPushButton {
    background-color: #45475a;
    color: #cdd6f4;
    border: 1px solid #585b70;
    border-radius: 4px;
    padding: 5px 12px;
}
QPushButton:hover {
    background-color: #585b70;
}
QPushButton:pressed {
    background-color: #313244;
}
QGroupBox {
    border: 1px solid #45475a;
    border-radius: 6px;
    margin-top: 8px;
    color: #bac2de;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 8px;
    padding: 0 4px;
}
QMenuBar {
    background-color: #181825;
    color: #cdd6f4;
}
QMenuBar::item:selected {
    background-color: #313244;
}
QMenu {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #45475a;
}
QMenu::item:selected {
    background-color: #313244;
}
QSplitter::handle {
    background-color: #313244;
}
QDialog {
    background-color: #1e1e2e;
    color: #cdd6f4;
}
QLabel {
    color: #cdd6f4;
}
QScrollBar:vertical {
    background: #1e1e2e;
    width: 10px;
}
QScrollBar::handle:vertical {
    background: #45475a;
    border-radius: 5px;
}
"""


class WelcomeWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("InfaPutty")
        font = QFont()
        font.setPointSize(24)
        font.setBold(True)
        title.setFont(font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub = QLabel("Double-click a connection in the sidebar to open a session.")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #6c7086;")
        layout.addWidget(title)
        layout.addSpacing(8)
        layout.addWidget(sub)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._cfg = load_data()
        self._tab_connections: dict[int, tuple[Connection, PuttyWidget]] = {}
        self.setWindowTitle("InfaPutty")
        self.resize(1200, 700)
        self._build_ui()
        self._build_menu()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Sidebar
        self._sidebar = Sidebar(self._cfg)
        self._sidebar.connect_requested.connect(self._open_session)
        self._sidebar.edit_requested.connect(self._edit_connection)
        self._sidebar.delete_requested.connect(self._delete_connection)
        self._sidebar.transfer_requested.connect(self._launch_winscp)
        self._sidebar.new_requested.connect(self._new_connection)
        splitter.addWidget(self._sidebar)

        # Tab area
        self._tabs = QTabWidget()
        self._tabs.setTabsClosable(True)
        self._tabs.tabCloseRequested.connect(self._close_tab)
        self._tabs.currentChanged.connect(self._on_tab_changed)
        self._tabs.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tabs.tabBar().customContextMenuRequested.connect(self._tab_context_menu)
        self._tabs.addTab(WelcomeWidget(), "Home")
        self._tabs.tabBar().setTabButton(0, QTabBar.ButtonPosition.RightSide, None)  # no X on home tab
        splitter.addWidget(self._tabs)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([220, 980])
        root_layout.addWidget(splitter)

    def _build_menu(self):
        mb = self.menuBar()

        file_menu = mb.addMenu("&File")
        new_act = QAction("&New connection…", self)
        new_act.setShortcut("Ctrl+N")
        new_act.triggered.connect(self._new_connection)
        file_menu.addAction(new_act)

        defaults_act = QAction("Connection &defaults…", self)
        defaults_act.triggered.connect(self._open_defaults)
        file_menu.addAction(defaults_act)

        settings_act = QAction("&Settings…", self)
        settings_act.triggered.connect(self._open_settings)
        file_menu.addAction(settings_act)

        file_menu.addSeparator()
        ops_act = QAction("Create &Ops Web Connections…", self)
        ops_act.triggered.connect(self._open_ops_web)
        file_menu.addAction(ops_act)

        file_menu.addSeparator()
        quit_act = QAction("&Quit", self)
        quit_act.setShortcut("Ctrl+Q")
        quit_act.triggered.connect(self.close)
        file_menu.addAction(quit_act)

        session_menu = mb.addMenu("&Session")
        close_tab_act = QAction("Close current tab", self)
        close_tab_act.setShortcut("Ctrl+W")
        close_tab_act.triggered.connect(lambda: self._close_tab(self._tabs.currentIndex()))
        session_menu.addAction(close_tab_act)

        help_menu = mb.addMenu("&Help")
        about_act = QAction("&About InfaPutty…", self)
        about_act.triggered.connect(self._open_about)
        help_menu.addAction(about_act)

    # ------------------------------------------------------------------ #
    #  Connection CRUD
    # ------------------------------------------------------------------ #

    def _new_connection(self):
        dlg = ConnectionDialog(self._cfg, parent=self)
        if dlg.exec():
            conn = dlg.get_connection()
            self._cfg.connections.append(conn)
            save_data(self._cfg)
            self._sidebar.refresh()

    def _edit_connection(self, conn: Connection):
        dlg = ConnectionDialog(self._cfg, conn, parent=self)
        if dlg.exec():
            save_data(self._cfg)
            self._sidebar.refresh()
            # Update tab title if open
            for idx, (c, _w) in self._tab_connections.items():
                if c.id == conn.id:
                    self._tabs.setTabText(idx, conn.name or conn.host)

    def _delete_connection(self, conn: Connection):
        reply = QMessageBox.question(
            self, "Delete connection",
            f"Delete \"{conn.name}\"? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        delete_password(conn.id)
        self._cfg.connections = [c for c in self._cfg.connections if c.id != conn.id]
        save_data(self._cfg)
        self._sidebar.refresh()

    # ------------------------------------------------------------------ #
    #  Session tabs
    # ------------------------------------------------------------------ #

    def _open_session(self, conn: Connection):
        # If already open, switch to it
        for idx, (c, _w) in self._tab_connections.items():
            if c.id == conn.id:
                self._tabs.setCurrentIndex(idx)
                return

        cmd = self._build_putty_cmd(conn)
        if cmd is None:
            return

        widget = PuttyWidget(cmd)
        label = conn.name or conn.host
        idx = self._tabs.addTab(widget, label)
        self._tabs.setCurrentIndex(idx)
        self._tab_connections[idx] = (conn, widget)

    def _build_putty_cmd(self, conn: Connection) -> list[str] | None:
        putty = self._cfg.putty_path
        if not os.path.isfile(putty):
            QMessageBox.critical(
                self, "PuTTY not found",
                f"Could not find putty.exe at:\n{putty}\n\nUpdate the path in File → Settings.",
            )
            return None

        cmd = [putty]

        if conn.putty_session:
            cmd += ["-load", conn.putty_session]
            return cmd

        cmd += ["-ssh"]
        if conn.username:
            cmd += ["-l", conn.username]
        cmd += ["-P", str(conn.port)]

        if conn.auth_type == "key file" and conn.key_file:
            cmd += ["-i", conn.key_file]
        else:
            from models import get_password
            pw = get_password(conn.id)
            if pw:
                cmd += ["-pw", pw]

        if conn.host:
            cmd.append(conn.host)

        return cmd

    def _on_tab_changed(self, idx: int):
        info = self._tab_connections.get(idx)
        if info:
            _conn, widget = info
            widget.focus_putty()

    def _close_tab(self, idx: int):
        if idx == 0:  # don't close home tab
            return
        info = self._tab_connections.pop(idx, None)
        if info:
            _, widget = info
            widget.terminate()

        self._tabs.removeTab(idx)

        # Re-index remaining tabs
        new_map = {}
        for old_idx, val in self._tab_connections.items():
            new_idx = old_idx - 1 if old_idx > idx else old_idx
            new_map[new_idx] = val
        self._tab_connections = new_map

    # ------------------------------------------------------------------ #
    #  Settings
    # ------------------------------------------------------------------ #

    def _open_settings(self):
        dlg = SettingsDialog(self._cfg, parent=self)
        if dlg.exec():
            save_data(self._cfg)

    def _open_defaults(self):
        dlg = ConnectionDefaultsDialog(self._cfg, parent=self)
        if dlg.exec():
            save_data(self._cfg)

    def _open_ops_web(self):
        dlg = OpsWebConnectionsDialog(self._cfg, parent=self)
        if dlg.exec():
            save_data(self._cfg)
            self._sidebar.refresh()
            parts = [f"{dlg.created} connection(s) created, {dlg.updated} updated"]
            if dlg.dbeaver_updated:
                parts.append(f"{dlg.dbeaver_updated} DBeaver connection(s) updated")
            QMessageBox.information(self, "Ops Web Connections", "Done — " + ", ".join(parts) + ".")

    def _open_about(self):
        AboutDialog(parent=self).exec()

    def _tab_context_menu(self, pos):
        from PySide6.QtWidgets import QMenu
        tab_idx = self._tabs.tabBar().tabAt(pos)
        if tab_idx <= 0:  # ignore home tab and empty space
            return
        info = self._tab_connections.get(tab_idx)
        if not info:
            return
        conn, _ = info
        menu = QMenu(self)
        label = conn.name or conn.host
        dup_act = QAction(f'Duplicate "{label}"', self)
        dup_act.triggered.connect(lambda: self._duplicate_tab(conn))
        menu.addAction(dup_act)
        xfer_act = QAction("Transfer files (WinSCP)…", self)
        xfer_act.triggered.connect(lambda: self._launch_winscp(conn))
        menu.addAction(xfer_act)
        menu.addSeparator()
        close_act = QAction("Close tab", self)
        close_act.triggered.connect(lambda: self._close_tab(tab_idx))
        menu.addAction(close_act)
        menu.exec(self._tabs.tabBar().mapToGlobal(pos))

    def _duplicate_tab(self, conn: Connection):
        cmd = self._build_putty_cmd(conn)
        if cmd is None:
            return
        widget = PuttyWidget(cmd)
        label = conn.name or conn.host
        idx = self._tabs.addTab(widget, label)
        self._tabs.setCurrentIndex(idx)
        self._tab_connections[idx] = (conn, widget)

    def _launch_winscp(self, conn: Connection):
        winscp = self._cfg.winscp_path
        if not os.path.isfile(winscp):
            QMessageBox.critical(
                self, "WinSCP not found",
                f"Could not find WinSCP.exe at:\n{winscp}\n\nUpdate the path in File → Settings.",
            )
            return

        # Build scp://user@host:port/ URL
        user = conn.username or ""
        host = conn.host
        port = conn.port

        if user:
            url = f"scp://{user}@{host}:{port}/"
        else:
            url = f"scp://{host}:{port}/"

        cmd = [winscp, url]

        if conn.auth_type == "key file" and conn.key_file:
            cmd += [f"/privatekey={conn.key_file}"]
        else:
            from models import get_password
            pw = get_password(conn.id)
            if pw:
                encoded_pw = urllib.parse.quote(pw, safe="")
                if user:
                    url = f"scp://{user}:{encoded_pw}@{host}:{port}/"
                else:
                    url = f"scp://{encoded_pw}@{host}:{port}/"
                cmd = [winscp, url]

        subprocess.Popen(cmd)

    def _focus_current_tab(self):
        idx = self._tabs.currentIndex()
        info = self._tab_connections.get(idx)
        if info:
            _, widget = info
            widget.focus_putty()

    def changeEvent(self, event):
        super().changeEvent(event)
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self._focus_current_tab()

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self._focus_current_tab()

    def closeEvent(self, event):
        for _idx, (_conn, widget) in self._tab_connections.items():
            widget.terminate()
        save_data(self._cfg)
        super().closeEvent(event)


def _load_icon() -> QIcon:
    base = os.path.dirname(__file__)
    # Prefer compiled .ico (used in EXE build), fall back to SVG for dev
    for name in ("app.ico", "PuTTY_Icon.svg"):
        path = os.path.join(base, name)
        if os.path.isfile(path):
            return QIcon(path)
    return QIcon()


def main():
    # Tell Windows to use our AppUserModelID so the taskbar shows our icon
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("InfaPutty")
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("InfaPutty")
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLE)
    icon = _load_icon()
    app.setWindowIcon(icon)
    window = MainWindow()
    window.setWindowIcon(icon)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
