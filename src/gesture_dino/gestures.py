from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from enum import Enum
from math import hypot
from time import perf_counter


class GestureAction(str, Enum):
    NONE = "none"
    JUMP = "jump"
    DUCK = "duck"
    RESTART = "restart"
    PAUSE = "pause"


@dataclass(frozen=True)
class Landmark:
    x: float
    y: float
    z: float = 0.0


@dataclass(frozen=True)
class FingerState:
    thumb_up: bool
    index: bool
    middle: bool
    ring: bool
    pinky: bool

    @property
    def non_thumb_count(self) -> int:
        return sum([self.index, self.middle, self.ring, self.pinky])

    def as_dict(self) -> dict[str, bool]:
        return {
            "thumb_up": self.thumb_up,
            "index": self.index,
            "middle": self.middle,
            "ring": self.ring,
            "pinky": self.pinky,
        }


@dataclass(frozen=True)
class RecognitionResult:
    raw_action: GestureAction
    stable_action: GestureAction
    triggered_action: GestureAction
    confidence: float
    fingers: FingerState
    latency_ms: float


@dataclass
class GestureRecognizer:
    """Rule-based recognizer with majority smoothing and edge-trigger debounce."""

    history_size: int = 5
    required_votes: int = 3
    cooldown_s: float = 0.45
    _history: deque[GestureAction] = field(init=False, repr=False)
    _held_action: GestureAction = field(default=GestureAction.NONE, init=False, repr=False)
    _last_trigger_time: float = field(default=-999.0, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.history_size < 1:
            raise ValueError("history_size must be positive")
        if self.required_votes < 1 or self.required_votes > self.history_size:
            raise ValueError("required_votes must be in [1, history_size]")
        self._history = deque(maxlen=self.history_size)

    def reset(self) -> None:
        self._history.clear()
        self._held_action = GestureAction.NONE
        self._last_trigger_time = -999.0

    def update(
        self,
        landmarks: list[Landmark] | None,
        now: float | None = None,
    ) -> RecognitionResult:
        start = perf_counter()
        now = perf_counter() if now is None else now
        raw_action, fingers = self.classify(landmarks)
        self._history.append(raw_action)

        stable_action, confidence = self._stable_action()
        triggered_action = GestureAction.NONE

        if stable_action == GestureAction.NONE:
            self._held_action = GestureAction.NONE
        elif stable_action != self._held_action and now - self._last_trigger_time >= self.cooldown_s:
            triggered_action = stable_action
            self._held_action = stable_action
            self._last_trigger_time = now

        latency_ms = (perf_counter() - start) * 1000.0
        return RecognitionResult(
            raw_action=raw_action,
            stable_action=stable_action,
            triggered_action=triggered_action,
            confidence=confidence,
            fingers=fingers,
            latency_ms=latency_ms,
        )

    def classify(self, landmarks: list[Landmark] | None) -> tuple[GestureAction, FingerState]:
        if not landmarks or len(landmarks) < 21:
            empty = FingerState(False, False, False, False, False)
            return GestureAction.NONE, empty

        fingers = self._finger_state(landmarks)

        if fingers.index and fingers.middle and fingers.ring and not fingers.pinky:
            return GestureAction.RESTART, fingers
        if fingers.index and fingers.middle and not fingers.ring and not fingers.pinky:
            return GestureAction.PAUSE, fingers
        if fingers.non_thumb_count >= 4:
            return GestureAction.JUMP, fingers
        if fingers.non_thumb_count == 0 and not fingers.thumb_up:
            return GestureAction.DUCK, fingers
        return GestureAction.NONE, fingers

    def _stable_action(self) -> tuple[GestureAction, float]:
        if not self._history:
            return GestureAction.NONE, 0.0

        counts = Counter(self._history)
        action = max(reversed(self._history), key=lambda item: (counts[item], item == self._history[-1]))
        votes = counts[action]
        confidence = votes / len(self._history)

        if votes >= self.required_votes:
            return action, confidence
        return GestureAction.NONE, confidence

    def _finger_state(self, lm: list[Landmark]) -> FingerState:
        palm_width = max(_distance(lm[5], lm[17]), 0.001)
        extension_margin = max(0.035, palm_width * 0.18)

        index = _finger_extended(lm, tip=8, pip=6, margin=extension_margin)
        middle = _finger_extended(lm, tip=12, pip=10, margin=extension_margin)
        ring = _finger_extended(lm, tip=16, pip=14, margin=extension_margin)
        pinky = _finger_extended(lm, tip=20, pip=18, margin=extension_margin)

        thumb_tip = lm[4]
        thumb_ip = lm[3]
        thumb_mcp = lm[2]
        vertical_thumb = (
            thumb_tip.y < thumb_ip.y < thumb_mcp.y
            and abs(thumb_tip.x - thumb_mcp.x) <= max(0.08, palm_width * 0.45)
        )

        return FingerState(
            thumb_up=vertical_thumb,
            index=index,
            middle=middle,
            ring=ring,
            pinky=pinky,
        )


def _finger_extended(lm: list[Landmark], tip: int, pip: int, margin: float) -> bool:
    return lm[tip].y < lm[pip].y - margin


def _distance(a: Landmark, b: Landmark) -> float:
    return hypot(a.x - b.x, a.y - b.y)
