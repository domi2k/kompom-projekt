"""Measurement state machine (identical rules in all three implementations)."""

from __future__ import annotations

from dataclasses import dataclass

from .data import ease

HOMING = 0.9  # s, platform returns to 0 deg after Stop

LABELS = {
    "idle": "Idle",
    "scanning": "Scanning",
    "paused": "Paused",
    "processing": "Processing",
    "completed": "Completed",
}


@dataclass
class Sim:
    mock: dict
    phase: str = "idle"
    elapsed: float = 0.0
    angle: float = 0.0
    processing: float = 0.0
    reveal_t: float = 0.0
    homing_from: float = 0.0
    homing_t: float = -1.0

    @property
    def cfg(self) -> dict:
        return self.mock["config"]

    @property
    def samples(self) -> dict:
        return self.mock["samples"]

    @property
    def running(self) -> bool:
        return self.phase in ("scanning", "paused", "processing")

    @property
    def sample_index(self) -> int:
        if self.phase == "idle":
            return -1
        return min(len(self.samples["t"]) - 1, int(self.elapsed * self.cfg["scan"]["rate"]))

    @property
    def sensors_live(self) -> bool:
        return self.sample_index >= 0 and self.phase in ("scanning", "paused")

    @property
    def progress(self) -> float:
        if self.phase in ("processing", "completed"):
            return 1.0
        return self.elapsed / self.cfg["scan"]["duration"]

    @property
    def values(self) -> dict | None:
        if self.phase == "completed":
            return self.mock["result"]["dimensions"]
        if self.phase in ("scanning", "paused", "processing"):
            return self.mock["estimates"][min(100, int(self.progress * 100))]
        return None

    def primary(self) -> None:
        if self.phase == "scanning":
            self.phase = "paused"
        elif self.phase == "paused":
            self.phase = "scanning"
        elif self.phase in ("idle", "completed"):
            self.elapsed = self.angle = self.processing = self.reveal_t = 0.0
            self.homing_t = -1.0
            self.phase = "scanning"

    def stop(self) -> None:
        if not self.running:
            return
        self.homing_from = self.angle
        self.homing_t = 0.0 if self.angle > 0.01 else -1.0
        self.elapsed = self.processing = 0.0
        self.phase = "idle"

    def tick(self, dt: float) -> None:
        scan = self.cfg["scan"]
        if self.phase == "scanning":
            self.elapsed = min(scan["duration"], self.elapsed + dt)
            self.angle = self.elapsed / scan["duration"] * scan["range"]
            if self.elapsed >= scan["duration"]:
                self.processing = 0.0
                self.phase = "processing"
        elif self.phase == "processing":
            self.processing += dt
            if self.processing >= scan["processing"]:
                self.reveal_t = 0.0
                self.phase = "completed"
        elif self.phase == "completed":
            if self.reveal_t < 2:
                self.reveal_t += dt
        elif self.homing_t >= 0:
            self.homing_t = min(1.0, self.homing_t + dt / HOMING)
            self.angle = self.homing_from * (1 - ease(self.homing_t))
            if self.homing_t >= 1:
                self.homing_t = -1.0
