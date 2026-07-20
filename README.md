# InfaPutty

A tabbed SSH session manager for Windows that embeds PuTTY terminal sessions directly inside a single GUI window — no more juggling separate PuTTY windows.

## Features

- **Tabbed sessions** — open multiple SSH connections as tabs; double-click any connection to launch
- **Duplicate tab** — right-click a tab to open a second session to the same host
- **Connection organizer** — group connections into named folders with a searchable sidebar
- **Secure passwords** — stored in Windows Credential Manager, never written to disk
- **Connection defaults** — set a default username, port, PPK key file, and group once; every new connection pre-fills from it
- **WinSCP integration** — right-click any connection or open tab to launch WinSCP with credentials pre-filled for file transfers
- **Ops Web bulk import** — paste an IP/hostname list, choose an AWS region, and bulk-create EC2 FQDN connections in one shot
- **Dark theme** — clean Catppuccin-inspired dark UI

## Requirements

- Windows 10/11
- [PuTTY](https://www.putty.org/) installed (default path: `C:\Toolbox\Putty\putty.exe` — configurable in File → Settings)
- [WinSCP](https://winscp.net/) optional, for file transfer support

## Getting Started

No installer needed — just unzip and run `InfaPutty.exe`.

To configure executable paths, open **File → Settings** and set the paths to `putty.exe` and `WinSCP.exe` on your machine.

## Building from Source

```bash
pip install -r requirements.txt
python build_icon.py
pyinstaller InfaPutty.spec
```

Output: `dist\InfaPutty\InfaPutty.exe`

## Documentation

See [CLAUDE.md](CLAUDE.md) for full architecture and design notes.
