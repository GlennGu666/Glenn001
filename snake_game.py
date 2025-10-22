"""Terminal-based Snake game implemented with curses.

Controls
========
- Arrow keys: Move the snake.
- P: Pause/resume the game.
- R: Restart after a game over or while paused.
- Q: Quit the game.

Run the script with `python snake_game.py` inside a terminal that supports
curses (most UNIX-like systems)."""

from __future__ import annotations

import curses
import random
from dataclasses import dataclass
from typing import List, Tuple


@dataclass(frozen=True)
class Point:
    x: int
    y: int


Direction = Tuple[int, int]


class SnakeGame:
    """Main game controller for Snake."""

    OPPOSITE_DIRECTIONS = {
        (0, -1): (0, 1),
        (0, 1): (0, -1),
        (-1, 0): (1, 0),
        (1, 0): (-1, 0),
    }

    def __init__(self, stdscr: "curses._CursesWindow", width: int = 40, height: int = 20, speed_ms: int = 120) -> None:
        self.stdscr = stdscr
        self.width = width
        self.height = height
        self.speed_ms = speed_ms

        curses.curs_set(0)
        self.stdscr.nodelay(False)
        self.stdscr.keypad(True)
        self.stdscr.clear()

        board_top = 3
        board_left = 2
        self.board = curses.newwin(height + 2, width + 2, board_top, board_left)
        self.board.keypad(True)
        self.board.timeout(self.speed_ms)

        self.running = True
        self.high_score = 0
        self.reset()

    def reset(self) -> None:
        """Reset the game state for a new game."""
        mid_x = self.width // 2
        mid_y = self.height // 2
        self.snake: List[Point] = [
            Point(mid_x, mid_y),
            Point(mid_x - 1, mid_y),
            Point(mid_x - 2, mid_y),
        ]
        self.direction: Direction = (1, 0)
        self.pending_direction: Direction = self.direction
        self.score = 0
        self.paused = False
        self.game_over = False
        self.message = ""
        self.board.timeout(self.speed_ms)
        self.food = self._place_food()
        self._render()

    def _place_food(self) -> Point:
        """Return a random empty location for the food."""
        available = [
            Point(x, y)
            for x in range(1, self.width + 1)
            for y in range(1, self.height + 1)
            if Point(x, y) not in self.snake
        ]
        if not available:
            return self.snake[0]
        return random.choice(available)

    def _handle_direction(self, key: int) -> None:
        mapping = {
            curses.KEY_UP: (0, -1),
            curses.KEY_DOWN: (0, 1),
            curses.KEY_LEFT: (-1, 0),
            curses.KEY_RIGHT: (1, 0),
        }
        if key in mapping:
            new_direction = mapping[key]
            if SnakeGame.OPPOSITE_DIRECTIONS[self.direction] != new_direction:
                self.pending_direction = new_direction

    def _handle_input(self, key: int) -> None:
        if key == -1:
            return
        if key in (ord("q"), ord("Q")):
            self.running = False
            return
        if key in (ord("p"), ord("P")) and not self.game_over:
            self.paused = not self.paused
            self.message = "Paused. Press P to resume, R to restart, or Q to quit."
            if not self.paused:
                self.message = ""
            return
        if key in (ord("r"), ord("R")):
            self.reset()
            return
        if not self.paused and not self.game_over:
            self._handle_direction(key)

    def _step(self) -> None:
        self.direction = self.pending_direction
        head = self.snake[0]
        dx, dy = self.direction
        new_head = Point(head.x + dx, head.y + dy)

        if self._collides(new_head):
            self.game_over = True
            self.high_score = max(self.high_score, self.score)
            self.message = "Game over! Press R to restart or Q to quit."
            return

        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 10
            self.food = self._place_food()
            # Increase speed slightly but keep playable.
            new_timeout = max(60, int(self.speed_ms * 0.95))
            self.board.timeout(new_timeout)
            self.speed_ms = new_timeout
        else:
            self.snake.pop()

    def _collides(self, point: Point) -> bool:
        hit_wall = point.x < 1 or point.x > self.width or point.y < 1 or point.y > self.height
        hits_body = point in self.snake
        return hit_wall or hits_body

    def _render(self) -> None:
        self._draw_hud()
        self.board.erase()
        self.board.border()
        for index, segment in enumerate(self.snake):
            ch = "@" if index == 0 else "o"
            self.board.addch(segment.y, segment.x, ch)
        if not self.game_over or self.food not in self.snake:
            self.board.addch(self.food.y, self.food.x, "*")
        self.board.refresh()

    def _draw_hud(self) -> None:
        hud_lines = [
            f"Score: {self.score}   High Score: {self.high_score}",
            "Arrows to move. P: Pause/Resume  R: Restart  Q: Quit",
        ]
        if self.message:
            hud_lines.append(self.message)
        else:
            hud_lines.append("")

        for idx, line in enumerate(hud_lines):
            self.stdscr.move(idx, 0)
            self.stdscr.clrtoeol()
            self.stdscr.addstr(idx, 0, line[: self.width + 10])
        self.stdscr.refresh()

    def run(self) -> None:
        while self.running:
            self._render()
            key = self.board.getch()
            self._handle_input(key)
            if not self.running:
                break
            if not self.paused and not self.game_over:
                self._step()


def main(stdscr: "curses._CursesWindow") -> None:
    game = SnakeGame(stdscr)
    game.run()


if __name__ == "__main__":
    curses.wrapper(main)
