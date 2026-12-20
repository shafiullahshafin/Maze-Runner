import pygame

from src.constants import SCREEN_HEIGHT, SCREEN_WIDTH, VERSION
from src.ui import render_spaced, text, text_spaced, wordmark


class Scene:
    def __init__(self, app):
        self.app = app
        self.t = 0.0

    def on_enter(self):
        pass

    def on_exit(self):
        pass

    def on_quit(self):
        pass

    def handle_event(self, e):
        pass

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        pass

    # ------------------------------------------------------------ helpers
    @property
    def theme(self):
        return self.app.theme

    def font(self, size, bold=False):
        return self.app.fonts.get(size, bold)

    def draw_title(self, surf, title, y, size=34):
        img = render_spaced(title, self.font(size, bold=True), self.theme.text, 2)
        rect = surf.blit(img, img.get_rect(center=(SCREEN_WIDTH // 2, y)))
        pygame.draw.rect(surf, self.theme.accent, (rect.centerx - 18, rect.bottom + 8, 36, 3), border_radius=2)

    def logo_surface(self, size=56):
        th = self.theme
        return wordmark([("MAZE", th.text), ("RUNNER", th.accent)], self.font(size, bold=True), spacing=3)

    def draw_logo(self, surf, y, size=56):
        img = self.logo_surface(size)
        surf.blit(img, img.get_rect(center=(SCREEN_WIDTH // 2, y)))

    def draw_footer(self, surf, hint):
        th = self.theme
        text(surf, hint, self.font(14), th.text_dim, (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 22))
        text(surf, f"v{VERSION}", self.font(12), th.text_dim, (14, SCREEN_HEIGHT - 22), anchor="midleft", alpha=150)

    def draw_tagline(self, surf, y):
        text_spaced(surf, "NAVIGATE  \u00b7  DEVOUR  \u00b7  ESCAPE", self.font(13, bold=True),
                    self.theme.text_dim, (SCREEN_WIDTH // 2, y), spacing=4)

    def is_back(self, e):
        return e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
