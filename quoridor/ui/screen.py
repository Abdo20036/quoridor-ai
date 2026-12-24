"""What every screen can do. The app calls these methods once per frame."""


class Screen:
    thinking = False     # True while a computer player is working in the background

    def handle_event(self, event):
        """React to a key press or a mouse click."""

    def update(self, seconds):
        """Move the animations and the computer's turn forward."""

    def draw(self, surface):
        """Draw the whole screen."""
        raise NotImplementedError
