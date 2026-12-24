"""Saving and loading matches as small JSON files.

Only the settings and the list of moves are stored. Loading replays the moves
through the normal rules, so an edited or damaged file can never produce an
illegal position.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List

from .match import LEVELS, IllegalMove, Match, MatchSettings
from .moves import from_text, to_text


def _main_folder() -> Path:
    """The folder of the .exe if the game runs as one, else the project folder.

    An .exe unpacks its code to a temporary folder that Windows deletes afterwards,
    so saved games must not go there.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


SAVE_FOLDER = _main_folder() / "saves"
MAX_SIZE, MAX_WALLS = 11, 20


class SaveError(Exception):
    """Raised when a file is not a usable saved game."""


def save_match(match: Match, folder: Path = SAVE_FOLDER) -> Path:
    """Write the match to a new file named after the current time."""
    settings = match.settings
    data = {
        "size": settings.size,
        "walls": settings.walls,
        "ai_level": settings.ai_level,
        "human_side": settings.human_side,
        "moves": [to_text(move, settings.size) for move in match.moves],
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"quoridor_{datetime.now():%Y-%m-%d_%H-%M-%S}.json"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def load_match(path: Path) -> Match:
    """Read a saved match and replay its moves."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        settings = MatchSettings(int(data["size"]), int(data["walls"]),
                                 data["ai_level"], int(data["human_side"]))
        if (settings.size > MAX_SIZE or settings.walls > MAX_WALLS
                or settings.ai_level not in (None,) + LEVELS
                or settings.human_side not in (0, 1)):
            raise ValueError("settings out of range")
        match = Match(settings)
        for text in data["moves"]:
            match.play(from_text(text, settings.size))
    except (OSError, ValueError, KeyError, TypeError, IllegalMove) as error:
        raise SaveError(f"{Path(path).name} is not a valid saved game ({error})") from error
    return match


def list_saves(folder: Path = SAVE_FOLDER) -> List[Path]:
    """Return the saved games, newest first."""
    return sorted(folder.glob("quoridor_*.json"), reverse=True)
