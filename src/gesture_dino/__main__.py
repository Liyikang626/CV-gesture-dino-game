from __future__ import annotations

import argparse

from .game import run_game


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Gesture-controlled Chrome Dino style game.")
    parser.add_argument("--camera-index", type=int, default=0, help="OpenCV camera index. Default: 0.")
    parser.add_argument("--handedness", default="Right", choices=["Right", "Left", ""], help="Preferred hand label.")
    parser.add_argument("--no-camera", action="store_true", help="Run keyboard-only mode.")
    parser.add_argument("--no-mirror", action="store_true", help="Disable selfie-style horizontal camera flip.")
    parser.add_argument("--width", type=int, default=960, help="Window width.")
    parser.add_argument("--height", type=int, default=540, help="Window height.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run_game(
        camera_index=args.camera_index,
        use_camera=not args.no_camera,
        target_handedness=args.handedness,
        mirror=not args.no_mirror,
        width=args.width,
        height=args.height,
    )


if __name__ == "__main__":
    raise SystemExit(main())
