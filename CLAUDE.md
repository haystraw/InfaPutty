# InfaPutty

A tabbed PuTTY session manager built with Python and PySide6. Embeds live PuTTY terminal sessions as tabs inside a single GUI window, with a connection organizer sidebar and WinSCP file transfer integration.

## Architecture

| File | Purpose |
|------|---------|
| `main.py` | App entry point, `MainWindow`, tab management, WinSCP launch, icon loading |
| `models.py` | `Connection`, `ConnectionDefaults`, `AppConfig` dataclasses; JSON persistence; keyring password helpers |
| `dialogs.py` | All dialogs: Add/Edit connection, Connection Defaults, Settings, Ops Web bulk importer |
| `sidebar.py` | Left-panel group tree with search bar and right-click context menu |
| `putty_embed.py` | Embeds PuTTY into a Qt tab via `QWindow.fromWinId` + `createWindowContainer` |
| `build_icon.py` | One-time script: renders `PuTTY_Icon.svg` → `app.ico` using PySide6 + Pillow |
| `InfaPutty.spec` | PyInstaller spec for building `dist\InfaPutty\InfaPutty.exe` |

## Key Design Decisions

- **PuTTY embedding**: Uses Qt's `QWindow.fromWinId(hwnd)` + `QWidget.createWindowContainer()` to host the PuTTY Win32 window inside a tab. PuTTY is found by polling `EnumWindows` for the child process PID and filtering for the `"PuTTY"` window class. Win32 decorations are stripped before embedding via `SetWindowLongW`.
- **Passwords**: Stored in **Windows Credential Manager** via the `keyring` library. Service name is `InfaPutty`, username is the connection's UUID. Never written to disk.
- **Focus**: Win32 `SetFocus(hwnd)` is called explicitly on tab switch and window activation (`changeEvent`) because `createWindowContainer` does not automatically forward keyboard focus to the embedded foreign window.
- **Connection defaults**: `ConnectionDefaults` in `AppConfig` pre-fills port, username, group, auth type, and PPK path for every new connection dialog.
- **WinSCP integration**: Launched as a standalone process with a `scp://user@host:port/` URL. Password is URL-encoded into the URL; key file is passed as `/privatekey=path.ppk`.

## Data Storage

- `connections.json` — connection metadata (no passwords); created at runtime in the project directory
- Windows Credential Manager — passwords, keyed by connection UUID

## Features

- **Tabbed PuTTY sessions** — double-click a connection or right-click → Open session
- **Duplicate tab** — right-click a session tab to open a second session to the same host
- **Transfer files** — right-click any connection (sidebar) or session tab → Transfer files (WinSCP)
- **Connection groups** — connections organized into collapsible folder groups with a search bar
- **Connection defaults** — set default port, username, group, auth type, PPK once (File → Connection defaults)
- **Ops Web bulk import** — File → Create Ops Web Connections: paste an IP/hostname list, choose AWS region, bulk-creates `ec2-X-X-X-X.<region>.compute.amazonaws.com` connections; optional checkbox also updates DBeaver connections whose folder name matches the short hostname
- **DBeaver sync** — `_update_dbeaver_connections()` in `dialogs.py` reads `data-sources.json`, finds connections by `folder` field matching the short hostname, and replaces `configuration.host` and `configuration.url` with the new EC2 FQDN
- **Dark theme** — Catppuccin Mocha-inspired stylesheet

## Executable Paths

Configured in **File → Settings**:
- `putty.exe` — default: `C:\Toolbox\Putty\putty.exe`
- `WinSCP.exe` — default: `C:\Program Files (x86)\WinSCP\WinSCP.exe`
- `data-sources.json` — DBeaver config; default: `%APPDATA%\DBeaverData\workspace6\General\.dbeaver\data-sources.json`; clear to disable the DBeaver sync checkbox in Ops Web

## Building

```bash
# Install dependencies
pip install -r requirements.txt

# Generate app.ico from SVG (run once, or after icon changes)
python build_icon.py

# Build the EXE
pyinstaller InfaPutty.spec
# Output: dist\InfaPutty\InfaPutty.exe
```

The `dist\InfaPutty\` folder is self-contained and portable. The root-level `InfaPutty.exe` and `_internal\` folder (created if PyInstaller is run without the spec) are excluded from git.

## Dependencies

- `PySide6` — GUI framework (LGPL, free for internal/personal use)
- `keyring` — Windows Credential Manager integration
- `Pillow` — SVG→ICO conversion in `build_icon.py`
- `pyinstaller` — EXE packaging
