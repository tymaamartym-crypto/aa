#!/usr/bin/env python3
"""Terminal Tetris implemented with curses (no external dependencies)."""

from __future__ import annotations

import curses
import random
import sys
import time
from collections import deque
from dataclasses import dataclass

BOARD_WIDTH = 10
BOARD_HEIGHT = 20
TICK_START = 0.45
TICK_FAST = 0.05
SPEED_UP_EVERY = 10
MIN_TICK = 0.08

# 4x4 piece definitions
PIECES = {
    "I": [
        ["....", "####", "....", "...."],
        ["..#.", "..#.", "..#.", "..#."],
    ],
    "O": [
        [".##.", ".##.", "....", "...."],
    ],
    "T": [
        ["....", ".###", "..#.", "...."],
        ["..#.", ".##.", "..#.", "...."],
        ["..#.", ".###", "....", "...."],
        ["..#.", "..##", "..#.", "...."],
    ],
    "S": [
        ["....", "..##", ".##.", "...."],
        ["..#.", "..##", "...#", "...."],
    ],
    "Z": [
        ["....", ".##.", "..##", "...."],
        ["...#", "..##", "..#.", "...."],
    ],
    "J": [
        ["....", ".###", "...#", "...."],
        ["..##", "..#.", "..#.", "...."],
        [".#..", ".###", "....", "...."],
        ["..#.", "..#.", ".##.", "...."],
    ],
    "L": [
        ["....", ".###", ".#..", "...."],
        ["..#.", "..#.", "..##", "...."],
        ["...#", ".###", "....", "...."],
        [".##.", "..#.", "..#.", "...."],
    ],
}


@dataclass
class Piece:
    name: str
    rotation: int = 0
    x: int = BOARD_WIDTH // 2 - 2
    y: int = -1

    @property
    def matrix(self) -> list[str]:
        variants = PIECES[self.name]
        return variants[self.rotation % len(variants)]

    def rotated(self) -> "Piece":
        return Piece(self.name, self.rotation + 1, self.x, self.y)


class Tetris:
    def __init__(self) -> None:
        self.board = [[0 for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False

        self._bag: deque[str] = deque()
        self.active = self._new_piece()
        self.next_piece = self._new_piece()

    def _refill_bag(self) -> None:
        names = list(PIECES.keys())
        random.shuffle(names)
        self._bag.extend(names)

    def _new_piece(self) -> Piece:
        if not self._bag:
            self._refill_bag()
        return Piece(self._bag.popleft())

    def _cells(self, piece: Piece) -> list[tuple[int, int]]:
        cells = []
        for py, row in enumerate(piece.matrix):
            for px, val in enumerate(row):
                if val == "#":
                    cells.append((piece.x + px, piece.y + py))
        return cells

    def _collides(self, piece: Piece) -> bool:
        for x, y in self._cells(piece):
            if x < 0 or x >= BOARD_WIDTH or y >= BOARD_HEIGHT:
                return True
            if y >= 0 and self.board[y][x]:
                return True
        return False

    def _lock_piece(self) -> None:
        for x, y in self._cells(self.active):
            if y < 0:
                self.game_over = True
                return
            self.board[y][x] = 1

        cleared = self._clear_lines()
        if cleared:
            self.lines += cleared
            self.score += {1: 100, 2: 300, 3: 500, 4: 800}[cleared] * self.level
            self.level = self.lines // SPEED_UP_EVERY + 1

        self.active = self.next_piece
        self.next_piece = self._new_piece()
        if self._collides(self.active):
            self.game_over = True

    def _clear_lines(self) -> int:
        new_board = [row for row in self.board if not all(row)]
        cleared = BOARD_HEIGHT - len(new_board)
        for _ in range(cleared):
            new_board.insert(0, [0 for _ in range(BOARD_WIDTH)])
        self.board = new_board
        return cleared

    def move(self, dx: int, dy: int) -> bool:
        moved = Piece(self.active.name, self.active.rotation, self.active.x + dx, self.active.y + dy)
        if self._collides(moved):
            if dy == 1 and dx == 0:
                self._lock_piece()
            return False
        self.active = moved
        return True

    def rotate(self) -> None:
        rotated = self.active.rotated()
        if not self._collides(rotated):
            self.active = rotated
            return
        for kick in (-1, 1, -2, 2):
            shifted = Piece(rotated.name, rotated.rotation, rotated.x + kick, rotated.y)
            if not self._collides(shifted):
                self.active = shifted
                return

    def hard_drop(self) -> None:
        while self.move(0, 1):
            self.score += 2

    def soft_drop(self) -> None:
        if self.move(0, 1):
            self.score += 1

    def tick_duration(self) -> float:
        speed = TICK_START - (self.level - 1) * 0.035
        return max(MIN_TICK, speed)


def _safe_addstr(stdscr: curses.window, y: int, x: int, text: str) -> None:
    try:
        stdscr.addstr(y, x, text)
    except curses.error:
        return


def draw(stdscr: curses.window, game: Tetris) -> None:
    stdscr.erase()
    stdscr.border()

    max_y, max_x = stdscr.getmaxyx()
    min_h = BOARD_HEIGHT + 2
    min_w = 48
    if max_y < min_h or max_x < min_w:
        _safe_addstr(stdscr, 1, 2, f"Terminal too small: need >= {min_w}x{min_h}")
        _safe_addstr(stdscr, 2, 2, f"Current size: {max_x}x{max_y}")
        _safe_addstr(stdscr, 4, 2, "Resize terminal and continue playing.")
        _safe_addstr(stdscr, 5, 2, "Press q to quit.")
        stdscr.refresh()
        return

    origin_x = 2
    origin_y = 1

    for y in range(BOARD_HEIGHT):
        for x in range(BOARD_WIDTH):
            filled = game.board[y][x]
            ch = "██" if filled else "  "
            _safe_addstr(stdscr, origin_y + y, origin_x + x * 2, ch)

    for x, y in game._cells(game.active):
        if y >= 0:
            _safe_addstr(stdscr, origin_y + y, origin_x + x * 2, "██")

    side_x = origin_x + BOARD_WIDTH * 2 + 3
    _safe_addstr(stdscr, origin_y, side_x, f"Score: {game.score}")
    _safe_addstr(stdscr, origin_y + 1, side_x, f"Lines: {game.lines}")
    _safe_addstr(stdscr, origin_y + 2, side_x, f"Level: {game.level}")
    _safe_addstr(stdscr, origin_y + 4, side_x, "Next:")

    for py, row in enumerate(game.next_piece.matrix):
        for px, val in enumerate(row):
            if val == "#":
                _safe_addstr(stdscr, origin_y + 5 + py, side_x + px * 2, "██")

    _safe_addstr(stdscr, origin_y + 11, side_x, "Controls:")
    _safe_addstr(stdscr, origin_y + 12, side_x, "←/→ : move")
    _safe_addstr(stdscr, origin_y + 13, side_x, "↑   : rotate")
    _safe_addstr(stdscr, origin_y + 14, side_x, "↓   : soft drop")
    _safe_addstr(stdscr, origin_y + 15, side_x, "space: hard drop")
    _safe_addstr(stdscr, origin_y + 16, side_x, "r   : restart")
    _safe_addstr(stdscr, origin_y + 17, side_x, "q   : quit")

    if game.game_over:
        _safe_addstr(stdscr, origin_y + 9, side_x, "GAME OVER")
        _safe_addstr(stdscr, origin_y + 10, side_x, "Press r")

    stdscr.refresh()


def run(stdscr: curses.window) -> None:
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    game = Tetris()
    last_tick = time.monotonic()

    while True:
        draw(stdscr, game)

        key = stdscr.getch()
        if key == ord("q"):
            break
        if key == ord("r"):
            game = Tetris()
            last_tick = time.monotonic()
            continue

        if not game.game_over:
            if key == curses.KEY_LEFT:
                game.move(-1, 0)
            elif key == curses.KEY_RIGHT:
                game.move(1, 0)
            elif key == curses.KEY_DOWN:
                game.soft_drop()
            elif key == curses.KEY_UP:
                game.rotate()
            elif key == ord(" "):
                game.hard_drop()

            now = time.monotonic()
            if now - last_tick >= game.tick_duration():
                game.move(0, 1)
                last_tick = now

        time.sleep(TICK_FAST)


def main() -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("This game needs an interactive terminal (TTY).", file=sys.stderr)
        print("Run it directly in your terminal: python3 tetris.py", file=sys.stderr)
        return 1

    try:
        curses.wrapper(run)
    except curses.error as err:
        print(f"Curses failed to initialize: {err}", file=sys.stderr)
        print("Try setting TERM, e.g.: TERM=xterm-256color python3 tetris.py", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
