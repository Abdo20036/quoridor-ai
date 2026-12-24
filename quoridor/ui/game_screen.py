"""The screen where the game is played: the board and the side panel."""

import pygame

from ..ai.players import create_player
from ..game.match import IllegalMove, Match
from ..game.moves import to_text
from ..game.storage import save_match
from . import theme
from .board_view import BoardView
from .computer import ComputerTurn
from .pixel_art import draw_brick, draw_knight, draw_panel
from .pixel_font import LINE_HEIGHT, draw_text, wrap_text
from .screen import Screen
from .widgets import Button

BOARD_AREA = pygame.Rect(16, 6, 220, 220)
PANEL_X, PANEL_WIDTH = 244, 112
PANEL_CENTRE = PANEL_X + PANEL_WIDTH // 2
MOVES_SHOWN = 4          # lines in the move list, one for each pair of turns


class GameScreen(Screen):
    def __init__(self, app, match: Match):
        self.app = app
        self.match = match
        self.board = BoardView(BOARD_AREA, match.settings.size)
        self.computer = (create_player(match.settings.ai_level)
                         if match.settings.vs_computer else None)
        self.turn_in_progress = None      # a ComputerTurn while the computer thinks
        self.notice = None                # (text, colour) shown until the next move
        self.buttons = self._create_buttons()
        x, y = BOARD_AREA.centerx, BOARD_AREA.centery + 16
        self.end_buttons = [
            Button((x - 74, y, 72, 16), "Play again", self.restart, primary=True),
            Button((x + 2, y, 72, 16), "Main menu", self.app.show_menu),
        ]
        self.shortcuts = {pygame.K_z: self.undo, pygame.K_y: self.redo,
                          pygame.K_s: self.save, pygame.K_o: self.load, pygame.K_n: self.restart}

    def _create_buttons(self):
        actions = [
            ("Undo", self.undo, lambda: self.match.can_undo),
            ("Redo", self.redo, lambda: self.match.can_redo),
            ("Save", self.save, lambda: True),
            ("Load", self.load, lambda: True),
            ("Reset", self.restart, lambda: True),
            ("Menu", self.app.show_menu, lambda: True),
        ]
        return [Button((PANEL_X + i % 3 * 38, 183 + i // 3 * 18, 36, 16), text, action,
                       enabled=enabled)
                for i, (text, action, enabled) in enumerate(actions)]

    # ----- Actions -----

    def _position_changed(self, notice=None):
        """Call after any change of position. Forgets a computer turn in progress."""
        self.turn_in_progress = None
        self.notice = notice

    def undo(self):
        if self.match.undo():
            self._position_changed(("Move taken back.", theme.TEXT_DIM))

    def redo(self):
        if self.match.redo():
            self._position_changed(("Move played again.", theme.TEXT_DIM))

    def save(self):
        try:
            save_match(self.match)
            self.notice = ("Game saved.", theme.GOLD)
        except OSError:
            self.notice = ("The game could not be saved.", theme.RED)

    def load(self):
        self.app.show_load_screen(back_to=self)

    def restart(self):
        self.app.start_match(self.match.settings)

    def _play(self, move):
        try:
            self.match.play(move)
            self._position_changed()
        except IllegalMove as error:
            self.notice = (str(error), theme.RED)

    # ----- Input and updates -----

    @property
    def human_can_play(self) -> bool:
        return self.match.state.winner is None and not self.match.computer_to_move

    @property
    def thinking(self) -> bool:
        return self.turn_in_progress is not None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.show_menu()
            elif event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META) and event.key in self.shortcuts:
                self.shortcuts[event.key]()
            return
        buttons = list(self.buttons)
        if self.match.state.winner is not None:
            buttons += self.end_buttons
        if any(button.handle_event(event) for button in buttons):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.human_can_play:
            move = self.board.move_at(event.pos)
            if move is not None:
                self._play(move)

    def update(self, seconds):
        self.board.animate(self.match.state, seconds)
        if not self.match.computer_to_move:
            return
        if self.turn_in_progress is None:
            self.turn_in_progress = ComputerTurn(self.computer, self.match.state)
        elif self.turn_in_progress.error:
            self.notice = ("The computer player failed. Undo or reset.", theme.RED)
        else:
            move = self.turn_in_progress.result()
            if move is not None:
                self._play(move)

    # ----- Drawing -----

    def _player_name(self, player: int) -> str:
        settings = self.match.settings
        if not settings.vs_computer:
            return theme.PLAYER_NAMES[player]
        return "You" if player == settings.human_side else f"{settings.ai_level} CPU"

    def _status(self) -> str:
        """The main message: who won, or whose turn it is."""
        state = self.match.state
        if state.winner is not None:
            name = self._player_name(state.winner)
            return f"{name} {'win' if name == 'You' else 'wins'}!"
        if self.match.computer_to_move:
            return "Thinking..."
        name = self._player_name(state.turn)
        return "Your turn" if name == "You" else f"{name}'s turn"

    def draw(self, surface):
        match, state = self.match, self.match.state
        hover = self.board.move_at(pygame.mouse.get_pos()) if self.human_can_play else None
        self.board.draw(surface, state, last_move=match.moves[-1] if match.moves else None,
                        show_moves=self.human_can_play, hover=hover,
                        hover_legal=hover is not None and state.is_legal(hover))
        draw_text(surface, "Quoridor", (PANEL_CENTRE, 4), theme.GOLD, scale=2, anchor="midtop",
                  shadow=(150, 60, 30))
        self._draw_status(surface, 23)
        for player in (0, 1):
            self._draw_player_card(surface, player, 74 + player * 28)
        self._draw_move_list(surface, 130)
        for button in self.buttons:
            button.draw(surface)
        self._draw_footer(surface, 221)
        if state.winner is not None:
            self._draw_winner(surface)

    def _draw_status(self, surface, y):
        """Whose turn it is, with a hint or the reason a move was refused below it."""
        state = self.match.state
        player = state.turn if state.winner is None else state.winner
        draw_panel(surface, (PANEL_X, y, PANEL_WIDTH, 50))
        draw_knight(surface, player, (PANEL_X + 13, y + 11))
        draw_text(surface, self._status(), (PANEL_X + 25, y + 12),
                  theme.PLAYER_COLOURS[player][2], anchor="midleft")
        text, colour = self.notice or (self._hint(), theme.TEXT_DIM)
        for i, line in enumerate(wrap_text(text, PANEL_WIDTH - 8)[:3]):
            draw_text(surface, line, (PANEL_X + 5, y + 21 + i * LINE_HEIGHT), colour)

    def _hint(self) -> str:
        if self.human_can_play:
            return "Step to a gold tile, or build in a gap."
        return ""

    def _draw_player_card(self, surface, player, y):
        state = self.match.state
        draw_panel(surface, (PANEL_X, y, PANEL_WIDTH, 27))
        if state.winner is None and state.turn == player:
            pygame.draw.rect(surface, theme.GOLD, (PANEL_X + 1, y + 1, PANEL_WIDTH - 2, 25), 1)
        draw_text(surface, self._player_name(player), (PANEL_X + 5, y + 5),
                  theme.PLAYER_COLOURS[player][0])
        left, total = state.walls_left[player], self.match.settings.walls
        draw_text(surface, left, (PANEL_X + PANEL_WIDTH - 5, y + 5), anchor="topright")
        # Up to ten full bricks fit in the card. With more walls, the bricks are narrower.
        width = 8 if total <= 10 else 4
        for i in range(total):
            draw_brick(surface, PANEL_X + 6 + i * (width + 2 if total <= 10 else width + 1),
                       y + 16, width, theme.BRICK if i < left else theme.BUTTON_OFF)

    def _draw_move_list(self, surface, y):
        """The latest moves, one line for each pair of turns."""
        draw_panel(surface, (PANEL_X, y, PANEL_WIDTH, 51))
        texts = [to_text(move, self.match.settings.size) for move in self.match.moves]
        lines = (len(texts) + 1) // 2
        first = max(0, lines - MOVES_SHOWN)
        if not texts:
            draw_text(surface, "No moves yet", (PANEL_CENTRE, y + 25), theme.TEXT_OFF,
                      anchor="center")
        for line in range(first, lines):
            row_y = y + 6 + (line - first) * 11
            draw_text(surface, line + 1, (PANEL_X + 5, row_y), theme.TEXT_DIM)
            for side, text in enumerate(texts[2 * line:2 * line + 2]):
                draw_text(surface, text, (PANEL_X + 32 + side * 40, row_y),
                          theme.PLAYER_COLOURS[side][0])

    def _draw_footer(self, surface, y):
        """What the computer's last search did, or the main shortcuts."""
        info = self.computer.last_search if self.computer else None
        if info:
            lines = (f"Depth {info.depth}: {info.seconds:.2f} s", f"{info.nodes:,} positions")
        else:
            lines = ("Ctrl+Z undo", "Esc menu")
        for i, line in enumerate(lines):
            draw_text(surface, line, (PANEL_X + 2, y + i * LINE_HEIGHT), theme.TEXT_DIM)

    def _draw_winner(self, surface):
        shade = pygame.Surface(self.board.rect.size, pygame.SRCALPHA)
        shade.fill(theme.BLACK + (150,))
        surface.blit(shade, self.board.rect)
        box = pygame.Rect(0, 0, 204, 88)
        box.center = BOARD_AREA.center
        winner = self.match.state.winner
        draw_panel(surface, box)
        pygame.draw.rect(surface, theme.GOLD, box.inflate(-2, -2), 1)
        draw_knight(surface, winner, (box.centerx, box.y + 17))
        draw_text(surface, self._status(), (box.centerx, box.y + 29),
                  theme.PLAYER_COLOURS[winner][0], scale=2, anchor="midtop")
        draw_text(surface, f"Goal reached in {(len(self.match.moves) + 1) // 2} turns",
                  (box.centerx, box.y + 48), theme.TEXT_DIM, anchor="midtop")
        for button in self.end_buttons:
            button.draw(surface)
