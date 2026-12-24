"""Sizes and colours shared by every screen.

The whole game is drawn on a small 360 x 240 canvas. Pygame enlarges it 2, 3
or more times to fit the window, which gives the large square pixels. All positions in the ui package
are in canvas pixels.
"""

WINDOW_SIZE = (360, 240)
FPS = 60
FPS_WHILE_THINKING = 20      # draw less often so the AI gets the processor time

BLACK = (12, 10, 18)
NIGHT = (22, 19, 32)
WHITE = (255, 255, 255)
TEXT_DIM = (164, 154, 200)
TEXT_OFF = (92, 84, 122)
GOLD = (255, 226, 96)
GOLD_DARK = (176, 116, 40)
RED = (255, 104, 128)

# Each of these is (light, main, dark).
PANEL = ((112, 100, 146), (44, 38, 64), (30, 26, 44))
BUTTON = ((136, 120, 180), (92, 78, 132), (58, 48, 88))
BUTTON_HOVER = ((166, 150, 212), (116, 100, 160), (74, 62, 108))
BUTTON_SELECTED = ((255, 246, 180), GOLD, GOLD_DARK)
BUTTON_OFF = ((52, 46, 72), (36, 31, 52), (30, 26, 44))

BRICK = ((236, 146, 98), (196, 92, 60), (122, 48, 40))
BRICK_NEW = ((255, 226, 150), (240, 156, 74), (156, 80, 40))      # the wall placed last
BRICK_LEGAL = ((178, 246, 166), (92, 190, 108), (42, 108, 66))
BRICK_ILLEGAL = ((255, 150, 176), (214, 44, 92), (116, 20, 56))

# (main, dark, light) for Blue and Orange.
PLAYER_COLOURS = (((74, 150, 255), (36, 84, 190), (168, 212, 255)),
                  ((255, 124, 64), (186, 62, 36), (255, 202, 144)))
PLAYER_NAMES = ("Blue", "Orange")
