"""Keyboard injection adapters for X11 and Wayland (ydotool)."""
from __future__ import annotations

import os
import shutil
import subprocess
import time
import random

# Linux input-event key codes (KEY_* from linux/input-event-codes.h).
KEY_CODES = {
    "A": 30, "B": 48, "C": 46, "D": 32, "E": 18, "F": 33, "G": 34,
    "H": 35, "I": 23, "J": 36, "K": 37, "L": 38, "M": 50, "N": 49,
    "O": 24, "P": 25, "Q": 16, "R": 19, "S": 31, "T": 20, "U": 22,
    "V": 47, "W": 17, "X": 45, "Y": 21, "Z": 44,
    "1": 2, "2": 3, "3": 4, "4": 5, "5": 6, "6": 7, "7": 8,
    "8": 9, "9": 10, "0": 11, "SPACE": 57, "ENTER": 28, "TAB": 15,
    "ESC": 1, "F1": 59, "F2": 60, "F3": 61, "F4": 62,
    "F5": 63, "F6": 64, "F7": 65, "F8": 66, "F9": 67,
    "F10": 68, "F11": 87, "F12": 88,
}


class InputController:
    def __init__(self) -> None:
        # On Wayland, xdotool cannot inject keys into the compositor. Prefer
        # ydotool exclusively there; under X11 either backend is usable.
        if os.environ.get("WAYLAND_DISPLAY"):
            self.backend = "ydotool" if shutil.which("ydotool") else ""
        else:
            self.backend = "xdotool" if shutil.which("xdotool") else (
                "ydotool" if shutil.which("ydotool") else ""
            )

    def available(self) -> bool:
        if not self.backend:
            return False
        try:
            if self.backend == "ydotool":
                # A non-key token is a delay-only no-op in ydotool; this verifies
                # that its daemon/socket is reachable without sending a key.
                subprocess.run(["ydotool", "key", "0"], check=True,
                               capture_output=True, text=True, timeout=1.5)
            else:
                subprocess.run(["xdotool", "getactivewindow"], check=True,
                               capture_output=True, text=True, timeout=1.5)
            return True
        except (OSError, subprocess.SubprocessError):
            return False

    def _ydotool(self, key: str, hold: float) -> None:
        code = KEY_CODES.get(key.upper())
        if code is None:
            raise RuntimeError(f"Klávesa {key!r} není podporována. Použij písmeno, číslici, SPACE nebo funkční klávesu.")
        # ydotoold must be active and have access to /dev/uinput.
        subprocess.run(["ydotool", "key", "--key-delay", str(max(12, int(hold * 1000))), f"{code}:1", f"{code}:0"],
                       check=True, capture_output=True, text=True, timeout=2)

    def _xdotool(self, key: str, hold: float) -> None:
        if not os.environ.get("DISPLAY"):
            raise RuntimeError("xdotool nemá přístup k X11 displeji. Pro Wayland použij ydotool.")
        subprocess.run(["xdotool", "key", "--clearmodifiers", "--delay", str(max(20, int(hold * 1000))), key.lower()],
                       check=True, capture_output=True, text=True, timeout=2)

    def press(self, key: str, hold: float = 0.10) -> None:
        if not self.backend:
            raise RuntimeError("Chybí ydotool (Wayland) nebo xdotool (X11). Nainstaluj ydotool a spusť ydotoold.")
        try:
            if self.backend == "ydotool":
                self._ydotool(key, hold)
            else:
                self._xdotool(key, hold)
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or exc.stdout or str(exc)).strip()
            if self.backend == "ydotool":
                raise RuntimeError("ydotool nedokázal poslat klávesu. Ověř, že běží ydotoold a má přístup k /dev/uinput. " + detail) from exc
            raise RuntimeError("xdotool nedokázal poslat klávesu. " + detail) from exc

    def perform(self, action: str, fishing_key: str) -> None:
        if action in ("cast", "hook"):
            self.press(fishing_key, random.uniform(0.04, 0.08))
        elif action == "jump":
            self.press("SPACE", 0.06)
        elif action == "move_forward":
            self.press("W", 0.06)
        elif action == "move_back":
            self.press("S", 0.06)
        else:
            raise ValueError(f"Neznámá akce: {action}")
