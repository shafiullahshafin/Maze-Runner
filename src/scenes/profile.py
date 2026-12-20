import time

import pygame

from src.achievements import ACHIEVEMENTS
from src.constants import SCREEN_WIDTH
from src.scenes.base import CONTENT_BOTTOM, CONTENT_TOP, HEADER_Y, MARGIN, Scene
from src.ui import draw_panel, fmt_int, fmt_time, lerp_color, text, text_spaced, wrap

COLS = 3


def draw_trophy(surf, center, color):
    cx, cy = center
    pygame.draw.rect(surf, color, (cx - 7, cy - 8, 14, 9), border_bottom_left_radius=7, border_bottom_right_radius=7)
    pygame.draw.rect(surf, color, (cx - 1, cy, 3, 6))
    pygame.draw.rect(surf, color, (cx - 6, cy + 6, 13, 3), border_radius=1)


def draw_lock(surf, center, color):
    cx, cy = center
    pygame.draw.rect(surf, color, (cx - 6, cy - 9, 12, 12), 2, border_radius=6)
    pygame.draw.rect(surf, color, (cx - 8, cy - 2, 16, 11), border_radius=2)


class ProfileScene(Scene):
    def handle_event(self, e):
        if self.is_back(e) or self.back_clicked(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN):
            self.app.audio.play("back")
            from src.scenes.menu import MenuScene
            self.app.switch(MenuScene(self.app))

    def update(self, dt):
        super().update(dt)
        self.app.backdrop.update(dt)

    def draw(self, surf):
        th = self.theme
        self.app.backdrop.draw(surf, dim=215)
        self.draw_header(surf, "Profile")
        self._draw_player_pill(surf)

        # career stats
        st = self.app.store.stats
        stats = [
            ("GAMES", fmt_int(st["games"])),
            ("APPLES", fmt_int(st["apples"])),
            ("BEST COMBO", f"x{st['best_combo']}"),
            ("DEEPEST MAZE", f"Level {st['best_level']}" if st["best_level"] else "None"),
            ("LONGEST SNAKE", fmt_int(st["best_length"])),
            ("PLAY TIME", fmt_time(st["time"])),
        ]
        panel = pygame.Rect(MARGIN, CONTENT_TOP, SCREEN_WIDTH - 2 * MARGIN, 76)
        draw_panel(surf, panel, th, alpha=235)
        w = panel.w / len(stats)
        for i, (label, value) in enumerate(stats):
            cx = panel.x + w * (i + 0.5)
            text(surf, value, self.font(19, bold=True), th.text, (cx, panel.y + 30))
            text_spaced(surf, label, self.font(9, bold=True), th.text_dim, (cx, panel.y + 54), spacing=1)
            if i:
                x = panel.x + w * i
                pygame.draw.line(surf, th.panel_border, (x, panel.y + 16), (x, panel.bottom - 16))

        # achievements
        unlocked = self.app.store.unlocked()
        box = pygame.Rect(MARGIN, panel.bottom + 12, SCREEN_WIDTH - 2 * MARGIN, CONTENT_BOTTOM - panel.bottom - 12)
        draw_panel(surf, box, th, alpha=235)
        text_spaced(surf, "ACHIEVEMENTS", self.font(11, bold=True), th.text_dim, (box.x + 20, box.y + 24),
                    spacing=2, anchor="midleft")
        count = sum(1 for a in ACHIEVEMENTS if a.id in unlocked)
        text(surf, f"{count} / {len(ACHIEVEMENTS)}", self.font(13, bold=True), th.text_dim,
             (box.right - 20, box.y + 24), anchor="midright")
        bar = pygame.Rect(box.x + 20, box.y + 42, box.w - 40, 4)
        pygame.draw.rect(surf, th.button, bar, border_radius=2)
        if count:
            pygame.draw.rect(surf, th.gold, (bar.x, bar.y, int(bar.w * count / len(ACHIEVEMENTS)), bar.h),
                             border_radius=2)

        gap = 10
        card_w = (box.w - 40 - gap * (COLS - 1)) / COLS
        card_h = 84
        for i, a in enumerate(ACHIEVEMENTS):
            col, row = i % COLS, i // COLS
            card = pygame.Rect(box.x + 20 + col * (card_w + gap), box.y + 58 + row * (card_h + gap), card_w, card_h)
            got = a.id in unlocked
            pygame.draw.rect(surf, th.button if got else lerp_color(th.panel, th.button, 0.5), card, border_radius=10)
            pygame.draw.rect(surf, th.gold if got else th.panel_border, card, 1, border_radius=10)
            icon = pygame.Rect(card.x + 12, card.y + 14, 34, 34)
            if got:
                pygame.draw.rect(surf, th.gold, icon, border_radius=8)
                draw_trophy(surf, icon.center, (48, 36, 8))
            else:
                pygame.draw.rect(surf, th.panel, icon, border_radius=8)
                draw_lock(surf, icon.center, th.text_dim)
            tx = icon.right + 12
            text(surf, a.title, self.font(14, bold=True), th.text if got else th.text_dim, (tx, card.y + 22),
                 anchor="midleft")
            for j, line in enumerate(wrap(a.description, self.font(12), card.right - tx - 10)[:2]):
                text(surf, line, self.font(12), th.text_dim, (tx, card.y + 42 + j * 15), anchor="midleft")
            if got:
                when = time.strftime("%d %b %Y", time.localtime(unlocked[a.id]))
                text(surf, when, self.font(10, bold=True), th.gold, (card.right - 10, card.bottom - 12),
                     anchor="midright")

        self.draw_footer(surf, [("Esc", "Back")])

    def _draw_player_pill(self, surf):
        th = self.theme
        name = self.app.username or "Player"
        f = self.font(14, bold=True)
        pill = pygame.Rect(0, 0, f.size(name)[0] + 48, 32)
        pill.midright = (SCREEN_WIDTH - MARGIN, HEADER_Y)
        draw_panel(surf, pill, th, alpha=220, radius=16)
        av = (pill.x + 16, pill.centery)
        pygame.draw.circle(surf, lerp_color(th.button, th.accent, 0.3), av, 11)
        text(surf, name[:1].upper(), self.font(12, bold=True), th.accent, av)
        text(surf, name, f, th.text, (pill.x + 34, pill.centery), anchor="midleft")
