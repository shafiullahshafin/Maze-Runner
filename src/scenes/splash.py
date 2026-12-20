import pygame

from src.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from src.scenes.base import Scene
from src.ui import ease_out_cubic, text

DURATION = 1.8


class SplashScene(Scene):
    def _next(self):
        if self.app.username:
            from src.scenes.menu import MenuScene
            self.app.switch(MenuScene(self.app))
        else:
            from src.scenes.login import LoginScene
            self.app.switch(LoginScene(self.app))

    def handle_event(self, e):
        if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN) and self.t > 0.3:
            self._next()

    def update(self, dt):
        super().update(dt)
        self.app.backdrop.update(dt)
        if self.t >= DURATION:
            self._next()

    def draw(self, surf):
        self.app.backdrop.draw(surf, dim=200)
        k = ease_out_cubic(self.t / 0.9)
        logo = self.logo_surface(56)
        w, h = logo.get_size()
        scale = 0.85 + 0.15 * k
        img = pygame.transform.smoothscale(logo, (int(w * scale), int(h * scale)))
        img.set_alpha(int(255 * k))
        surf.blit(img, img.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20)))
        if self.t > 0.5:
            a = int(255 * ease_out_cubic((self.t - 0.5) / 0.6))
            self.draw_tagline(surf, SCREEN_HEIGHT // 2 + 34)
            # loading bar
            bar = pygame.Rect(0, 0, 180, 4)
            bar.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80)
            pygame.draw.rect(surf, self.theme.button, bar, border_radius=2)
            fill = bar.copy()
            fill.width = int(bar.width * min(1.0, self.t / DURATION))
            pygame.draw.rect(surf, self.theme.accent, fill, border_radius=2)
            text(surf, "Press any key", self.font(13), self.theme.text_dim,
                 (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 104), alpha=a // 2)
