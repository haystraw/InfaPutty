"""Left-panel connection tree organized by group."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QHBoxLayout, QMenu, QLineEdit,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QAction

from models import Connection, AppConfig


class Sidebar(QWidget):
    connect_requested = Signal(Connection)
    edit_requested = Signal(Connection)
    delete_requested = Signal(Connection)
    transfer_requested = Signal(Connection)
    new_requested = Signal()

    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self.setMinimumWidth(200)
        self.setMaximumWidth(320)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Search bar
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search connections…")
        self._search.textChanged.connect(self._apply_filter)
        layout.addWidget(self._search)

        # Tree
        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tree.customContextMenuRequested.connect(self._show_context_menu)
        self._tree.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self._tree)

        # Bottom toolbar
        bar = QHBoxLayout()
        bar.setSpacing(2)
        add_btn = QPushButton("+ New")
        add_btn.clicked.connect(self.new_requested.emit)
        bar.addWidget(add_btn)
        bar.addStretch()
        layout.addLayout(bar)

        self.refresh()

    def refresh(self):
        self._tree.clear()
        filter_text = self._search.text().lower()
        groups: dict[str, QTreeWidgetItem] = {}

        for conn in self._cfg.connections:
            if filter_text and filter_text not in conn.name.lower() and filter_text not in conn.host.lower():
                continue
            group_name = conn.group or "Default"
            if group_name not in groups:
                group_item = QTreeWidgetItem([group_name])
                font = group_item.font(0)
                font.setBold(True)
                group_item.setFont(0, font)
                self._tree.addTopLevelItem(group_item)
                group_item.setExpanded(True)
                groups[group_name] = group_item
            conn_item = QTreeWidgetItem([conn.name or conn.host])
            conn_item.setData(0, Qt.ItemDataRole.UserRole, conn)
            conn_item.setToolTip(0, f"{conn.username}@{conn.host}:{conn.port}")
            groups[group_name].addChild(conn_item)

    def _apply_filter(self):
        self.refresh()

    def _selected_connection(self) -> Connection | None:
        items = self._tree.selectedItems()
        if not items:
            return None
        conn = items[0].data(0, Qt.ItemDataRole.UserRole)
        return conn if isinstance(conn, Connection) else None

    def _on_double_click(self, item: QTreeWidgetItem, _col: int):
        conn = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(conn, Connection):
            self.connect_requested.emit(conn)

    def _show_context_menu(self, pos):
        conn = self._selected_connection()
        menu = QMenu(self)
        if conn:
            open_act = QAction("Open session", self)
            open_act.triggered.connect(lambda: self.connect_requested.emit(conn))
            menu.addAction(open_act)
            xfer_act = QAction("Transfer files (WinSCP)…", self)
            xfer_act.triggered.connect(lambda: self.transfer_requested.emit(conn))
            menu.addAction(xfer_act)
            menu.addSeparator()
            edit_act = QAction("Edit…", self)
            edit_act.triggered.connect(lambda: self.edit_requested.emit(conn))
            menu.addAction(edit_act)
            del_act = QAction("Delete", self)
            del_act.triggered.connect(lambda: self.delete_requested.emit(conn))
            menu.addAction(del_act)
        else:
            new_act = QAction("New connection…", self)
            new_act.triggered.connect(self.new_requested.emit)
            menu.addAction(new_act)
        menu.exec(self._tree.viewport().mapToGlobal(pos))
