"""Tests that drive the real window through mouse clicks, without showing it."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

from quoridor.game import storage
from quoridor.game.match import MatchSettings
from quoridor.game.moves import HORIZONTAL, PawnMove, WallMove
from quoridor.game.state import GameState
from quoridor.ui import computer
from quoridor.ui.app import App
from quoridor.ui.board_view import BoardView
from quoridor.ui.game_screen import BOARD_AREA, PANEL_WIDTH, GameScreen
from quoridor.ui.menu_screens import WALLS_FOR_SIZE, LoadScreen, MenuScreen
from quoridor.ui.pixel_font import text_width, wrap_text


@pytest.fixture(scope="module")
def window():
    return App()


@pytest.fixture
def app(window, tmp_path, monkeypatch):
    """The app at its start screen, with saved games going to a temporary folder."""
    monkeypatch.setattr(storage.save_match, "__defaults__", (tmp_path,))
    monkeypatch.setattr(storage.list_saves, "__defaults__", (tmp_path,))
    monkeypatch.setattr(computer, "MIN_THINKING_TIME", 0)
    window.last_settings = MatchSettings()
    window.show_menu()
    return window


def click(app, position):
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position))
    app.frame(0.02)


def press(app, text):
    """Click the button with this text on the current screen."""
    screen = app.screen
    controls = getattr(screen, "controls", None) or screen.buttons + screen.end_buttons
    buttons = []
    for control in controls:
        buttons += [b for _, b in control.buttons] if hasattr(control, "value") and hasattr(
            control, "on_change") else getattr(control, "buttons", [control])
    click(app, next(b.rect.center for b in buttons if b.text == text))


def click_move(app, move):
    board = app.screen.board
    rect = board.square_rect(*move) if isinstance(move, PawnMove) else board.wall_rect(move)
    click(app, rect.center)


@pytest.mark.parametrize("size", WALLS_FOR_SIZE)
def test_every_legal_move_can_be_clicked(size):
    board = BoardView(BOARD_AREA, size)
    state = GameState.initial(size)
    offset = board.square * 0.3                  # to either side of the wall's centre
    for wall in state.wall_moves():
        x, y = board.wall_rect(wall).center
        for side in (-offset, offset):
            point = (x + side, y) if wall.orientation == HORIZONTAL else (x, y + side)
            assert board.move_at(point) == wall
    for row in range(size):
        for col in range(size):
            assert board.move_at(board.square_rect(row, col).center) == PawnMove(row, col)
    assert board.move_at((0, 0)) is None


@pytest.mark.parametrize("message", [
    "A wall must be completely on the board.", "Walls cannot cross.", "Walls cannot overlap.",
    "Your pawn cannot move there.", "You have no walls left.",
    "That wall would close the last path to the goal.", "The game could not be saved.",
    "The computer player failed. Undo or reset.", "Step to a gold tile, or build in a gap.",
])
def test_every_message_fits_in_the_side_panel(message):
    lines = wrap_text(message, PANEL_WIDTH - 8)
    assert len(lines) <= 3
    assert all(text_width(line) <= PANEL_WIDTH - 8 for line in lines)


def test_menu_settings_reach_the_game(app):
    for text in ("Human vs Computer", "Hard", "Second (Orange)", "7 x 7", "+", "Start game"):
        press(app, text)
    assert app.screen.match.settings == MatchSettings(7, WALLS_FOR_SIZE[7] + 1, "hard", 1)


def test_human_vs_human_with_an_illegal_move(app):
    press(app, "Human vs Human")
    press(app, "Start game")
    game = app.screen
    click_move(app, PawnMove(7, 4))
    click_move(app, PawnMove(4, 4))                  # too far away
    assert game.match.ply == 1
    assert game.notice[0] == "Your pawn cannot move there."
    click_move(app, PawnMove(1, 4))
    assert game.match.ply == 2 and game.notice is None
    press(app, "Undo")
    assert game.match.ply == 1
    press(app, "Redo")
    assert game.match.ply == 2
    press(app, "Reset")
    assert app.screen.match.ply == 0


def test_save_then_load(app):
    app.start_match(MatchSettings())
    click_move(app, PawnMove(7, 4))
    press(app, "Save")
    press(app, "Menu")
    assert isinstance(app.screen, MenuScreen)
    press(app, "Load game")
    assert isinstance(app.screen, LoadScreen)
    click(app, app.screen.controls[1].rect.center)
    assert isinstance(app.screen, GameScreen)
    assert app.screen.match.moves == [PawnMove(7, 4)]


@pytest.mark.parametrize("level", ["easy", "medium", "hard"])
def test_a_full_game_against_each_level(app, level):
    """The human follows the shortest path. A small board keeps the Hard game short."""
    app.start_match(MatchSettings(size=5, walls=3, ai_level=level))
    game = app.screen
    if level == "hard":
        game.computer.time_limit = 0.3
    for _ in range(20_000):
        state = game.match.state
        if state.winner is not None:
            break
        if game.human_can_play:
            click_move(app, min(state.pawn_moves(),
                                key=lambda move: state.distance_to_goal(0, move)))
        else:
            app.frame(0.02)
    assert game.match.state.winner is not None
    app.frame(0.02)                                   # draws the winner message
    press(app, "Play again")
    assert app.screen.match.ply == 0


def test_undo_while_the_computer_is_thinking(app):
    app.start_match(MatchSettings(ai_level="hard"))
    game = app.screen
    game.computer.time_limit = 0.4
    click_move(app, PawnMove(7, 4))
    assert game.thinking
    press(app, "Undo")
    assert game.match.ply == 0 and not game.thinking
    pygame.time.wait(500)
    app.frame(0.02)
    assert game.match.ply == 0                        # the late answer is ignored
