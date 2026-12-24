"""Tests for the Quoridor rules in Section 2 of the project requirements."""

from collections import deque

import pytest

from quoridor.game.moves import HORIZONTAL, VERTICAL, PawnMove, WallMove, from_text, to_text
from quoridor.game.state import DIRECTIONS, GameState


def position(pawn0, pawn1, walls=(), turn=0, size=9, walls_left=(10, 10)):
    """Build a position by hand from a list of walls."""
    h = sum(1 << (w.row * size + w.col) for w in walls if w.orientation == HORIZONTAL)
    v = sum(1 << (w.row * size + w.col) for w in walls if w.orientation == VERTICAL)
    return GameState(size, (pawn0, pawn1), walls_left, turn, h, v)


def queue_bfs_distance(state, player):
    """A plain queue BFS, used to check the fast bit-set BFS."""
    start = state.pawns[player]
    queue, seen = deque([(start, 0)]), {start}
    while queue:
        square, distance = queue.popleft()
        if square[0] == state.goal_row(player):
            return distance
        for step in DIRECTIONS:
            if state.can_step(square, step):
                neighbour = (square[0] + step[0], square[1] + step[1])
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append((neighbour, distance + 1))
    return None


# ----- Set-up -----

def test_starting_position():
    state = GameState.initial()
    assert state.pawns == ((8, 4), (0, 4))
    assert state.walls_left == (10, 10)
    assert state.distance_to_goal(0) == state.distance_to_goal(1) == 8
    assert state.winner is None


def test_all_first_moves():
    state = GameState.initial()
    assert set(state.pawn_moves()) == {PawnMove(7, 4), PawnMove(8, 3), PawnMove(8, 5)}
    assert len(state.wall_moves()) == 128      # 8 x 8 places, two orientations


@pytest.mark.parametrize("size", [2, 4, 8, 1])
def test_board_size_must_be_odd(size):
    with pytest.raises(ValueError):
        GameState.initial(size)


# ----- Pawn movement and jumps -----

def test_pawn_cannot_move_diagonally_or_through_walls():
    state = position((4, 4), (0, 0), [WallMove(3, 4, HORIZONTAL), WallMove(4, 4, VERTICAL)])
    assert set(state.pawn_moves()) == {PawnMove(5, 4), PawnMove(4, 3)}


def test_wall_blocks_both_squares_it_covers():
    wall = [WallMove(3, 4, HORIZONTAL)]
    assert PawnMove(3, 4) not in position((4, 4), (0, 0), wall).pawn_moves()
    assert PawnMove(3, 5) not in position((4, 5), (0, 0), wall).pawn_moves()
    assert PawnMove(3, 6) in position((4, 6), (0, 0), wall).pawn_moves()


def test_straight_jump():
    moves = position((4, 4), (3, 4)).pawn_moves()
    assert set(moves) == {PawnMove(2, 4), PawnMove(5, 4), PawnMove(4, 3), PawnMove(4, 5)}


def test_diagonal_jump_when_a_wall_is_behind_the_opponent():
    moves = position((4, 4), (3, 4), [WallMove(2, 4, HORIZONTAL)]).pawn_moves()
    assert PawnMove(2, 4) not in moves
    assert {PawnMove(3, 3), PawnMove(3, 5)} <= set(moves)


def test_diagonal_jump_when_the_board_edge_is_behind_the_opponent():
    moves = position((4, 1), (4, 0)).pawn_moves()
    assert {PawnMove(3, 0), PawnMove(5, 0)} <= set(moves)


def test_diagonal_jump_is_blocked_by_a_side_wall():
    walls = [WallMove(2, 4, HORIZONTAL), WallMove(3, 4, VERTICAL)]
    moves = position((4, 4), (3, 4), walls).pawn_moves()
    assert PawnMove(3, 3) in moves
    assert PawnMove(3, 5) not in moves


def test_no_jump_through_a_wall_between_the_pawns():
    moves = position((4, 4), (3, 4), [WallMove(3, 4, HORIZONTAL)]).pawn_moves()
    assert set(moves) == {PawnMove(5, 4), PawnMove(4, 3), PawnMove(4, 5)}


# ----- Walls -----

@pytest.mark.parametrize("wall, message", [
    (WallMove(3, 3, HORIZONTAL), "overlap"),
    (WallMove(3, 2, HORIZONTAL), "overlap"),
    (WallMove(3, 4, HORIZONTAL), "overlap"),
    (WallMove(3, 3, VERTICAL), "cross"),
    (WallMove(8, 3, HORIZONTAL), "on the board"),
    (WallMove(3, 8, VERTICAL), "on the board"),
])
def test_illegal_walls(wall, message):
    state = position((8, 4), (0, 4), [WallMove(3, 3, HORIZONTAL)])
    assert message in state.illegal_reason(wall)


@pytest.mark.parametrize("wall", [
    WallMove(3, 5, HORIZONTAL),   # end to end with the first wall
    WallMove(3, 1, HORIZONTAL),
    WallMove(2, 3, VERTICAL),     # touches it in a T shape
    WallMove(4, 3, VERTICAL),
])
def test_walls_may_touch(wall):
    assert position((8, 4), (0, 4), [WallMove(3, 3, HORIZONTAL)]).is_legal(wall)


def test_vertical_walls_do_not_wrap_round_the_board():
    """Walls at the edges must not conflict with the next row's bits."""
    state = position((8, 4), (0, 4), [WallMove(3, 7, HORIZONTAL)])
    assert state.is_legal(WallMove(4, 0, HORIZONTAL))


def test_path_rule():
    """Three horizontal walls and one vertical wall leave a single gap for the pawn."""
    walls = [WallMove(7, 3, HORIZONTAL), WallMove(7, 2, VERTICAL)]
    state = position((8, 4), (0, 4), walls)
    closing_wall = WallMove(7, 4, VERTICAL)
    assert "last path" in state.illegal_reason(closing_wall)
    assert closing_wall not in state.wall_moves()


def test_no_walls_left():
    state = position((8, 4), (0, 4), walls_left=(0, 5))
    assert "no walls left" in state.illegal_reason(WallMove(3, 3, HORIZONTAL))
    assert state.wall_moves() == []


def test_playing_a_wall_uses_one_and_passes_the_turn():
    state = GameState.initial().after(WallMove(3, 3, HORIZONTAL))
    assert state.walls_left == (9, 10)
    assert state.turn == 1
    assert state.placed_walls() == [WallMove(3, 3, HORIZONTAL)]


# ----- Winning -----

def test_winner():
    state = position((1, 0), (4, 4)).after(PawnMove(0, 0))
    assert state.winner == 0
    assert state.illegal_reason(PawnMove(5, 4)) == "The game is over."
    assert position((4, 4), (7, 0), turn=1).after(PawnMove(8, 0)).winner == 1


# ----- Checks over many random positions -----

@pytest.mark.parametrize("size, walls", [(9, 10), (5, 4), (7, 6), (11, 14)])
def test_fast_bfs_matches_queue_bfs(random_positions, size, walls):
    for state in random_positions(size=size, walls=walls):
        for player in (0, 1):
            distance = state.distance_to_goal(player)
            assert distance == queue_bfs_distance(state, player)
            assert distance is not None        # the path rule was never broken


def test_shortest_path_is_connected_and_ends_at_the_goal(random_positions):
    for state in random_positions():
        for player in (0, 1):
            path = state.shortest_path(player)
            assert len(path) == state.distance_to_goal(player) + 1
            assert path[0] == state.pawns[player]
            assert path[-1][0] == state.goal_row(player)
            for a, b in zip(path, path[1:]):
                assert state.can_step(a, (b[0] - a[0], b[1] - a[1]))


def test_there_is_always_a_pawn_move_and_never_onto_the_opponent(random_positions):
    for state in random_positions(games=20):
        if state.winner is None:
            moves = state.pawn_moves()
            assert moves
            assert state.pawns[1 - state.turn] not in moves


def test_notation_round_trip(random_positions):
    assert to_text(PawnMove(7, 4), 9) == "e2"
    assert to_text(WallMove(5, 4, HORIZONTAL), 9) == "e3h"
    for state in random_positions(games=1):
        for move in state.pawn_moves() + state.wall_moves():
            assert from_text(to_text(move, 9), 9) == move
