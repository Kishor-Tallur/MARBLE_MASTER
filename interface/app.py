"""Pygame application lifecycle, gameplay, and interface."""

from __future__ import annotations

import math
import time

import pygame

from config import (
    COLOR_BACKGROUND,
    COLOR_BLUE,
    COLOR_GOLD,
    COLOR_HOLE,
    COLOR_MUTED,
    COLOR_PANEL,
    COLOR_PANEL_EDGE,
    COLOR_TEAL,
    COLOR_TEXT,
    COLOR_WOOD,
    COLOR_WOOD_LIGHT,
    FPS,
    WINDOW_HEIGHT,
    WINDOW_TITLE,
    WINDOW_WIDTH,
)
from engine.board import english_classic
from engine.state import BoardState, Move, legal_moves
from solver.search import find_solution
from systems.audio import SoundManager


class GameApplication:
    """Owns a playable English Classic board and the complete shell UI."""

    def __init__(self, *, headless: bool = False) -> None:
        self.headless = headless
        self.running = False
        pygame.font.init()
        pygame.display.init()

        self.canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.display: pygame.Surface | None = None
        if not headless:
            self.display = pygame.display.set_mode(
                (WINDOW_WIDTH, WINDOW_HEIGHT),
                pygame.RESIZABLE,
            )
            pygame.display.set_caption(WINDOW_TITLE)

        self.clock = pygame.time.Clock()
        self.geometry = english_classic()
        self.initial_state = BoardState.from_marble_count(
            self.geometry,
            {(3, 3)},
        )
        self.state = self.initial_state
        self.history: list[BoardState] = []
        self.selected: tuple[int, int] | None = None
        self.move_count = 0
        self.started_at = time.monotonic()
        self.elapsed = 0.0
        self.paused = False
        self.paused_at = 0.0
        self.feedback = "Select a marble"
        self.feedback_error = False
        self.playback_moves: list[Move] = []
        self.solution_playback = False
        self.result: str | None = None
        self.confetti: list[dict[str, float | int | tuple[int, int, int]]] = []
        self.hint_max = 10
        self.hints_remaining = self.hint_max
        self.hint_pulse_started = 0.0
        self.audio = SoundManager(enabled=not headless)

        self.title_font = pygame.font.SysFont("segoeui", 46, bold=True)
        self.world_font = pygame.font.SysFont("segoeui", 26, bold=True)
        self.body_font = pygame.font.SysFont("segoeui", 17)
        self.small_font = pygame.font.SysFont("segoeui", 14)
        self.label_font = pygame.font.SysFont("segoeui", 12, bold=True)
        self.number_font = pygame.font.SysFont("segoeui", 20, bold=True)

        self.board_center = (480, 418)
        self.spacing = 64
        self._build_buttons()

    def _build_buttons(self) -> None:
        self.buttons = {
            "undo": pygame.Rect(922, 572, 142, 44),
            "restart": pygame.Rect(1074, 572, 142, 44),
            "hint": pygame.Rect(922, 626, 294, 44),
            "solution": pygame.Rect(922, 680, 294, 44),
            "pause": pygame.Rect(922, 114, 294, 44),
        }

    def run(self) -> None:
        self.running = True
        if self.headless:
            self._draw()
            self.running = False
            return

        while self.running:
            for event in pygame.event.get():
                self._handle_event(event)
            self._update()
            self._draw()
            self._present()
            self.clock.tick(FPS)

    def _handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            self._handle_key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            position = pygame.mouse.get_pos()
            logical = self._display_to_canvas(position)
            if logical is not None and self.result is not None:
                self._handle_result_click(*logical)
                return
            if self.paused:
                self._toggle_pause()
                return
            if logical is not None:
                self._handle_canvas_click(*logical)

    def _handle_result_click(self, x: int, y: int) -> None:
        replay = pygame.Rect(480, 532, 150, 46)
        menu = pygame.Rect(650, 532, 150, 46)
        if replay.collidepoint(x, y):
            self.restart()
        elif menu.collidepoint(x, y):
            self.restart()

    def _handle_key(self, key: int) -> None:
        if self.result is not None:
            if key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self.restart()
            return
        if key == pygame.K_ESCAPE:
            if self.paused:
                self._toggle_pause()
            else:
                self.running = False
        elif key == pygame.K_u:
            self.undo()
        elif key == pygame.K_r:
            self.restart()
        elif key == pygame.K_h:
            self.show_hint()
        elif key == pygame.K_p:
            self._toggle_pause()
        elif key == pygame.K_s:
            self.play_solution()

    def _display_to_canvas(self, position: tuple[int, int]) -> tuple[int, int] | None:
        if self.display is None:
            return position
        width, height = self.display.get_size()
        scale = min(width / WINDOW_WIDTH, height / WINDOW_HEIGHT)
        scaled_width = round(WINDOW_WIDTH * scale)
        scaled_height = round(WINDOW_HEIGHT * scale)
        left = (width - scaled_width) // 2
        top = (height - scaled_height) // 2
        x = position[0] - left
        y = position[1] - top
        if 0 <= x < scaled_width and 0 <= y < scaled_height:
            return (round(x / scale), round(y / scale))
        return None

    def _handle_canvas_click(self, x: int, y: int) -> None:
        if self.result is not None:
            return
        for name, rect in self.buttons.items():
            if rect.collidepoint(x, y):
                self.audio.play("button")
                {
                    "undo": self.undo,
                    "restart": self.restart,
                    "hint": self.show_hint,
                    "solution": self.play_solution,
                    "pause": self._toggle_pause,
                }[name]()
                return

        point = self._point_from_pixel(x, y)
        if point is None:
            return

        if self.selected is not None:
            candidates = [
                move
                for move in legal_moves(self.geometry, self.state)
                if move[0] == self.selected and move[2] == point
            ]
            if candidates:
                self._apply_move(candidates[0])
                return

        if point in self.state.occupancy:
            moving_options = [
                move
                for move in legal_moves(self.geometry, self.state)
                if move[0] == point
            ]
            if moving_options:
                self.selected = point
                self.feedback = "Choose a highlighted destination"
                self.feedback_error = False
                self.audio.play("select")
            else:
                self.selected = None
                self.feedback = "This marble has no legal jump"
                self.feedback_error = True
                self.audio.play("failure")
        else:
            self.selected = None
            self.feedback = "Select a marble, not an empty hole"
            self.feedback_error = True
            self.audio.play("button")

    def _point_from_pixel(self, x: int, y: int) -> tuple[int, int] | None:
        for point in self.geometry.valid_positions:
            row, col = point
            px = self.board_center[0] + (col - 3) * self.spacing
            py = self.board_center[1] + (row - 3) * self.spacing
            if math.hypot(x - px, y - py) <= 29:
                return point
        return None

    def _apply_move(self, move: Move) -> None:
        self.history.append(self.state)
        self.state = self.state.apply_move(move)
        self.move_count += 1
        self.selected = None
        self.feedback = "Captured! Keep solving"
        self.feedback_error = False
        self.audio.play("capture")
        self._check_position()

    def undo(self) -> None:
        if not self.history:
            self.feedback = "Nothing to undo"
            self.feedback_error = True
            return
        self.state = self.history.pop()
        self.move_count = max(0, self.move_count - 1)
        self.selected = None
        self.feedback = "Move undone"
        self.feedback_error = False

    def restart(self) -> None:
        self.state = self.initial_state
        self.history.clear()
        self.move_count = 0
        self.selected = None
        self.started_at = time.monotonic()
        self.elapsed = 0.0
        self.paused = False
        self.solution_playback = False
        self.playback_moves.clear()
        self.result = None
        self.confetti.clear()
        self.hints_remaining = self.hint_max
        self.hint_pulse_started = 0.0
        self.feedback = "Board restarted"
        self.feedback_error = False

    def show_hint(self) -> None:
        if self.result is not None:
            return
        if self.paused:
            self.feedback = "Resume the board before using a hint"
            self.feedback_error = True
            return
        if self.hints_remaining <= 0:
            self.feedback = "No hints remaining"
            self.feedback_error = True
            self.audio.play("failure")
            return
        if self.solution_playback:
            return
        solution = find_solution(self.geometry, self.state)
        if not solution:
            self.feedback = "No winning continuation"
            self.feedback_error = True
            return
        source, jumped, destination = solution[0]
        self.hints_remaining -= 1
        self.selected = source
        self.hint_pulse_started = time.monotonic()
        row, col = source
        destination_row, destination_col = destination
        self.feedback = f"Hint: move row {row + 1}, column {col + 1} to row {destination_row + 1}, column {destination_col + 1}"
        self.feedback_error = False
        self.audio.play("hint")

    def play_solution(self) -> None:
        if self.solution_playback:
            self.solution_playback = False
            self.playback_moves.clear()
            self.feedback = "Solution playback stopped"
            return
        solution = find_solution(self.geometry, self.state)
        if not solution:
            self.feedback = "No solution from this position"
            self.feedback_error = True
            return
        self.playback_moves = list(solution)
        self.solution_playback = True
        self.selected = None
        self.feedback = f"Playing solution: {len(solution)} moves"

    def _toggle_pause(self) -> None:
        if self.paused:
            self.elapsed += time.monotonic() - self.paused_at
            self.paused = False
        else:
            self.paused_at = time.monotonic()
            self.paused = True

    def _update(self) -> None:
        if self.confetti:
            dt = 1.0 / FPS
            for particle in self.confetti:
                particle["vy"] = float(particle["vy"]) + 7.5 * dt
                particle["x"] = float(particle["x"]) + float(particle["vx"]) * 60 * dt
                particle["y"] = float(particle["y"]) + float(particle["vy"]) * 60 * dt
                particle["life"] = int(particle["life"]) - 1
            self.confetti = [particle for particle in self.confetti if int(particle["life"]) > 0]

        if self.result is not None:
            return
        if not self.paused and not self.solution_playback:
            pass

        if self.solution_playback and self.playback_moves:
            now = time.monotonic()
            if not hasattr(self, "_playback_tick") or now - self._playback_tick >= 0.32:
                self._playback_tick = now
                move = self.playback_moves.pop(0)
                if self.state.can_move(move):
                    self.history.append(self.state)
                    self.state = self.state.apply_move(move)
                    self.move_count += 1
                    self.selected = move[2]
                    self._check_position()
        elif self.solution_playback:
            self.solution_playback = False
            self.selected = None

    def _check_position(self) -> None:
        if legal_moves(self.geometry, self.state):
            return

        remaining = self.state.marble_count()
        self.selected = None
        self.solution_playback = False
        self.playback_moves.clear()
        self.elapsed += time.monotonic() - self.started_at

        if remaining == 1:
            central = (3, 3) in self.state.occupancy
            self.result = "victory"
            self.feedback = (
                "Perfect finish - the center marble remains"
                if central
                else "Victory - only one marble remains"
            )
            self.feedback_error = False
            self.audio.play("victory")
            self._create_confetti()
        else:
            self.result = "failure"
            self.feedback = f"No moves left - {remaining} marbles remain"
            self.feedback_error = True
            self.audio.play("failure")

    def _create_confetti(self) -> None:
        import random

        colors = [
            (255, 209, 102),
            (99, 230, 165),
            (33, 185, 232),
            (53, 214, 177),
            (243, 245, 247),
        ]
        self.confetti = [
            {
                "x": random.randint(410, 870),
                "y": random.randint(260, 390),
                "vx": random.randint(-120, 120) / 40,
                "vy": random.randint(-260, -80) / 40,
                "color": random.choice(colors),
                "life": random.randint(80, 150),
            }
            for _ in range(90)
        ]

    def _draw(self) -> None:
        self.canvas.fill(COLOR_BACKGROUND)
        pygame.draw.circle(self.canvas, (17, 44, 57), (1030, 120), 300)
        pygame.draw.circle(self.canvas, (20, 38, 48), (220, 760), 220)

        self._draw_header()
        self._draw_board()
        self._draw_side_panel()
        self._draw_footer()
        if self.result is not None:
            self._draw_result_overlay()
        if self.paused:
            self._draw_pause_overlay()

    def _draw_header(self) -> None:
        pygame.draw.rect(self.canvas, (18, 27, 39), (82, 24, 372, 78), border_radius=16)
        pygame.draw.rect(self.canvas, COLOR_PANEL_EDGE, (82, 24, 372, 78), 1, border_radius=16)
        self._text("MARBLE MASTERS", self.title_font, COLOR_TEXT, 106, 34)
        pygame.draw.circle(self.canvas, COLOR_TEAL, (110, 92), 4)
        self._text("AWAKENING  /  LEVEL 01", self.label_font, COLOR_TEAL, 124, 84)
        self._text("English Classic", self.world_font, COLOR_GOLD, 864, 38)
        elapsed = self.elapsed
        if not self.paused and self.result is None:
            elapsed += time.monotonic() - self.started_at
        minutes, seconds = divmod(int(elapsed), 60)
        self._text(f"{minutes:02}:{seconds:02}", self.number_font, COLOR_TEXT, 1122, 76)
        self._text("TIME", self.label_font, COLOR_MUTED, 1122, 60)

    def _draw_board(self) -> None:
        board_rect = pygame.Rect(108, 118, 744, 610)
        pygame.draw.rect(self.canvas, (7, 12, 19), board_rect.move(0, 12), border_radius=32)
        pygame.draw.rect(self.canvas, COLOR_WOOD, board_rect, border_radius=32)
        pygame.draw.rect(self.canvas, COLOR_WOOD_LIGHT, board_rect, width=2, border_radius=32)

        for row in range(-3, 4):
            for col in range(-3, 4):
                if (row, col) not in self.geometry.valid_positions:
                    continue
        for point in sorted(self.geometry.valid_positions):
            row, col = point
            center = (
                self.board_center[0] + (col - 3) * self.spacing,
                self.board_center[1] + (row - 3) * self.spacing,
            )
            pygame.draw.circle(self.canvas, (62, 39, 30), center, 26)
            pygame.draw.circle(self.canvas, COLOR_HOLE, center, 21)

            if point in self.state.occupancy:
                selected = point == self.selected
                if selected:
                        pulse = 2 + int(3 * (math.sin(time.monotonic() * 5) + 1) / 2)
                        pygame.draw.circle(self.canvas, (255, 209, 102), center, 29 + pulse, 3)
                self._draw_marble(
                    center,
                    18,
                    COLOR_GOLD if selected else (33, 185, 232),
                    selected,
                )
            elif self.selected is not None:
                legal_destinations = {
                    move[2]
                    for move in legal_moves(self.geometry, self.state)
                    if move[0] == self.selected
                }
                if point in legal_destinations:
                    pygame.draw.circle(self.canvas, (99, 230, 165), center, 7)

    def _draw_marble(
        self,
        center: tuple[int, int],
        radius: int,
        color: tuple[int, int, int],
        selected: bool,
    ) -> None:
        x, y = center
        if selected:
            pygame.draw.circle(self.canvas, (255, 209, 102), center, radius + 6, 2)
        pygame.draw.circle(self.canvas, (18, 19, 23), (x + 2, y + 5), radius + 1)
        pygame.draw.circle(self.canvas, color, center, radius)
        highlight = tuple(min(255, channel + 55) for channel in color)
        pygame.draw.circle(self.canvas, highlight, (x - 6, y - 7), 7)
        pygame.draw.arc(
            self.canvas,
            (226, 249, 252),
            pygame.Rect(x - radius + 3, y - radius + 2, radius * 2 - 6, radius * 2 - 4),
            3.55,
            5.15,
            2,
        )

    def _draw_side_panel(self) -> None:
        pygame.draw.rect(self.canvas, COLOR_PANEL, (922, 172, 294, 82), border_radius=16)
        pygame.draw.rect(self.canvas, COLOR_PANEL_EDGE, (922, 172, 294, 82), 1, border_radius=16)
        self._text("MOVES", self.label_font, COLOR_MUTED, 945, 189)
        self._text(str(self.move_count), self.title_font, COLOR_TEXT, 945, 207)
        pygame.draw.line(self.canvas, COLOR_PANEL_EDGE, (1028, 190), (1028, 236), 1)
        remaining = self.state.marble_count()
        self._text("MARBLES", self.label_font, COLOR_MUTED, 1044, 189)
        self._text(str(remaining), self.title_font, COLOR_TEAL, 1044, 207)

        pygame.draw.rect(self.canvas, COLOR_PANEL, (922, 266, 294, 112), border_radius=16)
        pygame.draw.rect(self.canvas, COLOR_PANEL_EDGE, (922, 266, 294, 112), 1, border_radius=16)
        self._text("STAR TARGET", self.label_font, COLOR_MUTED, 945, 282)
        stars = "★★★" if self.move_count <= 31 else ("★★☆" if self.move_count <= 34 else ("★☆☆" if self.move_count <= 40 else "☆☆☆"))
        self._text(stars, self.world_font, COLOR_GOLD, 945, 305)
        self._text("31 moves  /  34 moves  /  40 moves", self.small_font, COLOR_MUTED, 945, 345)

        pygame.draw.rect(self.canvas, (19, 30, 44), (922, 390, 294, 58), border_radius=14)
        pygame.draw.rect(self.canvas, COLOR_PANEL_EDGE, (922, 390, 294, 58), 1, border_radius=14)
        hint_color = COLOR_GOLD if self.hints_remaining > 0 else (255, 98, 108)
        self._text("HINTS", self.label_font, COLOR_MUTED, 945, 405)
        self._text(
            f"{self.hints_remaining:02d} / {self.hint_max}",
            self.number_font,
            hint_color,
            1134,
            402,
        )

        feedback_color = (255, 98, 108) if self.feedback_error else (99, 230, 165)
        pygame.draw.circle(self.canvas, feedback_color, (928, 475), 5)
        self._wrap_text(self.feedback, 945, 463, 270, 17, feedback_color)

        self._draw_button("undo", "UNDO  U", 922, 572)
        self._draw_button("restart", "RESTART  R", 1074, 572)
        self._draw_button(
            "hint",
            "HINT  H" if self.hints_remaining > 0 else "NO HINTS",
            922,
            626,
        )
        self._draw_button("solution", "SOLUTION  S", 922, 680)
        self._draw_button("pause", "PAUSE  P", 922, 114)

    def _draw_button(self, name: str, label: str, x: int, y: int) -> None:
        rect = pygame.Rect(x, y, self.buttons[name].width, self.buttons[name].height)
        mouse_x, mouse_y = pygame.mouse.get_pos()
        display_point = self._display_to_canvas((mouse_x, mouse_y))
        hovered = display_point is not None and rect.collidepoint(display_point)
        disabled = name == "hint" and self.hints_remaining <= 0
        if disabled:
            base = (31, 40, 52)
            text_color = (112, 126, 142)
        else:
            base = (49, 66, 81) if hovered else COLOR_PANEL
            text_color = COLOR_TEXT
        pygame.draw.rect(
            self.canvas,
            base,
            rect,
            border_radius=10,
        )
        pygame.draw.rect(self.canvas, COLOR_PANEL_EDGE, rect, 1, border_radius=10)
        text = self.label_font.render(label, True, text_color)
        self.canvas.blit(text, text.get_rect(center=rect.center))

    def _draw_footer(self) -> None:
        pygame.draw.line(self.canvas, COLOR_PANEL_EDGE, (82, 752), (1218, 752), 1)
        self._text(
            "SELECT  →  MOVE  ·  U UNDO  ·  R RESTART  ·  H HINT  ·  S SOLUTION  ·  P PAUSE",
            self.small_font,
            COLOR_MUTED,
            82,
            766,
        )

    def _draw_result_overlay(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 13, 21, 188))
        self.canvas.blit(overlay, (0, 0))

        for particle in self.confetti:
            x = int(particle["x"])
            y = int(particle["y"])
            color = particle["color"]
            pygame.draw.rect(self.canvas, color, (x, y, 5, 9), border_radius=2)

        panel = pygame.Rect(390, 196, 500, 410)
        pygame.draw.rect(self.canvas, (24, 34, 48), panel, border_radius=24)
        pygame.draw.rect(
            self.canvas,
            (99, 230, 165) if self.result == "victory" else (255, 98, 108),
            panel,
            width=2,
            border_radius=24,
        )

        if self.result == "victory":
            self._text("VICTORY", self.title_font, COLOR_GOLD, 550, 228)
            emoji_font = pygame.font.SysFont("segoeuiemoji", 64)
            emoji = emoji_font.render("🏆", True, (255, 209, 102))
            self.canvas.blit(emoji, (594, 284))

            if self.move_count <= 31:
                stars = 3
            elif self.move_count <= 34:
                stars = 2
            elif self.move_count <= 40:
                stars = 1
            else:
                stars = 1
            star_text = "★ " * stars + "☆ " * (3 - stars)
            self._text(star_text.strip(), self.world_font, COLOR_GOLD, 534, 366)
            self._text(
                f"{self.move_count} moves  ·  1 marble left",
                self.body_font,
                COLOR_TEXT,
                539,
                416,
            )
            central = (3, 3) in self.state.occupancy
            self._text(
                "PERFECT CENTER!" if central else "BOARD CLEARED!",
                self.label_font,
                COLOR_TEAL,
                562,
                452,
            )
        else:
            emoji_font = pygame.font.SysFont("segoeuiemoji", 64)
            emoji = emoji_font.render("🧩", True, (243, 245, 247))
            self.canvas.blit(emoji, (600, 235))
            self._text("NO MOVES LEFT", self.title_font, COLOR_TEXT, 494, 318)
            remaining = self.state.marble_count()
            self._text(
                f"{remaining} marbles remain",
                self.world_font,
                (255, 98, 108),
                558,
                378,
            )
            self._text(
                "Try undo or restart to find a better line.",
                self.body_font,
                COLOR_MUTED,
                503,
                424,
            )

        replay = pygame.Rect(480, 532, 150, 46)
        close = pygame.Rect(650, 532, 150, 46)
        for rect, label in ((replay, "PLAY AGAIN"), (close, "RESTART")):
            pygame.draw.rect(self.canvas, COLOR_PANEL, rect, border_radius=10)
            pygame.draw.rect(self.canvas, COLOR_PANEL_EDGE, rect, 1, border_radius=10)
            text = self.label_font.render(label, True, COLOR_TEXT)
            self.canvas.blit(text, text.get_rect(center=rect.center))

        self._text(
            "R or Enter - play again",
            self.small_font,
            COLOR_MUTED,
            551,
            588,
        )

    def _draw_pause_overlay(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 13, 21, 210))
        self.canvas.blit(overlay, (0, 0))
        panel = pygame.Rect(430, 300, 420, 200)
        pygame.draw.rect(self.canvas, COLOR_PANEL, panel, border_radius=20)
        pygame.draw.rect(self.canvas, COLOR_PANEL_EDGE, panel, 1, border_radius=20)
        self._text("PAUSED", self.title_font, COLOR_TEXT, 543, 340)
        self._text("Click anywhere or press P to continue", self.body_font, COLOR_MUTED, 485, 424)

    def _text(
        self,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        x: int,
        y: int,
    ) -> None:
        self.canvas.blit(font.render(text, True, color), (x, y))

    def _wrap_text(
        self,
        text: str,
        x: int,
        y: int,
        width: int,
        line_height: int,
        color: tuple[int, int, int],
    ) -> None:
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if self.small_font.size(candidate)[0] <= width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        for index, line in enumerate(lines[:3]):
            self._text(line, self.small_font, color, x, y + index * line_height)

    def _present(self) -> None:
        if self.display is None:
            return
        width, height = self.display.get_size()
        scale = min(width / WINDOW_WIDTH, height / WINDOW_HEIGHT)
        scaled_size = (
            max(1, round(WINDOW_WIDTH * scale)),
            max(1, round(WINDOW_HEIGHT * scale)),
        )
        frame = pygame.transform.smoothscale(self.canvas, scaled_size)
        self.display.fill(COLOR_BACKGROUND)
        left = (width - scaled_size[0]) // 2
        top = (height - scaled_size[1]) // 2
        self.display.blit(frame, (left, top))
        pygame.display.flip()
