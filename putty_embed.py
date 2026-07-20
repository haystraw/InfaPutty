"""Embed a PuTTY process into a Qt widget using Qt's createWindowContainer."""

import subprocess
import ctypes
import ctypes.wintypes

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtGui import QWindow
from PySide6.QtCore import Qt, QTimer, QSize

user32 = ctypes.windll.user32
GWL_STYLE = -16
WS_CAPTION    = 0x00C00000
WS_THICKFRAME = 0x00040000
WS_SYSMENU    = 0x00080000
SWP_NOMOVE      = 0x0002
SWP_NOSIZE      = 0x0001
SWP_NOZORDER    = 0x0004
SWP_FRAMECHANGED = 0x0020

_EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)

_PUTTY_CLASSES = {"PuTTY", "PuTTY_ConfigBox"}


def _get_class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def _enum_pid_windows(pid: int) -> list[int]:
    """Return visible top-level HWNDs for the given PID, PuTTY terminal first."""
    results = []

    def _cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        wid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wid))
        if wid.value == pid:
            cls = _get_class_name(hwnd)
            results.append((cls, hwnd))
        return True

    user32.EnumWindows(_EnumWindowsProc(_cb), 0)

    # Prefer the terminal window over the config dialog
    terminal = [hwnd for cls, hwnd in results if cls == "PuTTY"]
    if terminal:
        return terminal
    return [hwnd for _, hwnd in results]


def _strip_decoration(hwnd: int) -> None:
    """Remove title bar, resize border, and system menu from a window."""
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    style &= ~(WS_CAPTION | WS_THICKFRAME | WS_SYSMENU)
    user32.SetWindowLongW(hwnd, GWL_STYLE, style)
    # Flush the frame change before Qt embeds it
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED)


class PuttyWidget(QWidget):
    """Hosts a PuTTY window embedded via Qt createWindowContainer."""

    def __init__(self, cmd: list[str], parent=None):
        super().__init__(parent)
        self._cmd = cmd
        self._proc = None
        self._hwnd = None
        self._foreign_win = None
        self._container = None

        self._status_label = QLabel("Connecting…", self)
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.addWidget(self._status_label)
        self.setMinimumSize(QSize(400, 200))

        QTimer.singleShot(100, self._launch)

    def _launch(self):
        try:
            self._proc = subprocess.Popen(self._cmd)
        except FileNotFoundError as e:
            self._status_label.setText(f"PuTTY not found:\n{e}")
            return

        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._poll_for_hwnd)
        self._poll_timer.start(200)

    def _poll_for_hwnd(self):
        if self._proc is None or self._proc.poll() is not None:
            self._poll_timer.stop()
            self._status_label.setText("PuTTY process exited.")
            return

        hwnds = _enum_pid_windows(self._proc.pid)
        if hwnds:
            self._poll_timer.stop()
            self._embed(hwnds[0])

    def _embed(self, hwnd: int):
        self._hwnd = hwnd

        # Strip title bar before Qt takes ownership
        _strip_decoration(hwnd)

        # Wrap the native HWND as a Qt window and embed it
        self._foreign_win = QWindow.fromWinId(hwnd)
        self._foreign_win.setFlags(Qt.WindowType.FramelessWindowHint)

        self._container = QWidget.createWindowContainer(self._foreign_win, self)
        self._container.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._status_label.hide()
        self._layout.addWidget(self._container)
        self.focus_putty()

    def focus_putty(self):
        """Drive Win32 focus directly to the PuTTY HWND."""
        if not self._hwnd:
            return
        if self._container:
            self._container.setFocus()
        user32.SetFocus(self._hwnd)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.focus_putty()

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.focus_putty()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # createWindowContainer handles resize automatically via the layout

    def closeEvent(self, event):
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
        super().closeEvent(event)

    def terminate(self):
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
