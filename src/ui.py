"""Drawing helpers: fonts, gradients, panels, text and small vector shapes."""

import math

import pygame

FONT_STACK = "avenirnext,segoeui,helveticaneue,helvetica,ubuntu,dejavusans,arial"

_cache = {}


# ----------------------------------------------------------------- math utils
def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def ease_out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_out_back(t):
    t = clamp(t)
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def fmt_int(n):
    return f"{int(n):,}"


def fmt_time(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m {s:02d}s"


# ---------------------------------------------------------------------- fonts
class Fonts:
    def __init__(self):
        self._fonts = {}

    def get(self, size, bold=False):
        key = (size, bold)
        if key not in self._fonts:
            try:
                font = pygame.font.SysFont(FONT_STACK, size, bold=bold)
            except Exception:
                font = pygame.font.Font(None, int(size * 1.3))
                font.set_bold(bold)
            self._fonts[key] = font
        return self._fonts[key]


# ------------------------------------------------------------------ surfaces
def _finish(surf, alpha=False):
    if pygame.display.get_surface() is None:
        return surf
    return surf.convert_alpha() if alpha else surf.convert()


def vertical_gradient(size, top, bottom):
    key = ("vg", size, top, bottom)
    if key not in _cache:
        w, h = size
        col = pygame.Surface((1, h))
        for y in range(h):
            col.set_at((0, y), lerp_color(top, bottom, y / max(1, h - 1)))
        _cache[key] = _finish(pygame.transform.scale(col, (w, h)))
    return _cache[key]


def panel_surface(size, fill, border, alpha=215, radius=16, border_width=1):
    key = ("panel", size, fill, border, alpha, radius, border_width)
    if key not in _cache:
        s = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.rect(s, (*fill, alpha), s.get_rect(), border_radius=radius)
        if border_width:
            pygame.draw.rect(s, (*border, 255), s.get_rect(), border_width, border_radius=radius)
        _cache[key] = s
    return _cache[key]


def draw_panel(surf, rect, theme, alpha=215, radius=16, border=None, fill=None, border_width=1):
    rect = pygame.Rect(rect)
    surf.blit(panel_surface(rect.size, fill or theme.panel, border or theme.panel_border,
                            alpha, radius, border_width), rect.topleft)


def overlay(size, color=(0, 0, 0), alpha=150):
    key = ("ov", size, color, alpha)
    if key not in _cache:
        s = pygame.Surface(size, pygame.SRCALPHA)
        s.fill((*color, alpha))
        _cache[key] = s
    return _cache[key]


def vignette(size, strength=170):
    key = ("vig", size, strength)
    if key not in _cache:
        sw, sh = 64, 48
        small = pygame.Surface((sw, sh), pygame.SRCALPHA)
        for y in range(sh):
            for x in range(sw):
                dx = (x - sw / 2 + 0.5) / (sw / 2)
                dy = (y - sh / 2 + 0.5) / (sh / 2)
                d = clamp((math.sqrt(dx * dx + dy * dy) - 0.55) / 0.85)
                small.set_at((x, y), (0, 0, 0, int(strength * d * d)))
        _cache[key] = pygame.transform.smoothscale(small, size)
    return _cache[key]


def checker(size, cell, alpha=8, color=(255, 255, 255)):
    key = ("chk", size, cell, alpha, color)
    if key not in _cache:
        s = pygame.Surface(size, pygame.SRCALPHA)
        w, h = size
        for r in range(h // cell + 1):
            for c in range(w // cell + 1):
                if (c + r) % 2:
                    s.fill((*color, alpha), (c * cell, r * cell, cell, cell))
        _cache[key] = s
    return _cache[key]


# ---------------------------------------------------------------------- text
def text(surf, s, font, color, pos, anchor="center", alpha=None, shadow=None):
    img = font.render(str(s), True, color)
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    if shadow:
        sh = font.render(str(s), True, shadow)
        if alpha is not None:
            sh.set_alpha(alpha)
        surf.blit(sh, rect.move(0, 2))
    if alpha is not None:
        img.set_alpha(alpha)
    surf.blit(img, rect)
    return rect


def render_spaced(s, font, color, spacing=3):
    """Render letter-spaced text. Word gaps grow with the tracking so words stay distinct."""
    glyphs = [font.render(ch, True, color) for ch in s]
    if not glyphs:
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    advances = [g.get_width() + (spacing * 2 if ch == " " else 0) for ch, g in zip(s, glyphs)]
    w = sum(advances) + spacing * (len(glyphs) - 1)
    h = max(g.get_height() for g in glyphs)
    out = pygame.Surface((max(1, w), h), pygame.SRCALPHA)
    x = 0
    for g, adv in zip(glyphs, advances):
        out.blit(g, (x, 0))
        x += adv + spacing
    return out


def text_spaced(surf, s, font, color, pos, spacing=3, anchor="center", alpha=None):
    img = render_spaced(s, font, color, spacing)
    if alpha is not None:
        img.set_alpha(alpha)
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    surf.blit(img, rect)
    return rect


def wrap(s, font, width):
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if font.size(trial)[0] <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def wordmark(parts, font, spacing=2):
    """Flat multi-colour title, e.g. [("MAZE", text), ("RUNNER", accent)]."""
    key = ("wm", tuple(parts), id(font), spacing)
    if key in _cache:
        return _cache[key]
    imgs = [render_spaced(word, font, color, spacing) for word, color in parts]
    gap = font.size(" ")[0]
    w = sum(i.get_width() for i in imgs) + gap * (len(imgs) - 1)
    h = max(i.get_height() for i in imgs)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    x = 0
    for img in imgs:
        out.blit(img, (x, 0))
        x += img.get_width() + gap
    _cache[key] = out
    return out


# -------------------------------------------------------------------- shapes
def draw_chevron(surf, center, size, direction, color, width=3):
    cx, cy = center
    s = size
    if direction == "left":
        pts = [(cx + s * 0.4, cy - s), (cx - s * 0.5, cy), (cx + s * 0.4, cy + s)]
    elif direction == "right":
        pts = [(cx - s * 0.4, cy - s), (cx + s * 0.5, cy), (cx - s * 0.4, cy + s)]
    elif direction == "up":
        pts = [(cx - s, cy + s * 0.4), (cx, cy - s * 0.5), (cx + s, cy + s * 0.4)]
    else:
        pts = [(cx - s, cy - s * 0.4), (cx, cy + s * 0.5), (cx + s, cy - s * 0.4)]
    pygame.draw.lines(surf, color, False, pts, width)


def draw_triangle(surf, center, size, direction, color):
    cx, cy = center
    s = size
    pts = {
        "up": [(cx, cy - s), (cx - s, cy + s * 0.7), (cx + s, cy + s * 0.7)],
        "down": [(cx, cy + s), (cx - s, cy - s * 0.7), (cx + s, cy - s * 0.7)],
        "left": [(cx - s, cy), (cx + s * 0.7, cy - s), (cx + s * 0.7, cy + s)],
        "right": [(cx + s, cy), (cx - s * 0.7, cy - s), (cx - s * 0.7, cy + s)],
    }[direction]
    pygame.draw.polygon(surf, color, pts)


def draw_heart(surf, center, size, color):
    cx, cy = center
    r = size * 0.3
    pygame.draw.circle(surf, color, (cx - r * 0.95, cy - r * 0.3), r)
    pygame.draw.circle(surf, color, (cx + r * 0.95, cy - r * 0.3), r)
    pygame.draw.polygon(surf, color, [(cx - r * 1.9, cy - r * 0.05), (cx + r * 1.9, cy - r * 0.05),
                                      (cx, cy + r * 1.9)])


def draw_star(surf, center, radius, color, points=4, rotation=0.0, inner=0.35):
    cx, cy = center
    pts = []
    for i in range(points * 2):
        ang = rotation + math.pi * i / points
        r = radius if i % 2 == 0 else radius * inner
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    pygame.draw.polygon(surf, color, pts)


def draw_keycap(surf, rect, theme, font, label=None, arrow=None):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, lerp_color(theme.button, (0, 0, 0), 0.35), rect.move(0, 3), border_radius=7)
    pygame.draw.rect(surf, theme.button, rect, border_radius=7)
    pygame.draw.rect(surf, theme.panel_border, rect, 1, border_radius=7)
    if arrow:
        draw_triangle(surf, rect.center, 6, arrow, theme.text)
    elif label:
        text(surf, label, font, theme.text, rect.center)


def make_icon():
    """Window icon: a coiled snake on a rounded tile."""
    size = 64
    icon = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(icon, (22, 25, 32), icon.get_rect(), border_radius=14)
    pts = [(14, 46), (14, 18), (50, 18), (50, 46), (28, 46), (28, 32)]
    for i in range(len(pts) - 1):
        c = lerp_color((36, 128, 88), (102, 212, 140), i / (len(pts) - 2))
        pygame.draw.line(icon, c, pts[i], pts[i + 1], 9)
        pygame.draw.circle(icon, c, pts[i + 1], 4)
    pygame.draw.circle(icon, (36, 128, 88), pts[0], 4)
    pygame.draw.circle(icon, (102, 212, 140), (28, 32), 7)
    pygame.draw.circle(icon, (232, 84, 84), (40, 32), 5)
    return icon
