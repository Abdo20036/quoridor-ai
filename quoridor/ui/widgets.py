"""Small reusable controls: a button, a row of choices and a number stepper."""

import pygame

from . import theme
from .pixel_art import draw_box, draw_panel
from .pixel_font import draw_text

HEIGHT = 16


class Button:
    """A clickable button. enabled is a function, so it always shows the current state."""

    def __init__(self, rect, text, on_click, primary=False, enabled=lambda: True):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.on_click = on_click
        self.primary = primary
        self.enabled = enabled

    def handle_event(self, event) -> bool:
        """Run the action if this button was clicked. Returns True if it was."""
        clicked = (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                   and self.rect.collidepoint(event.pos) and self.enabled())
        if clicked:
            self.on_click()
        return clicked

    def draw(self, surface, selected=False):
        ink, shadow = theme.WHITE, theme.BUTTON[2]
        if not self.enabled():
            colours, ink, shadow = theme.BUTTON_OFF, theme.TEXT_OFF, theme.BUTTON_OFF[2]
        elif self.primary or selected:
            colours, ink, shadow = theme.BUTTON_SELECTED, theme.BLACK, theme.GOLD
        elif self.rect.collidepoint(pygame.mouse.get_pos()):
            colours = theme.BUTTON_HOVER
        else:
            colours = theme.BUTTON
        draw_box(surface, self.rect, colours)
        draw_text(surface, self.text, self.rect.center, ink, anchor="center", shadow=shadow)


class ChoiceRow:
    """A label and a row of buttons, of which exactly one is selected."""

    def __init__(self, label_x, x, y, width, label, options, selected, on_change=None,
                 enabled=lambda: True):
        self.label, self.label_position = label, (label_x, y + HEIGHT // 2)
        self.value = selected
        self.on_change = on_change
        self.enabled = enabled
        gap = 2
        button_width = (width - gap * (len(options) - 1)) // len(options)
        self.buttons = [
            (value, Button((x + i * (button_width + gap), y, button_width, HEIGHT), text,
                           lambda value=value: self._select(value), enabled=enabled))
            for i, (value, text) in enumerate(options)
        ]

    def _select(self, value):
        self.value = value
        if self.on_change:
            self.on_change(value)

    def handle_event(self, event) -> bool:
        return any(button.handle_event(event) for _, button in self.buttons)

    def draw(self, surface):
        colour = theme.TEXT_DIM if self.enabled() else theme.TEXT_OFF
        draw_text(surface, self.label, self.label_position, colour, anchor="midleft")
        for value, button in self.buttons:
            button.draw(surface, selected=value == self.value and self.enabled())


class Stepper:
    """A label and a number with minus and plus buttons."""

    def __init__(self, label_x, x, y, width, label, value, low, high):
        self.label, self.label_position = label, (label_x, y + HEIGHT // 2)
        self.rect = pygame.Rect(x, y, width, HEIGHT)
        self.value, self.low, self.high = value, low, high
        self.buttons = (
            Button((x, y, 24, HEIGHT), "-", lambda: self._add(-1),
                   enabled=lambda: self.value > self.low),
            Button((x + width - 24, y, 24, HEIGHT), "+", lambda: self._add(1),
                   enabled=lambda: self.value < self.high),
        )

    def _add(self, amount):
        self.value += amount

    def handle_event(self, event) -> bool:
        return any(button.handle_event(event) for button in self.buttons)

    def draw(self, surface):
        draw_text(surface, self.label, self.label_position, theme.TEXT_DIM, anchor="midleft")
        draw_panel(surface, self.rect)
        draw_text(surface, self.value, self.rect.center, anchor="center")
        for button in self.buttons:
            button.draw(surface)
