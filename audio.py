"""PipeWire per-application audio capture for Linux/Bazzite."""
from __future__ import annotations

import json
import shutil
import subprocess
import threading
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(slots=True)
class AudioNode:
    node_id: int
    name: str
    app: str
    binary: str
    description: str
    score: int

    @property
    def label(self) -> str:
        return self.app or self.description or self.name


def list_audio_nodes() -> list[AudioNode]:
    missing = [name for name in ("pw-dump", "pw-record") if not shutil.which(name)]
    if missing:
        raise RuntimeError("Chybí nástroje PipeWire: " + ", ".join(missing) + ".")
    result = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=5, check=False)
    if result.returncode != 0:
        raise RuntimeError("PipeWire nevrátil seznam zvukových zařízení.")
    try:
        objects = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Nepodařilo se přečíst seznam zvukových zařízení PipeWire.") from exc

    nodes: list[AudioNode] = []
    for obj in objects if isinstance(objects, list) else []:
        if not str(obj.get("type", "")).endswith(":Node"):
            continue
        info = obj.get("info") or {}
        props = info.get("props") or {}
        media_class = props.get("media.class", "")
        if media_class != "Stream/Output/Audio":
            continue
        app = str(props.get("application.name") or props.get("media.name") or "")
        binary = str(props.get("application.process.binary") or "")
        name = str(props.get("node.name") or "")
        description = str(props.get("node.description") or "")
        haystack = " ".join((app, binary, name, description)).lower()
        score = 0
        if "world of warcraft" in haystack:
            score += 100
        if "wow.exe" in haystack or "wow" in name.lower():
            score += 90
        if "wine" in haystack or "proton" in haystack:
            score += 30
        if "lutris" in haystack or "bottles" in haystack:
            score += 20
        if "game" in str(props.get("media.role", "")).lower():
            score += 10
        try:
            node_id = int(obj.get("id"))
        except (TypeError, ValueError):
            continue
        nodes.append(AudioNode(node_id, name, app, binary, description, score))
    return sorted(nodes, key=lambda x: (x.score, x.label.lower()), reverse=True)


def find_wow_audio_node() -> AudioNode:
    nodes = list_audio_nodes()
    direct = [n for n in nodes if n.score >= 90]
    if direct:
        return direct[0]
    # Some Wine/Proton configurations expose the process under a generic name.
    candidates = [n for n in nodes if n.score >= 30]
    if len(candidates) == 1:
        return candidates[0]
    if len(nodes) == 1:
        return nodes[0]
    if not nodes:
        raise RuntimeError("Nenašel jsem aktivní zvukový výstup hry. Spusť WoW a zkus to znovu.")
    labels = ", ".join(n.label for n in nodes[:6])
    raise RuntimeError("Nenašel jsem jednoznačně zvuk WoW. Aktivní aplikace: " + labels)


class PipeWireCapture:
    RATE = 48_000
    FRAME_SAMPLES = 960
    CHANNELS = 2

    def __init__(self, node: AudioNode, stop_event: threading.Event) -> None:
        self.node = node
        self.stop_event = stop_event
        self.process: subprocess.Popen[bytes] | None = None
        self.invalid_samples = 0

    def start(self) -> None:
        if not shutil.which("pw-record"):
            raise RuntimeError("Chybí pw-record. Nainstaluj PipeWire utilities.")
        # PipeWire versions differ in how stdout capture is selected:
        # older releases stream raw samples for FILE '-', while newer
        # releases expose an explicit --raw switch. Without it, pw-cat may
        # prepend an AU header; decoding that header as float32 can produce
        # NaN/Inf values and poison every detector frame.
        raw_option = False
        try:
            help_result = subprocess.run(
                ["pw-record", "--help"], capture_output=True, text=True, timeout=3, check=False
            )
            raw_option = "--raw" in (help_result.stdout + help_result.stderr)
        except (OSError, subprocess.SubprocessError):
            raw_option = False

        command = [
            "pw-record", "--target", self.node.name,
            "--media-type", "Audio", "--media-category", "Capture", "--media-role", "Game",
            "--format", "f32", "--rate", str(self.RATE),
            "--channels", str(self.CHANNELS), "--latency", "40ms",
        ]
        if raw_option:
            command.append("--raw")
        command.append("-")
        self.process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0
        )

    def read_frame(self) -> np.ndarray | None:
        if self.process is None or self.process.stdout is None:
            raise RuntimeError("Zvukový záznam nebyl spuštěn.")
        target_bytes = self.FRAME_SAMPLES * self.CHANNELS * 4
        chunks: list[bytes] = []
        remaining = target_bytes
        while remaining > 0 and not self.stop_event.is_set():
            chunk = self.process.stdout.read(remaining)
            if not chunk:
                if self.process.poll() is not None:
                    detail = ""
                    if self.process.stderr is not None:
                        try:
                            detail = self.process.stderr.read().decode("utf-8", "replace").strip()
                        except Exception:
                            detail = ""
                    if detail:
                        raise RuntimeError("pw-record skončil: " + detail)
                return None
            chunks.append(chunk)
            remaining -= len(chunk)
        if remaining > 0:
            return None
        raw = b"".join(chunks)
        if len(raw) % 4:
            raise RuntimeError(
                f"PipeWire vrátil neúplný float32 zvukový rámec ({len(raw)} bajtů)."
            )
        samples = np.frombuffer(raw, dtype="<f4").reshape(self.FRAME_SAMPLES, self.CHANNELS)
        # Be defensive: one invalid sample must not turn RMS/FFT into NaN.
        invalid = ~np.isfinite(samples)
        if invalid.any():
            self.invalid_samples += int(np.count_nonzero(invalid))
            samples = samples.copy()
            samples[invalid] = 0.0
        return np.clip(samples, -1.0, 1.0).astype(np.float32, copy=False)

    def close(self) -> None:
        proc, self.process = self.process, None
        if proc is not None:
            try:
                proc.terminate()
                proc.wait(timeout=1.5)
            except Exception:
                proc.kill()
                try:
                    proc.wait(timeout=1)
                except Exception:
                    pass
