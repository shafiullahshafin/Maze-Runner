"""Leaderboard: filters, a rankings table and the player's standing."""

import math

import pygame

from src.constants import DIFFICULTIES, MODES, SCREEN_HEIGHT, SCREEN_WIDTH, category_key
from src.scenes.base import Scene
from src.ui import draw_panel, fmt_int, lerp_color, text, text_spaced, wrap

MEDALS = [(222, 172, 52), (168, 176, 190), (192, 128, 78)]  # gold, silver, bronze
SHOWN = 10

MARGIN = 32
TOP = 84
BOTTOM = SCREEN_HEIGHT - 52
GAP = 16
TABLE = pygame.Rect(MARGIN, TOP + 56, 480, BOTTOM - TOP - 56)
SIDE_X = TABLE.right + GAP
SIDE_W = SCREEN_WIDTH - MARGIN - SIDE_X
ROW_H = 38
HEAD_H = 44


def _segments(x, y, w, h, n):
    seg = w // n
    return [pygame.Rect(x + i * seg, y, seg if i < n - 1 else w - seg * (n - 1), h) for i in range(n)]


class LeaderboardScene(Scene):
    def __init__(self, app, mode="Classic", difficulty="Medium"):
        super().__init__(app)
        self.mode_idx = MODES.index(mode)
        self.diff_idx = DIFFICULTIES.index(difficulty)
        self.mode_tabs = _segments(MARGIN, TOP, TABLE.w, 40, len(MODES))
        self.diff_tabs = _segments(SIDE_X, TOP, SIDE_W, 40, len(DIFFICULTIES))
        self.reveal = 0.0
        self.next_check = 5.0
        app.leaderboard.refresh()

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
                if r.collidepoint(e.pos) and i != self.mode_idx:
                    self._change(mode=i)
            for i, r in enumerate(self.diff_tabs):
                if r.collidepoint(e.pos) and i != self.diff_idx:
                    self._change(diff=i)

    def update(self, dt):
        super().update(dt)
        self.reveal += dt
        self.app.backdrop.update(dt)
        # Check at most every few seconds; refresh() itself waits until the cache is stale,
        # and the spacing keeps a failing connection from being retried every frame.
        self.next_check -= dt
        if self.next_check <= 0 and not self.app.leaderboard.fetching:
            self.next_check = 5.0
            self.app.leaderboard.refresh()

    # ---------------------------------------------------------------- draw
    def draw(self, surf):
        lb = self.app.leaderboard
        cat = category_key(MODES[self.mode_idx], DIFFICULTIES[self.diff_idx])
        rows, source = lb.scores(cat)
        rows = rows[:SHOWN]

        self.app.backdrop.draw(surf, dim=215)
        self._draw_header(surf, source)
        self._draw_tabs(surf, self.mode_tabs, MODES, self.mode_idx)
        self._draw_tabs(surf, self.diff_tabs, DIFFICULTIES, self.diff_idx)
        self._draw_table(surf, rows)
        standing = self._draw_standing(surf, rows, cat, source)
        self._draw_about(surf, standing, rows, source)

        hint = "Up / Down: mode   \u00b7   Left / Right: difficulty   \u00b7   Esc: back"
        if lb.online:
            hint += "   \u00b7   R: refresh"
        self.draw_footer(surf, hint)

    def _draw_header(self, surf, source):
        th = self.theme
        lb = self.app.leaderboard
        text(surf, "Leaderboard", self.font(26, bold=True), th.text, (MARGIN, 44), anchor="midleft")

        label = "Global" if source == "global" else "This device"
        color = th.success if source == "global" else th.text_dim
        f = self.font(13, bold=True)
        pill = pygame.Rect(0, 0, f.size(label)[0] + 36, 28)
        pill.midright = (SCREEN_WIDTH - MARGIN, 44)
        draw_panel(surf, pill, th, alpha=220, radius=14)
        pygame.draw.circle(surf, color, (pill.x + 15, pill.centery), 4)
        text(surf, label, f, th.text, (pill.x + 26, pill.centery), anchor="midleft")
        if lb.fetching:
            for i in range(3):
                a = self.t * 5 + i * 2.1
                pygame.draw.circle(surf, th.accent, (pill.x - 28 + i * 9, pill.centery), 2 + math.sin(a))

    def _draw_tabs(self, surf, rects, labels, selected):
        """Segmented control: one track, the selected segment filled."""
        th = self.theme
        track = rects[0].unionall(rects)
        pygame.draw.rect(surf, th.panel, track, border_radius=10)
        pygame.draw.rect(surf, th.panel_border, track, 1, border_radius=10)
        f = self.font(15, bold=True)
        for i, (r, label) in enumerate(zip(rects, labels)):
            if i == selected:
                pygame.draw.rect(surf, th.accent, r.inflate(-6, -6), border_radius=8)
            text(surf, label, f, th.text_dark if i == selected else th.text_dim, r.center)

    def _draw_table(self, surf, rows):
        th = self.theme
        lb = self.app.leaderboard
        tb = TABLE
        draw_panel(surf, tb, th, alpha=235)

        hf = self.font(11, bold=True)
        hy = tb.y + HEAD_H // 2 + 2
        rank_x, name_x, score_x = tb.x + 38, tb.x + 76, tb.right - 28
        text_spaced(surf, "RANK", hf, th.text_dim, (rank_x, hy), spacing=2)
        text_spaced(surf, "PLAYER", hf, th.text_dim, (name_x, hy), spacing=2, anchor="midleft")
        text_spaced(surf, "SCORE", hf, th.text_dim, (score_x, hy), spacing=2, anchor="midright")
        pygame.draw.line(surf, th.panel_border, (tb.x + 16, tb.y + HEAD_H), (tb.right - 16, tb.y + HEAD_H))

        if not rows:
            msg = "Loading scores..." if lb.status == "connecting" else "No scores yet"
            sub = "" if lb.status == "connecting" else "Finish a run to claim the top spot."
            text(surf, msg, self.font(18, bold=True), th.text, (tb.centerx, tb.centery - 10))
            if sub:
                text(surf, sub, self.font(14), th.text_dim, (tb.centerx, tb.centery + 16))
            return

        me = self.app.username
        name_w = score_x - name_x - 110
        for i, (name, score) in enumerate(rows):
            k = min(1.0, max(0.0, (self.reveal - i * 0.03) / 0.22))
            if k <= 0:
                continue
            y = tb.y + HEAD_H + 6 + i * ROW_H + int((1 - k) * 10)
            row = pygame.Rect(tb.x + 10, y, tb.w - 20, ROW_H - 4)
            mine = name == me
            if mine:
                pygame.draw.rect(surf, lerp_color(th.panel, th.accent, 0.16), row, border_radius=8)
                pygame.draw.rect(surf, th.accent, (row.x, row.y + 8, 3, row.h - 16), border_radius=2)
            elif i % 2 == 1:
                pygame.draw.rect(surf, lerp_color(th.panel, th.button, 0.6), row, border_radius=8)

            if i < 3:
                pygame.draw.circle(surf, MEDALS[i], (rank_x, row.centery), 11)
                text(surf, str(i + 1), self.font(13, bold=True), (30, 24, 10), (rank_x, row.centery))
            else:
                text(surf, str(i + 1), self.font(15, bold=True), th.text_dim, (rank_x, row.centery))

            f = self.font(16, bold=True)
            shown = name
            while f.size(shown)[0] > name_w and len(shown) > 1:
                shown = shown[:-1]
            if shown != name:
                shown = shown[:-1] + "\u2026"
            text(surf, shown, f, th.text, (name_x, row.centery), anchor="midleft")
            if mine:
                tag = self.font(11, bold=True)
                tx = name_x + f.size(shown)[0] + 10
                tr = pygame.Rect(tx, row.centery - 9, tag.size("YOU")[0] + 14, 18)
                pygame.draw.rect(surf, th.accent, tr, border_radius=9)
                text(surf, "YOU", tag, th.text_dark, tr.center)
            text(surf, fmt_int(score), self.font(16, bold=True), th.text, (score_x, row.centery), anchor="midright")

    def _card(self, surf, rect, title):
        draw_panel(surf, rect, self.theme, alpha=235)
        text_spaced(surf, title, self.font(11, bold=True), self.theme.text_dim, (rect.x + 20, rect.y + 24),
                    spacing=2, anchor="midleft")

    def _row(self, surf, x, right, y, label, value):
        th = self.theme
        text(surf, label, self.font(13), th.text_dim, (x, y), anchor="midleft")
        text(surf, value, self.font(13, bold=True), th.text, (right, y), anchor="midright")

    def _draw_standing(self, surf, rows, cat, source):
        th = self.theme
        card = pygame.Rect(SIDE_X, TABLE.y, SIDE_W, 236)
        self._card(surf, card, "YOUR STANDING")
        x, right = card.x + 20, card.right - 20
        me = self.app.username or "Player"
        best = self.app.leaderboard.personal_best(me, cat)
        names = [n for n, _ in rows]
        rank = names.index(me) + 1 if me in names else None

        text(surf, f"#{rank}" if rank else "\u2014", self.font(40, bold=True), th.accent if rank else th.text_dim,
             (x, card.y + 72), anchor="midleft")
        if rank:
            caption = "Global rank" if source == "global" else "Rank on this device"
        else:
            caption = "Not in the top 10 yet" if best else "No score yet"
        text(surf, caption, self.font(13), th.text_dim, (x, card.y + 104), anchor="midleft")

        pygame.draw.line(surf, th.panel_border, (x, card.y + 126), (right, card.y + 126))
        self._row(surf, x, right, card.y + 148, "Personal best", fmt_int(best) if best else "None yet")
        if rank == 1:
            goal = ("Lead over #2", f"+{fmt_int(rows[0][1] - rows[1][1])}") if len(rows) > 1 else ("Lead", "Top spot")
        elif rank:
            goal = (f"To reach #{rank - 1}", f"{fmt_int(rows[rank - 2][1] - best + 1)} pts")
        elif len(rows) >= SHOWN:
            goal = ("To enter the top 10", f"{fmt_int(rows[-1][1] - best + 1)} pts")
        else:
            goal = ("To enter the board", "Any score")
        self._row(surf, x, right, card.y + 174, *goal)
        self._row(surf, x, right, card.y + 200, "Top score", fmt_int(rows[0][1]) if rows else "None yet")
        return card

    def _draw_about(self, surf, above, rows, source):
        th = self.theme
        lb = self.app.leaderboard
        card = pygame.Rect(SIDE_X, above.bottom + GAP, SIDE_W, TABLE.bottom - above.bottom - GAP)
        self._card(surf, card, "ABOUT THIS BOARD")
        x = card.x + 20
        if source == "global":
            body = "Best score per player from everyone online. Refreshes every 30 seconds while this screen is open."
        elif lb.configured:
            body = "Scores saved on this device. You're offline; new scores upload when you reconnect."
        else:
            body = "Scores saved on this device. The global leaderboard is not available in this build."
        y = card.y + 52
        for line in wrap(body, self.font(13), card.w - 40)[:5]:
            text(surf, line, self.font(13), th.text_dim, (x, y), anchor="midleft")
            y += 19
        y += 10
        for line in wrap("Only your best score for each mode and difficulty is kept.", self.font(13), card.w - 40):
            text(surf, line, self.font(13), th.text_dim, (x, y), anchor="midleft")
            y += 19
        pending = len(self.app.store.pending())
        if pending and y < card.bottom - 20:
            msg = f"{pending} score{'s' if pending > 1 else ''} waiting to upload"
            text(surf, msg, self.font(13, bold=True), th.gold, (x, card.bottom - 24), anchor="midleft")
