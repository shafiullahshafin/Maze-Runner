"""Application shell: window, main loop, scene switching and shared services."""

import logging

import pygame

from src.audio import Audio
from src.gamepad import Gamepads
from src.constants import CAPTION, FPS, SCREEN_HEIGHT, SCREEN_WIDTH
from src.leaderboard import Leaderboard
from src.storage import Store
from src.themes import get_theme
from src.toasts import Toasts
from src.ui import Fonts, make_icon

FADE_TIME = 0.22


class App:
    def __init__(self):
        self.store = Store()
        pygame.display.set_caption(CAPTION)
        pygame.display.set_icon(make_icon())
        try:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.fullscreen = False
        if self.store.settings.get("fullscreen"):
            self.toggle_fullscreen(save=False)

        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.theme = get_theme(self.store.settings.get("theme"))
        self.audio = Audio(volume=self.store.settings.get("volume", 80))
        self.leaderboard = Leaderboard(self.store)
        self.gamepads = Gamepads()
        self.toasts = Toasts(self)
        pygame.key.set_repeat(0)

        from src.scenes.backdrop import Backdrop
        from src.scenes.splash import SplashScene
        self.backdrop = Backdrop(self)
        self.scene = None
        self._fade_surface = None
        self._fade_t = 0.0
        self.running = True
        self.switch(SplashScene(self), fade=False)

    # ---------------------------------------------------------------- state
    @property
    def username(self):
        return self.store.username

    def set_theme(self, name):
        self.theme = get_theme(name)
        self.store.set_setting("theme", self.theme.name)

    def set_volume(self, volume):
        self.audio.set_volume(volume)
        self.store.set_setting("volume", self.audio.volume)
        self.audio.play("tick")

    @property
    def reduced_motion(self):
        return bool(self.store.settings.get("reduced_motion", False))

    def notify(self, title, subtitle="", kind="info"):
        self.toasts.push(title, subtitle, kind)

    def toggle_fullscreen(self, save=True):
        try:
            pygame.display.toggle_fullscreen()
            self.fullscreen = not self.fullscreen
        except pygame.error:
            logging.warning("Fullscreen toggle not supported", exc_info=True)
        if save:
            self.store.set_setting("fullscreen", self.fullscreen)

    def set_fullscreen(self, on):
        if bool(on) != self.fullscreen:
            self.toggle_fullscreen()

    def switch(self, scene, fade=True):
        if fade and self.scene is not None:
            self._fade_surface = self.screen.copy()
            self._fade_t = 0.0
        if self.scene is not None:
            self.scene.on_exit()
        self.scene = scene
        scene.on_enter()

    def quit(self):
        self.running = False

    def _events(self):
        """System events, with controller input translated to key presses."""
        for e in pygame.event.get():
            translated = self.gamepads.translate(e)
            if translated is None:
                yield e
            else:
                yield from translated

    # ------------------------------------------------------------------ loop
    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for e in self._events():
                if e.type == pygame.QUIT:
                    self.scene.on_quit()
                    self.running = False
                    break
                if e.type == pygame.KEYDOWN and (e.key == pygame.K_F11 or
                                                 (e.key == pygame.K_f and e.mod & (pygame.KMOD_META | pygame.KMOD_CTRL))):
                    self.toggle_fullscreen()
                    continue
                self.scene.handle_event(e)
            if not self.running:
                break

            self.scene.update(dt)
            self.scene.draw(self.screen)
            self.toasts.update(dt)
            self.toasts.draw(self.screen)

            if self._fade_surface is not None:
                self._fade_t += dt
                k = 1 - self._fade_t / FADE_TIME
                if k <= 0:
                    self._fade_surface = None
                else:
                    self._fade_surface.set_alpha(int(255 * k))
                    self.screen.blit(self._fade_surface, (0, 0))
            pygame.display.flip()
