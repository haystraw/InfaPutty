"""Data models and JSON persistence for InfaPutty connections."""

import json
import os
import uuid
from dataclasses import dataclass, field, asdict
from typing import Optional

DATA_FILE = os.path.join(os.path.dirname(__file__), "connections.json")
KEYRING_SERVICE = "InfaPutty"
PUTTY_DEFAULT = r"C:\Toolbox\Putty\putty.exe"
WINSCP_DEFAULT = r"C:\Program Files (x86)\WinSCP\WinSCP.exe"
DBEAVER_DEFAULT = os.path.expandvars(
    r"%APPDATA%\DBeaverData\workspace6\General\.dbeaver\data-sources.json"
)


@dataclass
class Connection:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    host: str = ""
    port: int = 22
    username: str = ""
    auth_type: str = "password"   # "password" | "key"
    key_file: str = ""
    group: str = "Default"
    putty_session: str = ""       # load a named PuTTY saved session instead


@dataclass
class ConnectionDefaults:
    """Template values pre-filled when creating a new connection."""
    port: int = 22
    username: str = ""
    auth_type: str = "password"
    key_file: str = ""
    group: str = "Default"


@dataclass
class AppConfig:
    putty_path: str = PUTTY_DEFAULT
    winscp_path: str = WINSCP_DEFAULT
    dbeaver_path: str = DBEAVER_DEFAULT
    ops_web_group: str = "Ops Web"
    groups: list = field(default_factory=lambda: ["Default"])
    connections: list = field(default_factory=list)
    defaults: ConnectionDefaults = field(default_factory=ConnectionDefaults)


def load_data() -> AppConfig:
    if not os.path.exists(DATA_FILE):
        return AppConfig()
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        raw = json.load(f)
    defaults_raw = raw.get("defaults", {})
    cfg = AppConfig(
        putty_path=raw.get("putty_path", PUTTY_DEFAULT),
        winscp_path=raw.get("winscp_path", WINSCP_DEFAULT),
        dbeaver_path=raw.get("dbeaver_path", DBEAVER_DEFAULT),
        ops_web_group=raw.get("ops_web_group", "Ops Web"),
        groups=raw.get("groups", ["Default"]),
        defaults=ConnectionDefaults(**defaults_raw) if defaults_raw else ConnectionDefaults(),
    )
    for c in raw.get("connections", []):
        cfg.connections.append(Connection(**c))
    return cfg


def save_data(cfg: AppConfig) -> None:
    raw = {
        "putty_path": cfg.putty_path,
        "winscp_path": cfg.winscp_path,
        "dbeaver_path": cfg.dbeaver_path,
        "ops_web_group": cfg.ops_web_group,
        "groups": cfg.groups,
        "defaults": asdict(cfg.defaults),
        "connections": [asdict(c) for c in cfg.connections],
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=2)


def store_password(conn_id: str, password: str) -> None:
    import keyring
    keyring.set_password(KEYRING_SERVICE, conn_id, password)


def get_password(conn_id: str) -> Optional[str]:
    import keyring
    return keyring.get_password(KEYRING_SERVICE, conn_id)


def delete_password(conn_id: str) -> None:
    import keyring
    try:
        keyring.delete_password(KEYRING_SERVICE, conn_id)
    except Exception:
        pass
