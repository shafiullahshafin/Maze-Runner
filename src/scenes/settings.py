import pygame

from src.constants import SCREEN_WIDTH, VERSION
from src.scenes.base import Scene
from src.storage import data_dir
from src.themes import THEME_NAMES
from src.ui import draw_panel, text, text_spaced
from src.widgets import Button, MenuList, Selector

ON_OFF = ["Off", "On"]
VOLUME_STEPS = [0, 20, 40, 60, 80, 100]


VOLUME_LABELS = {("Off" if v == 0 else f"{v}%"): v for v in VOLUME_STEPS}


class SettingsScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        s = app.store.settings
        volume = s.get("volume", 80)
        vol_idx = min(range(len(VOLUME_STEPS)), key=lambda i: abs(VOLUME_STEPS[i] - volume))
        items = [
            Selector("Theme", THEME_NAMES, THEME_NAMES.index(app.theme.name), app.set_theme),
            Selector("Volume", list(VOLUME_LABELS), vol_idx, lambda label: app.set_volume(VOLUME_LABELS[label])),
            Selector("Grid", ON_OFF, int(bool(s.get("grid", True))),
                     lambda v: app.store.set_setting("grid", v == "On")),
            Selector("Reduced Motion", ON_OFF, int(bool(s.get("reduced_motion", False))),
                     lambda v: app.store.set_setting("reduced_motion", v == "On")),
            Selector("Fullscreen", ON_OFF, int(app.fullscreen), lambda v: app.set_fullscreen(v == "On")),
            Button("Change Player", self.change_player),
            Button("Back", self.back),
        ]
        self.fullscreen_sel = items[4]
        self.menu = MenuList(app, items, SCREEN_WIDTH // 2, 104, 440, row_h=40, gap=8, gaps_before={5: 14})

    def back(self):
        from src.scenes.menu import MenuScene
        self.app.switch(MenuScene(self.app))

    def change_player(self):
        from src.scenes.login import LoginScene
        self.app.switch(LoginScene(self.app, return_to_menu=True))

    def handle_event(self, e):
        if self.is_back(e):
            self.app.audio.play("back")
            self.back()
            return
        self.menu.handle_event(e)

    def update(self, dt):
        super().update(dt)
        self.app.backdrop.update(dt)
        self.menu.update(dt)
        self.fullscreen_sel.index = int(self.app.fullscreen)   # stay in sync with F11

    def draw(self, surf):
        th = self.theme
        self.app.backdrop.draw(surf)
        self.draw_title(surf, "SETTINGS", 50)
        mr = self.menu.rect
        draw_panel(surf, mr.inflate(40, 36), th, alpha=225)
        self.menu.draw(surf)

        # hint for the focused option
        hints = [
            "Colour theme for the whole game. High Contrast is colour-blind friendly.",
            "Sound effects volume.",
            "Checkerboard pattern on the play field.",
            "Turns off screen shake and flashes, and reduces particles.",
            "Also available any time with F11.",
            "Switch to a different player name.",
            "Return to the main menu.",
        ]
        text(surf, hints[self.menu.focus], self.font(13), th.text_dim, (SCREEN_WIDTH // 2, mr.bottom + 34))

        # input + about panel
        panel = pygame.Rect(40, mr.bottom + 60, SCREEN_WIDTH - 80, 78)
        draw_panel(surf, panel, th, alpha=225)
        pad = "Gamepad connected" if self.app.gamepads.connected else "No gamepad detected"
        cols = [
            ("INPUT", f"Keyboard, mouse  \u00b7  {pad}"),
            ("VERSION", f"Maze Runner {VERSION}"),
        ]
        w = panel.w / len(cols)
        for i, (label, value) in enumerate(cols):
            cx = panel.x + w * (i + 0.5)
            text_spaced(surf, label, self.font(10, bold=True), th.text_dim, (cx, panel.y + 24), spacing=2)
            text(surf, value, self.font(14, bold=True), th.text, (cx, panel.y + 50))
            if i:
                x = panel.x + w * i
                pygame.draw.line(surf, th.panel_border, (x, panel.y + 16), (x, panel.bottom - 16))
        text(surf, f"Data folder: {data_dir()}", self.font(11), th.text_dim, (SCREEN_WIDTH // 2, panel.bottom + 16),
             alpha=170)

        self.draw_footer(surf, "Arrows to navigate   \u00b7   LEFT / RIGHT to change   \u00b7   ESC back")
