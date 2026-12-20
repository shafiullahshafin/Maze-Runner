import math

import pygame

from src.constants import SCREEN_WIDTH, USERNAME_MAX
from src.scenes.base import Scene
from src.ui import draw_panel, lerp_color, text, text_spaced

ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")


class LoginScene(Scene):
    def __init__(self, app, return_to_menu=False):
        super().__init__(app)
        self.name = app.username
        self.error = ""
        self.shake = 0.0
        self.return_to_menu = return_to_menu

    def on_enter(self):
        pygame.key.start_text_input()

    def _submit(self):
        name = self.name.strip()
        if not name:
            self.error = "Please enter a name to continue"
            self.shake = 0.4
            self.app.audio.play("error")
            return
        self.app.store.username = name
        self.app.audio.play("select")
        from src.scenes.menu import MenuScene
        self.app.switch(MenuScene(self.app))

    def handle_event(self, e):
        if e.type == pygame.TEXTINPUT:
            for ch in e.text:
                if ch in ALLOWED and len(self.name) < USERNAME_MAX:
                    self.name += ch
                    self.error = ""
                elif ch not in ALLOWED:
                    self.error = "Letters, numbers, - and _ only"
        elif e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._submit()
            elif e.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif e.key == pygame.K_ESCAPE:
                if self.return_to_menu:
                    from src.scenes.menu import MenuScene
                    self.app.audio.play("back")
                    self.app.switch(MenuScene(self.app))
                else:
                    self.app.quit()

    def update(self, dt):
        super().update(dt)
        self.app.backdrop.update(dt)
        self.shake = max(0.0, self.shake - dt)

    def draw(self, surf):
        th = self.theme
        self.app.backdrop.draw(surf)
        self.draw_logo(surf, 130)
        self.draw_tagline(surf, 186)

        panel = pygame.Rect(0, 0, 460, 250)
        panel.center = (SCREEN_WIDTH // 2, 370)
        draw_panel(surf, panel, th)
        text_spaced(surf, "WHO'S PLAYING?", self.font(15, bold=True), th.accent, (panel.centerx, panel.y + 40), spacing=3)

        box = pygame.Rect(0, 0, 340, 56)
        dx = int(math.sin(self.shake * 60) * 10 * (self.shake / 0.4)) if self.shake else 0
        box.center = (panel.centerx + dx, panel.y + 104)
        pygame.draw.rect(surf, lerp_color(th.button, (0, 0, 0), 0.3), box, border_radius=12)
        border = th.danger if self.error and self.shake else th.accent
        pygame.draw.rect(surf, border, box, 2, border_radius=12)

        font = self.font(26, bold=True)
        if self.name:
            r = text(surf, self.name, font, th.text, box.center)
            cursor_x = r.right + 3
        else:
            text(surf, "Your name", font, th.text_dim, box.center, alpha=110)
            cursor_x = box.centerx - font.size("Your name")[0] // 2 - 6
        if int(self.t * 2) % 2 == 0:
            pygame.draw.rect(surf, th.accent, (cursor_x, box.centery - 14, 2, 28))

        counter = f"{len(self.name)}/{USERNAME_MAX}"
        text(surf, counter, self.font(13), th.text_dim, (box.right, box.bottom + 14), anchor="midright")
        if self.error:
            text(surf, self.error, self.font(14), th.danger, (box.x, box.bottom + 14), anchor="midleft")

        text(surf, "Your name appears on the leaderboard", self.font(14), th.text_dim,
             (panel.centerx, panel.bottom - 44))
        self.draw_footer(surf, "ENTER to continue   \u00b7   ESC to " + ("go back" if self.return_to_menu else "quit"))
