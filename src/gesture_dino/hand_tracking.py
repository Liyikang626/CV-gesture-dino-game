from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Any

from .gestures import Landmark


@dataclass(frozen=True)
class TrackingResult:
    ok: bool
    landmarks: list[Landmark] | None
    image: Any | None
    handedness: str | None
    latency_ms: float
    error: str = ""


class HandTracker:
    """OpenCV + MediaPipe Hands wrapper.

    Imports are intentionally lazy so tests and keyboard-only mode can run
    without camera dependencies installed.
    """

    def __init__(
        self,
        camera_index: int = 0,
        target_handedness: str = "Right",
        mirror: bool = True,
        max_num_hands: int = 1,
        min_detection_confidence: float = 0.6,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        try:
            import cv2
            import mediapipe as mp
        except ImportError as exc:
            raise RuntimeError(
                "Camera gesture mode needs opencv-python and mediapipe. "
                "Install them with: pip install -r requirements.txt"
            ) from exc

        self.cv2 = cv2
        self.mp = mp
        self.camera_index = camera_index
        self.target_handedness = target_handedness
        self.mirror = mirror
        self.capture = cv2.VideoCapture(camera_index)

        if not self.capture.isOpened():
            raise RuntimeError(
                f"Could not open camera index {camera_index}. "
                "Use --camera-index N or --no-camera to play with keyboard only."
            )

        self.hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self.drawer = mp.solutions.drawing_utils
        self.hand_connections = mp.solutions.hands.HAND_CONNECTIONS

    def read(self, draw: bool = False) -> TrackingResult:
        start = perf_counter()
        ok, frame = self.capture.read()
        if not ok:
            return TrackingResult(
                ok=False,
                landmarks=None,
                image=None,
                handedness=None,
                latency_ms=(perf_counter() - start) * 1000.0,
                error="Camera frame could not be read.",
            )

        if self.mirror:
            frame = self.cv2.flip(frame, 1)

        rgb = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        selected_landmarks = None
        selected_label = None

        if results.multi_hand_landmarks:
            handedness = results.multi_handedness or []
            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                label = None
                if idx < len(handedness):
                    label = handedness[idx].classification[0].label
                if self.target_handedness and label and label != self.target_handedness:
                    continue
                selected_landmarks = hand_landmarks
                selected_label = label or "Unknown"
                break

            if selected_landmarks is None:
                selected_landmarks = results.multi_hand_landmarks[0]
                selected_label = "Unknown"

        landmarks = None
        if selected_landmarks is not None:
            landmarks = [
                Landmark(point.x, point.y, point.z)
                for point in selected_landmarks.landmark
            ]
            if draw:
                self.drawer.draw_landmarks(frame, selected_landmarks, self.hand_connections)

        return TrackingResult(
            ok=True,
            landmarks=landmarks,
            image=frame,
            handedness=selected_label,
            latency_ms=(perf_counter() - start) * 1000.0,
        )

    def close(self) -> None:
        self.capture.release()
        self.hands.close()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
