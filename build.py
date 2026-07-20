"""
InfaPutty build script.
Usage: double-click in Windows Explorer, or run: python build.py
"""

import os
import sys
import subprocess
import shutil
from datetime import date

# Always resolve paths relative to this script's location,
# regardless of where it's launched from (e.g. double-click in Explorer).
ROOT = os.path.dirname(os.path.abspath(__file__))
DIST_BASE = os.path.join(ROOT, "dist")
BUILD_OUTPUT = os.path.join(DIST_BASE, "InfaPutty")  # pyinstaller default


def step(msg: str):
    print(f"\n{'='*60}\n  {msg}\n{'='*60}")


def run(cmd: list[str]):
    print(f"> {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {result.returncode}:\n  {' '.join(cmd)}")


def dated_folder() -> str:
    """Return a unique dist subfolder like InfaPutty-2026-07-20 (or ...a, ...b)."""
    today = date.today().strftime("%Y%m%d")
    base = os.path.join(DIST_BASE, f"InfaPutty_{today}")
    if not os.path.exists(base):
        return base
    for suffix in "abcdefghijklmnopqrstuvwxyz":
        candidate = f"{base}{suffix}"
        if not os.path.exists(candidate):
            return candidate
    raise RuntimeError("Ran out of suffix letters for today's build — clean up dist/ first.")


def main():
    step("1 / 3  Generate app.ico from SVG")
    run([sys.executable, os.path.join(ROOT, "build_icon.py")])

    step("2 / 3  PyInstaller — build EXE")
    if os.path.exists(BUILD_OUTPUT):
        shutil.rmtree(BUILD_OUTPUT)
    run([sys.executable, "-m", "PyInstaller",
         os.path.join(ROOT, "InfaPutty.spec"), "--noconfirm"])

    step("3 / 3  Move output to dated folder")
    dest = dated_folder()
    shutil.move(BUILD_OUTPUT, dest)
    print(f"\nBuild complete: {dest}")
    print(f"  Executable:   {os.path.join(dest, 'InfaPutty.exe')}")


if __name__ == "__main__":
    try:
        main()
        print("\nDone!")
    except Exception as e:
        print(f"\nBUILD FAILED: {e}")
    finally:
        input("\nPress Enter to close...")

