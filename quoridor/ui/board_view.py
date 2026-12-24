"""Draws the board and works out which move the mouse is pointing at."""

import random
from typing import Optional

import pygame

from ..game.moves import HORIZONTAL, VERTICAL, Move, PawnMove, WallMove
from ..game.state import GameState
from . import theme
from .pixel_art import (KNIGHT_SIZE, draw_cross, draw_floor_tile, draw_knight, draw_target,
                        draw_wall)
from .pixel_font import draw_text

GAP_FOR_SIZE = {5: 6, 7: 5, 9: 4, 11: 3}     # width of the grooves on each board size
GROOVE_MARGIN = 0.12    # how far into a square the mouse still counts as "on the groove"
SLIDE_SPEED = 14        # how quickly a knight walks to its new square
BOB_TIME = 400          # milliseconds between the small jumps of the player to move


class BoardView:
    """The board for one board size, drawn inside a square area of the canvas."""

    def __init__(self, area: pygame.Rect, size: int):
        self.size = size
        self.gap = GAP_FOR_SIZE.get(size, 3)
        self.square = (area.width - (size + 1) * self.gap) // size
        self.pitch = self.square + self.gap      # from one square to the next
        width = size * self.pitch + self.gap
        self.rect = pygame.Rect(0, 0, width, width)
        self.rect.center = area.center
        self._floor = self._draw_floor()
        self._pawn_positions = None              # where the knights are drawn right now

    # ----- From board to screen -----

    def square_rect(self, row: int, col: int) -> pygame.Rect:
        return pygame.Rect(self.rect.x + self.gap + col * self.pitch,
                           self.rect.y + self.gap + row * self.pitch,
                           self.square, self.square)

    def wall_rect(self, wall: WallMove) -> pygame.Rect:
        corner = self.square_rect(wall.row, wall.col)
        length = 2 * self.square + self.gap
        if wall.orientation == HORIZONTAL:
            return pygame.Rect(corner.x, corner.bottom, length, self.gap)
        return pygame.Rect(corner.right, corner.y, self.gap, length)

    # ----- From screen to board -----

    def move_at(self, position) -> Optional[Move]:
        """Return the move under the mouse: a square, or a wall in a groove."""
        if not self.rect.collidepoint(position):
            return None
        x = position[0] - self.rect.x - self.gap
        y = position[1] - self.rect.y - self.gap
        in_column_groove = self._in_groove(x)
        in_row_groove = self._in_groove(y)
        if in_column_groove and not in_row_groove:
            return WallMove(self._nearest_middle(y), self._groove_index(x), VERTICAL)
        if in_row_groove:
            return WallMove(self._groove_index(y), self._nearest_middle(x), HORIZONTAL)
        row, col = int(y // self.pitch), int(x // self.pitch)
        if 0 <= row < self.size and 0 <= col < self.size:
            return PawnMove(row, col)
        return None

    def _in_groove(self, offset: float) -> bool:
        """True if a coordinate is on (or very near) a groove between two squares."""
        margin = self.square * GROOVE_MARGIN
        first, last = self.square - margin, (self.size - 1) * self.pitch + margin
        inside = offset % self.pitch
        return first <= offset <= last and (inside >= self.square - margin or inside <= margin)

    def _groove_index(self, offset: float) -> int:
        """The number of the groove nearest to a coordinate."""
        middle_of_first = self.square + self.gap / 2
        return self._clamp(round((offset - middle_of_first) / self.pitch))

    # The middle of a wall lies on a groove, so the nearest wall is found the same way.
    _nearest_middle = _groove_index

    def _clamp(self, index: int) -> int:
        return max(0, min(self.size - 2, index))

    # ----- Drawing -----

    def animate(self, state: GameState, seconds: float) -> None:
        """Walk the drawn knights towards their real squares."""
        targets = [pygame.Vector2(self.square_rect(*pawn).center) for pawn in state.pawns]
        if self._pawn_positions is None:
            self._pawn_positions = targets
            return
        step = min(1.0, seconds * SLIDE_SPEED)
        self._pawn_positions = [now.lerp(target, step)
                                for now, target in zip(self._pawn_positions, targets)]

    def draw(self, surface, state: GameState, last_move: Optional[Move] = None,
             show_moves: bool = False, hover: Optional[Move] = None, hover_legal: bool = False):
        surface.blit(self._floor, self.rect)
        self._draw_goals_and_labels(surface)
        if show_moves:
            for move in state.pawn_moves():
                draw_target(surface, self.square_rect(*move), large=move == hover)
        self._draw_knights(surface, state)
        for wall in state.placed_walls():
            draw_wall(surface, self.wall_rect(wall),
                      theme.BRICK_NEW if wall == last_move else theme.BRICK)
        if isinstance(hover, WallMove):
            self._draw_wall_preview(surface, hover, hover_legal)

    def _draw_floor(self) -> pygame.Surface:
        """The stone floor never changes, so it is drawn once and kept."""
        rng = random.Random(self.size)
        floor = pygame.Surface(self.rect.size)
        floor.fill(theme.BLACK)
        for row in range(self.size):
            for col in range(self.size):
                tile = self.square_rect(row, col).move(-self.rect.x, -self.rect.y)
                draw_floor_tile(floor, tile, rng)
        return floor

    def _draw_goals_and_labels(self, surface):
        """Mark each player's goal edge in their colour, and label rows and columns."""
        for player, y in ((0, self.rect.y - 4), (1, self.rect.bottom)):
            main, _, light = theme.PLAYER_COLOURS[player]
            surface.fill(theme.BLACK, (self.rect.x, y, self.rect.width, 4))
            for x in range(self.rect.x + self.gap, self.rect.right - self.gap, 8):
                width = min(7, self.rect.right - self.gap - x)
                surface.fill(main, (x, y, width, 3))
                surface.fill(light, (x, y, width, 1))
        for i in range(self.size):
            square = self.square_rect(i, i)
            draw_text(surface, self.size - i, (self.rect.x - 7, square.centery),
                      theme.TEXT_DIM, anchor="center")
            draw_text(surface, chr(ord("a") + i), (square.centerx, self.rect.bottom + 5),
                      theme.TEXT_DIM, anchor="midtop")

    def _draw_knights(self, surface, state):
        if self._pawn_positions is None:
            self.animate(state, 0)
        scale = max(1, self.square // KNIGHT_SIZE[0])
        for player, (x, y) in enumerate(self._pawn_positions):
            feet = y + KNIGHT_SIZE[1] * scale // 2
            surface.fill((48, 44, 62), (round(x) - 6 * scale, round(feet) - 1, 12 * scale, 2))
            if state.winner is None and state.turn == player:
                y -= pygame.time.get_ticks() // BOB_TIME % 2
            draw_knight(surface, player, (x, y), scale)

    def _draw_wall_preview(self, surface, wall, legal):
        """Show where a wall would go: green if it is legal, red with a cross if not."""
        rect = self.wall_rect(wall)
        draw_wall(surface, rect, theme.BRICK_LEGAL if legal else theme.BRICK_ILLEGAL)
        if not legal:
            draw_cross(surface, rect.center)
