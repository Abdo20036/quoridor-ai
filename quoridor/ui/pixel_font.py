"""The game's own pixel font. Every letter is 5 x 7 pixels, written out below."""

from functools import lru_cache

import pygame

from . import theme

LETTER_WIDTH, LETTER_HEIGHT = 5, 7
ADVANCE = LETTER_WIDTH + 1       # from the start of one letter to the next
LINE_HEIGHT = 9

# Seven rows for each letter, from top to bottom.
LETTERS = {
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".#### #.... #.... #.... #.... #.... .####",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".#### #.... #.... #.### #...# #...# .####",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# ##..# ##..# #.#.# #..## #..## #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ..##. .#... #.... #####",
    "3": "####. ....# ....# .###. ....# ....# ####.",
    "4": "#..#. #..#. #..#. ##### ...#. ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ...#. ..#.. ..#.. ..#..",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    ".": "..... ..... ..... ..... ..... .##.. .##..",
    ",": "..... ..... ..... ..... .##.. ..#.. .#...",
    "!": "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    "?": ".###. #...# ....# ..##. ..#.. ..... ..#..",
    ":": "..... .##.. .##.. ..... .##.. .##.. .....",
    "'": "..#.. ..#.. .#... ..... ..... ..... .....",
    "-": "..... ..... ..... .###. ..... ..... .....",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "/": "....# ....# ...#. ..#.. .#... #.... #....",
    "(": "...#. ..#.. .#... .#... .#... ..#.. ...#.",
    ")": ".#... ..#.. ...#. ...#. ...#. ..#.. .#...",
    " ": "..... ..... ..... ..... ..... ..... .....",
}


def text_width(text: str, scale: int = 1) -> int:
    return (len(text) * ADVANCE - 1) * scale


@lru_cache(maxsize=1000)
def _text_image(text: str, colour, scale: int, shadow) -> pygame.Surface:
    """Draw the text once, with a shadow one pixel to the lower right."""
    image = pygame.Surface((text_width(text) + 1, LETTER_HEIGHT + 1), pygame.SRCALPHA)
    for ink, offset in ((shadow, 1), (colour, 0)):
        for i, letter in enumerate(text):
            for y, row in enumerate(LETTERS.get(letter, LETTERS["?"]).split()):
                for x, pixel in enumerate(row):
                    if pixel == "#":
                        image.set_at((i * ADVANCE + x + offset, y + offset), ink)
    return pygame.transform.scale_by(image, scale)


def draw_text(surface, text, position, colour=theme.WHITE, scale=1, anchor="topleft",
              shadow=theme.BLACK) -> None:
    """Draw one line of text. anchor is the Rect corner placed at position."""
    if not text:
        return
    text = str(text).upper()
    image = _text_image(text, colour, scale, shadow)
    # The shadow does not count towards the size, so that centred text looks centred.
    rect = pygame.Rect(0, 0, text_width(text, scale), LETTER_HEIGHT * scale)
    setattr(rect, anchor, position)
    surface.blit(image, rect)


def wrap_text(text: str, width: int) -> list:
    """Split text into lines that fit the width in canvas pixels."""
    lines = []
    for word in text.split():
        if lines and text_width(f"{lines[-1]} {word}") <= width:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines
