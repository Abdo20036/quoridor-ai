"""Tests for undo/redo and saved games."""

import json

import pytest

from quoridor.game.match import IllegalMove, Match, MatchSettings
from quoridor.game.moves import HORIZONTAL, PawnMove, WallMove
from quoridor.game.storage import SaveError, list_saves, load_match, save_match


def play(match, *moves):
    for move in moves:
        match.play(move)


def test_undo_and_redo_human_vs_human():
    match = Match(MatchSettings())
    play(match, PawnMove(7, 4), PawnMove(1, 4))
    assert match.undo() and match.ply == 1
    assert match.undo() and match.ply == 0
    assert not match.can_undo and not match.undo()
    assert match.redo() and match.redo() and match.ply == 2
    assert not match.can_redo


def test_undo_against_the_computer_takes_back_both_moves():
    match = Match(MatchSettings(ai_level="easy", human_side=0))
    play(match, PawnMove(7, 4), PawnMove(1, 4))
    match.undo()
    assert match.ply == 0
    match.redo()
    assert match.ply == 2 and not match.computer_to_move


def test_cannot_undo_the_computers_opening_move():
    match = Match(MatchSettings(ai_level="easy", human_side=1))
    assert match.computer_to_move
    play(match, PawnMove(7, 4))
    assert not match.can_undo


def test_playing_after_undo_drops_the_undone_moves():
    match = Match(MatchSettings())
    play(match, PawnMove(7, 4), PawnMove(1, 4))
    match.undo()
    play(match, WallMove(3, 3, HORIZONTAL))
    assert match.moves == [PawnMove(7, 4), WallMove(3, 3, HORIZONTAL)]
    assert not match.can_redo


def test_illegal_move_changes_nothing():
    match = Match(MatchSettings())
    with pytest.raises(IllegalMove):
        match.play(PawnMove(5, 5))
    assert match.ply == 0


def test_save_and_load(tmp_path):
    match = Match(MatchSettings(size=7, walls=5, ai_level="hard", human_side=1))
    play(match, PawnMove(5, 3), WallMove(4, 2, HORIZONTAL))
    path = save_match(match, tmp_path)
    loaded = load_match(path)
    assert loaded.settings == match.settings
    assert loaded.moves == match.moves
    assert loaded.state.pawns == match.state.pawns
    assert loaded.can_undo is match.can_undo
    assert list_saves(tmp_path) == [path]


@pytest.mark.parametrize("change", [
    {"moves": ["e9"]}, {"moves": ["?"]}, {"moves": [5]}, {"moves": None}, {"size": 8}, {"size": 99},
    {"walls": -1}, {"ai_level": "genius"}, {"human_side": 7},
])
def test_damaged_saves_are_rejected(tmp_path, change):
    path = save_match(Match(MatchSettings()), tmp_path)
    path.write_text(json.dumps({**json.loads(path.read_text()), **change}))
    with pytest.raises(SaveError):
        load_match(path)


def test_file_that_is_not_json(tmp_path):
    path = tmp_path / "quoridor_bad.json"
    path.write_text("hello")
    with pytest.raises(SaveError):
        load_match(path)
