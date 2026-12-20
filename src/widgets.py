"""Keyboard- and mouse-driven menu widgets."""

import pygame

from src.ui import draw_chevron, lerp_color, text

RADIUS = 12
VALUE_OFFSET = 110  # distance of a selector's value text from its right edge
CHEVRON_GAP = 72    # distance of a selector's arrows from its value


class Button:
    def __init__(self, label, action, primary=False):
        self.label = label
        self.action = action
        self.primary = primary
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.hover = 0.0

    def activate(self, app):
        app.audio.play("select")
        self.action()


class Selector:
    def __init__(self, label, values, index=0, on_change=None):
        self.label = label
        self.values = list(values)
        self.index = index
        self.on_change = on_change
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.hover = 0.0
        self.nudge = 0.0

    @property
    def value(self):
        return self.values[self.index]

    def shift(self, app, delta):
        self.index = (self.index + delta) % len(self.values)
        self.nudge = delta
        app.audio.play("tick")
        if self.on_change:
            self.on_change(self.value)

    def select(self, app, index):
        """Jump straight to a value, e.g. when a tile or segment is clicked."""
        if index != self.index:
            self.nudge = 1 if index > self.index else -1
            self.index = index
            app.audio.play("tick")
            if self.on_change:
                self.on_change(self.value)

    def activate(self, app):
        self.shift(app, 1)


class MenuList:
    def __init__(self, app, items, center_x, top, width, row_h=44, gap=8, gaps_before=None, focus=0):
        self.app = app
        self.items = items
        self.center_x, self.top, self.width = center_x, top, width
        self.row_h, self.gap = row_h, gap
        self.gaps_before = gaps_before or {}
        self.focus = focus
        self.layout()

    def layout(self):
        y = self.top
        for i, item in enumerate(self.items):
            y += self.gaps_before.get(i, 0)
            item.rect = pygame.Rect(self.center_x - self.width // 2, y, self.width, self.row_h)
            y += self.row_h + self.gap
        self.bottom = y - self.gap

    @property
    def rect(self):
        return self.items[0].rect.unionall([i.rect for i in self.items])

    def _move(self, delta):
        self.focus = (self.focus + delta) % len(self.items)
        self.app.audio.play("tick")

    def handle_event(self, e):
        item = self.items[self.focus]
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self._move(-1)
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self._move(1)
            elif e.key in (pygame.K_LEFT, pygame.K_a) and isinstance(item, Selector):
                item.shift(self.app, -1)
            elif e.key in (pygame.K_RIGHT, pygame.K_d) and isinstance(item, Selector):
                item.shift(self.app, 1)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                item.activate(self.app)
            else:
                return False
            return True
        if e.type == pygame.MOUSEMOTION:
            for i, it in enumerate(self.items):
                if it.rect.collidepoint(e.pos) and i != self.focus:
                    self.focus = i
                    self.app.audio.play("tick")
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, it in enumerate(self.items):
                if it.rect.collidepoint(e.pos):
                    self.focus = i
                    if isinstance(it, Selector):
                        # The left arrow steps back; the value or right arrow steps forward.
                        left_arrow_x = it.rect.right - VALUE_OFFSET - CHEVRON_GAP
                        it.shift(self.app, -1 if e.pos[0] <= left_arrow_x + 16 else 1)
                    else:
                        it.activate(self.app)
                    return True
        return False

    def update(self, dt):
        k = min(1.0, dt * 14)
        for i, it in enumerate(self.items):
            target = 1.0 if i == self.focus else 0.0
            it.hover += (target - it.hover) * k
            if isinstance(it, Selector):
                it.nudge *= max(0.0, 1 - dt * 10)

    def draw(self, surf):
        """Primary buttons are solid accent; others are outlined. Focus shows as a ring."""
        theme, fonts = self.app.theme, self.app.fonts
        font = fonts.get(17, bold=True)
        small = fonts.get(14, bold=True)
        for it in self.items:
            h = it.hover
            rect = it.rect
            primary = isinstance(it, Button) and it.primary
            if primary:
                fill = lerp_color(theme.accent, lerp_color(theme.accent, (255, 255, 255), 0.12), h)
                fg = theme.text_dark
            else:
                fill = lerp_color(theme.button, lerp_color(theme.button, theme.text, 0.08), h)
                fg = theme.text
            pygame.draw.rect(surf, fill, rect, border_radius=RADIUS)
            if not primary:
                pygame.draw.rect(surf, theme.panel_border, rect, 1, border_radius=RADIUS)
            if h > 0.02:
                ring = rect.inflate(6, 6)
                pygame.draw.rect(surf, lerp_color(theme.panel, theme.accent, h * 0.7), ring, 2,
                                 border_radius=RADIUS + 3)

            if isinstance(it, Selector):
                text(surf, it.label, small, lerp_color(theme.text_dim, theme.text, h),
                     (rect.x + 18, rect.centery), anchor="midleft")
                vx = rect.right - VALUE_OFFSET
                text(surf, it.value, font, fg, (vx + int(it.nudge * 6), rect.centery))
                chev = lerp_color(theme.text_dim, theme.accent, h)
                draw_chevron(surf, (vx - CHEVRON_GAP, rect.centery), 5, "left", chev, 2)
                draw_chevron(surf, (vx + CHEVRON_GAP, rect.centery), 5, "right", chev, 2)
            else:
                text(surf, it.label, font, fg, rect.center)
