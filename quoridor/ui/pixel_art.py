"""Draws the pixel art in code: knights, bricks, floor tiles, torches and the panels
behind the text. The game uses no image files."""

import random
from functools import lru_cache

import pygame

from . import theme

# o outline   m metal   c main colour   d dark colour   l light colour
# e eye slit  s sword
KNIGHT = """
......oooo......
.....ommmmo.....
....ommmmmmo....
....oeeeeeeo....
....oeleeleo....
....ommmmmmo..o.
...oodcccdoo.oso
..ommccccccmooso
.omo.cccccc.moso
.omo.cccccc.osso
.oo.odccccdo.oo.
....occcccco....
....odd..ddo....
....ommoommo....
....oooooooo....
"""
KNIGHT_SIZE = (16, 15)

FLAMES = ("""
...r...
..ro...
..roor.
.rooor.
.royor.
.royyr.
..ryr..
""", """
....r..
...or..
.roor..
.rooor.
.royor.
.ryyor.
..ryr..
""")
FLAME_COLOURS = {"r": (226, 84, 42), "o": (255, 156, 56), "y": (255, 238, 150)}
FLAME_TIME = 180       # milliseconds for each picture of the flame


def _sprite(rows: str, colours: dict) -> pygame.Surface:
    """Turn rows of letters into an image. Letters without a colour stay clear."""
    lines = rows.split()
    image = pygame.Surface((len(lines[0]), len(lines)), pygame.SRCALPHA)
    for y, line in enumerate(lines):
        for x, letter in enumerate(line):
            if letter.lower() in colours:
                image.set_at((x, y), colours[letter.lower()])
    return image


@lru_cache(maxsize=None)
def knight_image(player: int, scale: int = 1) -> pygame.Surface:
    main, dark, light = theme.PLAYER_COLOURS[player]
    image = _sprite(KNIGHT, {"o": theme.BLACK, "m": (206, 212, 228), "c": main, "d": dark,
                             "l": light, "e": (30, 27, 42), "s": (250, 240, 190)})
    if player == 1:
        image = pygame.transform.flip(image, True, False)
    return pygame.transform.scale_by(image, scale)


def draw_knight(surface, player, centre, scale=1):
    image = knight_image(player, scale)
    surface.blit(image, image.get_rect(center=(round(centre[0]), round(centre[1]))))


def draw_torch(surface, x, y):
    """A burning torch with its flame at (x, y)."""
    surface.fill(theme.BLACK, (x + 1, y + 6, 5, 11))
    surface.fill((128, 84, 52), (x + 2, y + 7, 3, 9))
    surface.fill((196, 200, 214), (x + 1, y + 7, 5, 2))
    picture = pygame.time.get_ticks() // FLAME_TIME % len(FLAMES)
    surface.blit(_flame_image(picture), (x, y))


@lru_cache(maxsize=None)
def _flame_image(picture: int) -> pygame.Surface:
    return _sprite(FLAMES[picture], FLAME_COLOURS)


def draw_box(surface, rect, colours):
    """A raised box with a black outline, for panels and buttons."""
    light, main, dark = colours
    rect = pygame.Rect(rect)
    surface.fill(theme.BLACK, rect)
    inside = rect.inflate(-2, -2)
    surface.fill(main, inside)
    surface.fill(light, (inside.x, inside.y, inside.width, 1))
    surface.fill(dark, (inside.x, inside.bottom - 2, inside.width, 2))


def draw_panel(surface, rect):
    """A dark box with a thin light frame."""
    light, main, _ = theme.PANEL
    rect = pygame.Rect(rect)
    surface.fill(theme.BLACK, rect)
    surface.fill(light, rect.inflate(-2, -2))
    surface.fill(main, rect.inflate(-4, -4))


def draw_wall(surface, rect, colours=theme.BRICK):
    """A brick wall that fills a groove and stands two pixels higher than it."""
    light, main, dark = colours
    rect = pygame.Rect(rect.x, rect.y - 2, rect.width, rect.height + 2)
    surface.fill(theme.BLACK, rect.inflate(2, 2))
    surface.fill(main, rect)
    if rect.width > rect.height:
        for x in range(rect.x + 5, rect.right, 6):
            surface.fill(dark, (x, rect.y, 1, rect.height))
        surface.fill(dark, (rect.x, rect.bottom - 2, rect.width, 2))
    else:
        for y in range(rect.y + 5, rect.bottom, 5):
            surface.fill(dark, (rect.x, y, rect.width, 1))
        surface.fill(dark, (rect.x, rect.bottom - 2, rect.width, 2))
    surface.fill(light, (rect.x, rect.y, rect.width, 1))


def draw_cross(surface, centre):
    """A white X, so an illegal wall can be recognised without seeing its colour."""
    x, y = centre
    for size, colour in ((2, theme.BLACK), (1, theme.WHITE)):
        for i in range(-3, 4):
            for j in (i, -i):
                surface.fill(colour, (x + i, y + j, size, size))


def draw_brick(surface, x, y, width, colours):
    """One small brick, used to count the walls a player has left."""
    light, main, dark = colours
    surface.fill(main, (x, y, width, 7))
    surface.fill(light, (x, y, width, 1))
    surface.fill(dark, (x, y + 6, width, 1))
    surface.fill(dark, (x + width // 2, y + 1, 1, 5))


def draw_target(surface, rect, large=False):
    """Mark a square the pawn can move to: gold corners and a coin."""
    rect = pygame.Rect(rect)
    length = max(4, rect.width // 4)
    for x, step_x in ((rect.x, 1), (rect.right - 1, -1)):
        for y, step_y in ((rect.y, 1), (rect.bottom - 1, -1)):
            for i in range(length):
                for thickness in (0, 1):
                    surface.set_at((x + step_x * i, y + step_y * thickness), theme.GOLD)
                    surface.set_at((x + step_x * thickness, y + step_y * i), theme.GOLD)
    coin = pygame.Rect(0, 0, *((9, 9) if large else (5, 5)))
    coin.center = rect.center
    surface.fill(theme.GOLD_DARK, coin.move(0, 1))
    surface.fill(theme.GOLD, coin)
    surface.fill((255, 250, 200), (coin.x + 1, coin.y + 1, coin.width // 2, coin.height // 2))


def draw_floor_tile(surface, rect, rng):
    """One stone slab with a few random marks and sometimes a crack."""
    stone = rng.choice(((92, 88, 112), (86, 82, 106), (97, 92, 116)))
    light, dark = (122, 117, 143), (58, 54, 76)
    surface.fill(stone, rect)
    surface.fill(light, (rect.x, rect.y, rect.width, 1))
    surface.fill(light, (rect.x, rect.y, 1, rect.height))
    surface.fill(dark, (rect.x, rect.bottom - 1, rect.width, 1))
    surface.fill(dark, (rect.right - 1, rect.y, 1, rect.height))
    for _ in range(rect.width // 4):
        spot = (rect.x + rng.randrange(2, rect.width - 3),
                rect.y + rng.randrange(2, rect.height - 3), rng.choice((1, 2)), 1)
        surface.fill(rng.choice(((78, 74, 98), (106, 102, 126))), spot)
    if rng.random() < 0.15:
        x, y = rect.x + rng.randrange(4, rect.width - 6), rect.y + 4
        for step in range(5):
            surface.set_at((x + (step * 2) % 3, y + step), dark)


@lru_cache(maxsize=1)
def dungeon_wall() -> pygame.Surface:
    """The dark brick wall behind everything."""
    rng = random.Random(7)
    width, height = theme.WINDOW_SIZE
    image = pygame.Surface(theme.WINDOW_SIZE)
    image.fill(theme.NIGHT)
    for row, y in enumerate(range(0, height, 8)):
        for x in range(-8 * (row % 2), width, 16):
            image.fill(rng.choice(((30, 26, 43), (33, 29, 47), (28, 24, 40))), (x, y, 15, 7))
            image.fill((38, 33, 54), (x, y, 15, 1))
    return image
