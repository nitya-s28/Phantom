"""Game manager: state machine (menu / playing / paused / won / lost), update loop,
and the lighting/atmosphere composition."""
import math
import random
import sys

import pygame

from audio import Audio
from config import *
from controls import read_movement
from effects import (FloatingText, LightKit, ParticleSystem, draw_fog, make_fog_texture,
                     make_vignette)
from entities import Card, Exit, Phantom, Player, tile_center
from level import generate_level
from render import render_static_level
from ui import UI


class Game:
    def __init__(self, seed=None):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("PHANTOM")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()

        self.audio = Audio()
        self.ui = UI()
        self.kit = LightKit()
        self.fog_tex = make_fog_texture(512, random.Random(7))
        self.vignette = make_vignette((WORLD_W, WORLD_H), (0, 0, 0), 235, 2.2)
        self.danger_vignette = make_vignette((WORLD_W, WORLD_H), (150, 0, 10), 210, 2.6)
        self.world = pygame.Surface((WORLD_W, WORLD_H))
        self.darkness = pygame.Surface((WORLD_W, WORLD_H), pygame.SRCALPHA)

        self.debug = False
        self.difficulty = "Normal"
        self.demo_mode = False
        self.demo_timer = 0.0
        self.demo_steps = []
        self.demo_index = 0
        self.demo_expanded = set()
        self.demo_frontier = set()
        self.demo_path = []
        self.demo_done = False
        self.demo_goal = None
        self.seed_arg = seed            # a seed given on the command line is used for the first game
        self.best_time = None
        self.new_best = False
        self.level = None
        self.t = 0.0
        self.state = "menu"
        self.new_game()                 # build a level so every attribute exists

    # =========================================================================
    # setup / state changes
    # =========================================================================
    def new_game(self, seed=None):
        """Generate a brand-new validated maze and reset everything."""
        previous = self.level.maze.grid if self.level else None
        for _ in range(5):              # (practically never loops) never repeat the last maze
            level = generate_level(seed)
            if seed is not None or previous is None or level.maze.grid != previous:
                break
        self.level, self.maze = level, level.maze
        self.static = render_static_level(self.maze, level.seed)

        self.player = Player(level.player_start)
        self.phantom = Phantom(level.phantom_start, self.difficulty)
        self.cards = [Card(t) for t in level.card_tiles]
        self.exit = Exit(level.exit_tile)

        self.particles = ParticleSystem()
        self.floaters = []
        self.banner = None
        self.flash = None               # [colour, alpha]
        self.shake = 0.0
        self.time = 0.0
        self.end_timer = 0.0
        self.fade_in = 1.0
        self.step_timer = 0.0
        self.step_flip = False
        self.heart_timer = 0.0
        self.flicker = 0.0
        self.danger = 0.0
        self.exit_unlocked = False
        self.player_on_exit = False
        self.new_best = False

    def start_game(self):
        seed, self.seed_arg = self.seed_arg, None
        self.new_game(seed)
        self.state = "playing"
        self.demo_mode = False
        self.audio.play("click")
        self.audio.start_ambient()
        self.show_banner("FIND THE 3 ACCESS CARDS", "Follow the golden glow. Don't stop moving.", CARD_COL)

    def restart(self):
        self.audio.resume()
        self.start_game()

    def to_menu(self):
        self.audio.resume()
        self.audio.stop_ambient()
        self.state = "menu"

    def pause(self):
        self.state = "paused"
        self.audio.pause()

    def resume(self):
        self.state = "playing"
        self.audio.resume()

    def quit(self):
        pygame.quit()
        sys.exit()

    def show_banner(self, title, sub, color, life=3.0):
        self.banner = {"title": title, "sub": sub, "color": color, "life": life, "max": life}

    # =========================================================================
    # main loop
    # =========================================================================
    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)      # clamp: no huge steps after a stall
            self.handle_events()
            self.update(dt)
            self.draw()

    def handle_events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.quit()
            elif e.type == pygame.WINDOWFOCUSLOST and self.state == "playing":
                self.pause()                                   # auto-pause when the window loses focus
            elif e.type == pygame.KEYDOWN:
                self.on_key(e.key)

    def on_key(self, key):
        confirm = key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
        if key == pygame.K_m:
            self.audio.toggle_mute()
        elif self.state == "menu":
            if key in (pygame.K_LEFT, pygame.K_a):
                self.cycle_difficulty(-1)
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self.cycle_difficulty(1)
            elif confirm:
                self.start_game()
            elif key == pygame.K_ESCAPE:
                self.quit()
        elif self.state == "playing":
            if key == pygame.K_ESCAPE:
                self.pause()
            elif key == pygame.K_r:
                self.restart()
            elif key == pygame.K_F1:
                self.debug = not self.debug
            elif key == pygame.K_F2:
                self.start_astar_demo()
        elif self.state == "astar_demo":
            if key in (pygame.K_ESCAPE, pygame.K_F2, pygame.K_RETURN, pygame.K_SPACE):
                self.demo_mode = False
                self.state = "playing"
            elif key == pygame.K_RIGHT and self.demo_done:
                self.demo_mode = False
                self.state = "playing"
        elif self.state == "paused":
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.resume()
            elif key == pygame.K_r:
                self.restart()
            elif key == pygame.K_q:
                self.to_menu()
        elif self.state in ("won", "lost"):
            if self.end_timer < 0.6:
                return                                          # ignore accidental key-mashing
            if key == pygame.K_r or key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.restart()
            elif key == pygame.K_q:
                self.to_menu()
            elif key == pygame.K_ESCAPE:
                self.quit()

    def cycle_difficulty(self, direction):
        choices = ("Easy", "Normal", "Hard")
        self.difficulty = choices[(choices.index(self.difficulty) + direction) % len(choices)]
        self.audio.play("click")

    def start_astar_demo(self):
        """Freeze the game and replay a fresh A* search as an educational animation."""
        self.demo_goal = self.player.tile
        self.demo_steps = list(astar_steps(self.maze, self.phantom.tile, self.demo_goal))
        self.demo_index = 0
        self.demo_timer = 0.0
        self.demo_expanded, self.demo_frontier, self.demo_path = set(), set(), []
        self.demo_done = False
        self.demo_mode = True
        self.state = "astar_demo"

    def update_astar_demo(self, dt):
        if self.demo_done:
            return
        self.demo_timer += dt
        # Reveal a few tiles per second so a presenter can narrate the algorithm.
        while self.demo_timer >= 0.055 and self.demo_index < len(self.demo_steps):
            self.demo_timer -= 0.055
            self.demo_expanded, self.demo_frontier, path = self.demo_steps[self.demo_index]
            self.demo_index += 1
            if path:
                self.demo_path = path
                self.demo_done = True
        if self.demo_index >= len(self.demo_steps):
            self.demo_done = True

    # =========================================================================
    # update
    # =========================================================================
    def update(self, dt):
        self.t += dt
        if self.state == "menu":
            self.ui.update_menu(dt)
        elif self.state == "playing":
            self.update_play(dt)
            self.update_effects(dt)
        elif self.state == "astar_demo":
            self.update_astar_demo(dt)
        elif self.state in ("won", "lost"):
            self.end_timer += dt
            self.update_effects(dt)

    def update_effects(self, dt):
        self.particles.update(dt)
        for f in self.floaters:
            f.update(dt)
        self.floaters = [f for f in self.floaters if f.life > 0]
        if self.banner:
            self.banner["life"] -= dt
            if self.banner["life"] <= 0:
                self.banner = None
        if self.flash:
            self.flash[1] -= 380 * dt
            if self.flash[1] <= 0:
                self.flash = None
        self.shake = max(0.0, self.shake - dt * 2.5)
        self.fade_in = max(0.0, self.fade_in - dt * 1.2)

    def update_play(self, dt):
        self.time += dt
        pl, ph = self.player, self.phantom

        pl.update(dt, self.maze, read_movement())
        ph.update(dt, self.maze, pl)

        # footsteps
        if pl.speed > 60:
            self.step_timer -= dt
            if self.step_timer <= 0:
                self.step_flip = not self.step_flip
                self.audio.play("step2" if self.step_flip else "step1")
                self.step_timer = 0.33
        else:
            self.step_timer = 0.0

        if ph.just_woke:
            self.audio.play("wake")
            self.show_banner("IT HAS AWAKENED", "The Phantom is hunting you.", BLOOD, 2.2)
            self.flash = [(120, 0, 10), 90]

        # collect cards
        for c in self.cards:
            if not c.collected and math.hypot(pl.x - c.pos[0], pl.y - c.pos[1]) < COLLECT_RADIUS:
                self.collect(c)

        self.player_on_exit = math.hypot(pl.x - self.exit.pos[0], pl.y - self.exit.pos[1]) < COLLECT_RADIUS

        # proximity danger: heartbeat, flicker, red vignette
        dist_tiles = ph.distance_to(pl) / TILE
        self.danger = max(0.0, min(1.0, (DANGER_RANGE_TILES - dist_tiles) / DANGER_RANGE_TILES)) if ph.awake else 0.0
        if self.danger > 0:
            self.heart_timer -= dt
            if self.heart_timer <= 0:
                self.audio.play("heart", 0.4 + 0.6 * self.danger)
                self.heart_timer = 1.05 - 0.65 * self.danger
            if random.random() < self.danger * 0.06:
                self.flicker = 0.09
        self.flicker = max(0.0, self.flicker - dt)

        # end conditions
        if ph.distance_to(pl) < CATCH_DISTANCE:
            self.lose()
        elif self.exit_unlocked and self.player_on_exit:
            self.win()

    def collect(self, card):
        card.collected = True
        self.player.cards += 1
        n = self.player.cards
        x, y = card.pos
        self.audio.play("pickup")
        self.particles.burst(x, y, (255, 215, 80))
        self.floaters.append(FloatingText(f"CARD {n}/{CARDS_REQUIRED}", x, y - 18, CARD_COL))
        self.shake = max(self.shake, 0.25)
        if n >= CARDS_REQUIRED:
            self.exit_unlocked = True
            self.audio.play("unlock")
            self.flash = [(40, 220, 110), 120]
            self.show_banner("EXIT UNLOCKED!", "Reach the GREEN door - the Phantom is at full speed!", EXIT_OPEN, 3.6)
        else:
            self.flash = [(255, 200, 60), 70]
            self.show_banner(f"ACCESS CARD {n}/{CARDS_REQUIRED}",
                             f"The Phantom grows faster ({self.phantom.current_speed_for(n):.0f} px/s)...", CARD_COL, 2.4)

    def lose(self):
        self.state = "lost"
        self.end_timer = 0.0
        self.banner = None
        self.audio.stop_ambient()
        self.audio.play("caught")
        self.flash = [(200, 0, 20), 255]
        self.shake = 1.0

    def win(self):
        self.state = "won"
        self.end_timer = 0.0
        self.banner = None
        self.audio.stop_ambient()
        self.audio.play("win")
        self.particles.burst(*self.exit.pos, EXIT_OPEN, n=60, speed=200)
        self.new_best = self.best_time is None or self.time < self.best_time
        if self.new_best:
            self.best_time = self.time

    # =========================================================================
    # drawing
    # =========================================================================
    def draw(self):
        if self.state == "menu":
            self.ui.draw_menu(self.screen, self.t, self.kit, self.fog_tex, self.best_time, self.difficulty)
        else:
            self.draw_world()
            self.screen.fill(BLACK)
            s = int(self.shake * 7)
            off = (random.randint(-s, s), random.randint(-s, s)) if s else (0, 0)
            self.screen.blit(self.world, (off[0], HUD_H + off[1]))
            self.ui.draw_hud(self.screen, self)
            self.ui.draw_banner(self.screen, self.banner)
            if self.debug:
                self.ui.draw_debug_info(self.screen, self)
            if self.state == "astar_demo":
                self.ui.draw_astar_demo_overlay(self.screen, self)
            if self.flash:
                veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
                veil.fill((*self.flash[0], int(max(0, min(255, self.flash[1])))))
                self.screen.blit(veil, (0, 0))
            if self.fade_in > 0:
                veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
                veil.fill((0, 0, 0, int(255 * self.fade_in)))
                self.screen.blit(veil, (0, 0))
            if self.state == "paused":
                self.ui.draw_pause(self.screen)
            elif self.state in ("won", "lost"):
                self.ui.draw_end(self.screen, self)
        pygame.display.flip()

    def draw_world(self):
        w, pl, ph = self.world, self.player, self.phantom
        w.blit(self.static, (0, 0))
        self.exit.draw(w, self.exit_unlocked, self.t)
        for c in self.cards:
            c.draw(w, self.t)
        ph.draw(w)
        pl.draw(w, self.t)
        draw_fog(w, self.fog_tex, self.t)

        if self.state == "astar_demo":
            self.draw_astar_demo_tiles(w)
        elif self.debug:
            self.draw_astar_debug(w)                  # F1: instant diagnostic view
        else:
            self.apply_lighting(w)
            self.draw_phantom_eyes(w)
        self.particles.draw(w)
        for f in self.floaters:
            f.draw(w, self.ui.f_body)

        w.blit(self.vignette, (0, 0))
        if self.danger > 0 and self.state == "playing":
            pulse = 0.65 + 0.35 * math.sin(self.t * (6 + 8 * self.danger))
            self.danger_vignette.set_alpha(int(255 * self.danger * pulse))
            w.blit(self.danger_vignette, (0, 0))

    def apply_lighting(self, w):
        """1) add coloured glows  2) cut light 'holes' in a dark layer  3) draw the dark layer."""
        kit, pl, t = self.kit, self.player, self.t
        px, py = int(pl.x), int(pl.y)
        add = pygame.BLEND_RGB_ADD

        w.blit(kit.player_glow, (px - 125, py - 125), special_flags=add)
        glow_items = []                                          # (hole, x, y)
        for i, c in enumerate(self.cards):
            if c.collected:
                continue
            idx = int((math.sin(t * 3 + i * 2) + 1) / 2 * 3.99)
            glow_items.append((kit.card_holes[idx], *c.pos))
            r = kit.card_glows[idx].get_width() // 2
            w.blit(kit.card_glows[idx], (c.pos[0] - r, c.pos[1] - r), special_flags=add)
        idx = int((math.sin(t * (5 if self.exit_unlocked else 2)) + 1) / 2 * 3.99)
        glows = kit.exit_glow_open if self.exit_unlocked else kit.exit_glow_locked
        r = glows[idx].get_width() // 2
        w.blit(glows[idx], (self.exit.pos[0] - r, self.exit.pos[1] - r), special_flags=add)
        glow_items.append((kit.exit_holes[idx], *self.exit.pos))

        dark = self.darkness
        dark.fill((0, 0, 0, AMBIENT_DARKNESS))
        base = 5 + int(math.sin(t * 11) * 0.8 + math.sin(t * 27) * 0.6)   # subtle torch wobble
        idx = base - (3 if self.flicker > 0 else 0)
        hole = kit.player_holes[max(0, min(len(kit.player_holes) - 1, idx))]
        r = hole.get_width() // 2
        dark.blit(hole, (px - r, py - r), special_flags=pygame.BLEND_RGBA_SUB)
        for hole, hx, hy in glow_items:
            r = hole.get_width() // 2
            dark.blit(hole, (hx - r, hy - r), special_flags=pygame.BLEND_RGBA_SUB)
        w.blit(dark, (0, 0))

    def draw_phantom_eyes(self, w):
        """Two red eyes glow in the dark whenever the Phantom has a clear line of sight."""
        ph, pl = self.phantom, self.player
        if not ph.awake or self.state == "menu":
            return
        d = ph.distance_to(pl) / TILE
        if d > 11 or not self.maze.line_of_sight(pl.tile, ph.tile):
            return
        g = self.kit.eye_glows[min(3, int((1 - d / 11) * 4))]
        x, y = ph.pos
        for dx in (-6, 6):
            w.blit(g, (x + dx - 20, y - 4 - 20), special_flags=pygame.BLEND_RGB_ADD)

    def draw_astar_demo_tiles(self, w):
        """Paint the current search frontier and explored tiles over the maze."""
        overlay = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        overlay.fill((40, 130, 255, 115))
        for x, y in self.demo_expanded:
            w.blit(overlay, (x * TILE, y * TILE))
        overlay.fill((255, 205, 55, 145))
        for x, y in self.demo_frontier:
            if (x, y) not in self.demo_expanded:
                w.blit(overlay, (x * TILE, y * TILE))
        if self.demo_path:
            points = [tile_center(t) for t in self.demo_path]
            if len(points) > 1:
                pygame.draw.lines(w, (70, 255, 160), False, points, 5)
            for x, y in self.demo_path:
                pygame.draw.circle(w, (70, 255, 160), (x * TILE + TILE // 2, y * TILE + TILE // 2), 4)

    def draw_astar_debug(self, w):
        """Presentation view: blue = tiles A* expanded, orange = the chosen path."""
        ph = self.phantom
        tile = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        tile.fill((70, 130, 255, 70))
        for (x, y) in ph.explored:
            w.blit(tile, (x * TILE, y * TILE))
        pts = [ph.pos] + [tile_center(t) for t in ph.path]
        if len(pts) > 1:
            pygame.draw.lines(w, (255, 140, 0), False, pts, 3)
            pygame.draw.circle(w, (255, 140, 0), (int(pts[-1][0]), int(pts[-1][1])), 6, 2)
