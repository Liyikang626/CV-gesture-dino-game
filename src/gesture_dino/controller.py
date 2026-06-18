from __future__ import annotations

from dataclasses import dataclass

from .gestures import GestureAction, RecognitionResult


@dataclass(frozen=True)
class ControlFrame:
    jump: bool = False
    duck: bool = False
    restart: bool = False
    toggle_pause: bool = False
    source: str = ""

    def merge(self, other: "ControlFrame") -> "ControlFrame":
        source = "+".join(part for part in [self.source, other.source] if part)
        return ControlFrame(
            jump=self.jump or other.jump,
            duck=self.duck or other.duck,
            restart=self.restart or other.restart,
            toggle_pause=self.toggle_pause or other.toggle_pause,
            source=source,
        )


class GameController:
    """Translate recognized gestures into game-level control commands."""

    def from_gesture(self, result: RecognitionResult | None) -> ControlFrame:
        if result is None:
            return ControlFrame()

        event = result.triggered_action
        stable = result.stable_action
        has_input = event != GestureAction.NONE or stable == GestureAction.DUCK

        return ControlFrame(
            jump=event == GestureAction.JUMP,
            duck=stable == GestureAction.DUCK,
            restart=event == GestureAction.RESTART,
            toggle_pause=event == GestureAction.PAUSE,
            source="gesture" if has_input else "",
        )
