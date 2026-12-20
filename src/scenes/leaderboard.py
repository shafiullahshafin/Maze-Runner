import math

import pygame

from src.constants import DIFFICULTIES, MODES, SCREEN_WIDTH, category_key
from src.scenes.base import Scene
from src.ui import draw_panel, fmt_int, lerp_color, text, text_spaced

MEDALS = [(222, 172, 52), (168, 176, 190), (192, 128, 78)]  # gold, silver, bronze


class LeaderboardScene(Scene):
    def __init__(self, app, mode="Classic", difficulty="Medium"):
        super().__init__(app)
        self.mode_idx = MODES.index(mode)
        self.diff_idx = DIFFICULTIES.index(difficulty)
        self.mode_tabs = self._tab_rects(len(MODES), 140, 34, 108, gap=4)
        self.diff_tabs = self._tab_rects(len(DIFFICULTIES), 100, 28, 158, gap=4)
        self.table = pygame.Rect(100, 196, 600, 400)
        self.reveal = 0.0
        app.leaderboard.refresh()

    @staticmethod
    def _tab_rects(n, w, h, cy, gap=10):
        total = n * w + (n - 1) * gap
        x0 = (SCREEN_WIDTH - total) // 2
        return [pygame.Rect(x0 + i * (w + gap), cy - h // 2, w, h) for i in range(n)]

    def _change(self, mode=None, diff=None):
        if mode is not None:
            self.mode_idx = mode % len(MODES)
        if diff is not None:
            self.diff_idx = diff % len(DIFFICULTIES)
        self.reveal = 0.0
        self.app.audio.play("tick")

    def handle_event(self, e):
        if self.is_back(e):
            self.app.audio.play("back")
            from src.scenes.menu import MenuScene
            self.app.switch(MenuScene(self.app))
        elif e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self._change(mode=self.mode_idx - 1)
            elif e.key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB):
                self._change(mode=self.mode_idx + 1)
            elif e.key in (pygame.K_LEFT, pygame.K_a):
                self._change(diff=self.diff_idx - 1)
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self._change(diff=self.diff_idx + 1)
            elif e.key == pygame.K_r:
                self.app.leaderboard.refresh(force=True)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.mode_tabs):
                if r.collidepoint(e.pos):
                    self._change(mode=i)
            for i, r in enumerate(self.diff_tabs):
                if r.collidepoint(e.pos):
                    self._change(diff=i)

    def update(self, dt):
        super().update(dt)
        self.reveal += dt
        self.app.backdrop.update(dt)

    def _draw_tabs(self, surf, rects, labels, selected, font, radius):
        """Segmented control: one track, the selected segment filled."""
        th = self.theme
        track = rects[0].unionall(rects).inflate(8, 8)
        pygame.draw.rect(surf, th.panel, track, border_radius=radius + 4)
        pygame.draw.rect(surf, th.panel_border, track, 1, border_radius=radius + 4)
        for i, (r, label) in enumerate(zip(rects, labels)):
            if i == selected:
                pygame.draw.rect(surf, th.accent, r, border_radius=radius)
                text(surf, label, font, th.text_dark, r.center)
            else:
                text(surf, label, font, th.text_dim, r.center)

    def draw(self, surf):
        th = self.theme
        lb = self.app.leaderboard
        self.app.backdrop.draw(surf)
        self.draw_title(surf, "LEADERBOARD", 48)

        self._draw_tabs(surf, self.mode_tabs, MODES, self.mode_idx, self.font(16, bold=True), 8)
        self._draw_tabs(surf, self.diff_tabs, DIFFICULTIES, self.diff_idx, self.font(13, bold=True), 7)

        cat = category_key(MODES[self.mode_idx], DIFFICULTIES[self.diff_idx])
        rows, source = lb.scores(cat)
        tb = self.table
        draw_panel(surf, tb, th, alpha=225)

        # source badge
        badge = "GLOBAL" if source == "global" else "THIS DEVICE"
        bf = self.font(11, bold=True)
        bw = bf.size(badge)[0] + 22
        br = pygame.Rect(tb.right - bw - 14, tb.y + 12, bw, 20)
        pygame.draw.rect(surf, th.accent if source == "global" else th.button, br, border_radius=10)
        text(surf, badge, bf, th.text_dark if source == "global" else th.text_dim, br.center)
        if lb.fetching:
            for i in range(3):
                a = self.t * 5 + i * 2.1
                pygame.draw.circle(surf, th.accent, (br.x - 30 + i * 9, br.centery), 2 + math.sin(a))

        hf = self.font(12, bold=True)
        hy = tb.y + 22
        text_spaced(surf, "RANK", hf, th.text_dim, (tb.x + 40, hy), spacing=2)
        text_spaced(surf, "PLAYER", hf, th.text_dim, (tb.x + 90, hy), spacing=2, anchor="midleft")
        text_spaced(surf, "SCORE", hf, th.text_dim, (br.x - 50, hy), spacing=2, anchor="midright")
        pygame.draw.line(surf, th.panel_border, (tb.x + 20, tb.y + 42), (tb.right - 20, tb.y + 42))

        me = self.app.username
        if not rows:
            msg = "Loading scores..." if lb.status == "connecting" else "No scores yet. Be the first!"
            text(surf, msg, self.font(20, bold=True), th.text_dim, (tb.centerx, tb.centery))
        row_h = 34
        for i, (name, score) in enumerate(rows[:10]):
            k = min(1.0, max(0.0, (self.reveal - i * 0.035) / 0.25))
            if k <= 0:
                continue
            y = tb.y + 52 + i * row_h + int((1 - k) * 12)
            row = pygame.Rect(tb.x + 14, y, tb.w - 28, row_h - 4)
            mine = name == me
            if mine:
                pygame.draw.rect(surf, lerp_color(th.panel, th.accent, 0.22), row, border_radius=8)
                pygame.draw.rect(surf, th.accent, row, 1, border_radius=8)
            elif i % 2 == 0:
                pygame.draw.rect(surf, lerp_color(th.panel, (255, 255, 255), 0.03), row, border_radius=8)
            cx = tb.x + 40
            if i < 3:
                pygame.draw.circle(surf, MEDALS[i], (cx, row.centery), 12)
                text(surf, str(i + 1), self.font(14, bold=True), (30, 24, 10), (cx, row.centery))
            else:
                text(surf, str(i + 1), self.font(16, bold=True), th.text_dim, (cx, row.centery))
            color = th.accent if mine else th.text
            text(surf, name, self.font(18, bold=mine), color, (tb.x + 90, row.centery), anchor="midleft")
            text(surf, fmt_int(score), self.font(18, bold=True), color,
                 (br.x - 50, row.centery), anchor="midright")

        best = lb.personal_best(me, cat)
        text(surf, f"YOUR BEST  {fmt_int(best)}", self.font(12, bold=True), th.accent,
             (tb.right - 6, tb.bottom + 14), anchor="midright")
        hint = "UP / DOWN mode   \u00b7   LEFT / RIGHT difficulty   \u00b7   ESC back"
        if lb.online:
            hint += "   \u00b7   R refresh"
        self.draw_footer(surf, hint)
