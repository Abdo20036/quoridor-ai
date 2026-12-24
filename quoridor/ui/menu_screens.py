"""The start screen (match settings) and the list of saved games."""

from datetime import datetime

import pygame

from ..game.match import MatchSettings
from ..game.storage import MAX_WALLS, SaveError, list_saves, load_match
from . import theme
from .pixel_art import draw_knight, draw_torch
from .pixel_font import draw_text
from .screen import Screen
from .widgets import Button, ChoiceRow, Stepper

WALLS_FOR_SIZE = {5: 3, 7: 6, 9: 10, 11: 14}     # suggested walls for each board size
SAVES_SHOWN = 8
CENTRE = theme.WINDOW_SIZE[0] // 2


class MenuScreen(Screen):
    def __init__(self, app, settings: MatchSettings):
        self.app = app
        labels, left, width = 24, 98, 238
        self.mode = ChoiceRow(labels, left, 66, width, "Mode",
                              [("human", "Human vs Human"), ("computer", "Human vs Computer")],
                              "computer" if settings.vs_computer else "human")

        def vs_computer():
            return self.mode.value == "computer"

        self.level = ChoiceRow(labels, left, 86, width, "Level",
                               [("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")],
                               settings.ai_level or "easy", enabled=vs_computer)
        self.side = ChoiceRow(labels, left, 106, width, "You play",
                              [(0, "First (Blue)"), (1, "Second (Orange)")],
                              settings.human_side, enabled=vs_computer)
        self.size = ChoiceRow(labels, left, 126, width, "Board size",
                              [(size, f"{size} x {size}") for size in WALLS_FOR_SIZE],
                              settings.size, on_change=self._suggest_walls)
        self.walls = Stepper(labels, left, 146, 118, "Walls each", settings.walls, 0, MAX_WALLS)
        self.controls = [
            self.mode, self.level, self.side, self.size, self.walls,
            Button((left, 176, width, 22), "Start game", self._start, primary=True),
            Button((left, 202, 118, 16), "Load game", lambda: app.show_load_screen(back_to=self)),
            Button((left + 120, 202, 118, 16), "Quit", app.quit),
        ]

    def _suggest_walls(self, size):
        self.walls.value = WALLS_FOR_SIZE[size]

    def _start(self):
        level = self.level.value if self.mode.value == "computer" else None
        self.app.start_match(MatchSettings(self.size.value, self.walls.value, level,
                                           self.side.value if level else 0))

    def handle_event(self, event):
        any(control.handle_event(event) for control in self.controls)

    def draw(self, surface):
        draw_text(surface, "Quoridor", (CENTRE, 12), theme.GOLD, scale=4, anchor="midtop",
                  shadow=(150, 60, 30))
        draw_text(surface, "Reach the other side first. Build walls to block the way.",
                  (CENTRE, 49), theme.TEXT_DIM, anchor="midtop")
        for x in (50, 303):
            draw_torch(surface, x, 16)
        for control in self.controls:
            control.draw(surface)
        draw_knight(surface, 0, (38, 197), scale=2)
        draw_knight(surface, 1, (73, 197), scale=2)


class LoadScreen(Screen):
    """Shows the newest saved games. Clicking one opens it."""

    def __init__(self, app, back_to):
        self.app = app
        self.back_to = back_to
        self.controls = [Button((120, 214, 120, 18), "Back", self._back)]
        self.descriptions = []
        for i, path in enumerate(list_saves()[:SAVES_SHOWN]):
            try:
                match = load_match(path)
            except SaveError:
                match = None
            self.descriptions.append(self._describe(path, match))
            self.controls.append(Button((20, 40 + i * 21, 320, 19), "",
                                        lambda match=match: app.open_match(match),
                                        enabled=lambda match=match: match is not None))

    @staticmethod
    def _describe(path, match):
        try:
            saved = datetime.strptime(path.stem, "quoridor_%Y-%m-%d_%H-%M-%S")
            when = f"{saved:%d %b %Y, %H:%M}"
        except ValueError:
            when = path.stem[:20]
        if match is None:
            return when, "Damaged file"
        settings = match.settings
        opponent = f"vs {settings.ai_level}" if settings.vs_computer else "2 players"
        return when, f"{opponent}, {settings.size} x {settings.size}, {match.ply} moves"

    def _back(self):
        self.app.screen = self.back_to

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back()
        else:
            any(control.handle_event(event) for control in self.controls)

    def draw(self, surface):
        draw_text(surface, "Load a game", (CENTRE, 14), theme.GOLD, scale=2, anchor="midtop",
                  shadow=(150, 60, 30))
        for control in self.controls:
            control.draw(surface)
        for (when, details), button in zip(self.descriptions, self.controls[1:]):
            colour = theme.WHITE if button.enabled() else theme.TEXT_OFF
            draw_text(surface, when, (button.rect.x + 7, button.rect.centery), colour,
                      anchor="midleft")
            draw_text(surface, details, (button.rect.right - 7, button.rect.centery), colour,
                      anchor="midright")
        if not self.descriptions:
            draw_text(surface, "There are no saved games yet.", (CENTRE, 110), theme.TEXT_DIM,
                      anchor="center")
