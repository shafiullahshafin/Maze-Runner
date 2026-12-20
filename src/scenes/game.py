import math

import pygame

from src.constants import (
    CELL, COMBO_WINDOW, FIELD_H, FIELD_W, GHOST_TIME, HUD_HEIGHT, LIVES,
    SCREEN_HEIGHT, SCREEN_WIDTH, SLOW_TIME, category_key,
)
from src.achievements import newly_earned
from src.fx import FloatingTexts, Particles, Shake
from src.render import arena_background, draw_item, draw_portal, draw_snake, item_color, snake_points
from src.scenes.base import Scene
from src.session import DOWN, LEFT, RIGHT, UP, Session
from src.ui import (
    draw_heart, draw_panel, ease_out_back, ease_out_cubic, fmt_int, lerp_color, overlay,
    text, text_spaced, vertical_gradient,
)
from src.widgets import Button, MenuList

KEY_DIRS = {
    pygame.K_UP: UP, pygame.K_w: UP,
    pygame.K_DOWN: DOWN, pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT, pygame.K_a: LEFT,
    pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
}
EFFECT_TIME = {"ghost": GHOST_TIME, "slow": SLOW_TIME}
POWER_LABEL = {"golden": "Golden apple", "ghost": "Ghost mode", "slow": "Slow-mo", "shrink": "Snip"}
COUNTDOWN = 3.0


def cell_center(cell):
    return (cell[0] + 0.5) * CELL, (cell[1] + 0.5) * CELL


class GameScene(Scene):
    def __init__(self, app, mode, difficulty):
        super().__init__(app)
        self.mode, self.difficulty = mode, difficulty
        self.category = category_key(mode, difficulty)
        self.session = Session(mode, difficulty)
        self.best = app.leaderboard.personal_best(app.username, self.category)
        self.field = pygame.Surface((FIELD_W, FIELD_H)).convert()
        self.reduced_motion = app.reduced_motion
        self.particles = Particles(scale=0.35 if self.reduced_motion else 1.0)
        self.texts = FloatingTexts()
        self.shake = Shake()
        self.shake.enabled = not self.reduced_motion
        self.countdown = 0.0
        self.career = dict(app.store.stats)          # totals before this run
        self.unlocked = set(app.store.unlocked())
        self.flash = 0.0
        self.display_score = 0.0
        self.banner = None          # (title, subtitle, age)
        self.paused = False
        self.saved = False
        self.result = None
        self.over_t = 0.0
        self.pause_menu = MenuList(app, [
            Button("Resume", self.resume, primary=True),
            Button("Restart", self.restart),
            Button("Main menu", self.to_menu),
        ], SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30, 260, row_h=44, gap=12)
        self.over_menu = None
        self._show_level_banner()

    # ------------------------------------------------------------ actions
    def resume(self):
        """Unpause with a short countdown so the player can get ready."""
        self.paused = False
        if self.session.state == "playing":
            self.countdown = COUNTDOWN

    def restart(self):
        self._save()
        self.app.switch(GameScene(self.app, self.mode, self.difficulty))

    def to_menu(self):
        self._save()
        from src.scenes.menu import MenuScene
        self.app.switch(MenuScene(self.app))

    def on_quit(self):
        self._save()

    def _save(self):
        """Persist the run once, whether it ended naturally or was abandoned."""
        if self.saved:
            return
        s = self.session
        if s.state != "over" and s.score == 0 and s.apples == 0:
            return  # never really started
        self.saved = True
        s.abandon()
        self.result = self.app.leaderboard.submit(self.app.username, s.score, self.category)
        self.app.store.record_game(s.apples, s.time_played, s.max_combo,
                                   s.level_no if self.mode == "Maze" else 0, s.max_length)

    def _show_level_banner(self):
        if self.mode == "Maze":
            self.banner = (f"LEVEL {self.session.level_no}", f"Eat {self.session.quota} apples to open the exit", 0.0)
        else:
            self.banner = (self.mode.upper(), self.difficulty.upper(), 0.0)

    # -------------------------------------------------------------- input
    def handle_event(self, e):
        if self.over_menu:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                self.to_menu()
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                self.restart()
            elif self.over_t > 0.6:
                self.over_menu.handle_event(e)
            return
        if self.paused:
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_BACKSPACE):
                self.resume()
            else:
                self.pause_menu.handle_event(e)
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_TAB, pygame.K_BACKSPACE):
                self._pause()
            elif e.key in KEY_DIRS:
                self.session.turn(KEY_DIRS[e.key])
        elif e.type == pygame.WINDOWFOCUSLOST and self.session.state == "playing" and not self.over_menu:
            self._pause()

    def _pause(self):
        self.paused = True
        self.pause_menu.focus = 0
        self.app.audio.play("tick")

    # ------------------------------------------------------------- update
    def update(self, dt):
        super().update(dt)
        s = self.session
        if self.over_menu:
            self.over_t += dt
            self.over_menu.update(dt)
        elif self.paused:
            self.pause_menu.update(dt)
            return
        elif self.countdown > 0:
            self.countdown = max(0.0, self.countdown - dt)
        else:
            s.update(dt)
            self._process_events()
            self._check_achievements()
        self.particles.update(dt)
        self.texts.update(dt)
        self.shake.update(dt)
        self.flash = max(0.0, self.flash - dt * 3)
        self.display_score += (s.score - self.display_score) * min(1.0, dt * 10)
        if abs(s.score - self.display_score) < 0.5:
            self.display_score = s.score
        if self.banner:
            title, sub, age = self.banner
            age += dt
            self.banner = (title, sub, age) if age < 2.2 else None

    def _check_achievements(self):
        for a in newly_earned(self.session, self.career, self.unlocked):
            self.unlocked.add(a.id)
            if self.app.store.unlock(a.id):
                self.app.notify("Achievement unlocked", a.title, "achievement")
                self.app.audio.play("record")

    def _process_events(self):
        app, th = self.app, self.theme
        big = self.font(18, bold=True)
        for ev in self.session.drain_events():
            kind = ev[0]
            if kind == "eat":
                _, cell, pts, combo = ev
                x, y = cell_center(cell)
                self.particles.emit(x, y, th.food, 14, speed=(60, 180))
                self.particles.emit(x, y, (255, 255, 255), 4, speed=(20, 80), size=(1.5, 2.5))
                label = f"+{pts}" + (f"  x{combo}" if combo > 1 else "")
                self.texts.add(label, big, th.gold if combo > 1 else th.text, x, y - 8)
                app.audio.play_eat(combo)
            elif kind == "power":
                _, pkind, cell, pts = ev
                x, y = cell_center(cell)
                color = item_color(pkind, th)
                self.particles.emit(x, y, color, 26, speed=(80, 240), size=(2, 5))
                self.texts.add(POWER_LABEL[pkind], self.font(20, bold=True), color, x, y - 12, life=1.2)
                app.audio.play("power")
            elif kind == "shrink":
                for cell in ev[1]:
                    x, y = cell_center(cell)
                    self.particles.emit(x, y, th.snake_tail, 4, speed=(30, 120))
            elif kind == "die":
                body = ev[1]
                step = max(1, len(body) // 40)
                for i, cell in enumerate(body[::step]):
                    x, y = cell_center(cell)
                    c = lerp_color(th.snake_head, th.snake_tail, i * step / max(1, len(body) - 1))
                    self.particles.emit(x, y, c, 6, speed=(60, 260), life=(0.5, 1.1), size=(2, 5))
                self.shake.add(12)
                if not self.reduced_motion:
                    self.flash = 0.5
                app.audio.play("die")
            elif kind == "gate_open":
                x, y = cell_center(ev[1])
                self.particles.emit(x, y, th.gold, 30, speed=(80, 220))
                self.texts.add("Exit open", self.font(18, bold=True), th.gold, x, y - 14, life=1.4)
                app.audio.play("gate")
            elif kind == "portal":
                for cell in ev[1:]:
                    x, y = cell_center(cell)
                    self.particles.emit(x, y, th.portal, 12, speed=(40, 140))
                app.audio.play("portal")
            elif kind == "level_clear":
                _, level, bonus = ev
                self.banner = (f"LEVEL {level} CLEAR", f"+{fmt_int(bonus)} bonus", 0.0)
                hx, hy = cell_center(self.session.snake.head)
                self.particles.emit(hx, hy, th.gold, 60, speed=(100, 320), life=(0.6, 1.4))
                app.audio.play("level")
            elif kind == "level_start":
                self.particles.clear()
                self._show_level_banner()
            elif kind == "respawn":
                left = self.session.lives
                if self.mode != "Blitz":
                    self.banner = ("GET READY", f"{left} {'life' if left == 1 else 'lives'} left", 0.0)
            elif kind == "start":
                app.audio.play("start")
            elif kind == "expire":
                x, y = cell_center(ev[1])
                self.particles.emit(x, y, th.text_dim, 8, speed=(20, 60))
            elif kind == "game_over":
                self._finish()

    def _finish(self):
        self._save()
        res = self.result or {}
        self.app.audio.play("record" if res.get("new_best") else "gameover")
        self.over_menu = MenuList(self.app, [
            Button("Play again", self.restart, primary=True),
            Button("Main menu", self.to_menu),
        ], SCREEN_WIDTH // 2, 0, 240, row_h=44, gap=12)
        self.over_t = 0.0

    # --------------------------------------------------------------- draw
    def draw(self, surf):
        s, th = self.session, self.theme
        field = self.field
        field.blit(arena_background(s.level, th, self.app.store.settings.get("grid", True)), (0, 0))

        for a, b in s.level.portals:
            draw_portal(field, cell_center(a), th, self.t)
            draw_portal(field, cell_center(b), th, self.t)
        for it in (s.gate, s.apple, s.bonus):
            if it:
                draw_item(field, it.kind, cell_center(it.cell), th, self.t, it.age, it.ttl)

        dead = s.state in ("dying", "over") and s.end_reason != "time"
        visible = not (s.state == "dying" and int(self.t * 14) % 2 == 0)
        if visible:
            pts = snake_points(s.snake, s.alpha)
            draw_snake(field, pts, s.snake.direction, th, self.t, ghost="ghost" in s.effects, dead=dead)

        self.particles.draw(field)
        self.texts.draw(field)

        if s.state == "ready" and not self.paused and not self.over_menu:
            self._draw_ready(field)

        # compose
        surf.fill(th.bg_top)
        ox, oy = self.shake.offset
        surf.blit(field, (ox, HUD_HEIGHT + oy))
        if "slow" in s.effects:
            surf.blit(overlay((FIELD_W, FIELD_H), (60, 120, 255), 28), (0, HUD_HEIGHT))
        self._draw_hud(surf)
        if self.flash > 0:
            surf.blit(overlay((SCREEN_WIDTH, SCREEN_HEIGHT), th.danger, int(110 * self.flash)), (0, 0))
        if self.banner:
            self._draw_banner(surf)
        if self.countdown > 0 and not self.paused:
            self._draw_countdown(surf)
        if self.paused:
            self._draw_pause(surf)
        if self.over_menu:
            self._draw_over(surf)

    def _draw_ready(self, field):
        th = self.theme
        hx, hy = cell_center(self.session.level.spawn)
        a = int(170 + 85 * math.sin(self.t * 4))
        msg = "Press an arrow key to start"
        f = self.font(16, bold=True)
        w = f.size(msg)[0] + 36
        r = pygame.Rect(0, 0, w, 34)
        r.center = (FIELD_W // 2, hy + 52)
        draw_panel(field, r, th, alpha=200, radius=17)
        text(field, msg, f, th.text, r.center, alpha=a)
        # pulsing ring around the head
        rad = CELL * (0.9 + 0.3 * ((self.t * 1.5) % 1.0))
        pygame.draw.circle(field, th.accent, (hx, hy), rad, 2)

    def _draw_hud(self, surf):
        s, th = self.session, self.theme
        surf.blit(vertical_gradient((SCREEN_WIDTH, HUD_HEIGHT), th.panel, lerp_color(th.panel, th.bg_top, 0.5)), (0, 0))
        pygame.draw.line(surf, th.panel_border, (0, HUD_HEIGHT - 1), (SCREEN_WIDTH, HUD_HEIGHT - 1))
        label = self.font(11, bold=True)

        # score + best
        text_spaced(surf, "SCORE", label, th.text_dim, (18, 15), spacing=2, anchor="midleft")
        sr = text(surf, fmt_int(round(self.display_score)), self.font(26, bold=True), th.text, (16, 36), anchor="midleft")
        best = max(self.best, s.score)
        bx = max(sr.right + 24, 140)
        text_spaced(surf, "BEST", label, th.text_dim, (bx, 15), spacing=2, anchor="midleft")
        best_color = th.gold if s.score > self.best and self.best > 0 else th.text_dim
        text(surf, fmt_int(best), self.font(18, bold=True), best_color, (bx, 36), anchor="midleft")

        # combo
        if s.combo > 1 and s.combo_timer > 0:
            cx = bx + 92
            pill = pygame.Rect(cx, 13, 56, 24)
            pygame.draw.rect(surf, th.accent, pill, border_radius=6)
            text(surf, f"x{s.combo}", self.font(15, bold=True), th.text_dark, pill.center)
            bar = pygame.Rect(cx, 41, 56, 3)
            pygame.draw.rect(surf, th.button, bar, border_radius=2)
            bar.width = int(56 * s.combo_timer / COMBO_WINDOW)
            pygame.draw.rect(surf, th.accent, bar, border_radius=2)

        # centre: mode specific
        cx = SCREEN_WIDTH // 2
        if self.mode == "Maze":
            text_spaced(surf, f"LEVEL {s.level_no}", label, th.text_dim, (cx, 15), spacing=2)
            bar = pygame.Rect(0, 0, 180, 6)
            bar.center = (cx, 36)
            pygame.draw.rect(surf, th.button, bar, border_radius=3)
            k = min(1.0, s.apples_in_level / s.quota)
            if k > 0:
                fill = bar.copy()
                fill.width = max(6, int(bar.width * k))
                pygame.draw.rect(surf, th.gold if s.gate else th.accent, fill, border_radius=3)
            status = "EXIT OPEN" if s.gate else f"{min(s.apples_in_level, s.quota)}/{s.quota}"
            text_spaced(surf, status, self.font(11, bold=True), th.gold if s.gate else th.text_dim,
                        (bar.right + 10, 36), spacing=1, anchor="midleft")
        elif self.mode == "Blitz":
            tl = s.time_left
            danger = tl < 10
            color = th.danger if danger and int(self.t * 4) % 2 == 0 else th.text
            text_spaced(surf, "TIME", label, th.text_dim, (cx, 15), spacing=2)
            text(surf, f"{int(tl // 60)}:{tl % 60:04.1f}", self.font(24, bold=True), color, (cx, 37))
        else:
            text_spaced(surf, f"{self.difficulty.upper()}", label, th.text_dim, (cx, 15), spacing=2)
            text(surf, f"Length {s.length}", self.font(18, bold=True), th.text, (cx, 36))

        # right: lives + active effects
        x = SCREEN_WIDTH - 22
        if self.mode != "Blitz":
            for i in range(LIVES):
                alive = i < s.lives
                draw_heart(surf, (x - i * 26, 30), 22, th.danger if alive else th.button)
            x -= LIVES * 26 + 10
        for kind, remaining in s.effects.items():
            center = (x - 14, 29)
            pygame.draw.circle(surf, th.button, center, 16)
            draw_item(surf, kind, center, th, self.t, size=16)
            k = max(0.0, remaining / EFFECT_TIME.get(kind, 6.0))
            rect = pygame.Rect(0, 0, 34, 34)
            rect.center = center
            if k > 0.01:
                pygame.draw.arc(surf, item_color(kind, th), rect, math.pi / 2, math.pi / 2 + math.tau * k, 3)
            x -= 42

    def _draw_banner(self, surf):
        th = self.theme
        title, sub, age = self.banner
        k_in = ease_out_cubic(age / 0.3)
        alpha = 255 if age < 1.7 else int(255 * max(0.0, 1 - (age - 1.7) / 0.5))
        title_img = self.font(40, bold=True).render(title, True, th.text)
        sub_font = self.font(13, bold=True)
        cy = HUD_HEIGHT + FIELD_H // 2 - 96 + int((1 - k_in) * 12)
        panel = pygame.Rect(0, 0, max(title_img.get_width(), sub_font.size(sub)[0] * 1.25) + 64, 104)
        panel.center = (SCREEN_WIDTH // 2, cy + 14)
        backing = pygame.Surface(panel.size, pygame.SRCALPHA)
        draw_panel(backing, backing.get_rect(), th, alpha=235, radius=14)
        backing.set_alpha(int(alpha * k_in))
        surf.blit(backing, panel.topleft)
        title_img.set_alpha(alpha)
        surf.blit(title_img, title_img.get_rect(center=(SCREEN_WIDTH // 2, cy)))
        text_spaced(surf, sub.upper(), sub_font, th.text_dim, (SCREEN_WIDTH // 2, cy + 38), spacing=2, alpha=alpha)

    def _draw_countdown(self, surf):
        th = self.theme
        n = int(math.ceil(self.countdown))
        frac = self.countdown - (n - 1)            # 1 -> 0 within each second
        surf.blit(overlay((SCREEN_WIDTH, SCREEN_HEIGHT), (0, 0, 0), 90), (0, 0))
        circle = (SCREEN_WIDTH // 2, HUD_HEIGHT + FIELD_H // 2)
        pygame.draw.circle(surf, th.panel, circle, 54)
        rect = pygame.Rect(0, 0, 108, 108)
        rect.center = circle
        pygame.draw.arc(surf, th.accent, rect, math.pi / 2, math.pi / 2 + math.tau * frac, 4)
        text(surf, str(n), self.font(48, bold=True), th.text, circle)
        text(surf, "Get ready", self.font(14, bold=True), th.text_dim, (circle[0], circle[1] + 78))

    def _draw_pause(self, surf):
        th = self.theme
        surf.blit(overlay((SCREEN_WIDTH, SCREEN_HEIGHT), (0, 0, 0), 150), (0, 0))
        mr = self.pause_menu.rect
        panel = pygame.Rect(0, 0, 340, mr.h + 130)
        panel.midtop = (SCREEN_WIDTH // 2, mr.y - 88)
        draw_panel(surf, panel, th, alpha=235)
        self.draw_title(surf, "Paused", panel.y + 44, size=28)
        self.pause_menu.draw(surf)
        text(surf, "Press P, Esc or Start to resume", self.font(13), th.text_dim, (SCREEN_WIDTH // 2, panel.bottom - 20))

    def _leaderboard_status(self):
        """One accurate line about where this run's score ended up."""
        lb, s, res = self.app.leaderboard, self.session, self.result or {}
        name = self.app.username
        local = f"#{res['local_rank']} on this device" if res.get("local_rank") else "Saved on this device"
        if s.score <= 0 or not lb.configured:
            return local
        if lb.is_pending(name, s.score, self.category):
            if lb.online:
                return "Uploading to the global leaderboard..."
            return "Saved offline. It will upload when you're back online"
        rank = lb.global_rank(name, self.category)
        if rank:
            return f"Your global rank: #{rank}"
        return "Uploaded. Not in the global top 10 yet"

    def _draw_over(self, surf):
        s, th = self.session, self.theme
        res = self.result or {}
        k = ease_out_cubic(self.over_t / 0.45)
        surf.blit(overlay((SCREEN_WIDTH, SCREEN_HEIGHT), (0, 0, 0), int(170 * k)), (0, 0))

        panel = pygame.Rect(0, 0, 480, 430)
        panel.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + int((1 - k) * 40))
        draw_panel(surf, panel, th, alpha=240)
        title = {"time": "Time's up", "quit": "Run ended"}.get(s.end_reason, "Game over")
        self.draw_title(surf, title, panel.y + 44, size=30)
        text_spaced(surf, f"{self.mode.upper()}  \u00b7  {self.difficulty.upper()}", self.font(12, bold=True),
                    th.text_dim, (panel.centerx, panel.y + 94), spacing=3)

        # score count-up
        shown = int(s.score * ease_out_cubic((self.over_t - 0.2) / 1.0))
        text(surf, fmt_int(shown), self.font(56, bold=True), th.text, (panel.centerx, panel.y + 136))
        if res.get("new_best") and self.over_t > 1.1:
            pop = ease_out_back((self.over_t - 1.1) / 0.4)
            rib = pygame.Rect(0, 0, int(200 * pop), 26)
            rib.center = (panel.centerx, panel.y + 180)
            if rib.w > 20:
                pygame.draw.rect(surf, th.gold, rib, border_radius=6)
                if pop > 0.8:
                    text(surf, "NEW PERSONAL BEST", self.font(12, bold=True), (48, 36, 8), rib.center)
        else:
            prev = res.get("previous_best", self.best)
            text(surf, f"Personal best  {fmt_int(max(prev, s.score))}", self.font(14), th.text_dim,
                 (panel.centerx, panel.y + 180))

        # stats row
        fourth = ("LEVEL", str(s.level_no)) if self.mode == "Maze" else ("LENGTH", str(s.max_length))
        stats = [("APPLES", str(s.apples)), ("BEST COMBO", f"x{s.max_combo}"), fourth,
                 ("TIME", f"{int(s.time_played // 60)}:{int(s.time_played % 60):02d}")]
        sw = (panel.w - 40) / 4
        for i, (label, value) in enumerate(stats):
            box = pygame.Rect(panel.x + 20 + i * sw + 4, panel.y + 208, sw - 8, 62)
            pygame.draw.rect(surf, th.button, box, border_radius=10)
            text(surf, value, self.font(20, bold=True), th.text, (box.centerx, box.y + 24))
            text_spaced(surf, label, self.font(9, bold=True), th.text_dim, (box.centerx, box.y + 46), spacing=1)

        text(surf, self._leaderboard_status(), self.font(13, bold=True), th.accent, (panel.centerx, panel.y + 290))

        menu = self.over_menu
        if menu.top != panel.y + 312:
            menu.top = panel.y + 312
            menu.layout()
        menu.draw(surf)
