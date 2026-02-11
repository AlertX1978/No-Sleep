#!/usr/bin/env python3
"""
No-Sleep USB Mouse Simulator
Sends REAL USB/HID-level mouse input events via Windows SendInput API.

This version ships with a futuristic control deck GUI, rich settings, and
pause/start/stop controls. It still supports a CLI mode via --cli.
"""

import argparse
import configparser
import ctypes
import math
import queue
import random
import signal
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    from tkinter.scrolledtext import ScrolledText
except ImportError:  # pragma: no cover - Tk may be missing in minimal envs
    tk = None
    ttk = None
    messagebox = None
    ScrolledText = None

def _get_app_dir() -> Path:
    """
    Directory treated as "app home" for persistent files (settings.ini).

    - Source run: folder containing this .py file.
    - PyInstaller/frozen: folder containing the executable.

    In one-file builds, `__file__` points inside a temporary extraction dir, so
    using it would make settings appear to "not apply" between runs.
    """

    if getattr(sys, "frozen", False) and getattr(sys, "executable", None):
        # When launched from `run_usb_simulator.bat` the CWD is typically the
        # project folder containing `nosleep_usb.py` and the user's settings.ini.
        # Prefer that location if detected; otherwise keep settings beside the EXE.
        cwd = Path.cwd()
        if (cwd / "nosleep_usb.py").exists() or (cwd / "settings.ini").exists():
            return cwd
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


APP_DIR = _get_app_dir()
SETTINGS_PATH = APP_DIR / "settings.ini"

# Windows API Constants
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000
INPUT_MOUSE = 0

# Default configuration for the simulator
DEFAULT_SETTINGS = {
    "interval_seconds": 30.0,
    "range_pixels": 50.0,
    "micro_enabled": True,
    "fidget_enabled": True,
    "overshoot_enabled": True,
    "micro_chance": 0.40,
    "fidget_chance": 0.06,
    "overshoot_chance": 0.30,
    "noise_level": 1.0,
    "speed_multiplier": 1.0,
    "interval_jitter": 0.20,
    "edge_padding": 50,
    "auto_start": True,
    "topmost": True,
    "language": "en",
}

TRANSLATIONS = {
    "en": {
        "title": "USB Mouse Simulator",
        "tagline": "Hardware-level movement with neon control deck",
        "control": "Control",
        "start": "Start",
        "pause": "Pause",
        "resume": "Resume",
        "stop": "Stop",
        "auto_start": "Auto-start on launch",
        "keep_on_top": "Keep window on top",
        "next_event_label": "Next event",
        "status_label": "Status",
        "live_feed": "Live feed",
        "interval_label": "Interval (seconds)",
        "range_label": "Movement range (px)",
        "speed_label": "Speed multiplier",
        "noise_label": "Noise / jitter",
        "jitter_label": "Interval randomness",
        "micro_chance_label": "Micro movement chance",
        "fidget_chance_label": "Fidget chance",
    "overshoot_chance_label": "Overshoot chance",
    "padding_label": "Edge padding",
    "micro_enabled_label": "Micro movements enabled",
    "fidget_enabled_label": "Fidgeting enabled",
    "overshoot_enabled_label": "Overshoot enabled",
    "timer_label": "Timer",
    "clock_label": "Clock",
    "coords_label": "Pointer",
    "apply_label": "Apply settings",
    "save_and_start_label": "Save + Apply + Start",
    "language_label": "Language",
},
    "es": {
        "title": "Simulador de Ratón USB",
        "tagline": "Movimiento a nivel hardware con panel de control neón",
        "control": "Control",
        "start": "Iniciar",
        "pause": "Pausar",
        "resume": "Reanudar",
        "stop": "Detener",
        "auto_start": "Autoarrancar al iniciar",
        "keep_on_top": "Mantener ventana al frente",
        "next_event_label": "Próximo evento",
        "status_label": "Estado",
        "live_feed": "Registro en vivo",
        "interval_label": "Intervalo (segundos)",
        "range_label": "Rango de movimiento (px)",
        "speed_label": "Multiplicador de velocidad",
        "noise_label": "Ruido / jitter",
        "jitter_label": "Aleatoriedad del intervalo",
        "micro_chance_label": "Prob. micro movimiento",
        "fidget_chance_label": "Prob. fidget",
    "overshoot_chance_label": "Prob. overshoot",
    "padding_label": "Margen al borde",
    "micro_enabled_label": "Micro movimientos activados",
    "fidget_enabled_label": "Fidget activado",
    "overshoot_enabled_label": "Overshoot activado",
    "timer_label": "Temporizador",
    "clock_label": "Reloj",
    "coords_label": "Puntero",
    "apply_label": "Aplicar ajustes",
    "save_and_start_label": "Guardar + Aplicar + Iniciar",
    "language_label": "Idioma",
},
}

LANG_NAMES = {"en": "English", "es": "Español"}


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]

    _anonymous_ = ("_input",)
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("_input", _INPUT),
    ]


class USBMouseSimulator:
    """Core simulator that sends hardware-level mouse input."""

    def __init__(
        self,
        on_log: Optional[Callable[[str], None]] = None,
        on_status: Optional[Callable[[str], None]] = None,
    ):
        self.on_log = on_log
        self.on_status = on_status

        self.running = False
        self.paused = False

        # Settings (loaded from file)
        self.move_interval = DEFAULT_SETTINGS["interval_seconds"]
        self.movement_range = DEFAULT_SETTINGS["range_pixels"]
        self.micro_enabled = DEFAULT_SETTINGS["micro_enabled"]
        self.fidget_enabled = DEFAULT_SETTINGS["fidget_enabled"]
        self.overshoot_enabled = DEFAULT_SETTINGS["overshoot_enabled"]
        self.micro_chance = DEFAULT_SETTINGS["micro_chance"]
        self.fidget_chance = DEFAULT_SETTINGS["fidget_chance"]
        self.overshoot_chance = DEFAULT_SETTINGS["overshoot_chance"]
        self.noise_level = DEFAULT_SETTINGS["noise_level"]
        self.speed_multiplier = DEFAULT_SETTINGS["speed_multiplier"]
        self.interval_jitter = DEFAULT_SETTINGS["interval_jitter"]
        self.edge_padding = DEFAULT_SETTINGS["edge_padding"]
        self.auto_start = DEFAULT_SETTINGS["auto_start"]
        self.topmost_preference = DEFAULT_SETTINGS["topmost"]
        self.language = DEFAULT_SETTINGS["language"]

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._load_settings()

        # Get screen dimensions (primary + virtual screen for multi-monitor)
        self.screen_width = ctypes.windll.user32.GetSystemMetrics(0)
        self.screen_height = ctypes.windll.user32.GetSystemMetrics(1)
        self.virtual_left = ctypes.windll.user32.GetSystemMetrics(76)
        self.virtual_top = ctypes.windll.user32.GetSystemMetrics(77)
        self.virtual_width = ctypes.windll.user32.GetSystemMetrics(78)
        self.virtual_height = ctypes.windll.user32.GetSystemMetrics(79)
        self.virtual_right = self.virtual_left + self.virtual_width - 1
        self.virtual_bottom = self.virtual_top + self.virtual_height - 1
        self._manual_override_until = 0.0

        self.log_message(
            f"Screen size: {self.screen_width}x{self.screen_height} | "
            f"Virtual: {self.virtual_width}x{self.virtual_height} @ ({self.virtual_left},{self.virtual_top})"
        )
        self.log_message("USB Mouse Simulator initialized (hardware-level input)")

    # -------- Settings helpers -------- #
    def log_message(self, message: str) -> None:
        """Print timestamped message and forward to GUI log if present."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        text = f"[{timestamp}] {message}"
        print(text)
        if self.on_log:
            try:
                self.on_log(text)
            except Exception:
                # Do not let GUI logging failures stop the simulator
                pass

    def _notify_status(self) -> None:
        """Push status updates to the GUI."""
        if not self.on_status:
            return
        status = "running"
        if not self.running:
            status = "stopped"
        elif self.paused:
            status = "paused"
        try:
            self.on_status(status)
        except Exception:
            pass

    def _safe_getfloat(
        self,
        config: configparser.ConfigParser,
        section: str,
        option: str,
        fallback: float,
        minimum: Optional[float] = None,
        maximum: Optional[float] = None,
    ) -> float:
        """Read float from config with validation and fallback."""
        try:
            value = config.getfloat(section, option, fallback=fallback)
            if minimum is not None:
                value = max(minimum, value)
            if maximum is not None:
                value = min(maximum, value)
            return value
        except (ValueError, TypeError):
            self.log_message(f"Ignoring invalid value for '{option}' in settings.ini")
            return fallback

    def _safe_getbool(
        self,
        config: configparser.ConfigParser,
        section: str,
        option: str,
        fallback: bool,
    ) -> bool:
        """Read boolean from config with validation and fallback."""
        try:
            return config.getboolean(section, option, fallback=fallback)
        except (ValueError, TypeError):
            self.log_message(f"Ignoring invalid value for '{option}' in settings.ini")
            return fallback

    def _load_settings(self) -> None:
        """Load settings from disk, creating the file if missing."""
        config = configparser.ConfigParser()
        values = dict(DEFAULT_SETTINGS)

        if SETTINGS_PATH.exists():
            config.read(SETTINGS_PATH)
            if config.has_section("settings"):
                values["interval_seconds"] = self._safe_getfloat(
                    config, "settings", "interval_seconds", values["interval_seconds"], minimum=1, maximum=7200
                )
                values["range_pixels"] = self._safe_getfloat(
                    config, "settings", "range_pixels", values["range_pixels"], minimum=10, maximum=800
                )
                values["micro_enabled"] = self._safe_getbool(config, "settings", "micro_enabled", values["micro_enabled"])
                values["fidget_enabled"] = self._safe_getbool(config, "settings", "fidget_enabled", values["fidget_enabled"])
                values["overshoot_enabled"] = self._safe_getbool(config, "settings", "overshoot_enabled", values["overshoot_enabled"])
                values["micro_chance"] = self._safe_getfloat(
                    config, "settings", "micro_chance", values["micro_chance"], minimum=0, maximum=1
                )
                values["fidget_chance"] = self._safe_getfloat(
                    config, "settings", "fidget_chance", values["fidget_chance"], minimum=0, maximum=1
                )
                values["overshoot_chance"] = self._safe_getfloat(
                    config, "settings", "overshoot_chance", values["overshoot_chance"], minimum=0, maximum=1
                )
                values["noise_level"] = self._safe_getfloat(
                    config, "settings", "noise_level", values["noise_level"], minimum=0, maximum=4
                )
                values["speed_multiplier"] = self._safe_getfloat(
                    config, "settings", "speed_multiplier", values["speed_multiplier"], minimum=0.2, maximum=3.0
                )
                values["interval_jitter"] = self._safe_getfloat(
                    config, "settings", "interval_jitter", values["interval_jitter"], minimum=0, maximum=0.8
                )
                values["edge_padding"] = int(
                    self._safe_getfloat(config, "settings", "edge_padding", values["edge_padding"], minimum=0, maximum=400)
                )
                values["auto_start"] = self._safe_getbool(config, "settings", "auto_start", values["auto_start"])
                values["topmost"] = self._safe_getbool(config, "settings", "topmost", values["topmost"])
                lang_value = config.get("settings", "language", fallback=values["language"]).lower()
                if lang_value not in TRANSLATIONS:
                    lang_value = values["language"]
                values["language"] = lang_value
        else:
            config["settings"] = {}

        self.move_interval = values["interval_seconds"]
        self.movement_range = values["range_pixels"]
        self.micro_enabled = values["micro_enabled"]
        self.fidget_enabled = values["fidget_enabled"]
        self.overshoot_enabled = values["overshoot_enabled"]
        self.micro_chance = values["micro_chance"]
        self.fidget_chance = values["fidget_chance"]
        self.overshoot_chance = values["overshoot_chance"]
        self.noise_level = values["noise_level"]
        self.speed_multiplier = values["speed_multiplier"]
        self.interval_jitter = values["interval_jitter"]
        self.edge_padding = values["edge_padding"]
        self.auto_start = values["auto_start"]
        self.topmost_preference = values["topmost"]
        self.language = values["language"]

        self._write_settings(existing_config=config)

    def _write_settings(self, existing_config: Optional[configparser.ConfigParser] = None) -> None:
        """Persist all settings to settings.ini."""
        config = existing_config or configparser.ConfigParser()
        if not config.has_section("settings"):
            config["settings"] = {}

        config["settings"]["interval_seconds"] = f"{self.move_interval:.2f}"
        config["settings"]["range_pixels"] = f"{self.movement_range:.2f}"
        config["settings"]["micro_enabled"] = str(self.micro_enabled)
        config["settings"]["fidget_enabled"] = str(self.fidget_enabled)
        config["settings"]["overshoot_enabled"] = str(self.overshoot_enabled)
        config["settings"]["micro_chance"] = f"{self.micro_chance:.2f}"
        config["settings"]["fidget_chance"] = f"{self.fidget_chance:.2f}"
        config["settings"]["overshoot_chance"] = f"{self.overshoot_chance:.2f}"
        config["settings"]["noise_level"] = f"{self.noise_level:.2f}"
        config["settings"]["speed_multiplier"] = f"{self.speed_multiplier:.2f}"
        config["settings"]["interval_jitter"] = f"{self.interval_jitter:.2f}"
        config["settings"]["edge_padding"] = str(self.edge_padding)
        config["settings"]["auto_start"] = str(self.auto_start)
        config["settings"]["topmost"] = str(self.topmost_preference)
        config["settings"]["language"] = self.language

        with SETTINGS_PATH.open("w", encoding="utf-8") as f:
            config.write(f)

    def _snapshot_settings(self) -> dict:
        """Return a thread-safe snapshot of the current settings."""
        with self._lock:
            return {
                "move_interval": self.move_interval,
                "movement_range": self.movement_range,
                "micro_enabled": self.micro_enabled,
                "fidget_enabled": self.fidget_enabled,
                "overshoot_enabled": self.overshoot_enabled,
                "micro_chance": self.micro_chance,
                "fidget_chance": self.fidget_chance,
                "overshoot_chance": self.overshoot_chance,
                "noise_level": self.noise_level,
                "speed_multiplier": self.speed_multiplier,
                "interval_jitter": self.interval_jitter,
                "edge_padding": self.edge_padding,
                "language": self.language,
            }

    # -------- Windows input helpers -------- #
    def get_cursor_pos(self):
        """Get current cursor position using Windows API."""
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def _normalize_absolute(self, x: int, y: int) -> tuple[int, int]:
        """Normalize pixel coordinates to absolute SendInput range (0-65535)."""
        # Clamp to virtual screen bounds (supports multi-monitor with negative coords)
        x = max(self.virtual_left, min(self.virtual_right, x))
        y = max(self.virtual_top, min(self.virtual_bottom, y))

        width = max(1, self.virtual_width - 1)
        height = max(1, self.virtual_height - 1)

        norm_x = int((x - self.virtual_left) * 65535 / width)
        norm_y = int((y - self.virtual_top) * 65535 / height)
        return norm_x, norm_y

    def send_mouse_input(self, dx, dy, absolute=False):
        """
        Send REAL mouse input event via Windows SendInput API.

        Args:
            dx: X movement (relative) or position (absolute)
            dy: Y movement (relative) or position (absolute)
            absolute: If True, use absolute positioning
        """
        if absolute:
            dx, dy = self._normalize_absolute(int(dx), int(dy))
            flags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
            if (
                self.virtual_left != 0
                or self.virtual_top != 0
                or self.virtual_width != self.screen_width
                or self.virtual_height != self.screen_height
            ):
                flags |= MOUSEEVENTF_VIRTUALDESK
        else:
            flags = MOUSEEVENTF_MOVE

        mouse_input = MOUSEINPUT(
            dx=dx,
            dy=dy,
            mouseData=0,
            dwFlags=flags,
            time=0,
            dwExtraInfo=None,
        )

        input_struct = INPUT(type=INPUT_MOUSE)
        input_struct.mi = mouse_input

        result = ctypes.windll.user32.SendInput(
            1,
            ctypes.byref(input_struct),
            ctypes.sizeof(INPUT),
        )
        return result

    # -------- Movement generation -------- #
    def bezier_curve(self, p0, p1, p2, p3, num_points=100):
        """Generate points along a cubic Bezier curve."""
        points = []
        for i in range(num_points + 1):
            t = i / num_points
            x = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t**2 * p2[0] + t**3 * p3[0]
            y = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t**2 * p2[1] + t**3 * p3[1]
            points.append((x, y))
        return points

    def move_mouse_with_usb_signals(self) -> bool:
        """Move mouse using REAL USB-level input events."""
        settings = self._snapshot_settings()
        current_x, current_y = self.get_cursor_pos()

        # Generate random target position
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(10, settings["movement_range"])

        new_x = current_x + int(distance * math.cos(angle))
        new_y = current_y + int(distance * math.sin(angle))

        padding = settings["edge_padding"]
        min_x = self.virtual_left + padding
        max_x = self.virtual_right - padding
        min_y = self.virtual_top + padding
        max_y = self.virtual_bottom - padding
        new_x = max(min_x, min(max_x, new_x))
        new_y = max(min_y, min(max_y, new_y))

        # Generate Bezier curve for natural movement
        mid_x = (current_x + new_x) / 2
        mid_y = (current_y + new_y) / 2
        dist = math.sqrt((new_x - current_x) ** 2 + (new_y - current_y) ** 2)
        offset = dist * 0.2

        cp1_x = current_x * 0.7 + mid_x * 0.3 + random.uniform(-offset, offset)
        cp1_y = current_y * 0.7 + mid_y * 0.3 + random.uniform(-offset, offset)
        cp2_x = mid_x * 0.3 + new_x * 0.7 + random.uniform(-offset, offset)
        cp2_y = mid_y * 0.3 + new_y * 0.7 + random.uniform(-offset, offset)

        num_points = max(int(dist / 2), 30)
        points = self.bezier_curve(
            (current_x, current_y),
            (cp1_x, cp1_y),
            (cp2_x, cp2_y),
            (new_x, new_y),
            num_points,
        )

        base_duration = (0.3 + (dist / 800.0)) / max(settings["speed_multiplier"], 0.2)

        self.log_message(f"Sending USB signals from ({current_x}, {current_y}) to ({new_x}, {new_y})")

        last_sent = (current_x, current_y)
        user_override = False
        override_threshold = 8

        for i, (x, y) in enumerate(points):
            if not self.running or self._stop_event.is_set():
                break

            if i > 0:
                actual_x, actual_y = self.get_cursor_pos()
                if (actual_x - last_sent[0]) ** 2 + (actual_y - last_sent[1]) ** 2 > override_threshold**2:
                    self._manual_override_until = time.time() + 2.0
                    self.log_message("User moved mouse - pausing movement")
                    user_override = True
                    break

            progress = i / max(len(points) - 1, 1)

            # Add noise for realism
            noise_factor = math.sin(progress * math.pi) * settings["noise_level"]
            if noise_factor:
                x += random.uniform(-1, 1) * noise_factor
                y += random.uniform(-1, 1) * noise_factor

            self.send_mouse_input(int(x), int(y), absolute=True)
            last_sent = (int(x), int(y))

            if i < len(points) - 1:
                base_delay = base_duration / len(points)
                speed_factor = 1.0 + math.sin(progress * math.pi) * 0.3
                delay = base_delay * speed_factor * random.uniform(0.8, 1.2)

                if random.random() < 0.05:
                    delay += random.uniform(0.01, 0.03)

                time.sleep(max(0.001, delay))

        if (
            settings["overshoot_enabled"]
            and random.random() < settings["overshoot_chance"]
            and self.running
            and not self._stop_event.is_set()
            and not user_override
        ):
            overshoot_x = new_x + random.randint(-3, 3)
            overshoot_y = new_y + random.randint(-3, 3)
            self.send_mouse_input(overshoot_x, overshoot_y, absolute=True)
            time.sleep(random.uniform(0.02, 0.05))
            self.send_mouse_input(new_x, new_y, absolute=True)

        if user_override:
            self.log_message("Movement cancelled due to user override")
            return False

        self.log_message("✓ USB input signals sent successfully")
        return True

    def perform_micro_movement(self):
        """Perform tiny USB-level micro-movement."""
        settings = self._snapshot_settings()
        if not settings["micro_enabled"]:
            return
        micro_dx = random.randint(-3, 3)
        micro_dy = random.randint(-3, 3)
        self.send_mouse_input(micro_dx, micro_dy, absolute=False)

    def movement_loop(self):
        """Main movement loop with USB-level input."""
        self.log_message("USB Mouse Simulator started - sending REAL hardware signals")
        self._notify_status()

        while self.running and not self._stop_event.is_set():
            if not self.paused:
                try:
                    settings = self._snapshot_settings()
                    if time.time() < self._manual_override_until:
                        time.sleep(0.25)
                        continue

                    completed = self.move_mouse_with_usb_signals()
                    if not completed:
                        time.sleep(0.25)
                        continue

                    if settings["micro_enabled"] and random.random() < settings["micro_chance"]:
                        time.sleep(random.uniform(0.1, 0.5))
                        self.perform_micro_movement()
                        self.log_message("Micro USB signal sent")

                    next_interval = settings["move_interval"]
                    jitter = settings["interval_jitter"]
                    next_interval *= random.uniform(max(0.2, 1 - jitter), 1 + jitter)
                    self.log_message(f"Next USB signal in {next_interval:.1f} seconds")

                    sleep_time = 0
                    while sleep_time < next_interval and self.running and not self._stop_event.is_set():
                        if (
                            settings["fidget_enabled"]
                            and random.random() < settings["fidget_chance"]
                            and sleep_time > 2
                        ):
                            self.perform_micro_movement()
                            self.log_message("Fidget micro-move sent")

                        time.sleep(0.5)
                        sleep_time += 0.5

                except Exception as exc:
                    self.log_message(f"Error: {exc}")
                    time.sleep(1)
            else:
                time.sleep(0.25)

        self._notify_status()
        self.log_message("Movement loop exited")

    # -------- Public controls -------- #
    def start(self) -> None:
        """Start the USB mouse simulation."""
        if self.running:
            self.log_message("Already running")
            return

        self.running = True
        self.paused = False
        self._stop_event.clear()

        self.movement_thread = threading.Thread(target=self.movement_loop, daemon=True)
        self.movement_thread.start()
        self._notify_status()

    def stop(self) -> None:
        """Stop the USB mouse simulation."""
        if not self.running:
            self.log_message("Already stopped")
            return

        self.log_message("Stopping USB simulation...")
        self.running = False
        self._stop_event.set()

        if hasattr(self, "movement_thread"):
            self.movement_thread.join(timeout=2)

        self._notify_status()
        self.log_message("USB simulation stopped")

    def pause(self) -> None:
        """Pause/unpause the simulation."""
        if not self.running:
            self.log_message("Cannot pause - simulation not running")
            return

        self.paused = not self.paused
        status = "paused" if self.paused else "resumed"
        self.log_message(f"USB simulation {status}")
        self._notify_status()

    def update_settings(
        self,
        *,
        interval_seconds: Optional[float] = None,
        range_pixels: Optional[float] = None,
        micro_enabled: Optional[bool] = None,
        fidget_enabled: Optional[bool] = None,
        overshoot_enabled: Optional[bool] = None,
        micro_chance: Optional[float] = None,
        fidget_chance: Optional[float] = None,
        overshoot_chance: Optional[float] = None,
        noise_level: Optional[float] = None,
        speed_multiplier: Optional[float] = None,
        interval_jitter: Optional[float] = None,
        edge_padding: Optional[int] = None,
        auto_start: Optional[bool] = None,
        topmost: Optional[bool] = None,
        language: Optional[str] = None,
    ) -> None:
        """Update runtime settings and persist them."""
        with self._lock:
            if interval_seconds is not None:
                self.move_interval = max(1.0, float(interval_seconds))
            if range_pixels is not None:
                self.movement_range = max(10.0, float(range_pixels))
            if micro_enabled is not None:
                self.micro_enabled = bool(micro_enabled)
            if fidget_enabled is not None:
                self.fidget_enabled = bool(fidget_enabled)
            if overshoot_enabled is not None:
                self.overshoot_enabled = bool(overshoot_enabled)
            if micro_chance is not None:
                self.micro_chance = max(0.0, min(1.0, float(micro_chance)))
            if fidget_chance is not None:
                self.fidget_chance = max(0.0, min(1.0, float(fidget_chance)))
            if overshoot_chance is not None:
                self.overshoot_chance = max(0.0, min(1.0, float(overshoot_chance)))
            if noise_level is not None:
                self.noise_level = max(0.0, min(4.0, float(noise_level)))
            if speed_multiplier is not None:
                self.speed_multiplier = max(0.2, min(3.0, float(speed_multiplier)))
            if interval_jitter is not None:
                self.interval_jitter = max(0.0, min(0.8, float(interval_jitter)))
            if edge_padding is not None:
                self.edge_padding = max(0, int(edge_padding))
            if auto_start is not None:
                self.auto_start = bool(auto_start)
            if topmost is not None:
                self.topmost_preference = bool(topmost)
            if language is not None:
                lang_code = language.lower()
                if lang_code in TRANSLATIONS:
                    self.language = lang_code

        self._write_settings()
        self._notify_status()

    @property
    def status_text(self) -> str:
        """Human readable status string."""
        if self.running and self.paused:
            return "paused"
        if self.running:
            return "running"
        return "stopped"


# -------- CLI fallback -------- #
def print_help():
    """Print usage instructions for CLI mode."""
    print("\n=== USB Mouse Simulator ===")
    print("Sends REAL hardware-level mouse input via Windows SendInput API")
    print("\nCommands:")
    print("  start    - Start USB simulation")
    print("  stop     - Stop USB simulation")
    print("  pause    - Pause/resume")
    print("  status   - Show current status")
    print("  interval <seconds> - Set movement interval")
    print("  range <pixels>     - Set movement range")
    print("  micro <0-1>        - Set micro movement chance")
    print("  fidget <0-1>       - Set fidget chance")
    print("  overshoot <0-1>    - Set overshoot chance")
    print("  help     - Show this help")
    print("  quit     - Exit application")
    print("\nPress Ctrl+C to exit at any time")


def run_cli(simulator: USBMouseSimulator, start_immediately: bool = True) -> int:
    """Run the legacy terminal interface."""
    print("=" * 60)
    print("🖱️  USB MOUSE SIMULATOR (Hardware-Level Input)")
    print("=" * 60)
    print("Initializing Windows SendInput API...")

    print_help()

    if start_immediately:
        print("\n🚀 Auto-starting USB simulation...")
        print("This will send REAL hardware input signals")
        simulator.start()
    else:
        print("\nStart when ready with 'start'")

    while True:
        try:
            command = input("\nEnter command (help for options): ").strip().lower()

            if command == "start":
                simulator.start()
            elif command == "stop":
                simulator.stop()
            elif command == "pause":
                simulator.pause()
            elif command == "status":
                status = simulator.status_text
                print(f"Status: {status}")
                snap = simulator._snapshot_settings()
                print(f"Interval: {snap['move_interval']:.1f}s, Range: {snap['movement_range']:.0f}px")
                print(f"Micro chance: {snap['micro_chance']:.2f}, Fidget chance: {snap['fidget_chance']:.2f}")
                print("Using: Windows SendInput API (Real USB-level input)")
            elif command.startswith("interval "):
                try:
                    seconds = float(command.split()[1])
                    simulator.update_settings(interval_seconds=seconds)
                except (IndexError, ValueError):
                    print("Usage: interval <seconds>")
            elif command.startswith("range "):
                try:
                    pixels = float(command.split()[1])
                    simulator.update_settings(range_pixels=pixels)
                except (IndexError, ValueError):
                    print("Usage: range <pixels>")
            elif command.startswith("micro "):
                try:
                    chance = float(command.split()[1])
                    simulator.update_settings(micro_chance=chance)
                except (IndexError, ValueError):
                    print("Usage: micro <0-1>")
            elif command.startswith("fidget "):
                try:
                    chance = float(command.split()[1])
                    simulator.update_settings(fidget_chance=chance)
                except (IndexError, ValueError):
                    print("Usage: fidget <0-1>")
            elif command.startswith("overshoot "):
                try:
                    chance = float(command.split()[1])
                    simulator.update_settings(overshoot_chance=chance)
                except (IndexError, ValueError):
                    print("Usage: overshoot <0-1>")
            elif command == "help":
                print_help()
            elif command in ["quit", "exit", "q"]:
                break
            else:
                print("Unknown command. Type 'help' for options.")

        except EOFError:
            break
        except KeyboardInterrupt:
            break
        except Exception as exc:
            print(f"Error: {exc}")

    simulator.stop()
    print("Goodbye!")
    return 0


# -------- GUI layer -------- #
class SimulatorGUI:
    """Neon-inspired control deck for the USB simulator."""

    def __init__(self, simulator: USBMouseSimulator, force_no_autostart: bool = False):
        if tk is None or ttk is None or ScrolledText is None:
            raise RuntimeError("Tkinter is required for the GUI but is not available on this system.")

        self.simulator = simulator
        self.force_no_autostart = force_no_autostart
        self.log_queue: queue.Queue[str] = queue.Queue()

        # Rewire logging to the GUI queue
        self.simulator.on_log = self.log_queue.put
        self.simulator.on_status = self.on_status_update

        self.root = tk.Tk()
        self.root.title("USB Mouse Simulator — Futuristic Control Deck")
        self.root.geometry("940x680")
        self.root.configure(bg="#060a16")
        self.root.minsize(900, 640)

        self.interval_var = tk.DoubleVar(value=self.simulator.move_interval)
        self.range_var = tk.DoubleVar(value=self.simulator.movement_range)
        self.speed_var = tk.DoubleVar(value=self.simulator.speed_multiplier)
        self.noise_var = tk.DoubleVar(value=self.simulator.noise_level)
        self.jitter_var = tk.DoubleVar(value=self.simulator.interval_jitter)
        self.micro_chance_var = tk.DoubleVar(value=self.simulator.micro_chance)
        self.fidget_chance_var = tk.DoubleVar(value=self.simulator.fidget_chance)
        self.overshoot_chance_var = tk.DoubleVar(value=self.simulator.overshoot_chance)
        self.padding_var = tk.IntVar(value=self.simulator.edge_padding)

        self.micro_enabled_var = tk.BooleanVar(value=self.simulator.micro_enabled)
        self.fidget_enabled_var = tk.BooleanVar(value=self.simulator.fidget_enabled)
        self.overshoot_enabled_var = tk.BooleanVar(value=self.simulator.overshoot_enabled)
        self.auto_start_var = tk.BooleanVar(value=self.simulator.auto_start and not force_no_autostart)
        self.topmost_var = tk.BooleanVar(value=self.simulator.topmost_preference)
        self.language_var = tk.StringVar(
            value=self.simulator.language if self.simulator.language in TRANSLATIONS else "en"
        )
        self.toggle_vars = {
            "micro": self.micro_enabled_var,
            "fidget": self.fidget_enabled_var,
            "overshoot": self.overshoot_enabled_var,
        }

        self.status_var = tk.StringVar(value=self.simulator.status_text)
        self.next_action_var = tk.StringVar(value="Idle")
        self.timer_var = tk.StringVar(value="00:00:00")
        self.clock_var = tk.StringVar(value=time.strftime("%H:%M:%S"))
        self.coords_var = tk.StringVar(value="0, 0")

        self.launch_time = time.time()
        self.sim_started_at: Optional[float] = None

        self.dependent_frames = {}
        self._grid_rows = {}

        self._init_text_vars()
        self._setup_style()
        self._build_layout()
        self._sync_dependent_visibility()

        self.root.after(150, self._process_log_queue)
        self.root.after(750, self._refresh_status_text)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        if self.topmost_var.get():
            self.root.attributes("-topmost", True)

        if self.auto_start_var.get():
            self.start_simulation()

    def _setup_style(self):
        """Configure ttk styles for a futuristic neon look."""
        style = ttk.Style()
        style.theme_use("clam")

        bg = "#060a16"
        panel = "#0b1229"
        accent = "#18e0c4"
        danger = "#ff4d6d"
        text = "#d7e7ff"

        self.colors = {
            "bg": bg,
            "panel": panel,
            "accent": accent,
            "accent2": "#7c5dff",
            "danger": danger,
            "text": text,
            "muted": "#8ea3c0",
        }

        style.configure(".", background=bg, foreground=text, font=("Bahnschrift SemiLight", 11))
        style.configure("Card.TFrame", background=panel, relief="flat")
        style.configure("Title.TLabel", background=bg, foreground=text, font=("Bahnschrift SemiBold", 22))
        style.configure("Muted.TLabel", background=bg, foreground=self.colors["muted"], font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background=panel, foreground=text, font=("Bahnschrift SemiBold", 12))
        style.configure(
            "Accent.TButton",
            background=accent,
            foreground="#051126",
            font=("Bahnschrift SemiBold", 11),
            padding=10,
            borderwidth=0,
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#32f1d8")],
            relief=[("pressed", "flat")],
        )
        style.configure(
            "Ghost.TButton",
            background=panel,
            foreground=text,
            font=("Bahnschrift SemiBold", 11),
            padding=10,
        )
        style.map(
            "Ghost.TButton",
            background=[("active", "#101a35")],
            foreground=[("active", text)],
        )
        style.configure(
            "Danger.TButton",
            background=danger,
            foreground="#0b1229",
            font=("Bahnschrift SemiBold", 11),
            padding=10,
        )
        style.map(
            "Danger.TButton",
            background=[("active", "#ff7088")],
        )
        style.configure(
            "Neon.Horizontal.TScale",
            background=panel,
            troughcolor="#0f1936",
        )
        style.configure(
            "Neon.TCheckbutton",
            background=panel,
            foreground=text,
            font=("Segoe UI", 10, "bold"),
        )

    def _init_text_vars(self):
        """Initialize StringVars used for translations."""
        self.text_vars = {
            key: tk.StringVar(value=TRANSLATIONS["en"].get(key, key))
            for key in TRANSLATIONS["en"]
        }
        # Apply current language immediately
        self._apply_language_vars()

    def _t(self, key: str) -> str:
        """Translate UI strings with graceful fallback."""
        lang = self.language_var.get()
        lang_map = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
        return lang_map.get(key, TRANSLATIONS["en"].get(key, key))

    def _apply_language_vars(self):
        """Push current language into all tracked StringVars."""
        for key, var in self.text_vars.items():
            var.set(self._t(key))

    def _build_layout(self):
        """Compose the GUI layout with scrolling and responsive sizing."""
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(self.root, bg=self.colors["bg"], highlightthickness=0)
        self.v_scroll = ttk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.v_scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.v_scroll.grid(row=0, column=1, sticky="ns")

        self.content = ttk.Frame(self.canvas, style="Card.TFrame")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        self.content.bind("<Configure>", lambda _: self._on_content_configure())
        self.canvas.bind("<Configure>", lambda _: self._on_canvas_configure())
        self._bind_mousewheel(self.canvas)

        header = ttk.Frame(self.content, style="Card.TFrame", padding=(16, 14, 16, 10))
        header.pack(fill="x", padx=16, pady=(14, 10))

        title_row = ttk.Frame(header, style="Card.TFrame")
        title_row.pack(fill="x", pady=(0, 10))
        title_row.columnconfigure(0, weight=1)

        title_left = ttk.Frame(title_row, style="Card.TFrame")
        title_left.grid(row=0, column=0, sticky="w")
        ttk.Label(title_left, textvariable=self.text_vars["title"], style="Title.TLabel").pack(side="left")
        ttk.Label(title_left, textvariable=self.text_vars["tagline"], style="Muted.TLabel").pack(
            side="left", padx=(12, 0)
        )

        title_right = ttk.Frame(title_row, style="Card.TFrame")
        title_right.grid(row=0, column=1, sticky="e")

        lang_frame = ttk.Frame(title_right, style="Card.TFrame")
        lang_frame.pack(side="right", padx=(0, 12))
        ttk.Label(lang_frame, textvariable=self.text_vars["language_label"], style="Muted.TLabel").pack(side="left", padx=(0, 6))
        self.language_select = ttk.Combobox(
            lang_frame,
            state="readonly",
            values=[LANG_NAMES[k] for k in TRANSLATIONS],
            width=12,
        )
        self.language_select.set(LANG_NAMES.get(self.language_var.get(), LANG_NAMES["en"]))
        self.language_select.bind("<<ComboboxSelected>>", self.on_language_change)
        self.language_select.pack(side="left")

        status_block = ttk.Frame(title_right, style="Card.TFrame")
        status_block.pack(side="right")
        self.status_canvas = tk.Canvas(status_block, width=16, height=16, bg=self.colors["panel"], highlightthickness=0)
        self.status_canvas.pack(side="left", padx=(0, 6))
        self.status_dot = self.status_canvas.create_oval(3, 3, 13, 13, fill=self.colors["danger"], outline="")
        self.status_label = ttk.Label(status_block, textvariable=self.status_var, style="CardTitle.TLabel")
        self.status_label.pack(side="left")

        metrics = ttk.Frame(header, style="Card.TFrame")
        metrics.pack(fill="x", pady=(6, 0))
        for col, (label_key, value_var) in enumerate(
            [
                ("timer_label", self.timer_var),
                ("clock_label", self.clock_var),
                ("coords_label", self.coords_var),
            ]
        ):
            cell = ttk.Frame(metrics, style="Card.TFrame")
            cell.grid(row=0, column=col, sticky="w", padx=(0 if col == 0 else 12, 0))
            ttk.Label(cell, textvariable=self.text_vars[label_key], style="Muted.TLabel").pack(anchor="w")
            ttk.Label(cell, textvariable=value_var, style="CardTitle.TLabel").pack(anchor="w")

        control_frame = ttk.Frame(self.content, style="Card.TFrame", padding=14)
        control_frame.pack(fill="x", padx=16, pady=(0, 10))

        ttk.Label(control_frame, textvariable=self.text_vars["control"], style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")

        btns = ttk.Frame(control_frame, style="Card.TFrame")
        btns.grid(row=1, column=0, sticky="w", pady=(6, 0))

        self.start_text_var = tk.StringVar(value=self._t("start"))
        self.pause_text_var = tk.StringVar(value=self._t("pause"))
        self.stop_text_var = tk.StringVar(value=self._t("stop"))

        ttk.Button(btns, textvariable=self.start_text_var, style="Accent.TButton", command=self.start_simulation).pack(
            side="left", padx=6
        )
        self.pause_btn = ttk.Button(btns, textvariable=self.pause_text_var, style="Ghost.TButton", command=self.toggle_pause)
        self.pause_btn.pack(side="left", padx=6)
        ttk.Button(btns, textvariable=self.stop_text_var, style="Danger.TButton", command=self.stop_simulation).pack(
            side="left", padx=6
        )

        toggles = ttk.Frame(control_frame, style="Card.TFrame")
        toggles.grid(row=1, column=1, sticky="e", padx=(20, 0))

        ttk.Checkbutton(
            toggles,
            textvariable=self.text_vars["auto_start"],
            variable=self.auto_start_var,
            style="Neon.TCheckbutton",
            command=self._persist_settings_only,
        ).pack(side="left", padx=8)
        ttk.Checkbutton(
            toggles,
            textvariable=self.text_vars["keep_on_top"],
            variable=self.topmost_var,
            style="Neon.TCheckbutton",
            command=self._toggle_topmost,
        ).pack(side="left", padx=8)

        info = ttk.Frame(self.content, style="Card.TFrame", padding=14)
        info.pack(fill="x", padx=16, pady=(0, 10))
        ttk.Label(info, textvariable=self.text_vars["next_event_label"], style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(info, textvariable=self.next_action_var, style="CardTitle.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Label(info, textvariable=self.text_vars["status_label"], style="Muted.TLabel").grid(row=0, column=1, sticky="w", padx=(20, 0))
        ttk.Label(info, textvariable=self.status_var, style="CardTitle.TLabel").grid(row=1, column=1, sticky="w", padx=(20, 0))

        settings_frame = ttk.Frame(self.content, style="Card.TFrame", padding=14)
        settings_frame.pack(fill="both", expand=False, padx=16, pady=(0, 10))

        left = ttk.Frame(settings_frame, style="Card.TFrame")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = ttk.Frame(settings_frame, style="Card.TFrame")
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        settings_frame.columnconfigure(0, weight=1)
        settings_frame.columnconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        toggles_frame = ttk.Frame(left, style="Card.TFrame")
        toggles_frame.grid(row=0, column=0, sticky="w", pady=(0, 6))
        ttk.Checkbutton(
            toggles_frame,
            textvariable=self.text_vars["micro_enabled_label"],
            variable=self.micro_enabled_var,
            style="Neon.TCheckbutton",
            command=lambda: self._on_toggle("micro"),
        ).grid(row=0, column=0, sticky="w", pady=2)
        ttk.Checkbutton(
            toggles_frame,
            textvariable=self.text_vars["fidget_enabled_label"],
            variable=self.fidget_enabled_var,
            style="Neon.TCheckbutton",
            command=lambda: self._on_toggle("fidget"),
        ).grid(row=1, column=0, sticky="w", pady=2)
        ttk.Checkbutton(
            toggles_frame,
            textvariable=self.text_vars["overshoot_enabled_label"],
            variable=self.overshoot_enabled_var,
            style="Neon.TCheckbutton",
            command=lambda: self._on_toggle("overshoot"),
        ).grid(row=2, column=0, sticky="w", pady=2)

        self._grid_rows[left] = 1
        self._grid_rows[right] = 0

        self.dependent_frames["micro"] = self._add_slider(left, "micro_chance_label", self.micro_chance_var, 0, 1.0, step=0.02, fmt="{:.2f}")
        self.dependent_frames["fidget"] = self._add_slider(left, "fidget_chance_label", self.fidget_chance_var, 0, 0.6, step=0.02, fmt="{:.2f}")
        self.dependent_frames["overshoot"] = self._add_slider(left, "overshoot_chance_label", self.overshoot_chance_var, 0, 0.9, step=0.02, fmt="{:.2f}")

        self._add_slider(right, "interval_label", self.interval_var, 1, 180, step=1, fmt="{:.0f}s")
        self._add_slider(right, "range_label", self.range_var, 10, 600, step=5, fmt="{:.0f}px")
        self._add_slider(right, "speed_label", self.speed_var, 0.3, 2.5, step=0.05, fmt="{:.2f}x")
        self._add_slider(right, "noise_label", self.noise_var, 0, 3.0, step=0.05, fmt="{:.2f}")
        self._add_slider(right, "jitter_label", self.jitter_var, 0, 0.6, step=0.01, fmt="{:.2f}")
        self._add_slider(right, "padding_label", self.padding_var, 0, 200, step=2, fmt="{:.0f}px")

        apply_row = ttk.Frame(self.content, style="Card.TFrame", padding=14)
        apply_row.pack(fill="x", padx=16, pady=(0, 10))
        ttk.Button(apply_row, textvariable=self.text_vars["apply_label"], style="Accent.TButton", command=self.apply_settings).pack(
            side="left"
        )
        ttk.Button(
            apply_row, textvariable=self.text_vars["save_and_start_label"], style="Ghost.TButton", command=self.apply_and_start
        ).pack(side="left", padx=(10, 0))

        log_frame = ttk.Frame(self.content, style="Card.TFrame", padding=14)
        log_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        ttk.Label(log_frame, textvariable=self.text_vars["live_feed"], style="CardTitle.TLabel").pack(anchor="w")
        self.log_widget = ScrolledText(
            log_frame,
            height=10,
            bg="#050c1c",
            fg=self.colors["text"],
            insertbackground=self.colors["accent"],
            relief="flat",
            font=("JetBrains Mono", 10),
            wrap="word",
        )
        self.log_widget.pack(fill="both", expand=True, pady=(8, 0))
        self.log_widget.configure(state="disabled")

    def _on_content_configure(self):
        """Keep scroll region in sync with content size."""
        if not hasattr(self, "canvas"):
            return
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.canvas.itemconfigure(self.canvas_window, width=self.canvas.winfo_width())

    def _on_canvas_configure(self):
        """Ensure content width tracks canvas width."""
        if not hasattr(self, "canvas"):
            return
        self.canvas.itemconfigure(self.canvas_window, width=self.canvas.winfo_width())

    def _on_mousewheel(self, event):
        """Smooth scrolling for mouse wheel (Windows and Linux)."""
        if not hasattr(self, "canvas"):
            return
        if event.num == 4:
            delta = -120
        elif event.num == 5:
            delta = 120
        else:
            delta = -1 * event.delta
        self.canvas.yview_scroll(int(delta / 120), "units")

    def _bind_mousewheel(self, widget):
        """Bind mousewheel events to a widget for scrolling."""
        widget.bind_all("<MouseWheel>", self._on_mousewheel)
        widget.bind_all("<Button-4>", self._on_mousewheel)
        widget.bind_all("<Button-5>", self._on_mousewheel)

    def _update_dependent_visibility(self, key: str):
        """Show or hide sliders linked to optional features."""
        var = self.toggle_vars.get(key)
        frame = self.dependent_frames.get(key)
        if not var or frame is None:
            return
        if var.get():
            frame.grid()
        else:
            frame.grid_remove()
        self._on_content_configure()

    def _sync_dependent_visibility(self):
        """Apply visibility for all dependent controls."""
        for key in self.dependent_frames:
            self._update_dependent_visibility(key)

    def _on_toggle(self, key: str):
        """Handle checkbox toggles for optional features."""
        self._update_dependent_visibility(key)

    def on_language_change(self, _event=None):
        """Handle language selection changes."""
        display_value = self.language_select.get()
        code = next((k for k, v in LANG_NAMES.items() if v == display_value), "en")
        self.language_var.set(code)
        self.simulator.update_settings(language=code)
        self._apply_language_vars()
        self.start_text_var.set(self._t("start"))
        self.stop_text_var.set(self._t("stop"))
        self.pause_text_var.set(self._t("pause" if not self.simulator.paused else "resume"))
        self._update_status_indicator()

    def _add_slider(self, parent, label_key, variable, min_val, max_val, step=1, fmt="{:.0f}"):
        """Create a labeled slider with live value display."""
        row_index = self._grid_rows.get(parent, 0)
        frame = ttk.Frame(parent, style="Card.TFrame")
        frame.grid(row=row_index, column=0, sticky="ew", pady=6)
        self._grid_rows[parent] = row_index + 1

        row = ttk.Frame(frame, style="Card.TFrame")
        row.grid(row=0, column=0, sticky="ew")
        ttk.Label(row, textvariable=self.text_vars[label_key], style="CardTitle.TLabel").pack(side="left")
        value_label = ttk.Label(row, text=fmt.format(variable.get()), style="Muted.TLabel")
        value_label.pack(side="right")

        scale = ttk.Scale(
            frame,
            from_=min_val,
            to=max_val,
            orient="horizontal",
            variable=variable,
            command=lambda *_: value_label.config(text=fmt.format(variable.get())),
            style="Neon.Horizontal.TScale",
        )
        scale.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        scale.set(variable.get())
        frame.columnconfigure(0, weight=1)
        return frame

    def start_simulation(self):
        """Start the simulation."""
        was_running = self.simulator.running
        self.simulator.start()
        if not was_running and self.simulator.running:
            self.sim_started_at = time.time()
        self.status_var.set(self.simulator.status_text)
        self._update_status_indicator()

    def toggle_pause(self):
        """Pause or resume the simulation."""
        self.simulator.pause()
        self.status_var.set(self.simulator.status_text)
        self._update_status_indicator()

    def stop_simulation(self):
        """Stop the simulation."""
        self.simulator.stop()
        self.sim_started_at = None
        self.status_var.set(self.simulator.status_text)
        self._update_status_indicator()

    def _persist_settings_only(self):
        """Save settings without restarting."""
        self.apply_settings(start_after=False)

    def apply_and_start(self):
        """Apply settings then start the simulator."""
        self.apply_settings(start_after=True)

    def apply_settings(self, start_after: bool = False):
        """Apply values from the GUI into the simulator and optionally start."""
        self.simulator.update_settings(
            interval_seconds=self.interval_var.get(),
            range_pixels=self.range_var.get(),
            micro_enabled=self.micro_enabled_var.get(),
            fidget_enabled=self.fidget_enabled_var.get(),
            overshoot_enabled=self.overshoot_enabled_var.get(),
            micro_chance=self.micro_chance_var.get(),
            fidget_chance=self.fidget_chance_var.get(),
            overshoot_chance=self.overshoot_chance_var.get(),
            noise_level=self.noise_var.get(),
            speed_multiplier=self.speed_var.get(),
            interval_jitter=self.jitter_var.get(),
            edge_padding=self.padding_var.get(),
            auto_start=self.auto_start_var.get(),
            topmost=self.topmost_var.get(),
            language=self.language_var.get(),
        )

        if self.topmost_var.get():
            self.root.attributes("-topmost", True)
        else:
            self.root.attributes("-topmost", False)

        self.status_var.set(self.simulator.status_text)
        self._update_status_indicator()
        self._sync_dependent_visibility()

        if start_after:
            self.start_simulation()

    def _toggle_topmost(self):
        """Keep the window pinned if requested."""
        self.root.attributes("-topmost", bool(self.topmost_var.get()))
        self._persist_settings_only()

    def _update_status_indicator(self):
        """Update the LED indicator and pause button text."""
        status = self.simulator.status_text
        color = self.colors["danger"]
        if status == "running":
            color = self.colors["accent"]
        elif status == "paused":
            color = self.colors["accent2"]
        self.status_canvas.itemconfig(self.status_dot, fill=color)
        self.pause_text_var.set(self._t("resume") if status == "paused" else self._t("pause"))
        self.pause_btn.config(textvariable=self.pause_text_var)
        self.status_var.set(status)

    def on_status_update(self, status: str):
        """Receive status updates from the simulator thread."""
        self.status_var.set(status)
        self._update_status_indicator()

    def _process_log_queue(self):
        """Drain the log queue from the simulator thread into the UI."""
        if not self.root.winfo_exists():
            return
        try:
            while True:
                line = self.log_queue.get_nowait()
                self.log_widget.configure(state="normal")
                self.log_widget.insert("end", line + "\n")
                self.log_widget.see("end")
                self.log_widget.configure(state="disabled")
        except queue.Empty:
            pass
        finally:
            self.root.after(200, self._process_log_queue)

    def _refresh_status_text(self):
        """Update the 'next action' label periodically."""
        if not self.root.winfo_exists():
            return
        snap = self.simulator._snapshot_settings()
        self.next_action_var.set(
            f"Next USB ping every ~{snap['move_interval']:.1f}s • Range {snap['movement_range']:.0f}px • Noise {snap['noise_level']:.2f}"
        )
        now = time.time()
        if self.sim_started_at and (self.simulator.running or self.simulator.paused):
            elapsed = int(now - self.sim_started_at)
        else:
            elapsed = 0
        self.timer_var.set(self._format_elapsed(elapsed))
        self.clock_var.set(time.strftime("%H:%M:%S"))
        try:
            x, y = self.simulator.get_cursor_pos()
            self.coords_var.set(f"{x}, {y}")
        except Exception:
            pass
        self._update_status_indicator()
        self.root.after(1000, self._refresh_status_text)

    def _format_elapsed(self, seconds: int) -> str:
        """Format elapsed seconds as HH:MM:SS."""
        seconds = max(0, int(seconds))
        hours, remainder = divmod(seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        return f"{hours:02}:{minutes:02}:{secs:02}"

    def on_close(self):
        """Graceful shutdown."""
        try:
            self.simulator.stop()
        finally:
            self.root.destroy()

    def run(self):
        """Enter Tk main loop."""
        self._update_status_indicator()
        self.root.mainloop()


def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully."""
    print("\nShutting down...")
    if "app" in globals():
        app.stop()
    sys.exit(0)


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(description="USB Mouse Simulator with GUI control deck.")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode instead of GUI.")
    parser.add_argument("--no-auto-start", action="store_true", help="Launch paused / do not auto-start.")
    args = parser.parse_args()

    global app
    app = USBMouseSimulator()

    signal.signal(signal.SIGINT, signal_handler)

    if args.cli:
        return run_cli(app, start_immediately=not args.no_auto_start)

    if tk is None:
        print("Tkinter is not available; falling back to CLI mode.")
        return run_cli(app, start_immediately=not args.no_auto_start)

    gui = SimulatorGUI(app, force_no_autostart=args.no_auto_start)
    gui.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
