"""Local sound-template matcher using the reference data bundled by FishListener."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import numpy as np

RATE = 48_000
FRAME_SECONDS = 0.02
FRAME_SAMPLES = int(RATE * FRAME_SECONDS)
TEMPLATE_FRAMES = 8
BANDS = 32
DEFAULT_THRESHOLD = 0.92
NEGATIVE_MARGIN = 0.015


@dataclass(slots=True)
class Detection:
    score: float = 0.0
    negative_score: float = 0.0
    matched: bool = False
    rms: float = 0.0
    baseline: float = 0.0


class Features:
    """Recreates the original reference feature shape (8 x 32 values)."""

    def __init__(self, rate: int = RATE) -> None:
        if rate <= 0:
            raise ValueError("Neplatná vzorkovací frekvence zvuku.")
        self.rate = int(rate)
        self.size = int(round(self.rate * FRAME_SECONDS))
        self.window = np.hanning(self.size).astype(np.float32)
        frequencies = np.fft.rfftfreq(self.size, 1.0 / self.rate)
        edges = np.geomspace(250.0, min(10_000.0, self.rate / 2.0), BANDS + 1)
        self.indices = [
            np.flatnonzero((frequencies >= low) & (frequencies < high))
            for low, high in zip(edges[:-1], edges[1:])
        ]

    def frame(self, mono: np.ndarray) -> tuple[np.ndarray, float]:
        x = np.asarray(mono, dtype=np.float32).reshape(-1)
        # Final guard for audio backends that may briefly emit NaN/Inf.
        if not np.isfinite(x).all():
            x = np.nan_to_num(x, copy=True, nan=0.0, posinf=0.0, neginf=0.0)
        if x.size != self.size:
            if x.size < self.size:
                x = np.pad(x, (0, self.size - x.size))
            else:
                x = x[: self.size]
        rms = float(np.sqrt(np.mean(x * x, dtype=np.float64)) + 1e-6)
        spectrum = np.abs(np.fft.rfft(x * self.window))
        bands = np.asarray(
            [np.sqrt(np.sum(spectrum[ix] ** 2)) if ix.size else 0.0 for ix in self.indices],
            dtype=np.float32,
        )
        length = float(np.linalg.norm(bands))
        if length > 1e-10:
            bands /= length
        return bands, rms


def normalized_window(frames: list[np.ndarray] | tuple[np.ndarray, ...]) -> np.ndarray:
    vector = np.asarray(frames, dtype=np.float32).reshape(-1)
    length = float(np.linalg.norm(vector))
    if length > 1e-10:
        vector = vector / length
    return vector.astype(np.float32, copy=False)


class TemplateDetector:
    """Positive/negative template matcher with short-time attack gating."""

    def __init__(self, document: dict[str, Any], threshold: float = DEFAULT_THRESHOLD) -> None:
        if not (0.0 < float(threshold) <= 1.0):
            raise ValueError("Neplatný práh detekce.")
        self.threshold = float(threshold)
        self.templates = np.asarray(document.get("templates"), dtype=np.float32)
        self.negatives = np.asarray(document.get("negatives", []), dtype=np.float32)
        expected = TEMPLATE_FRAMES * BANDS
        if self.templates.ndim != 2 or self.templates.shape[1] != expected:
            raise ValueError(f"Zvukové vzory mají nekompatibilní rozměr: {self.templates.shape}")
        if self.negatives.size and (self.negatives.ndim != 2 or self.negatives.shape[1] != expected):
            raise ValueError("Negativní zvukové vzory mají nekompatibilní rozměr.")
        if not np.isfinite(self.templates).all() or (self.negatives.size and not np.isfinite(self.negatives).all()):
            raise ValueError("Zvukové vzory obsahují neplatná data.")
        self.frames: deque[np.ndarray] = deque(maxlen=TEMPLATE_FRAMES)
        self.energy_history: deque[float] = deque(maxlen=40)
        self.score = 0.0
        self.negative_score = 0.0
        self.attack_remaining = 0
        self.rms = 0.0

    @classmethod
    def from_file(cls, path: str | Path, threshold: float = DEFAULT_THRESHOLD) -> "TemplateDetector":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("version") != 1:
            raise ValueError("Neznámá verze zvukových vzorů.")
        return cls(data, threshold)

    def reset(self) -> None:
        self.frames.clear()
        self.energy_history.clear()
        self.score = 0.0
        self.negative_score = 0.0
        self.attack_remaining = 0
        self.rms = 0.0

    def feed(self, feature: np.ndarray, rms: float) -> Detection:
        rms = max(0.0, float(rms))
        # Rebuild the original baseline gate: median of up to 25 recent frames,
        # omitting near-zero values. A loud frame renews a 3-frame attack window;
        # after a match, -3 blocks repeated triggers for three frames.
        baseline_values = [value for value in list(self.energy_history)[-25:] if value > 1e-7]
        baseline = float(np.median(baseline_values)) if len(baseline_values) >= 3 else 0.0
        if rms > max(baseline * 3.0, 1e-5):
            self.attack_remaining = 3
        elif self.attack_remaining > 0:
            self.attack_remaining -= 1
        elif self.attack_remaining < 0:
            self.attack_remaining += 1
        self.rms = rms
        self.energy_history.append(rms)

        self.frames.append(np.asarray(feature, dtype=np.float32))
        if len(self.frames) < TEMPLATE_FRAMES:
            return Detection(0.0, 0.0, False, rms, baseline)

        window = normalized_window(list(self.frames))
        positive = np.einsum("ij,j->i", self.templates, window, optimize=True)
        self.score = float(np.max(positive)) if positive.size else 0.0
        if self.negatives.size:
            negative = np.einsum("ij,j->i", self.negatives, window, optimize=True)
            self.negative_score = float(np.max(negative)) if negative.size else 0.0
        else:
            self.negative_score = 0.0

        matched = (
            self.score >= self.threshold
            and self.score - self.negative_score >= NEGATIVE_MARGIN
            and self.attack_remaining > 0
        )
        if matched:
            self.attack_remaining = -3
        return Detection(self.score, self.negative_score, matched, rms, baseline)


def load_reference(path: str | Path) -> dict[str, Any]:
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if document.get("version") != 1 or not document.get("templates"):
        raise ValueError("Soubor reference.json není platný.")
    return document
