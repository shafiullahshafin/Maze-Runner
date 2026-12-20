"""Settings: grouped options on the left, a description and About panel on the right."""

import pygame

from src.constants import SCREEN_WIDTH, VERSION
from src.scenes.base import CONTENT_BOTTOM, CONTENT_TOP, MARGIN, Scene
from src.storage import data_dir
from src.themes import THEME_NAMES
from src.ui import draw_chevron, lerp_color, text, text_spaced, wrap
from src.widgets import CHEVRON_GAP, VALUE_OFFSET, Button, MenuList, Selector

ON_OFF = ["Off", "On"]
VOLUME_STEPS = [0, 20, 40, 60, 80, 100]
VOLUME_LABELS = {("Off" if v == 0 else f"{v}%"): v for v in VOLUME_STEPS}

CARD = pygame.Rect(MARGIN, CONTENT_TOP, 480, CONTENT_BOTTOM - CONTENT_TOP)
SIDE_X = CARD.right + 16
SIDE_W = SCREEN_WIDTH - MARGIN - SIDE_X
ROW_H = 44
ROW_GAP = 4
SECTION_GAP = 34

# (section heading shown above the item, or None), description
DETAILS = [
    ("APPEARANCE", "Colour theme for the whole game. High Contrast is colour-blind friendly."),
    (None, "Shows a subtle checkerboard on the play field to help judge distances."),
    ("AUDIO", "Volume of all sound effects."),
    ("ACCESSIBILITY", "Turns off screen shake and flashes, and reduces particle effects."),
    ("DISPLAY", "Fill the whole screen. You can also press F11 at any time."),
    ("PLAYER", "Switch to a different player name. Each name keeps its own scores."),
]


class SettingsScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        s = app.store.settings
        volume = s.get("volume", 80)
        vol_idx = min(range(len(VOLUME_STEPS)), key=lambda i: abs(VOLUME_STEPS[i] - volume))
        self.items = [
            Selector("Theme", THEME_NAMES, THEME_NAMES.index(app.theme.name), app.set_theme),
            Selector("Grid", ON_OFF, int(bool(s.get("grid", True))),
                     lambda v: app.store.set_setting("grid", v == "On")),
            Selector("Volume", list(VOLUME_LABELS), vol_idx, lambda label: app.set_volume(VOLUME_LABELS[label])),
            Selector("Reduced motion", ON_OFF, int(bool(s.get("reduced_motion", False))),
                     lambda v: app.store.set_setting("reduced_motion", v == "On")),
            Selector("Fullscreen", ON_OFF, int(app.fullscreen), lambda v: app.set_fullscreen(v == "On")),
            Button("Change player", self.change_player),
        ]
        self.fullscreen_sel = self.items[4]
        self.menu = MenuList(app, self.items, SCREEN_WIDTH // 2, 0, 100)
        self.sections = []
        y = CARD.y + 8
        for item, (section, _) in zip(self.items, DETAILS):
            if section:
                y += SECTION_GAP if self.sections else 30
                self.sections.append((section, y - 16))
            item.rect = pygame.Rect(CARD.x + 12, y, CARD.w - 24, ROW_H)
            y += ROW_H + ROW_GAP

    def back(self):
        from src.scenes.menu import MenuScene
        self.app.switch(MenuScene(self.app))

    def change_player(self):
        from src.scenes.login import LoginScene
        self.app.switch(LoginScene(self.app, return_to_menu=True))

    def handle_event(self, e):
        if self.is_back(e) or self.back_clicked(e):
            self.app.audio.play("back")
            self.back()
            return
        self.menu.handle_event(e)

    def update(self, dt):
        super().update(dt)
        self.app.backdrop.update(dt)
        self.menu.update(dt)
        self.fullscreen_sel.index = int(self.app.fullscreen)   # stay in sync with F11

    # ---------------------------------------------------------------- draw
    def draw(self, surf):
        th = self.theme
        self.app.backdrop.draw(surf, dim=215)
        self.draw_header(surf, "Settings")
        self.draw_card(surf, CARD)
        for label, y in self.sections:
            text_spaced(surf, label, self.font(11, bold=True), th.text_dim, (CARD.x + 30, y), spacing=2,
                        anchor="midleft")
        for it in self.items:
            self._draw_row(surf, it)
        self._draw_side(surf)
        self.draw_footer(surf, [("\u2191\u2193", "Navigate"), ("\u2190\u2192", "Change"), ("Enter", "Select"),
                                ("Esc", "Back")])

    def _draw_row(self, surf, it):
        th = self.theme
        r, h = it.rect, it.hover
        if h > 0.02:
            pygame.draw.rect(surf, lerp_color(th.panel, th.button, h), r, border_radius=10)
            pygame.draw.rect(surf, lerp_color(th.panel, th.accent, h), (r.x, r.y + 10, 3, r.h - 20), border_radius=2)
        text(surf, it.label, self.font(15, bold=True), lerp_color(th.text_dim, th.text, max(h, 0.55)),
             (r.x + 18, r.centery), anchor="midleft")
        chev = lerp_color(th.text_dim, th.accent, h)
        if isinstance(it, Selector):
            vx = r.right - VALUE_OFFSET
            text(surf, it.value, self.font(15, bold=True), th.text, (vx + int(it.nudge * 6), r.centery))
            draw_chevron(surf, (vx - CHEVRON_GAP, r.centery), 5, "left", chev, 2)
            draw_chevron(surf, (vx + CHEVRON_GAP, r.centery), 5, "right", chev, 2)
        else:
            draw_chevron(surf, (r.right - 20, r.centery), 5, "right", chev, 2)

    def _draw_side(self, surf):
        th = self.theme
        focused = self.items[self.menu.focus]
        desc = pygame.Rect(SIDE_X, CARD.y, SIDE_W, 200)
        self.draw_card(surf, desc, "SELECTED")
        text(surf, focused.label, self.font(18, bold=True), th.text, (desc.x + 20, desc.y + 58), anchor="midleft")
        y = desc.y + 88
        for line in wrap(DETAILS[self.menu.focus][1], self.font(13), desc.w - 40)[:5]:
            text(surf, line, self.font(13), th.text_dim, (desc.x + 20, y), anchor="midleft")
            y += 19

        about = pygame.Rect(SIDE_X, desc.bottom + 16, SIDE_W, CARD.bottom - desc.bottom - 16)
        self.draw_card(surf, about, "ABOUT")
        x, right = about.x + 20, about.right - 20
        pad = "Connected" if self.app.gamepads.connected else "Not connected"
        rows = [("Version", VERSION), ("Gamepad", pad),
                ("Leaderboard", {"online": "Online", "connecting": "Connecting", "offline": "Offline"}
                 [self.app.leaderboard.status])]
        y = about.y + 56
        for label, value in rows:
            text(surf, label, self.font(13), th.text_dim, (x, y), anchor="midleft")
            text(surf, value, self.font(13, bold=True), th.text, (right, y), anchor="midright")
            y += 26
        y += 8
        text(surf, "Data folder", self.font(13), th.text_dim, (x, y), anchor="midleft")
        y += 22
        for line in _wrap_path(str(data_dir()), self.font(11), about.w - 40)[:4]:
            text(surf, line, self.font(11), th.text_dim, (x, y), anchor="midleft", alpha=200)
            y += 16


def _wrap_path(path, font, width):
    """Break a file path at separators so it fits a narrow column."""
    sep = "\\" if "\\" in path and "/" not in path else "/"
    lines, line = [], ""
    for i, part in enumerate(path.split(sep)):
        piece = line + sep + part if i else part
        if font.size(piece)[0] > width and line:
            lines.append(line + sep)
            line = part
        else:
            line = piece
    lines.append(line)
    return lines
