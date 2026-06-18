from __future__ import annotations

import random
from dataclasses import dataclass, field
from time import perf_counter

from .controller import ControlFrame, GameController
from .gestures import GestureAction, GestureRecognizer, RecognitionResult
from .hand_tracking import HandTracker


SKY = (246, 247, 241)
GROUND = (82, 86, 89)
DINO = (40, 44, 47)
CACTUS = (42, 112, 76)
CLOUD = (200, 205, 204)
ACCENT = (44, 111, 187)
WARNING = (190, 66, 56)


@dataclass
class Obstacle:
    x: float
    y: float
    width: int
    height: int

    def rect(self, pygame: object) -> object:
        return pygame.Rect(int(self.x), int(self.y - self.height), self.width, self.height)


@dataclass
class Cloud:
    x: float
    y: float
    speed: float


@dataclass
class DinoRunner:
    width: int = 960
    height: int = 540
    ground_y: int = 425
    dino_x: int = 90
    dino_y: float = 385
    velocity_y: float = 0.0
    ducking: bool = False
    score: float = 0.0
    high_score: int = 0
    speed: float = 360.0
    paused: bool = False
    game_over: bool = False
    obstacles: list[Obstacle] = field(default_factory=list)
    clouds: list[Cloud] = field(default_factory=list)
    spawn_timer: float = 0.0
    spawn_interval: float = 1.25

    def reset(self) -> None:
        self.dino_y = self.ground_y - 40
        self.velocity_y = 0.0
        self.ducking = False
        self.score = 0.0
        self.speed = 360.0
        self.paused = False
        self.game_over = False
        self.obstacles.clear()
        self.clouds = [
            Cloud(260, 115, 22),
            Cloud(610, 82, 18),
            Cloud(840, 150, 16),
        ]
        self.spawn_timer = 0.0
        self.spawn_interval = 1.1

    def apply_controls(self, controls: ControlFrame) -> None:
        if controls.restart:
            self.high_score = max(self.high_score, int(self.score))
            self.reset()
            return

        if controls.toggle_pause and not self.game_over:
            self.paused = not self.paused

        was_on_ground = self.on_ground()
        self.ducking = controls.duck and was_on_ground and not self.paused and not self.game_over
        if was_on_ground:
            self.dino_y = self.ground_y - self.dino_height()

        if controls.jump and not self.paused and not self.game_over:
            self.jump()

    def jump(self) -> None:
        if self.on_ground() and not self.ducking:
            self.velocity_y = -820.0

    def on_ground(self) -> bool:
        return self.dino_y >= self.ground_y - self.dino_height()

    def dino_width(self) -> int:
        return 62 if self.ducking else 44

    def dino_height(self) -> int:
        return 28 if self.ducking else 48

    def dino_rect(self, pygame: object) -> object:
        return pygame.Rect(
            self.dino_x,
            int(self.dino_y),
            self.dino_width(),
            self.dino_height(),
        )

    def update(self, dt: float, pygame: object) -> None:
        if self.paused or self.game_over:
            return

        self.score += dt * 12.0
        self.speed = min(690.0, 360.0 + self.score * 2.4)

        self.velocity_y += 2400.0 * dt
        self.dino_y += self.velocity_y * dt
        floor_y = self.ground_y - self.dino_height()
        if self.dino_y >= floor_y:
            self.dino_y = floor_y
            self.velocity_y = 0.0

        self.spawn_timer += dt
        if self.spawn_timer >= self.spawn_interval:
            self.spawn_obstacle()
            self.spawn_timer = 0.0
            self.spawn_interval = random.uniform(0.85, 1.45)

        for obstacle in self.obstacles:
            obstacle.x -= self.speed * dt
        self.obstacles = [ob for ob in self.obstacles if ob.x + ob.width > -10]

        for cloud in self.clouds:
            cloud.x -= cloud.speed * dt
            if cloud.x < -90:
                cloud.x = self.width + random.randint(20, 180)
                cloud.y = random.randint(65, 170)

        dino_rect = self.dino_rect(pygame).inflate(-18, -12)
        for obstacle in self.obstacles:
            if dino_rect.colliderect(obstacle.rect(pygame).inflate(-5, -4)):
                self.game_over = True
                self.high_score = max(self.high_score, int(self.score))
                break

    def spawn_obstacle(self) -> None:
        height = random.choice([42, 52, 64])
        width = random.choice([22, 28, 34])
        self.obstacles.append(Obstacle(self.width + 20, self.ground_y, width, height))


def run_game(
    camera_index: int = 0,
    use_camera: bool = True,
    target_handedness: str = "Right",
    mirror: bool = True,
    width: int = 960,
    height: int = 540,
) -> int:
    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError(
            "Pygame is required to run the game. Install dependencies with: "
            "pip install -r requirements.txt"
        ) from exc

    pygame.init()
    pygame.display.set_caption("Gesture Dino")
    screen = pygame.display.set_mode((width, height))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 20)
    small_font = pygame.font.SysFont("consolas", 16)
    large_font = pygame.font.SysFont("consolas", 48, bold=True)

    runner = DinoRunner(width=width, height=height)
    runner.reset()
    controller = GameController()
    recognizer = GestureRecognizer()
    tracker = None
    camera_error = ""
    last_tracking = None
    last_result: RecognitionResult | None = None

    if use_camera:
        try:
            tracker = HandTracker(
                camera_index=camera_index,
                target_handedness=target_handedness,
                mirror=mirror,
            )
        except RuntimeError as exc:
            camera_error = str(exc)
            print(f"[gesture-dino] Camera gesture mode disabled: {camera_error}")

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        events = pygame.event.get()
        keyboard_controls = ControlFrame()

        for event in events:
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    keyboard_controls = keyboard_controls.merge(ControlFrame(jump=True, source="keyboard"))
                elif event.key == pygame.K_r:
                    keyboard_controls = keyboard_controls.merge(ControlFrame(restart=True, source="keyboard"))
                elif event.key == pygame.K_p:
                    keyboard_controls = keyboard_controls.merge(ControlFrame(toggle_pause=True, source="keyboard"))

        pressed = pygame.key.get_pressed()
        if pressed[pygame.K_DOWN] or pressed[pygame.K_s]:
            keyboard_controls = keyboard_controls.merge(ControlFrame(duck=True, source="keyboard"))

        gesture_controls = ControlFrame()
        if tracker is not None:
            last_tracking = tracker.read(draw=False)
            last_result = recognizer.update(last_tracking.landmarks)
            gesture_controls = controller.from_gesture(last_result)

        controls = keyboard_controls.merge(gesture_controls)
        runner.apply_controls(controls)
        runner.update(dt, pygame)

        _draw_game(
            pygame=pygame,
            screen=screen,
            runner=runner,
            font=font,
            small_font=small_font,
            large_font=large_font,
            fps=clock.get_fps(),
            result=last_result,
            tracking=last_tracking,
            camera_error=camera_error,
            use_camera=use_camera,
        )
        pygame.display.flip()

    if tracker is not None:
        tracker.close()
    pygame.quit()
    return 0


def _draw_game(
    pygame: object,
    screen: object,
    runner: DinoRunner,
    font: object,
    small_font: object,
    large_font: object,
    fps: float,
    result: RecognitionResult | None,
    tracking: object | None,
    camera_error: str,
    use_camera: bool,
) -> None:
    screen.fill(SKY)

    for cloud in runner.clouds:
        _draw_cloud(pygame, screen, int(cloud.x), int(cloud.y))

    pygame.draw.line(screen, GROUND, (0, runner.ground_y), (runner.width, runner.ground_y), 3)
    for x in range(0, runner.width, 36):
        pygame.draw.line(screen, (210, 211, 203), (x, runner.ground_y + 16), (x + 14, runner.ground_y + 16), 2)

    _draw_dino(pygame, screen, runner)
    for obstacle in runner.obstacles:
        _draw_cactus(pygame, screen, obstacle.rect(pygame))

    score = int(runner.score)
    _draw_text(screen, font, f"SCORE {score:05d}", (runner.width - 170, 24), GROUND)
    _draw_text(screen, font, f"HI {runner.high_score:05d}", (runner.width - 330, 24), GROUND)

    gesture_label = result.stable_action.value if result else "none"
    trigger_label = result.triggered_action.value if result else "none"
    confidence = f"{result.confidence:.2f}" if result else "0.00"
    tracking_latency = getattr(tracking, "latency_ms", 0.0) if tracking is not None else 0.0
    handedness = getattr(tracking, "handedness", None) if tracking is not None else None

    status = [
        f"FPS {fps:4.1f}",
        f"gesture {gesture_label}",
        f"trigger {trigger_label}",
        f"conf {confidence}",
        f"cam {tracking_latency:4.1f}ms",
    ]
    if handedness:
        status.append(f"hand {handedness}")
    _draw_text(screen, small_font, " | ".join(status), (22, 22), GROUND)

    help_line = "Keyboard: Space/Up jump, Down duck, R restart, P pause, Q/Esc quit"
    _draw_text(screen, small_font, help_line, (22, runner.height - 32), GROUND)

    if not use_camera:
        _draw_text(screen, small_font, "Camera disabled: keyboard-only mode", (22, 50), ACCENT)
    elif camera_error:
        _draw_text(screen, small_font, f"Camera disabled: {camera_error[:90]}", (22, 50), WARNING)
    elif tracking is not None and not getattr(tracking, "landmarks", None):
        _draw_text(screen, small_font, "Show your right hand to the webcam", (22, 50), ACCENT)

    if runner.paused:
        _center_text(screen, large_font, "PAUSED", runner.width, runner.height, ACCENT)
    if runner.game_over:
        _center_text(screen, large_font, "GAME OVER", runner.width, runner.height - 40, WARNING)
        _center_text(screen, font, "Press R or show three fingers to restart", runner.width, runner.height + 40, GROUND)


def _draw_dino(pygame: object, screen: object, runner: DinoRunner) -> None:
    rect = runner.dino_rect(pygame)
    if runner.ducking:
        pygame.draw.rect(screen, DINO, rect, border_radius=4)
        pygame.draw.rect(screen, DINO, (rect.x + 42, rect.y - 10, 24, 22), border_radius=3)
        pygame.draw.circle(screen, SKY, (rect.x + 58, rect.y - 4), 3)
    else:
        body = pygame.Rect(rect.x, rect.y + 12, 32, 36)
        head = pygame.Rect(rect.x + 24, rect.y, 26, 24)
        pygame.draw.rect(screen, DINO, body, border_radius=5)
        pygame.draw.rect(screen, DINO, head, border_radius=4)
        pygame.draw.rect(screen, DINO, (rect.x + 8, rect.y + 42, 8, 16), border_radius=2)
        pygame.draw.rect(screen, DINO, (rect.x + 28, rect.y + 42, 8, 16), border_radius=2)
        pygame.draw.circle(screen, SKY, (rect.x + 42, rect.y + 8), 3)


def _draw_cactus(pygame: object, screen: object, rect: object) -> None:
    pygame.draw.rect(screen, CACTUS, rect, border_radius=4)
    arm_w = max(6, rect.width // 3)
    pygame.draw.rect(screen, CACTUS, (rect.x - arm_w, rect.y + 16, arm_w + 4, 9), border_radius=3)
    pygame.draw.rect(screen, CACTUS, (rect.x + rect.width - 4, rect.y + 26, arm_w + 5, 9), border_radius=3)


def _draw_cloud(pygame: object, screen: object, x: int, y: int) -> None:
    pygame.draw.circle(screen, CLOUD, (x, y + 16), 15)
    pygame.draw.circle(screen, CLOUD, (x + 18, y + 8), 20)
    pygame.draw.circle(screen, CLOUD, (x + 40, y + 16), 14)
    pygame.draw.rect(screen, CLOUD, (x, y + 15, 44, 14), border_radius=8)


def _draw_text(screen: object, font: object, text: str, pos: tuple[int, int], color: tuple[int, int, int]) -> None:
    surface = font.render(text, True, color)
    screen.blit(surface, pos)


def _center_text(screen: object, font: object, text: str, width: int, y: int, color: tuple[int, int, int]) -> None:
    surface = font.render(text, True, color)
    rect = surface.get_rect(center=(width // 2, y // 2))
    screen.blit(surface, rect)
