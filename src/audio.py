"""Procedurally synthesised sound effects (no audio files to ship)."""

import logging
import math
import random
from array import array

import pygame

# name: (wave, volume, noise, [(start_hz, end_hz, seconds), ...])
SOUND_BANK = {
    "tick":     ("sine",   0.12, 0.0, [(880, 880, 0.03)]),
    "select":   ("square", 0.10, 0.0, [(523, 523, 0.05), (784, 784, 0.07)]),
    "back":     ("square", 0.09, 0.0, [(620, 380, 0.09)]),
    "start":    ("tri",    0.22, 0.0, [(660, 990, 0.10)]),
    "power":    ("tri",    0.24, 0.0, [(660, 660, 0.06), (880, 880, 0.06), (1320, 1320, 0.12)]),
    "die":      ("square", 0.22, 0.3, [(420, 60, 0.50)]),
    "gate":     ("sine",   0.26, 0.0, [(784, 784, 0.08), (1046, 1046, 0.08), (1568, 1568, 0.2)]),
    "level":    ("square", 0.14, 0.0, [(523, 523, 0.1), (659, 659, 0.1), (784, 784, 0.1), (1046, 1046, 0.3)]),
    "portal":   ("sine",   0.22, 0.0, [(300, 1400, 0.22)]),
    "gameover": ("tri",    0.28, 0.0, [(392, 392, 0.16), (330, 330, 0.16), (262, 262, 0.16), (196, 196, 0.4)]),
    "expire":   ("sine",   0.12, 0.0, [(500, 300, 0.12)]),
    "error":    ("square", 0.10, 0.0, [(200, 160, 0.12)]),
    "record":   ("tri",    0.24, 0.0, [(784, 784, 0.08), (988, 988, 0.08), (1175, 1175, 0.08), (1568, 1568, 0.3)]),
}
for _c in range(1, 6):
    _k = 1 + 0.12 * (_c - 1)
    SOUND_BANK[f"eat{_c}"] = ("tri", 0.28, 0.0, [(520 * _k, 920 * _k, 0.09)])


class Audio:
    def __init__(self, volume=80):
        self.volume = volume
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 512)
            rate, fmt, channels = pygame.mixer.get_init()
            if fmt != -16:
                pygame.mixer.quit()
                pygame.mixer.init(44100, -16, 2, 512)
                rate, fmt, channels = pygame.mixer.get_init()
            self.rate, self.channels = rate, channels
            for name, spec in SOUND_BANK.items():
                self.sounds[name] = self._synth(*spec)
            self.set_volume(volume)
        except Exception:
            logging.warning("Audio unavailable; continuing without sound", exc_info=True)
            self.sounds = {}

    def _synth(self, wave, volume, noise, segments):
        rate, ch = self.rate, self.channels
        data = array("h")
        phase = 0.0
        attack = rate * 0.004
        for f0, f1, dur in segments:
            n = max(1, int(rate * dur))
            for i in range(n):
                p = i / n
                phase += math.tau * (f0 + (f1 - f0) * p) / rate
                sv = math.sin(phase)
                if wave == "square":
                    s = 0.55 if sv >= 0 else -0.55
                elif wave == "tri":
                    s = 2 / math.pi * math.asin(sv)
                else:
                    s = sv
                if noise:
                    s = s * (1 - noise) + random.uniform(-1, 1) * noise
                env = min(1.0, i / attack) * (1 - p) ** 1.5
                v = int(max(-1.0, min(1.0, s * env * volume)) * 32767)
                for _ in range(ch):
                    data.append(v)
        return pygame.mixer.Sound(buffer=data.tobytes())

    @property
    def enabled(self):
        return self.volume > 0

    def set_volume(self, volume):
        """volume: 0-100, mapped on a perceptual curve so each step sounds even."""
        self.volume = max(0, min(100, int(volume)))
        gain = (self.volume / 100) ** 1.5
        for snd in self.sounds.values():
            snd.set_volume(gain)

    def play(self, name):
        if self.enabled:
            snd = self.sounds.get(name)
            if snd:
                snd.play()

    def play_eat(self, combo):
        self.play(f"eat{max(1, min(5, combo))}")
