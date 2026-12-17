"""All 2D interface drawing: text helper, start screen, HUD, banners, pause/end screens."""
import math
import random

import pygame

from config import *


class UI:
    def __init__(self):
        def mk(size, bold=False):
            return pygame.font.SysFont(FONT_NAMES, size, bold=bold)
        self.f_title, self.f_h1, self.f_h2 = mk(96, True), mk(44, True), mk(26, True)
        self.f_body, self.f_small = mk(19), mk(15)
        self.menu_eyes = []
        self._eye_timer = 0.0

    # -- helpers ----------------------------------------------------------------------
    def text(self, surf, s, font, color, pos, anchor="center", shadow=True, alpha=255):
        img = font.render(s, True, color)
        rect = img.get_rect(**{anchor: pos})
        if shadow:
            sh = font.render(s, True, (0, 0, 0))
            sh.set_alpha(int(alpha * 0.8))
            surf.blit(sh, rect.move(2, 2))
        if alpha < 255:
            img.set_alpha(int(alpha))
        surf.blit(img, rect)

    # -- start screen -----------------------------------------------------------------
    def update_menu(self, dt):
        self._eye_timer -= dt
        if self._eye_timer <= 0:                                  # eyes blink in the dark
            self._eye_timer = random.uniform(0.5, 1.4)
            self.menu_eyes.append({"x": random.randint(60, SCREEN_W - 60),
                                   "y": random.randint(60, SCREEN_H - 60),
                                   "age": 0.0, "life": random.uniform(1.4, 2.8)})
        for e in self.menu_eyes:
            e["age"] += dt
        self.menu_eyes = [e for e in self.menu_eyes if e["age"] < e["life"]]

    def draw_menu(self, surf, t, kit, fog_tex, best_time, difficulty="Normal"):
        from effects import draw_fog
        surf.fill((5, 5, 9))
        for e in self.menu_eyes:
            a = math.sin(math.pi * e["age"] / e["life"])
            g = kit.eye_glows[min(3, int(a * 4))]
            for dx in (-10, 10):
                surf.blit(g, (e["x"] + dx - 20, e["y"] - 20), special_flags=pygame.BLEND_RGB_ADD)
        draw_fog(surf, fog_tex, t)

        cx = SCREEN_W // 2
        flick = 255 if random.random() > 0.04 else random.randint(120, 200)
        for off, col in ((6, (60, 0, 8)), (3, (110, 8, 20))):         # blood-red glow layers
            self.text(surf, "PHANTOM", self.f_title, col, (cx, 120 + off // 2), shadow=False, alpha=flick)
        self.text(surf, "PHANTOM", self.f_title, BLOOD, (cx, 120), alpha=flick)
        self.text(surf, "Trapped in the dark. Something is hunting you.", self.f_body, GREY, (cx, 190))

        panel = pygame.Surface((760, 262), pygame.SRCALPHA)
        panel.fill((8, 8, 14, 205))
        pygame.draw.rect(panel, (70, 20, 30), panel.get_rect(), 2)
        surf.blit(panel, (cx - 380, 232))
        y = 256
        self.text(surf, "HOW TO PLAY", self.f_h2, CARD_COL, (cx, y)); y += 40
        lines = [
            ("1.", "Find the 3 glowing ACCESS CARDS hidden in the maze."),
            ("2.", "Each card makes the Phantom FASTER. It never stops hunting."),
            ("3.", "With all 3 cards the exit turns GREEN. Reach it to escape."),
            ("!", "The Phantom hunts you with A*: it knows the shortest route."),
        ]
        for bullet, line in lines:
            self.text(surf, bullet, self.f_body, BLOOD, (cx - 350, y), "midleft")
            self.text(surf, line, self.f_body, TEXT, (cx - 320, y), "midleft"); y += 30
        y += 14
        ctrl = [("WASD / ARROWS", "move"), ("ESC", "pause"), ("R", "new maze"),
                ("M", "mute"), ("F1", "A* debug"), ("F2", "animated A* demo")]
        x = cx - 350
        for key, desc in ctrl:
            self.text(surf, key, self.f_small, (255, 255, 255), (x, y), "midleft")
            kw = self.f_small.size(key)[0]
            self.text(surf, desc, self.f_small, GREY, (x + kw + 6, y), "midleft")
            x += kw + self.f_small.size(desc)[0] + 30

        diff_col = {"Easy": (100, 235, 160), "Normal": CARD_COL, "Hard": BLOOD}.get(difficulty, CARD_COL)
        self.text(surf, "DIFFICULTY", self.f_body, GREY, (cx - 115, 515), "midright")
        self.text(surf, "<", self.f_h2, TEXT, (cx - 90, 515))
        self.text(surf, difficulty.upper(), self.f_h2, diff_col, (cx + 5, 515))
        self.text(surf, ">", self.f_h2, TEXT, (cx + 105, 515))
        details = {"Easy": "Phantom slower  |  7s head start", "Normal": "Balanced  |  4s head start", "Hard": "Phantom faster  |  2.5s head start"}
        self.text(surf, details.get(difficulty, ""), self.f_small, GREY, (cx, 540))
        if int(t * 2) % 2 == 0:
            self.text(surf, "PRESS  ENTER  TO  BEGIN", self.f_h2, TEXT, (cx, 585))
        if best_time is not None:
            self.text(surf, f"Best escape this session: {best_time:.1f}s", self.f_small, GREY, (cx, 630))
        self.text(surf, "Press ESC to quit", self.f_small, (80, 80, 92), (cx, SCREEN_H - 30))

    # -- in-game HUD ----------------------------------------------------------------------
    def draw_hud(self, surf, g):
        pygame.draw.rect(surf, (9, 9, 15), (0, 0, SCREEN_W, HUD_H))
        pygame.draw.line(surf, (46, 28, 40), (0, HUD_H - 1), (SCREEN_W, HUD_H - 1), 2)
        mid = HUD_H // 2
        cards = g.player.cards

        # live card counter: icons + number
        self.text(surf, "CARDS", self.f_body, GREY, (14, mid), "midleft")
        for i in range(CARDS_REQUIRED):
            r = pygame.Rect(84 + i * 26, 9, 18, 26)
            if i < cards:
                pygame.draw.rect(surf, CARD_COL, r, border_radius=3)
                pygame.draw.rect(surf, (255, 240, 170), r, 1, border_radius=3)
            else:
                pygame.draw.rect(surf, (60, 60, 72), r, 2, border_radius=3)
        self.text(surf, f"{cards}/{CARDS_REQUIRED}", self.f_h2, CARD_COL if cards else GREY,
                  (84 + CARDS_REQUIRED * 26 + 6, mid), "midleft")

        # objective message
        ph = g.phantom
        if g.state == "playing" and not ph.awake:
            msg, col = f"The Phantom awakens in {math.ceil(ph.grace)}...", (190, 120, 130)
        elif cards >= CARDS_REQUIRED:
            msg, col = "EXIT UNLOCKED - reach the green door!", EXIT_OPEN
        elif g.player_on_exit:
            msg, col = f"Exit locked - need {CARDS_REQUIRED - cards} more card(s)", EXIT_LOCKED
        else:
            msg, col = f"Find the access cards ({CARDS_REQUIRED - cards} left)", TEXT
        self.text(surf, msg, self.f_body, col, (SCREEN_W // 2 + 10, mid))

        # threat meter (distance) + timer
        mm, ss = divmod(int(g.time), 60)
        self.text(surf, f"{mm:02d}:{ss:02d}", self.f_h2, TEXT, (SCREEN_W - 12, mid), "midright")
        level = 0
        if ph.awake:
            d = ph.distance_to(g.player) / TILE
            level = 5 if d < 3 else 4 if d < 5 else 3 if d < 7 else 2 if d < 10 else 1
        self.text(surf, "PHANTOM", self.f_small, GREY, (SCREEN_W - 190, mid), "midright")
        for i in range(5):
            on = i < level
            col = (230, 40 + (4 - i) * 10, 40) if on else (50, 50, 62)
            pygame.draw.rect(surf, col, (SCREEN_W - 182 + i * 18, 14 + (4 - i) * 2, 13, 16 - (4 - i) * 2))
        if g.audio.muted:
            self.text(surf, "MUTED", self.f_small, (150, 150, 60), (SCREEN_W - 190, HUD_H + 14), "midright")

    def draw_banner(self, surf, banner):
        if not banner:
            return
        a = max(0.0, min(1.0, banner["life"] * 2.0, (banner["max"] - banner["life"]) * 4.0))
        cx, y = SCREEN_W // 2, HUD_H + 70
        self.text(surf, banner["title"], self.f_h1, banner["color"], (cx, y), alpha=255 * a)
        if banner["sub"]:
            self.text(surf, banner["sub"], self.f_body, TEXT, (cx, y + 36), alpha=255 * a)

    def draw_debug_info(self, surf, g):
        ph = g.phantom
        lines = [f"[F1] A* DEBUG   seed {g.level.seed}",
                 f"A* expanded {len(ph.explored)} tiles -> path of {len(ph.path)} tiles",
                 f"heuristic: Manhattan distance   Phantom speed {ph.current_speed_for(g.player.cards):.0f}px/s "
                 f"(player {PLAYER_SPEED:.0f})"]
        for i, s in enumerate(lines):
            self.text(surf, s, self.f_small, (255, 190, 90), (10, SCREEN_H - 66 + i * 18), "midleft")

    def draw_astar_demo_overlay(self, surf, g):
        veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        veil.fill((2, 4, 10, 160))
        surf.blit(veil, (0, 0))
        cx = SCREEN_W // 2
        self.text(surf, "A* SEARCH — LIVE DEMO", self.f_h1, (120, 190, 255), (cx, 76))
        self.text(surf, "BLUE = explored   GOLD = frontier   GREEN = final shortest path", self.f_body, TEXT, (cx, 122))
        self.text(surf, "f(n) = g(n) + h(n)   |   g = cost so far   |   h = Manhattan estimate", self.f_body, CARD_COL, (cx, 154))
        if g.demo_done:
            msg = f"Search complete: {len(g.demo_expanded)} tiles expanded  •  {max(0, len(g.demo_path)-1)} steps in path"
            self.text(surf, msg, self.f_h2, (100, 255, 170), (cx, SCREEN_H - 80))
            self.text(surf, "F2 / ESC / ENTER to resume", self.f_body, TEXT, (cx, SCREEN_H - 45))
        else:
            self.text(surf, f"Expanding tile {g.demo_index} / {len(g.demo_steps)} …", self.f_h2, TEXT, (cx, SCREEN_H - 80))
            self.text(surf, "F2 / ESC to stop demo and resume", self.f_body, GREY, (cx, SCREEN_H - 45))

    # -- overlays ---------------------------------------------------------------------------
    def draw_pause(self, surf):
        veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 175))
        surf.blit(veil, (0, 0))
        cx, cy = SCREEN_W // 2, SCREEN_H // 2
        self.text(surf, "PAUSED", self.f_h1, TEXT, (cx, cy - 50))
        self.text(surf, "ESC / ENTER  resume", self.f_body, GREY, (cx, cy + 5))
        self.text(surf, "R  new maze       Q  main menu       M  mute", self.f_body, GREY, (cx, cy + 35))

    def draw_end(self, surf, g):
        k = min(1.0, g.end_timer / 0.8)
        veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(205 * k)))
        surf.blit(veil, (0, 0))
        if k < 0.4:
            return
        cx, cy = SCREEN_W // 2, SCREEN_H // 2
        if g.state == "won":
            self.text(surf, "YOU ESCAPED", self.f_title, EXIT_OPEN, (cx, cy - 90))
            self.text(surf, "The Phantom's howl fades behind you...", self.f_body, GREY, (cx, cy - 30))
            self.text(surf, f"Escape time: {g.time:.1f}s", self.f_h2, TEXT, (cx, cy + 15))
            if g.best_time is not None:
                tag = "  NEW BEST!" if g.new_best else ""
                self.text(surf, f"Best this session: {g.best_time:.1f}s{tag}", self.f_body, CARD_COL, (cx, cy + 52))
        else:
            self.text(surf, "CAUGHT", self.f_title, BLOOD, (cx, cy - 90))
            self.text(surf, "The Phantom found you in the dark.", self.f_body, GREY, (cx, cy - 30))
            self.text(surf, f"Survived {g.time:.1f}s   |   Cards: {g.player.cards}/{CARDS_REQUIRED}",
                      self.f_h2, TEXT, (cx, cy + 15))
        if int(g.end_timer * 2) % 2 == 0:
            self.text(surf, "R / ENTER  new maze", self.f_h2, TEXT, (cx, cy + 110))
        self.text(surf, "Q  main menu      ESC  quit", self.f_small, GREY, (cx, cy + 150))
