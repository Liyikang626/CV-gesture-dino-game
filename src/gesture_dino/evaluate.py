from __future__ import annotations

import argparse
import json
from collections import Counter
from statistics import mean
from time import perf_counter

from .gestures import GestureRecognizer
from .hand_tracking import HandTracker


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Measure webcam hand-tracking FPS and gesture counts.")
    parser.add_argument("--seconds", type=float, default=20.0, help="Measurement duration.")
    parser.add_argument("--camera-index", type=int, default=0, help="OpenCV camera index.")
    parser.add_argument("--handedness", default="Right", choices=["Right", "Left", ""], help="Preferred hand label.")
    parser.add_argument("--out", default="", help="Optional JSON output path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    recognizer = GestureRecognizer()
    gesture_counts: Counter[str] = Counter()
    tracking_latencies: list[float] = []
    recognition_latencies: list[float] = []
    frames = 0

    start = perf_counter()
    with HandTracker(camera_index=args.camera_index, target_handedness=args.handedness) as tracker:
        while perf_counter() - start < args.seconds:
            tracking = tracker.read(draw=False)
            result = recognizer.update(tracking.landmarks)
            frames += 1
            tracking_latencies.append(tracking.latency_ms)
            recognition_latencies.append(result.latency_ms)
            gesture_counts[result.stable_action.value] += 1

    elapsed = perf_counter() - start
    summary = {
        "seconds": round(elapsed, 3),
        "frames": frames,
        "fps": round(frames / elapsed, 2) if elapsed else 0.0,
        "avg_tracking_latency_ms": round(mean(tracking_latencies), 3) if tracking_latencies else 0.0,
        "avg_recognition_latency_ms": round(mean(recognition_latencies), 3) if recognition_latencies else 0.0,
        "gesture_counts": dict(gesture_counts),
    }
    text = json.dumps(summary, indent=2, ensure_ascii=False)
    print(text)

    if args.out:
        from pathlib import Path

        Path(args.out).write_text(text + "\n", encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
