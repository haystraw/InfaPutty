# InfaPutty

A tabbed SSH session manager for Windows that embeds PuTTY terminal sessions directly inside a single GUI window — no more juggling separate PuTTY windows.

## Features

- **Tabbed sessions** — open multiple SSH connections as tabs; double-click any connection to launch
- **Duplicate tab** — right-click a tab to open a second session to the same host
- **Connection organizer** — group connections into named folders with a searchable sidebar
- **Secure passwords** — stored in Windows Credential Manager, never written to disk
- **Connection defaults** — set a default username, port, PPK key file, and group once; every new connection pre-fills from it
- **WinSCP integration** — right-click any connection or open tab to launch WinSCP with credentials pre-filled for file transfers
- **Ops Web bulk import** — paste an IP/hostname list, choose an AWS region, and bulk-create EC2 FQDN connections in one shot; optionally syncs matching DBeaver connection hosts in the same operation
- **Dark theme** — clean Catppuccin-inspired dark UI

## Requirements

- Windows 10/11
- [PuTTY](https://www.putty.org/) installed (default path: `C:\Toolbox\Putty\putty.exe` — configurable in File → Settings)
- [WinSCP](https://winscp.net/) optional, for file transfer support

## Getting Started

No installer needed — just unzip and run `InfaPutty.exe`.

To configure executable paths, open **File → Settings** and set the paths to `putty.exe`, `WinSCP.exe`, and optionally the DBeaver `data-sources.json` file on your machine.

## Building from Source

```bash
pip install -r requirements.txt
python build_icon.py
pyinstaller InfaPutty.spec
```

Output: `dist\InfaPutty\InfaPutty.exe`

## Architecture Notes

| File | Purpose |
|------|---------|
| `main.py` | App entry point, tab management, WinSCP launch |
| `models.py` | Connection data, JSON persistence, keyring helpers |
| `dialogs.py` | All dialogs: Add/Edit connection, Defaults, Settings, Ops Web importer |
| `sidebar.py` | Left-panel group tree with search and right-click menu |
| `putty_embed.py` | Embeds PuTTY into a Qt tab via Win32 window hosting |

**Passwords** are stored in Windows Credential Manager via the `keyring` library — never written to disk.

**PuTTY embedding** works by launching PuTTY as a child process, finding its Win32 window handle, stripping the title bar, and docking it inside a Qt tab container.
