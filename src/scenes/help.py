import pygame

from src.constants import COMBO_WINDOW, MAX_COMBO, MODE_INFO, MODES, POWER_UPS, SCREEN_WIDTH
from src.render import draw_item, draw_portal
from src.scenes.base import CONTENT_BOTTOM, CONTENT_TOP, MARGIN, Scene
from src.ui import draw_keycap, text, text_spaced, wrap


class HelpScene(Scene):
    def handle_event(self, e):
        if self.is_back(e) or self.back_clicked(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN):
            self.app.audio.play("back")
            from src.scenes.menu import MenuScene
            self.app.switch(MenuScene(self.app))

    def update(self, dt):
        super().update(dt)
        self.app.backdrop.update(dt)

    def _section(self, surf, rect, title):
        self.draw_card(surf, rect, title)

    def draw(self, surf):
        th = self.theme
        self.app.backdrop.draw(surf, dim=215)
        self.draw_header(surf, "How to play")
        body = self.font(15)
        bold = self.font(15, bold=True)
        key_font = self.font(12, bold=True)

        # controls
        left = pygame.Rect(MARGIN, CONTENT_TOP, 360, 260)
        self._section(surf, left, "CONTROLS")
        y = left.y + 58
        # arrow cluster
        kx = left.x + 28
        draw_keycap(surf, (kx + 30, y - 16, 28, 24), th, key_font, arrow="up")
        for i, d in enumerate(("left", "down", "right")):
            draw_keycap(surf, (kx + i * 30, y + 12, 28, 24), th, key_font, arrow=d)
        pad_font = self.font(12, bold=True)
        pad_x = left.right - 20
        text_spaced(surf, "GAMEPAD", self.font(11, bold=True), th.text_dim, (pad_x, left.y + 24), spacing=2,
                    anchor="midright")
        text(surf, "Steer (or WASD)", body, th.text, (left.x + 130, y + 10), anchor="midleft")
        text(surf, "D-pad", pad_font, th.text_dim, (pad_x, y + 10), anchor="midright")
        rows = [("P", "Pause", "Start"), ("Esc", "Pause, back", "B"), ("Enter", "Select", "A"),
                ("F11", "Fullscreen", "")]
        y += 58
        for label, action, pad in rows:
            w = max(36, key_font.size(label)[0] + 16)
            draw_keycap(surf, (kx, y - 12, w, 24), th, key_font, label=label)
            text(surf, action, body, th.text, (left.x + 130, y), anchor="midleft")
            if pad:
                text(surf, pad, pad_font, th.text_dim, (pad_x, y), anchor="midright")
            y += 34

        # power-ups
        right = pygame.Rect(SCREEN_WIDTH - MARGIN - 360, CONTENT_TOP, 360, 260)
        self._section(surf, right, "PICK-UPS")
        entries = [("apple", "Apple", "Grow and score. Feeds the combo")]
        entries += [(k, *POWER_UPS[k]) for k in ("golden", "ghost", "slow", "shrink")]
        y = right.y + 54
        for kind, name, desc in entries:
            draw_item(surf, kind, (right.x + 36, y + 6), th, self.t)
            text(surf, name, bold, th.text, (right.x + 64, y - 2), anchor="midleft")
            text(surf, desc, self.font(13), th.text_dim, (right.x + 64, y + 16), anchor="midleft")
            y += 40

        # modes
        bottom = pygame.Rect(MARGIN, left.bottom + 16, SCREEN_WIDTH - 2 * MARGIN, CONTENT_BOTTOM - left.bottom - 16)
        self._section(surf, bottom, "GAME MODES")
        col_w = (bottom.w - 40) / 3
        for i, mode in enumerate(MODES):
            x = bottom.x + 20 + i * col_w
            text(surf, mode, self.font(20, bold=True), th.text, (x + 10, bottom.y + 56), anchor="midleft")
            for j, line in enumerate(wrap(MODE_INFO[mode], self.font(14), col_w - 30)):
                text(surf, line, self.font(14), th.text_dim, (x + 10, bottom.y + 84 + j * 19), anchor="midleft")
        # combo + maze legend
        ly = bottom.bottom - 44
        pygame.draw.line(surf, th.panel_border, (bottom.x + 20, ly - 22), (bottom.right - 20, ly - 22))
        text(surf, f"Combos: eat again within {COMBO_WINDOW:.0f}s to multiply points, up to x{MAX_COMBO}",
             bold, th.accent, (bottom.x + 30, ly), anchor="midleft")
        draw_portal(surf, (bottom.right - 196, ly), th, self.t)
        text(surf, "Portal", self.font(13), th.text_dim, (bottom.right - 180, ly), anchor="midleft")
        draw_item(surf, "gate", (bottom.right - 100, ly), th, self.t, size=16)
        text(surf, "Exit", self.font(13), th.text_dim, (bottom.right - 82, ly), anchor="midleft")

        self.draw_footer(surf, [("Esc", "Back")])
