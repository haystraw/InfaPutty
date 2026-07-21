"""Add / Edit connection dialog and Settings dialog."""

import json
import os

from PySide6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QSpinBox, QComboBox,
    QDialogButtonBox, QFileDialog, QPushButton, QHBoxLayout,
    QWidget, QLabel, QGroupBox, QVBoxLayout, QCheckBox, QPlainTextEdit,
    QMessageBox,
)
from PySide6.QtCore import Qt
from models import Connection, ConnectionDefaults, AppConfig, get_password, store_password, delete_password, DBEAVER_DEFAULT


class ConnectionDialog(QDialog):
    def __init__(self, cfg: AppConfig, conn: Connection = None, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._editing = conn is not None
        self._conn = conn or Connection()
        self.setWindowTitle("Edit Connection" if self._editing else "New Connection")
        self.setMinimumWidth(420)
        self._build_ui()
        if self._editing:
            self._populate()
        else:
            self._apply_defaults()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        form = QFormLayout()
        layout.addLayout(form)

        self._name = QLineEdit()
        self._name.setPlaceholderText("My Server")
        form.addRow("Display name:", self._name)

        self._group = QComboBox()
        self._group.setEditable(True)
        self._group.addItems(self._cfg.groups)
        form.addRow("Group:", self._group)

        # --- Connection target ---
        target_box = QGroupBox("Connection target")
        target_form = QFormLayout(target_box)

        self._putty_session = QLineEdit()
        self._putty_session.setPlaceholderText("Leave blank to use host/port/user below")
        target_form.addRow("PuTTY saved session:", self._putty_session)

        self._host = QLineEdit()
        self._host.setPlaceholderText("hostname or IP")
        target_form.addRow("Host:", self._host)

        self._port = QSpinBox()
        self._port.setRange(1, 65535)
        self._port.setValue(22)
        target_form.addRow("Port:", self._port)

        self._username = QLineEdit()
        target_form.addRow("Username:", self._username)

        layout.addWidget(target_box)

        # --- Auth ---
        auth_box = QGroupBox("Authentication")
        auth_form = QFormLayout(auth_box)

        self._auth_type = QComboBox()
        self._auth_type.addItems(["password", "key file"])
        self._auth_type.currentIndexChanged.connect(self._on_auth_changed)
        auth_form.addRow("Auth type:", self._auth_type)

        self._password = QLineEdit()
        self._password.setEchoMode(QLineEdit.EchoMode.Password)
        self._password.setPlaceholderText("Stored securely in Windows Credential Manager")
        auth_form.addRow("Password:", self._password)

        key_row = QWidget()
        key_layout = QHBoxLayout(key_row)
        key_layout.setContentsMargins(0, 0, 0, 0)
        self._key_file = QLineEdit()
        self._key_file.setPlaceholderText(".ppk file path")
        browse_btn = QPushButton("Browse…")
        browse_btn.setFixedWidth(80)
        browse_btn.clicked.connect(self._browse_key)
        key_layout.addWidget(self._key_file)
        key_layout.addWidget(browse_btn)
        auth_form.addRow("Key file:", key_row)

        layout.addWidget(auth_box)

        # Buttons
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self._accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self._on_auth_changed(0)

    def _on_auth_changed(self, idx):
        is_password = (self._auth_type.currentText() == "password")
        self._password.setEnabled(is_password)
        self._key_file.parent().setEnabled(not is_password)

    def _browse_key(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select key file", "", "PuTTY Key Files (*.ppk);;All Files (*)")
        if path:
            self._key_file.setText(path)

    def _apply_defaults(self):
        d = self._cfg.defaults
        self._port.setValue(d.port)
        self._username.setText(d.username)
        idx = self._group.findText(d.group)
        if idx >= 0:
            self._group.setCurrentIndex(idx)
        else:
            self._group.setEditText(d.group)
        if d.auth_type == "key file":
            self._auth_type.setCurrentIndex(1)
            self._key_file.setText(d.key_file)
        else:
            self._auth_type.setCurrentIndex(0)

    def _populate(self):
        c = self._conn
        self._name.setText(c.name)
        idx = self._group.findText(c.group)
        if idx >= 0:
            self._group.setCurrentIndex(idx)
        else:
            self._group.setEditText(c.group)
        self._putty_session.setText(c.putty_session)
        self._host.setText(c.host)
        self._port.setValue(c.port)
        self._username.setText(c.username)
        if c.auth_type == "key file":
            self._auth_type.setCurrentIndex(1)
            self._key_file.setText(c.key_file)
        else:
            self._auth_type.setCurrentIndex(0)
            pw = get_password(c.id)
            if pw:
                self._password.setText(pw)

    def _accept(self):
        name = self._name.text().strip()
        host = self._host.text().strip()
        if not name:
            self._name.setFocus()
            return
        c = self._conn
        c.name = name
        c.group = self._group.currentText().strip() or "Default"
        c.putty_session = self._putty_session.text().strip()
        c.host = host
        c.port = self._port.value()
        c.username = self._username.text().strip()
        c.auth_type = self._auth_type.currentText()
        c.key_file = self._key_file.text().strip()

        pw = self._password.text()
        if c.auth_type == "password" and pw:
            store_password(c.id, pw)
        elif c.auth_type != "password":
            delete_password(c.id)

        # Add new group if needed
        if c.group not in self._cfg.groups:
            self._cfg.groups.append(c.group)

        self.accept()

    def get_connection(self) -> Connection:
        return self._conn


class SettingsDialog(QDialog):
    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self.setWindowTitle("Settings")
        self.setMinimumWidth(400)
        self._build_ui()

    def _build_ui(self):
        layout = QFormLayout(self)

        self._putty_path = QLineEdit(self._cfg.putty_path)
        putty_row = self._browse_row(self._putty_path, "Locate putty.exe")
        layout.addRow("putty.exe path:", putty_row)

        self._winscp_path = QLineEdit(self._cfg.winscp_path)
        winscp_row = self._browse_row(self._winscp_path, "Locate WinSCP.exe")
        layout.addRow("WinSCP.exe path:", winscp_row)

        self._dbeaver_path = QLineEdit(self._cfg.dbeaver_path)
        self._dbeaver_path.setPlaceholderText(DBEAVER_DEFAULT)
        dbeaver_row = self._browse_row(self._dbeaver_path, "Locate DBeaver data-sources.json",
                                       filter="JSON Files (*.json);;All Files (*)")
        layout.addRow("DBeaver data-sources.json:", dbeaver_row)

        self._ops_web_group = QComboBox()
        self._ops_web_group.setEditable(True)
        self._ops_web_group.addItems(self._cfg.groups)
        current = self._cfg.ops_web_group
        idx = self._ops_web_group.findText(current)
        if idx >= 0:
            self._ops_web_group.setCurrentIndex(idx)
        else:
            self._ops_web_group.setEditText(current)
        layout.addRow("Ops Web default group:", self._ops_web_group)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self._accept)
        btns.rejected.connect(self.reject)
        layout.addRow(btns)

    def _browse_row(self, line_edit: QLineEdit, title: str, filter: str = "Executables (*.exe)") -> QWidget:
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.addWidget(line_edit)
        btn = QPushButton("Browse…")
        btn.setFixedWidth(80)
        btn.clicked.connect(lambda: self._browse_file(line_edit, title, filter))
        rl.addWidget(btn)
        return row

    def _browse_file(self, line_edit: QLineEdit, title: str, filter: str):
        path, _ = QFileDialog.getOpenFileName(self, title, "", filter)
        if path:
            line_edit.setText(path)

    def _accept(self):
        self._cfg.putty_path = self._putty_path.text().strip()
        self._cfg.winscp_path = self._winscp_path.text().strip()
        self._cfg.dbeaver_path = self._dbeaver_path.text().strip()
        self._cfg.ops_web_group = self._ops_web_group.currentText().strip() or "Ops Web"
        self.accept()


class ConnectionDefaultsDialog(QDialog):
    """Edit the template values pre-filled for every new connection."""

    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self.setWindowTitle("Connection Defaults")
        self.setMinimumWidth(420)
        self._build_ui()
        self._populate()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        note = QLabel("These values are pre-filled when you create a new connection.\nLeave a field blank to skip the default.")
        note.setWordWrap(True)
        note.setStyleSheet("color: #a6adc8; font-size: 11px;")
        layout.addWidget(note)

        form = QGroupBox("Defaults")
        fl = QFormLayout(form)

        self._port = QSpinBox()
        self._port.setRange(1, 65535)
        self._port.setValue(22)
        fl.addRow("Port:", self._port)

        self._username = QLineEdit()
        self._username.setPlaceholderText("default username")
        fl.addRow("Username:", self._username)

        self._group = QComboBox()
        self._group.setEditable(True)
        self._group.addItems(self._cfg.groups)
        fl.addRow("Group:", self._group)

        self._auth_type = QComboBox()
        self._auth_type.addItems(["password", "key file"])
        self._auth_type.currentIndexChanged.connect(self._on_auth_changed)
        fl.addRow("Auth type:", self._auth_type)

        key_row = QWidget()
        key_layout = QHBoxLayout(key_row)
        key_layout.setContentsMargins(0, 0, 0, 0)
        self._key_file = QLineEdit()
        self._key_file.setPlaceholderText(".ppk file path")
        browse_btn = QPushButton("Browse…")
        browse_btn.setFixedWidth(80)
        browse_btn.clicked.connect(self._browse_key)
        key_layout.addWidget(self._key_file)
        key_layout.addWidget(browse_btn)
        fl.addRow("Key file:", key_row)

        layout.addWidget(form)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self._accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _on_auth_changed(self, _idx):
        self._key_file.parent().setEnabled(self._auth_type.currentText() == "key file")

    def _browse_key(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select key file", "", "PuTTY Key Files (*.ppk);;All Files (*)")
        if path:
            self._key_file.setText(path)

    def _populate(self):
        d = self._cfg.defaults
        self._port.setValue(d.port)
        self._username.setText(d.username)
        idx = self._group.findText(d.group)
        if idx >= 0:
            self._group.setCurrentIndex(idx)
        else:
            self._group.setEditText(d.group)
        if d.auth_type == "key file":
            self._auth_type.setCurrentIndex(1)
            self._key_file.setText(d.key_file)
        else:
            self._auth_type.setCurrentIndex(0)
        self._on_auth_changed(0)

    def _accept(self):
        d = self._cfg.defaults
        d.port = self._port.value()
        d.username = self._username.text().strip()
        d.group = self._group.currentText().strip() or "Default"
        d.auth_type = self._auth_type.currentText()
        d.key_file = self._key_file.text().strip() if d.auth_type == "key file" else ""
        self.accept()


AWS_REGIONS = [
    "us-east-1",
    "us-east-2",
    "us-west-1",
    "us-west-2",
    "ca-central-1",
    "eu-west-1",
    "eu-west-2",
    "eu-west-3",
    "eu-central-1",
    "eu-north-1",
    "ap-southeast-1",
    "ap-southeast-2",
    "ap-northeast-1",
    "ap-northeast-2",
    "ap-south-1",
    "sa-east-1",
]


def _ip_to_ec2_hostname(ip: str, region: str) -> str:
    dashed = ip.replace(".", "-")
    return f"ec2-{dashed}.{region}.compute.amazonaws.com"


def _parse_ops_web_text(text: str) -> list[tuple[str, str]]:
    """Parse lines like '1.2.3.4 hostname', skip comments and blanks.
    Returns list of (ip, name) tuples."""
    entries = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            entries.append((parts[0], parts[1]))
    return entries


def _update_dbeaver_connections(entries: list[tuple[str, str]], region: str, path: str) -> tuple[int, list[str]]:
    """Update DBeaver data-sources.json host fields for matching folder names.

    For each (ip, short_name) entry, find all DBeaver connections whose folder
    matches short_name and update their host + url to the new EC2 FQDN.
    Returns (count_updated, list_of_warning_messages).
    """
    if not os.path.exists(path):
        return 0, [f"DBeaver data-sources.json not found:\n{path}"]

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    connections = data.get("connections", {})
    updated = 0

    for ip, short_name in entries:
        new_host = _ip_to_ec2_hostname(ip, region)
        for conn_data in connections.values():
            if conn_data.get("folder") != short_name:
                continue
            cfg_block = conn_data.get("configuration", {})
            old_host = cfg_block.get("host", "")
            if not old_host or old_host == new_host:
                continue
            cfg_block["host"] = new_host
            if "url" in cfg_block:
                cfg_block["url"] = cfg_block["url"].replace(old_host, new_host)
            updated += 1

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent="\t", ensure_ascii=False)

    return updated, []


class OpsWebConnectionsDialog(QDialog):
    """Paste an IP/hostname mapping and bulk-create or update SSH connections."""

    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self.created = 0
        self.updated = 0
        self.dbeaver_updated = 0
        self.setWindowTitle("Create Ops Web Connections")
        self.setMinimumSize(560, 420)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        note = QLabel("Paste your IP definitions below. Lines starting with # are ignored.")
        note.setWordWrap(True)
        note.setStyleSheet("color: #a6adc8; font-size: 11px;")
        layout.addWidget(note)

        self._text = QPlainTextEdit()
        self._text.setPlaceholderText(
            "# Example:\n44.227.218.202 infadomain3.mxdomain\n100.22.203.249 infadomain4.mxdomain"
        )
        self._text.setFont(self._text.font())
        layout.addWidget(self._text)

        options = QGroupBox("Options")
        fl = QFormLayout(options)

        self._region = QComboBox()
        self._region.addItems(AWS_REGIONS)
        self._region.setCurrentText("us-west-2")
        fl.addRow("AWS region:", self._region)

        self._group = QComboBox()
        self._group.setEditable(True)
        self._group.addItems(self._cfg.groups)
        default_group = self._cfg.ops_web_group
        ops_idx = self._group.findText(default_group)
        if ops_idx >= 0:
            self._group.setCurrentIndex(ops_idx)
        else:
            self._group.setEditText(default_group)
        fl.addRow("Group:", self._group)

        self._dbeaver_chk = QCheckBox("Also update DBeaver connections")
        dbeaver_path = self._cfg.dbeaver_path.strip() if self._cfg.dbeaver_path else ""
        dbeaver_available = bool(dbeaver_path) and os.path.exists(dbeaver_path)
        self._dbeaver_chk.setChecked(dbeaver_available)
        self._dbeaver_chk.setEnabled(dbeaver_available)
        if dbeaver_available:
            self._dbeaver_chk.setToolTip(
                "For each entry, find all DBeaver connections in the folder matching\n"
                "the short hostname and update their host to the new EC2 FQDN."
            )
        elif not dbeaver_path:
            self._dbeaver_chk.setToolTip("No DBeaver config path set — configure it in File → Settings.")
        else:
            self._dbeaver_chk.setToolTip(f"File not found:\n{dbeaver_path}")
        fl.addRow("", self._dbeaver_chk)

        layout.addWidget(options)

        self._preview = QLabel("")
        self._preview.setStyleSheet("color: #a6adc8; font-size: 11px;")
        self._preview.setWordWrap(True)
        layout.addWidget(self._preview)

        self._text.textChanged.connect(self._update_preview)
        self._region.currentTextChanged.connect(self._update_preview)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("Create / Update")
        btns.accepted.connect(self._accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _update_preview(self):
        entries = _parse_ops_web_text(self._text.toPlainText())
        if not entries:
            self._preview.setText("")
            return
        region = self._region.currentText()
        lines = []
        for ip, name in entries[:5]:
            host = _ip_to_ec2_hostname(ip, region)
            lines.append(f"  {name}  →  {host}")
        if len(entries) > 5:
            lines.append(f"  … and {len(entries) - 5} more")
        self._preview.setText("Preview:\n" + "\n".join(lines))

    def _accept(self):
        entries = _parse_ops_web_text(self._text.toPlainText())
        if not entries:
            return

        region = self._region.currentText()
        group = self._group.currentText().strip() or self._cfg.ops_web_group
        d = self._cfg.defaults

        if group not in self._cfg.groups:
            self._cfg.groups.append(group)

        # Build a lookup of existing connections by name
        by_name: dict[str, list[Connection]] = {}
        for c in self._cfg.connections:
            by_name.setdefault(c.name, []).append(c)

        for ip, name in entries:
            host = _ip_to_ec2_hostname(ip, region)
            if name in by_name:
                # Update all existing connections with this name
                for c in by_name[name]:
                    c.host = host
                    c.group = group
                self.updated += len(by_name[name])
            else:
                # Create new connection inheriting from defaults
                c = Connection(
                    name=name,
                    host=host,
                    port=d.port,
                    username=d.username,
                    auth_type=d.auth_type,
                    key_file=d.key_file,
                    group=group,
                )
                self._cfg.connections.append(c)
                self.created += 1

        if self._dbeaver_chk.isChecked():
            count, warnings = _update_dbeaver_connections(entries, region, self._cfg.dbeaver_path)
            self.dbeaver_updated = count
            if warnings:
                QMessageBox.warning(self, "DBeaver Update", "\n".join(warnings))

        self.accept()


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About InfaPutty")
        self.setMinimumWidth(460)
        self._build_ui()

    def _build_ui(self):
        import version as _v

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("<b style='font-size:18px;'>InfaPutty</b>")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(title)

        ver_lbl = QLabel(f"Version <b>{_v.VERSION}</b>")
        ver_lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        ver_lbl.setStyleSheet("color: #a6adc8;")
        layout.addWidget(ver_lbl)

        desc = QLabel(
            "A tabbed PuTTY session manager — embeds live terminal sessions\n"
            "inside a single window with WinSCP integration."
        )
        desc.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        authors = QLabel("Built by <b>Scott Hayes</b> and <b>Claude</b> (Anthropic)")
        authors.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        authors.setStyleSheet("color: #cba6f7;")
        layout.addWidget(authors)

        if _v.CHANGELOG.strip():
            cl_label = QLabel("<b>Recent changes</b>")
            cl_label.setStyleSheet("margin-top: 6px;")
            layout.addWidget(cl_label)
            cl_body = QLabel(_v.CHANGELOG.strip())
            cl_body.setWordWrap(True)
            cl_body.setStyleSheet("color: #cdd6f4; font-size: 11px;")
            layout.addWidget(cl_body)

        layout.addSpacing(4)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        btns.accepted.connect(self.accept)
        layout.addWidget(btns)
