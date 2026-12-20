"""Main menu: a play card (mode, difficulty, stats, Play) beside a navigation column."""

import math

import pygame

from src.achievements import ACHIEVEMENTS
from src.constants import DIFFICULTIES, DIFFICULTY_SETTINGS, MODE_INFO, MODES, SCREEN_HEIGHT, SCREEN_WIDTH, category_key
from src.scenes.base import Scene
from src.ui import draw_chevron, draw_panel, fmt_int, fmt_time, lerp_color, text, text_spaced, wrap
from src.widgets import Button, MenuList, Selector

STATUS_LABELS = {"online": "Online", "connecting": "Connecting", "offline": "Offline"}
MODE_SUBTITLES = {"Classic": "Endless arena", "Maze": "Level by level", "Blitz": "60-second sprint"}

MARGIN = 32
TOP = 84
CARD_W = 480
GAP = 16
PAD = 24
BOTTOM = SCREEN_HEIGHT - 52

CARD = pygame.Rect(MARGIN, TOP, CARD_W, BOTTOM - TOP)
NAV_X = MARGIN + CARD_W + GAP
NAV_W = SCREEN_WIDTH - MARGIN - NAV_X
INNER_X = CARD.x + PAD
INNER_W = CARD.w - 2 * PAD

TILE_GAP = 12
TILE_W = (INNER_W - 2 * TILE_GAP) // 3
TILE_Y = CARD.y + 48
TILE_H = 112
SEG_Y = CARD.y + 272
SEG_H = 40
STATS_Y = CARD.y + 336
PLAY_H = 56
PLAY_Y = CARD.bottom - PAD - PLAY_H

NAV_ROW = 44
NAV_ROW_GAP = 4
NAV_PAD = 10


def _tile_rect(i):
    return pygame.Rect(INNER_X + i * (TILE_W + TILE_GAP), TILE_Y, TILE_W, TILE_H)


def _segment_rect(i):
    w = INNER_W // 3
    return pygame.Rect(INNER_X + i * w, SEG_Y, w if i < 2 else INNER_W - 2 * w, SEG_H)


# ---------------------------------------------------------------- mode icons
def _icon_classic(surf, c, color):
    x, y = c
    pts = [(x - 15, y + 10), (x - 15, y - 6), (x, y - 6), (x, y + 6), (x + 15, y + 6), (x + 15, y - 10)]
    pygame.draw.lines(surf, color, False, pts, 5)
    for p in pts[1:-1]:
        pygame.draw.circle(surf, color, p, 2)
    pygame.draw.circle(surf, color, pts[-1], 4)
    pygame.draw.circle(surf, color, (x - 15, y - 14), 3)


def _icon_maze(surf, c, color):
    x, y = c
    r = pygame.Rect(0, 0, 34, 34)
    r.center = c
    pygame.draw.rect(surf, color, r, 3, border_radius=4)
    pygame.draw.line(surf, color, (x - 8, r.top), (x - 8, y + 6), 3)
    pygame.draw.line(surf, color, (x - 8, y + 6), (x + 4, y + 6), 3)
    pygame.draw.line(surf, color, (x + 8, r.bottom - 1), (x + 8, y - 6), 3)
    pygame.draw.circle(surf, color, (x + 1, y - 7), 3)


def _icon_blitz(surf, c, color):
    x, y = c
    pygame.draw.circle(surf, color, (x, y + 3), 15, 3)
    pygame.draw.line(surf, color, (x - 4, y - 16), (x + 4, y - 16), 3)
    pygame.draw.line(surf, color, (x, y - 15), (x, y - 12), 3)
    pygame.draw.line(surf, color, (x, y + 3), (x + 6, y - 4), 3)
    pygame.draw.circle(surf, color, (x, y + 3), 2)


MODE_ICONS = {"Classic": _icon_classic, "Maze": _icon_maze, "Blitz": _icon_blitz}


class MenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        s = app.store.settings
        mode = s.get("mode", "Classic")
        diff = s.get("difficulty", "Medium")
        self.mode_sel = Selector("Mode", MODES, MODES.index(mode) if mode in MODES else 0,
                                 lambda v: app.store.set_setting("mode", v))
        self.diff_sel = Selector("Difficulty", DIFFICULTIES, DIFFICULTIES.index(diff) if diff in DIFFICULTIES else 1,
                                 lambda v: app.store.set_setting("difficulty", v))
        self.play_btn = Button("Play", self.play, primary=True)
        self.nav = [
            Button("Leaderboard", self.open_leaderboard),
            Button("Profile", self.open_profile),
            Button("Settings", self.open_settings),
            Button("How to Play", self.open_help),
            Button("Quit", app.quit),
        ]
        items = [self.mode_sel, self.diff_sel, self.play_btn] + self.nav
        self.menu = MenuList(app, items, SCREEN_WIDTH // 2, 0, 100, focus=2)
        self._place()

    def _place(self):
        """Position every focusable item; MenuList only handles focus and input."""
        self.mode_sel.rect = _tile_rect(0).union(_tile_rect(2))
        self.diff_sel.rect = pygame.Rect(INNER_X, SEG_Y, INNER_W, SEG_H)
        self.play_btn.rect = pygame.Rect(INNER_X, PLAY_Y, INNER_W, PLAY_H)
        y = TOP + NAV_PAD
        for b in self.nav:
            b.rect = pygame.Rect(NAV_X + NAV_PAD, y, NAV_W - 2 * NAV_PAD, NAV_ROW)
            y += NAV_ROW + NAV_ROW_GAP
        self.nav_card = pygame.Rect(NAV_X, TOP, NAV_W, y - NAV_ROW_GAP + NAV_PAD - TOP)
        self.profile_card = pygame.Rect(NAV_X, self.nav_card.bottom + GAP, NAV_W, BOTTOM - self.nav_card.bottom - GAP)

    # -------------------------------------------------------------- actions
    def play(self):
        from src.scenes.game import GameScene
        self.app.switch(GameScene(self.app, self.mode_sel.value, self.diff_sel.value))

    def open_leaderboard(self):
        from src.scenes.leaderboard import LeaderboardScene
        self.app.switch(LeaderboardScene(self.app, self.mode_sel.value, self.diff_sel.value))

    def open_profile(self):
        from src.scenes.profile import ProfileScene
        self.app.switch(ProfileScene(self.app))

    def open_settings(self):
        from src.scenes.settings import SettingsScene
        self.app.switch(SettingsScene(self.app))

    def open_help(self):
        from src.scenes.help import HelpScene
        self.app.switch(HelpScene(self.app))

    # ---------------------------------------------------------------- loop
    def _focus(self, item):
        index = self.menu.items.index(item)
        if index != self.menu.focus:
            self.menu.focus = index
            self.app.audio.play("tick")

    def handle_event(self, e):
        focused = self.menu.items[self.menu.focus]
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.app.quit()
                return
            # Left/right moves between the play card and the navigation column.
            if e.key in (pygame.K_RIGHT, pygame.K_d) and focused is self.play_btn:
                self._focus(self.nav[0])
                return
            if e.key in (pygame.K_LEFT, pygame.K_a) and focused in self.nav:
                self._focus(self.play_btn)
                return
        if e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            for sel, rect_of in ((self.mode_sel, _tile_rect), (self.diff_sel, _segment_rect)):
                for i in range(len(sel.values)):
                    if rect_of(i).collidepoint(e.pos):
                        if e.type == pygame.MOUSEMOTION:
                            self._focus(sel)
                        elif e.button == 1:
                            self._focus(sel)
                            sel.select(self.app, i)
                        return
        self.menu.handle_event(e)

    def update(self, dt):
        super().update(dt)
        self.app.backdrop.update(dt)
        self.menu.update(dt)

    # ---------------------------------------------------------------- draw
    def draw(self, surf):
        self.app.backdrop.draw(surf, dim=215)
        self._draw_header(surf)
        self._draw_play_card(surf)
        self._draw_nav(surf)
        self._draw_profile(surf)
        self.draw_footer(surf, [("\u2191\u2193", "Navigate"), ("\u2190\u2192", "Change"), ("Enter", "Select"), ("Esc", "Quit")])

    def _draw_header(self, surf):
        th = self.theme
        logo = self.logo_surface(30)
        surf.blit(logo, logo.get_rect(midleft=(MARGIN, 44)))

        status = self.app.leaderboard.status
        color = {"online": th.success, "connecting": th.gold, "offline": th.text_dim}[status]
        label = STATUS_LABELS[status]
        f = self.font(13, bold=True)
        pill = pygame.Rect(0, 0, f.size(label)[0] + 36, 28)
        pill.midright = (SCREEN_WIDTH - MARGIN, 44)
        draw_panel(surf, pill, th, alpha=220, radius=14)
        r = 4 + (math.sin(self.t * 5) if status == "connecting" else 0)
        pygame.draw.circle(surf, color, (pill.x + 15, pill.centery), r)
        text(surf, label, f, th.text, (pill.x + 26, pill.centery), anchor="midleft")

    def _section_label(self, surf, label, y):
        text_spaced(surf, label, self.font(11, bold=True), self.theme.text_dim, (INNER_X, y), spacing=2,
                    anchor="midleft")

    def _focus_ring(self, surf, rect, h, radius=12):
        if h > 0.02:
            ring = rect.inflate(6, 6)
            color = lerp_color(self.theme.panel, self.theme.accent, h * 0.7)
            pygame.draw.rect(surf, color, ring, 2, border_radius=radius + 3)

    def _draw_play_card(self, surf):
        th = self.theme
        draw_panel(surf, CARD, th, alpha=235)

        # Mode tiles
        self._section_label(surf, "GAME MODE", CARD.y + 28)
        for i, mode in enumerate(MODES):
            r = _tile_rect(i)
            selected = i == self.mode_sel.index
            fill = lerp_color(th.button, th.accent, 0.14) if selected else th.button
            pygame.draw.rect(surf, fill, r, border_radius=12)
            pygame.draw.rect(surf, th.accent if selected else th.panel_border, r, 2 if selected else 1,
                             border_radius=12)
            fg = th.accent if selected else th.text_dim
            MODE_ICONS[mode](surf, (r.centerx, r.y + 40), fg)
            text(surf, mode, self.font(16, bold=True), th.text if selected else th.text_dim, (r.centerx, r.y + 78))
            text(surf, MODE_SUBTITLES[mode], self.font(12), th.text_dim, (r.centerx, r.y + 96))
            if selected:
                self._focus_ring(surf, r, self.mode_sel.hover)

        # Description
        for j, line in enumerate(wrap(MODE_INFO[self.mode_sel.value], self.font(14), INNER_W)[:2]):
            text(surf, line, self.font(14), th.text_dim, (INNER_X, TILE_Y + TILE_H + 24 + j * 20), anchor="midleft")

        # Difficulty segmented control
        self._section_label(surf, "DIFFICULTY", SEG_Y - 16)
        track = pygame.Rect(INNER_X, SEG_Y, INNER_W, SEG_H)
        pygame.draw.rect(surf, th.button, track, border_radius=10)
        pygame.draw.rect(surf, th.panel_border, track, 1, border_radius=10)
        for i, diff in enumerate(DIFFICULTIES):
            r = _segment_rect(i)
            selected = i == self.diff_sel.index
            if selected:
                pygame.draw.rect(surf, th.accent, r.inflate(-6, -6), border_radius=8)
            text(surf, diff, self.font(15, bold=True), th.text_dark if selected else th.text_dim, r.center)
        self._focus_ring(surf, track, self.diff_sel.hover, radius=10)

        # Stats for the current selection
        name = self.app.username
        cat = category_key(self.mode_sel.value, self.diff_sel.value)
        best = self.app.leaderboard.personal_best(name, cat)
        rank = self.app.leaderboard.global_rank(name, cat)
        mult = DIFFICULTY_SETTINGS[self.diff_sel.value]["multiplier"]
        stats = [
            ("Personal best", fmt_int(best) if best else "None yet"),
            ("Global rank", f"#{rank}" if rank else ("Unranked" if self.app.leaderboard.online else "Offline")),
            ("Score multiplier", f"x{mult:g}"),
        ]
        pygame.draw.line(surf, th.panel_border, (INNER_X, STATS_Y), (INNER_X + INNER_W, STATS_Y))
        col_w = INNER_W // 3
        for i, (label, value) in enumerate(stats):
            x = INNER_X + i * col_w
            text(surf, label, self.font(12), th.text_dim, (x, STATS_Y + 22), anchor="midleft")
            text(surf, value, self.font(20, bold=True), th.text, (x, STATS_Y + 48), anchor="midleft")

        # Play button
        b = self.play_btn
        r = b.rect
        fill = lerp_color(th.accent, lerp_color(th.accent, (255, 255, 255), 0.12), b.hover)
        pygame.draw.rect(surf, fill, r, border_radius=12)
        self._focus_ring(surf, r, b.hover)
        text(surf, "Play", self.font(20, bold=True), th.text_dark, r.center)
        draw_chevron(surf, (r.right - 26, r.centery), 6, "right", th.text_dark, 3)

    def _draw_nav(self, surf):
        th = self.theme
        draw_panel(surf, self.nav_card, th, alpha=235)
        f = self.font(16, bold=True)
        for b in self.nav:
            r = b.rect
            h = b.hover
            if h > 0.02:
                pygame.draw.rect(surf, lerp_color(th.panel, th.button, h), r, border_radius=10)
                bar = pygame.Rect(r.x, r.y + 10, 3, r.h - 20)
                pygame.draw.rect(surf, lerp_color(th.panel, th.accent, h), bar, border_radius=2)
            color = lerp_color(th.text_dim, th.text, h)
            text(surf, b.label, f, color, (r.x + 18, r.centery), anchor="midleft")
            if h > 0.02:
                draw_chevron(surf, (r.right - 18, r.centery), 4, "right", lerp_color(th.panel, th.accent, h), 2)

    def _draw_profile(self, surf):
        th = self.theme
        card = self.profile_card
        draw_panel(surf, card, th, alpha=235)
        x = card.x + 20
        name = self.app.username or "Player"

        # Avatar and name
        av = (x + 20, card.y + 36)
        pygame.draw.circle(surf, lerp_color(th.button, th.accent, 0.25), av, 20)
        text(surf, name[:1].upper(), self.font(18, bold=True), th.accent, av)
        f = self.font(16, bold=True)
        shown = name
        while f.size(shown + "\u2026")[0] > card.w - 84 and len(shown) > 1:
            shown = shown[:-1]
        text(surf, shown if shown == name else shown + "\u2026", f, th.text, (x + 50, card.y + 28), anchor="midleft")
        text(surf, "Player profile", self.font(12), th.text_dim, (x + 50, card.y + 46), anchor="midleft")

        # Achievement progress
        unlocked = len(self.app.store.unlocked())
        total = len(ACHIEVEMENTS)
        y = card.y + 82
        text(surf, "Achievements", self.font(13), th.text_dim, (x, y), anchor="midleft")
        text(surf, f"{unlocked} / {total}", self.font(13, bold=True), th.text, (card.right - 20, y), anchor="midright")
        bar = pygame.Rect(x, y + 14, card.w - 40, 6)
        pygame.draw.rect(surf, th.button, bar, border_radius=3)
        if unlocked:
            fill = bar.copy()
            fill.width = max(6, int(bar.width * unlocked / total))
            pygame.draw.rect(surf, th.gold, fill, border_radius=3)

        # Career stats
        st = self.app.store.stats
        rows = [("Games played", fmt_int(st.get("games", 0))),
                ("Apples eaten", fmt_int(st.get("apples", 0))),
                ("Time played", fmt_time(st.get("time", 0.0))),
                ("Best combo", f"x{st.get('best_combo', 0)}" if st.get("best_combo") else "None yet")]
        y = card.y + 130
        for label, value in rows:
            if y > card.bottom - 16:
                break
            text(surf, label, self.font(13), th.text_dim, (x, y), anchor="midleft")
            text(surf, value, self.font(13, bold=True), th.text, (card.right - 20, y), anchor="midright")
            y += 24
