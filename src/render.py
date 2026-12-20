"""Shared renderers for the snake, collectibles, portals and arena."""

import math

import pygame

from src.constants import CELL, FIELD_H, FIELD_W
from src.fx import blit_glow
from src.ui import checker, draw_star, ease_out_back, lerp_color, vertical_gradient

_layers = {}
_bg_cache = {}


def _layer(size, tag):
    key = (size, tag)
    if key not in _layers:
        _layers[key] = pygame.Surface(size, pygame.SRCALPHA)
    return _layers[key]


# ---------------------------------------------------------------------- snake
def snake_points(snake, alpha, cell=CELL):
    """Pixel centres of every segment, interpolated between steps."""
    prev = snake.prev_body or snake.body
    pts = []
    for i, (cx, cy) in enumerate(snake.body):
        px, py = prev[i] if i < len(prev) else prev[-1]
        if abs(cx - px) > 1 or abs(cy - py) > 1:  # wrap-around or portal jump
            px, py = cx, cy
        x = px + (cx - px) * alpha
        y = py + (cy - py) * alpha
        pts.append(((x + 0.5) * cell, (y + 0.5) * cell))
    return pts


TUBE_STEPS = 14
SS = 2  # supersampling factor: shapes are drawn at 2x and scaled down for clean edges


def _ss_layer(w, h, tag):
    """Reusable transparent 2x canvas, at least w x h (in 1x pixels)."""
    w, h = max(1, int(w)), max(1, int(h))
    bw, bh = ((w + 63) // 64) * 64, ((h + 63) // 64) * 64  # bucket sizes so canvases are reused
    layer = _layer((bw * SS, bh * SS), tag)
    layer.fill((0, 0, 0, 0), (0, 0, w * SS, h * SS))
    return layer


def _resolve(layer, w, h):
    return pygame.transform.smoothscale(layer.subsurface((0, 0, w * SS, h * SS)), (w, h))


# ---------------------------------------------------------------------- snake
def _tube(target, pts, radii, colors, cell):
    """One continuous body, drawn tail first so the head sits on top."""
    lim = cell * SS * 1.3
    n = len(pts)
    for i in range(n - 1, -1, -1):
        x, y = pts[i]
        if i > 0:
            nx, ny = pts[i - 1]
            if abs(nx - x) <= lim and abs(ny - y) <= lim:
                # Sub-steps blend colour and width smoothly from one segment to the next.
                for k in range(TUBE_STEPS):
                    f = k / TUBE_STEPS
                    pygame.draw.circle(target, lerp_color(colors[i], colors[i - 1], f),
                                       (x + (nx - x) * f, y + (ny - y) * f), radii[i] + (radii[i - 1] - radii[i]) * f)
                continue
        pygame.draw.circle(target, colors[i], (x, y), radii[i])


def _head(target, pos, r, direction, color, t, dead, theme):
    x, y = pos
    dx, dy = direction if direction != (0, 0) else (1, 0)
    px, py = -dy, dx
    # Capsule-shaped head, slightly longer than wide.
    pygame.draw.circle(target, color, (x - dx * r * 0.15, y - dy * r * 0.15), r)
    pygame.draw.circle(target, color, (x + dx * r * 0.2, y + dy * r * 0.2), r * 0.9)
    if not dead and (t % 3.0) < 0.18:  # brief tongue flick
        w = SS * 2
        base = (x + dx * r * 1.0, y + dy * r * 1.0)
        tip = (x + dx * r * 1.6, y + dy * r * 1.6)
        pygame.draw.line(target, theme.danger, base, tip, w)
        for side in (-1, 1):
            pygame.draw.line(target, theme.danger, tip,
                             (tip[0] + (dx + px * side) * r * 0.3, tip[1] + (dy + py * side) * r * 0.3), w)
    ink = lerp_color(color, (0, 0, 0), 0.8)
    for side in (-1, 1):
        ex = x + dx * r * 0.32 + px * r * 0.45 * side
        ey = y + dy * r * 0.32 + py * r * 0.45 * side
        if dead:
            k = r * 0.2
            pygame.draw.line(target, ink, (ex - k, ey - k), (ex + k, ey + k), SS * 2)
            pygame.draw.line(target, ink, (ex - k, ey + k), (ex + k, ey - k), SS * 2)
        else:
            pygame.draw.circle(target, (248, 250, 252), (ex, ey), r * 0.26)
            pygame.draw.circle(target, ink, (ex + dx * r * 0.08, ey + dy * r * 0.08), r * 0.15)


def draw_snake(surf, points, direction, theme, t, ghost=False, dead=False, cell=CELL, shadow=True):
    n = len(points)
    if not n:
        return
    head_r = cell * 0.42
    body_r = cell * 0.36
    tail_r = cell * 0.18
    radii, colors = [], []
    for i in range(n):
        k = i / (n - 1) if n > 1 else 0.0
        taper = max(0.0, (k - 0.55) / 0.45)  # full width for most of the body, tapering at the tail
        radii.append((body_r - (body_r - tail_r) * taper ** 1.2) * SS)
        colors.append(lerp_color(theme.snake_head, theme.snake_tail, k))

    # Work in a canvas covering only the snake's bounding box.
    pad = head_r * 1.8 + 4
    left = int(min(x for x, _ in points) - pad)
    top = int(min(y for _, y in points) - pad)
    w = int(max(x for x, _ in points) + pad) - left
    h = int(max(y for _, y in points) + pad) - top
    pts = [((x - left) * SS, (y - top) * SS) for x, y in points]

    if shadow and not ghost:
        layer = _ss_layer(w, h, "snake_shadow")
        _tube(layer, pts, radii, [(0, 0, 0)] * n, cell)
        pygame.draw.circle(layer, (0, 0, 0), pts[0], head_r * SS)
        img = _resolve(layer, w, h)
        img.set_alpha(55)
        surf.blit(img, (left, top + 3))

    layer = _ss_layer(w, h, "snake")
    _tube(layer, pts, radii, colors, cell)
    # Scale bands: a darker spot on every other segment gives the body rhythm without clutter.
    for i in range(2, n - 1, 2):
        pygame.draw.circle(layer, lerp_color(colors[i], (0, 0, 0), 0.15), pts[i], radii[i] * 0.4)
    _head(layer, pts[0], head_r * SS, direction, colors[0], t, dead, theme)
    img = _resolve(layer, w, h)
    if ghost:
        img.set_alpha(115 + int(40 * math.sin(t * 10)))
    surf.blit(img, (left, top))


# ---------------------------------------------------------------- collectibles
WHITE = (255, 255, 255)


def _apple(surf, c, size, color, leaf):
    cx, cy = c
    r = size * 0.4
    # Two overlapping lobes give the fruit its silhouette.
    pygame.draw.circle(surf, color, (cx - r * 0.3, cy + r * 0.1), r * 0.84)
    pygame.draw.circle(surf, color, (cx + r * 0.3, cy + r * 0.1), r * 0.84)
    pygame.draw.circle(surf, color, (cx, cy + r * 0.22), r * 0.8)
    pygame.draw.circle(surf, lerp_color(color, WHITE, 0.45), (cx - r * 0.42, cy - r * 0.1), r * 0.2)
    pygame.draw.line(surf, lerp_color(color, (0, 0, 0), 0.55), (cx, cy - r * 0.5), (cx + r * 0.12, cy - r * 0.98),
                     max(2, int(r * 0.2)))
    pygame.draw.polygon(surf, leaf, [(cx + r * 0.12, cy - r * 0.78), (cx + r * 0.52, cy - r * 1.12),
                                     (cx + r * 0.95, cy - r * 0.98), (cx + r * 0.52, cy - r * 0.7)])


def _badge(surf, c, size, color):
    """Shared base for power-ups: a solid disc with a lighter rim."""
    r = size * 0.45
    pygame.draw.circle(surf, lerp_color(color, WHITE, 0.4), c, r)
    pygame.draw.circle(surf, color, c, r - max(2, size * 0.07))
    return r


def _ghost_glyph(surf, c, r, t):
    cx, cy = c
    g = r * 0.58
    top = cy - g * 0.2
    pts = [(cx + math.cos(math.pi + math.pi * i / 12) * g, top + math.sin(math.pi + math.pi * i / 12) * g)
           for i in range(13)]
    bottom = cy + g * 0.85
    wobble = math.sin(t * 6) * g * 0.08
    for i in range(5):
        pts.append((cx + g - (2 * g) * i / 4, bottom + (-g * 0.24 if i % 2 else wobble)))
    pygame.draw.polygon(surf, WHITE, pts)
    for side in (-1, 1):
        pygame.draw.ellipse(surf, (30, 41, 59), (cx + side * g * 0.36 - g * 0.13, top - g * 0.15, g * 0.26, g * 0.38))


def _clock_glyph(surf, c, r, t):
    cx, cy = c
    g = r * 0.6
    w = max(2, int(r * 0.16))
    pygame.draw.circle(surf, WHITE, c, g, w)
    pygame.draw.line(surf, WHITE, c, (cx, cy - g * 0.6), w)
    a = t * 1.5
    pygame.draw.line(surf, WHITE, c, (cx + math.cos(a) * g * 0.55, cy + math.sin(a) * g * 0.55), w)
    pygame.draw.circle(surf, WHITE, c, w * 0.8)


def _snip_glyph(surf, c, r, badge_color):
    """Scissors."""
    cx, cy = c
    g = r * 0.6
    w = max(2, int(r * 0.15))
    for side in (-1, 1):
        hx, hy = cx + side * g * 0.42, cy + g * 0.5
        pygame.draw.line(surf, WHITE, (hx, hy), (cx - side * g * 0.45, cy - g * 0.78), w)
        pygame.draw.circle(surf, WHITE, (hx, hy), g * 0.32)
        pygame.draw.circle(surf, badge_color, (hx, hy), g * 0.32 - w)


def _gate(surf, c, size, theme, t):
    cx, cy = c
    for rad, speed, width in ((size * 0.72, 1.2, 0.09), (size * 0.48, -1.8, 0.06)):
        a = t * speed
        pts = [(cx + math.cos(a + i * math.pi / 2) * rad, cy + math.sin(a + i * math.pi / 2) * rad)
               for i in range(4)]
        pygame.draw.polygon(surf, theme.gold, pts, max(2, int(size * width)))
    pulse = 0.85 + 0.15 * math.sin(t * 5)
    star = theme.gold if theme.light else WHITE
    draw_star(surf, c, size * 0.34 * pulse, star, 4, t * 0.6, 0.4)


ITEM_COLORS = {
    "apple": lambda th: th.food,
    "golden": lambda th: th.gold,
    "ghost": lambda th: (13, 148, 136),
    "slow": lambda th: (37, 99, 235),
    "shrink": lambda th: (124, 58, 237),
    "gate": lambda th: th.gold,
}


def item_color(kind, theme):
    return ITEM_COLORS[kind](theme)


def _draw_item_shape(surf, kind, c, size, theme, t, color):
    if kind == "apple":
        _apple(surf, c, size * (1 + 0.04 * math.sin(t * 4)), theme.food, theme.snake_head)
    elif kind == "golden":
        _apple(surf, c, size * 1.12, theme.gold, lerp_color(theme.gold, WHITE, 0.5))
        sparkle = theme.gold if theme.light else WHITE
        draw_star(surf, (c[0] - size * 0.4, c[1] - size * 0.36), size * 0.2 * (0.6 + 0.4 * math.sin(t * 6)),
                  sparkle, 4, t)
    elif kind == "gate":
        _gate(surf, c, size, theme, t)
    else:
        r = _badge(surf, c, size, color)
        if kind == "ghost":
            _ghost_glyph(surf, c, r, t)
        elif kind == "slow":
            _clock_glyph(surf, c, r, t)
        elif kind == "shrink":
            _snip_glyph(surf, c, r, color)


def draw_item(surf, kind, center, theme, t, age=10.0, ttl=None, size=CELL):
    if ttl is not None and ttl < 2.0 and int(t * 8) % 2 == 0:
        return
    size = size * ease_out_back(age / 0.35)
    if size <= 1:
        return
    cx, cy = center
    cy += math.sin(t * 3 + cx * 0.05) * size * 0.04
    color = item_color(kind, theme)
    if kind in ("gate", "golden") and not theme.light:
        blit_glow(surf, (cx, cy), size * 1.1, color, 0.16)

    box = int(size * 1.8) + 4
    layer = _ss_layer(box, box, "item")
    mid = box * SS / 2
    _draw_item_shape(layer, kind, (mid, mid), size * SS, theme, t, color)
    surf.blit(_resolve(layer, box, box), (int(cx - box / 2), int(cy - box / 2)))


def draw_portal(surf, center, theme, t, size=CELL):
    cx, cy = center
    color = theme.portal
    if not theme.light:
        blit_glow(surf, center, size * 1.0, color, 0.18)
    pygame.draw.circle(surf, lerp_color(color, (0, 0, 0), 0.75), center, size * 0.5)
    for k in range(3):
        ph = (t * 1.2 + k / 3) % 1.0
        r = size * 0.55 * (1 - ph)
        if r > 1:
            pygame.draw.circle(surf, lerp_color(color, (255, 255, 255), ph * 0.6), center, r, 2)
    for i in range(3):
        a = t * 3 + i * math.tau / 3
        pygame.draw.circle(surf, (255, 255, 255),
                           (cx + math.cos(a) * size * 0.32, cy + math.sin(a) * size * 0.32), 1.6)


# ---------------------------------------------------------------------- arena
def arena_background(level, theme, grid=True):
    key = (id(level), theme.name, grid)
    if key in _bg_cache:
        return _bg_cache[key]
    if len(_bg_cache) > 8:
        _bg_cache.clear()
    surf = vertical_gradient((FIELD_W, FIELD_H), theme.bg_top, theme.bg_bottom).copy()
    if grid:
        surf.blit(checker((FIELD_W, FIELD_H), CELL, theme.grid_alpha, theme.grid), (0, 0))

    walls = level.walls
    edge = theme.wall_edge
    for (c, r) in walls:
        x, y = c * CELL, r * CELL
        rect = pygame.Rect(x, y, CELL, CELL)
        pygame.draw.rect(surf, theme.wall, rect)
    # subtle inner shading + glowing outline only on exposed edges
    for (c, r) in walls:
        x, y = c * CELL, r * CELL
        if (c, r - 1) not in walls:
            pygame.draw.line(surf, edge, (x, y), (x + CELL - 1, y), 2)
        if (c, r + 1) not in walls:
            pygame.draw.line(surf, lerp_color(edge, theme.wall, 0.5), (x, y + CELL - 2), (x + CELL - 1, y + CELL - 2), 2)
        if (c - 1, r) not in walls:
            pygame.draw.line(surf, lerp_color(edge, theme.wall, 0.25), (x, y), (x, y + CELL - 1), 2)
        if (c + 1, r) not in walls:
            pygame.draw.line(surf, lerp_color(edge, theme.wall, 0.25), (x + CELL - 2, y), (x + CELL - 2, y + CELL - 1), 2)
    _bg_cache[key] = surf
    return surf
