"""Automatic fishing sequence based on the original FishListener timings."""
from __future__ import annotations

import random
import time


class FishingSequence:
    def __init__(self, anti_disconnect: bool = False, recast_timeout: float = 35.0) -> None:
        self.anti_disconnect = bool(anti_disconnect)
        # Retry the cast when no bite was detected within this interval.
        # Keep a 30-second lower bound to avoid rapid accidental recasts.
        self.recast_timeout = max(30.0, min(180.0, float(recast_timeout)))
        self.active = False
        self.stage = "off"
        self.next_action_at = 0.0
        self.cast_started_at = 0.0
        self.listen_at = 0.0
        self.deadline = 0.0
        self.pending_hook_at = 0.0
        self.hook_sent = False
        self.movement_due = 0.0
        self.movement_queue: list[tuple[float, str]] = []

    def start(self, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self.active = True
        self.stage = "cast_due"
        self.next_action_at = now
        self.cast_started_at = 0.0
        self.listen_at = 0.0
        self.deadline = 0.0
        self.pending_hook_at = 0.0
        self.hook_sent = False
        self.movement_due = now + 600.0 if self.anti_disconnect else 0.0
        self.movement_queue.clear()

    def stop(self) -> None:
        self.active = False
        self.stage = "off"
        self.next_action_at = 0.0
        self.pending_hook_at = 0.0
        self.movement_queue.clear()

    def set_anti_disconnect(self, enabled: bool, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self.anti_disconnect = bool(enabled)
        self.movement_due = now + 600.0 if enabled and self.active else 0.0

    def _begin_cast(self, now: float) -> list[str]:
        self.cast_started_at = now
        self.listen_at = now + 2.0
        self.deadline = now + self.recast_timeout
        self.pending_hook_at = 0.0
        self.hook_sent = False
        self.stage = "listening"
        return ["cast"]

    def _start_movement(self, now: float) -> None:
        # Keep the original three-part anti-idle movement separated in time.
        self.movement_queue = [
            (now, "jump"),
            (now + 0.25, "move_forward"),
            (now + 1.50, "move_back"),
        ]
        self.movement_due = now + 600.0

    def update(self, now: float, bite: bool = False) -> list[str]:
        if not self.active:
            return []

        # Movement is deferred until the character is between casts. It must
        # never interrupt the bobber while the detector is waiting for a bite.
        if self.movement_queue:
            due, action = self.movement_queue[0]
            if now >= due:
                self.movement_queue.pop(0)
                return [action]
            return []

        if self.anti_disconnect and self.movement_due and now >= self.movement_due:
            if self.stage in ("cast_due", "recast_wait"):
                self._start_movement(now)
                due, action = self.movement_queue.pop(0)
                return [action]

        if self.stage == "cast_due" and now >= self.next_action_at:
            return self._begin_cast(now)

        if self.stage == "listening":
            if bite and now >= self.listen_at and now <= self.deadline and not self.hook_sent and not self.pending_hook_at:
                self.pending_hook_at = now + random.uniform(0.05, 0.20)
                self.stage = "hook_pending"
                return []
            if now >= self.deadline and not self.hook_sent:
                self.stage = "recast_wait"
                self.next_action_at = now + random.uniform(1.1, 1.5)
                return []

        if self.stage == "hook_pending" and now >= self.pending_hook_at:
            self.hook_sent = True
            self.stage = "recast_wait"
            self.next_action_at = now + random.uniform(1.1, 1.5)
            return ["hook"]

        if self.stage == "recast_wait" and now >= self.next_action_at:
            return self._begin_cast(now)
        return []
