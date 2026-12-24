"""Tests for the search algorithms and the computer players."""

import random
from time import perf_counter

import pytest

from quoridor.ai.candidates import walls_across_path
from quoridor.ai.evaluation import features
from quoridor.ai.players import AlphaBetaPlayer, GreedyPlayer, RandomPlayer, create_player
from quoridor.ai.search import WIN_SCORE, AlphaBeta, Minimax
from quoridor.game.moves import PawnMove
from quoridor.game.state import GameState


def unfinished(positions, step):
    return [state for state in positions if state.winner is None][::step]


def test_alpha_beta_finds_the_same_value_as_minimax(random_positions):
    """Pruning and move ordering must never change the answer."""
    for state in unfinished(random_positions(games=4), step=9):
        for depth in (1, 2, 3):
            _, expected = Minimax(state.turn).best_move(state, depth)
            for ordering in (False, True):
                search = AlphaBeta(state.turn, ordering=ordering)
                assert search.best_move(state, depth)[1] == expected


def test_no_wall_that_slows_the_opponent_is_missed(random_positions):
    """No wall that slows the opponent is missed, checked against every legal wall."""
    for state in unfinished(random_positions(games=4), step=5):
        opponent = 1 - state.turn
        distance = state.distance_to_goal(opponent)
        candidates = walls_across_path(state, opponent)
        for wall in state.wall_moves():
            if state.after(wall).distance_to_goal(opponent) > distance:
                assert wall in candidates


def test_evaluation_is_zero_sum(random_positions):
    for state in unfinished(random_positions(games=3), step=3):
        assert features(state, 0) == tuple(-value for value in features(state, 1))


def test_race_feature():
    def race(pawn0, pawn1, turn, walls=(0, 0)):
        return features(GameState(9, (pawn0, pawn1), walls, turn), 0).race
    assert race((3, 0), (4, 8), turn=1) == 1       # 3 steps against 4
    assert race((4, 0), (4, 8), turn=0) == 1       # a tie: the player to move wins it
    assert race((4, 0), (4, 8), turn=1) == -1
    assert race((3, 0), (4, 8), turn=1, walls=(0, 1)) == 0


@pytest.mark.parametrize("level", ["medium", "hard"])
def test_takes_a_win_in_one(level):
    state = GameState(9, ((1, 2), (6, 6)), (5, 5), turn=0)
    player = create_player(level, seed=1)
    assert player.choose_move(state) == PawnMove(0, 2)
    assert player.last_search.value == WIN_SCORE - 1


@pytest.mark.parametrize("level", ["medium", "hard"])
def test_blocks_an_opponent_who_is_about_to_win(level):
    state = GameState(9, ((4, 4), (7, 2)), (5, 5), turn=0)
    after = state.after(create_player(level, seed=1).choose_move(state))
    assert after.distance_to_goal(1) > 1


def test_easy_follows_the_shortest_path(random_positions):
    for state in unfinished(random_positions(games=3), step=4):
        move = GreedyPlayer(seed=1).choose_move(state)
        after = state.after(move)
        assert all(after.distance_to_goal(state.turn)
                   <= state.after(other).distance_to_goal(state.turn)
                   for other in state.pawn_moves())


@pytest.mark.parametrize("size, walls", [(5, 0), (5, 4), (7, 6), (11, 20)])
def test_every_player_is_legal_on_other_boards(size, walls):
    for level in ("easy", "medium", "hard"):
        player = create_player(level, seed=2)
        if level == "hard":
            player.time_limit = 0.15
        opponent = RandomPlayer(seed=3)
        state = GameState.initial(size, walls)
        for _ in range(12):
            mover = player if state.turn == 0 else opponent
            move = mover.choose_move(state)
            assert state.is_legal(move)
            state = state.after(move)
            if state.winner is not None:
                break


def test_hard_always_answers_within_two_seconds(random_positions):
    states = unfinished(random_positions(games=6, seed=7), step=1)
    for state in random.Random(1).sample(states, 5):
        start = perf_counter()
        move = AlphaBetaPlayer(seed=1).choose_move(state)
        assert perf_counter() - start < 2.0
        assert state.is_legal(move)


def test_hard_has_a_legal_move_even_with_no_time():
    state = GameState.initial()
    assert state.is_legal(AlphaBetaPlayer(seed=1, time_limit=0).choose_move(state))
