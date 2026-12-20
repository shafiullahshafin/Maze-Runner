"""Juice: particles, floating score text, screen shake and additive glows."""

import math
import random

import pygame

MAX_PARTICLES = 700
_glow_cache = {}


def glow(radius, color, strength=0.55):
    """Radial glow surface meant to be blitted with BLEND_ADD."""
    radius = max(2, int(radius))
    key = (radius, color, strength)
    surf = _glow_cache.get(key)
    if surf is None:
        surf = pygame.Surface((radius * 2, radius * 2))
        for i in range(radius, 0, -1):
            k = (1 - i / radius) ** 2 * strength
            pygame.draw.circle(surf, (int(color[0] * k), int(color[1] * k), int(color[2] * k)),
                               (radius, radius), i)
        _glow_cache[key] = surf
    return surf


def blit_glow(target, center, radius, color, strength=0.55):
    g = glow(radius, color, strength)
    r = g.get_width() // 2
    target.blit(g, (int(center[0]) - r, int(center[1]) - r), special_flags=pygame.BLEND_ADD)


class Particles:
    def __init__(self, scale=1.0):
        self.items = []  # [x, y, vx, vy, life, max_life, size, color, gravity]
        self.scale = scale  # < 1 emits fewer particles (reduced motion)

    def emit(self, x, y, color, count=12, speed=(40, 170), life=(0.35, 0.8), size=(2.0, 4.0),
             gravity=0.0, spread=math.tau, angle=0.0):
        count = max(1, int(count * self.scale))
        room = MAX_PARTICLES - len(self.items)
        for _ in range(min(count, room)):
            a = angle + random.uniform(-spread / 2, spread / 2)
            v = random.uniform(*speed)
            lf = random.uniform(*life)
            self.items.append([x, y, math.cos(a) * v, math.sin(a) * v, lf, lf,
                               random.uniform(*size), color, gravity])

    def update(self, dt):
        drag = 0.9 ** (dt * 60)
        alive = []
        for p in self.items:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= drag
            p[3] = p[3] * drag + p[8] * dt
            alive.append(p)
        self.items = alive

    def draw(self, surf, offset=(0, 0)):
        ox, oy = offset
        for x, y, _, _, life, max_life, size, color, _ in self.items:
            r = size * (life / max_life)
            if r >= 0.6:
                pygame.draw.circle(surf, color, (x + ox, y + oy), r)

    def clear(self):
        self.items.clear()


class FloatingTexts:
    def __init__(self):
        self.items = []  # [surface, x, y, life, max_life, rise]

    def add(self, s, font, color, x, y, life=0.9, rise=34):
        img = font.render(s, True, color)
        shadow = font.render(s, True, (0, 0, 0))
        surf = pygame.Surface((img.get_width() + 2, img.get_height() + 2), pygame.SRCALPHA)
        shadow.set_alpha(140)
        surf.blit(shadow, (2, 2))
        surf.blit(img, (0, 0))
        self.items.append([surf, x, y, life, life, rise])

    def update(self, dt):
        for t in self.items:
            t[3] -= dt
        self.items = [t for t in self.items if t[3] > 0]

    def draw(self, surf):
        for img, x, y, life, max_life, rise in self.items:
            k = 1 - life / max_life
            alpha = 255 if k < 0.6 else int(255 * (1 - (k - 0.6) / 0.4))
            img.set_alpha(alpha)
            rect = img.get_rect(center=(x, y - rise * (1 - (1 - k) ** 2)))
            surf.blit(img, rect)


class Shake:
    def __init__(self):
        self.magnitude = 0.0
        self.enabled = True

    def add(self, amount):
        self.magnitude = max(self.magnitude, amount)

    def update(self, dt):
        self.magnitude = max(0.0, self.magnitude - dt * 45)

    @property
    def offset(self):
        if not self.enabled or self.magnitude <= 0:
            return 0, 0
        m = self.magnitude
        return int(random.uniform(-m, m)), int(random.uniform(-m, m))
