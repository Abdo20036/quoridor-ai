"""The window and the main loop. One screen is shown at a time."""

import pygame

from ..game.match import Match, MatchSettings
from . import theme
from .game_screen import GameScreen
from .menu_screens import LoadScreen, MenuScreen
from .pixel_art import dungeon_wall, knight_image


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Quoridor")
        pygame.display.set_icon(knight_image(0, scale=2))
        # SCALED enlarges the small canvas to fit the window, and converts the mouse
        # position back to canvas pixels.
        self.window = pygame.display.set_mode(theme.WINDOW_SIZE, pygame.SCALED | pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.running = True
        self.last_settings = MatchSettings(ai_level="medium")
        self.show_menu()

    # ----- Changing screens -----

    def show_menu(self):
        self.screen = MenuScreen(self, self.last_settings)

    def show_load_screen(self, back_to):
        self.screen = LoadScreen(self, back_to)

    def start_match(self, settings: MatchSettings):
        self.open_match(Match(settings))

    def open_match(self, match: Match):
        self.last_settings = match.settings
        self.screen = GameScreen(self, match)

    def quit(self):
        self.running = False

    # ----- Main loop -----

    def frame(self, seconds: float):
        """Handle the input, update and draw once."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            else:
                self.screen.handle_event(event)
        self.screen.update(seconds)
        self.window.blit(dungeon_wall(), (0, 0))
        self.screen.draw(self.window)
        pygame.display.flip()

    def run(self):
        seconds = 0.0
        while self.running:
            self.frame(seconds)
            fps = theme.FPS_WHILE_THINKING if self.screen.thinking else theme.FPS
            seconds = self.clock.tick(fps) / 1000
        pygame.quit()
