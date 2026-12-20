"""Small notifications that slide in at the top-right of any screen."""

import pygame

from src.constants import SCREEN_WIDTH
from src.ui import draw_panel, ease_out_cubic, text

SHOW_TIME = 3.2
SLIDE = 0.25
WIDTH = 280
HEIGHT = 54


class Toasts:
    def __init__(self, app):
        self.app = app
        self.queue = []   # [title, subtitle, kind, age]

    def push(self, title, subtitle="", kind="info"):
        self.queue.append([title, subtitle, kind, 0.0])

    def update(self, dt):
        if self.queue:
            self.queue[0][3] += dt          # one at a time, in order
            if self.queue[0][3] >= SHOW_TIME:
                self.queue.pop(0)

    def draw(self, surf):
        if not self.queue:
            return
        title, subtitle, kind, age = self.queue[0]
        th = self.app.theme
        if age < SLIDE:
            k = ease_out_cubic(age / SLIDE)
        elif age > SHOW_TIME - SLIDE:
            k = ease_out_cubic((SHOW_TIME - age) / SLIDE)
        else:
            k = 1.0
        rect = pygame.Rect(0, 0, WIDTH, HEIGHT)
        rect.topright = (SCREEN_WIDTH - 12 + int((1 - k) * (WIDTH + 20)), 66)
        draw_panel(surf, rect, th, alpha=245, radius=10)
        accent = th.gold if kind == "achievement" else th.accent
        pygame.draw.rect(surf, accent, (rect.x, rect.y + 10, 3, rect.h - 20), border_radius=2)
        # trophy-style badge
        badge = pygame.Rect(rect.x + 14, rect.centery - 14, 28, 28)
        pygame.draw.rect(surf, accent, badge, border_radius=7)
        if kind == "achievement":
            ink = (48, 36, 8)
            cx, cy = badge.center
            pygame.draw.rect(surf, ink, (cx - 6, cy - 7, 12, 8), border_bottom_left_radius=6, border_bottom_right_radius=6)
            pygame.draw.rect(surf, ink, (cx - 1, cy, 2, 5))
            pygame.draw.rect(surf, ink, (cx - 5, cy + 5, 10, 2))
        else:
            text(surf, "i", self.app.fonts.get(15, bold=True), th.text_dark, badge.center)
        text(surf, title, self.app.fonts.get(14, bold=True), th.text, (badge.right + 12, rect.y + 18), anchor="midleft")
        if subtitle:
            text(surf, subtitle, self.app.fonts.get(12), th.text_dim, (badge.right + 12, rect.y + 36), anchor="midleft")
