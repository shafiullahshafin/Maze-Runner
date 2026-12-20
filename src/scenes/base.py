import pygame

from src.constants import SCREEN_HEIGHT, SCREEN_WIDTH, VERSION
from src.ui import draw_chevron, draw_panel, draw_triangle, lerp_color, text, text_spaced, wordmark

# Shared page layout, so every screen lines up with the same grid.
MARGIN = 32
HEADER_Y = 44
CONTENT_TOP = 84
CONTENT_BOTTOM = SCREEN_HEIGHT - 52

# Footer keys drawn as arrow shapes, so they never depend on font glyph coverage.
ARROW_KEYS = {"\u2191\u2193": ("up", "down"), "\u2190\u2192": ("left", "right")}


class Scene:
    def __init__(self, app):
        self.app = app
        self.t = 0.0
        self.back_rect = None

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

    def draw_title(self, surf, title, y, size=30):
        """Centred heading for dialogs (pause, run summary)."""
        text(surf, title, self.font(size, bold=True), self.theme.text, (SCREEN_WIDTH // 2, y))

    def draw_header(self, surf, title, back=True):
        """Page header: an optional back button and a left-aligned title."""
        th = self.theme
        x = MARGIN
        self.back_rect = None
        if back:
            r = pygame.Rect(x, HEADER_Y - 18, 36, 36)
            hover = r.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(surf, lerp_color(th.panel, th.button, 1.0 if hover else 0.4), r, border_radius=10)
            pygame.draw.rect(surf, th.accent if hover else th.panel_border, r, 1, border_radius=10)
            draw_chevron(surf, (r.centerx - 1, r.centery), 6, "left", th.text, 3)
            self.back_rect = r
            x = r.right + 14
        text(surf, title, self.font(26, bold=True), th.text, (x, HEADER_Y), anchor="midleft")

    def back_clicked(self, e):
        return (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.back_rect is not None
                and self.back_rect.collidepoint(e.pos))

    def logo_surface(self, size=56):
        th = self.theme
        return wordmark([("MAZE", th.text), ("RUNNER", th.accent)], self.font(size, bold=True), spacing=3)

    def draw_logo(self, surf, y, size=56):
        img = self.logo_surface(size)
        surf.blit(img, img.get_rect(center=(SCREEN_WIDTH // 2, y)))

    def draw_footer(self, surf, hints):
        """Key hints as [(key, action), ...], drawn as key chips with labels."""
        th = self.theme
        y = SCREEN_HEIGHT - 22
        text(surf, f"v{VERSION}", self.font(12), th.text_dim, (14, y), anchor="midleft", alpha=150)
        kf, af = self.font(11, bold=True), self.font(13)
        parts = []
        for key, action in hints:
            kw = 34 if key in ARROW_KEYS else max(22, kf.size(key)[0] + 12)
            parts.append((key, action, kw, kw + 6 + af.size(action)[0]))
        gap = 20
        x = SCREEN_WIDTH // 2 - (sum(p[3] for p in parts) + gap * (len(parts) - 1)) // 2
        for key, action, kw, w in parts:
            chip = pygame.Rect(x, y - 10, kw, 20)
            pygame.draw.rect(surf, th.button, chip, border_radius=5)
            pygame.draw.rect(surf, th.panel_border, chip, 1, border_radius=5)
            if key in ARROW_KEYS:
                for i, d in enumerate(ARROW_KEYS[key]):
                    draw_triangle(surf, (chip.centerx - 6 + i * 12, chip.centery), 4, d, th.text)
            else:
                text(surf, key, kf, th.text, chip.center)
            text(surf, action, af, th.text_dim, (chip.right + 6, y), anchor="midleft")
            x += w + gap

    def draw_tagline(self, surf, y):
        text_spaced(surf, "NAVIGATE  \u00b7  DEVOUR  \u00b7  ESCAPE", self.font(13, bold=True),
                    self.theme.text_dim, (SCREEN_WIDTH // 2, y), spacing=4)

    def draw_card(self, surf, rect, title=None):
        """Standard content card with an optional small-caps label."""
        draw_panel(surf, rect, self.theme, alpha=235)
        if title:
            text_spaced(surf, title, self.font(11, bold=True), self.theme.text_dim, (rect.x + 20, rect.y + 24),
                        spacing=2, anchor="midleft")

    def is_back(self, e):
        return e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
