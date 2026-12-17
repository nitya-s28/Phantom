"""Atmosphere helpers: light/glow textures, fog, vignette, particles, floating text.
All textures are generated once at start-up and re-used every frame (fast)."""
import math
import random

import pygame


# ----------------------------------------------------------------------------
# Radial textures
# ----------------------------------------------------------------------------
def radial_glow(radius, color, strength=1.0, power=2.0):
    """Black surface with a coloured soft glow. Blit with BLEND_RGB_ADD to light things up."""
    surf = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -1 if radius <= 90 else -2):
        f = (1 - r / radius) ** power * strength
        c = tuple(min(255, int(ch * f)) for ch in color)
        pygame.draw.circle(surf, c, (radius, radius), r)
    return surf


def radial_hole(radius, gain=1.5, power=1.0):
    """Alpha texture that is opaque in the middle. Blit with BLEND_RGBA_SUB on the
    darkness layer to cut a soft-edged hole in it (a light source)."""
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for r in range(radius, 0, -1 if radius <= 90 else -2):
        a = int(255 * min(1.0, (1 - r / radius) ** power * gain))
        pygame.draw.circle(surf, (0, 0, 0, a), (radius, radius), r)
    return surf


class LightKit:
    """All pre-rendered light textures used by the lighting pass."""
    PLAYER_RADII = (112, 120, 128, 136, 144, 152, 160)    # flashlight sizes (flicker)
    CARD_RADII = (30, 34, 38, 42)                         # pulsing card glow
    EXIT_RADII = (46, 50, 54, 58)

    def __init__(self):
        self.player_holes = [radial_hole(r, 1.5) for r in self.PLAYER_RADII]
        self.player_glow = radial_glow(125, (125, 105, 70), 0.55, 2.0)   # warm lamp tint
        self.card_holes = [radial_hole(r, 1.8) for r in self.CARD_RADII]
        self.card_glows = [radial_glow(r, (255, 200, 50), 1.0, 1.5) for r in self.CARD_RADII]
        self.exit_holes = [radial_hole(r, 1.8) for r in self.EXIT_RADII]
        self.exit_glow_locked = [radial_glow(r, (210, 40, 40), 0.9, 1.5) for r in self.EXIT_RADII]
        self.exit_glow_open = [radial_glow(r, (60, 255, 130), 1.0, 1.4) for r in self.EXIT_RADII]
        self.eye_glows = [radial_glow(20, (255, 30, 30), s, 1.4) for s in (0.3, 0.55, 0.8, 1.0)]


# ----------------------------------------------------------------------------
# Fog (two slowly drifting, tileable layers)
# ----------------------------------------------------------------------------
def make_fog_texture(size, rng):
    tex = pygame.Surface((size, size), pygame.SRCALPHA)
    for _ in range(28):
        r = rng.randint(50, 110)
        x, y = rng.randrange(size), rng.randrange(size)
        blob = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        peak = rng.randint(9, 17)
        for rr in range(r, 0, -2):
            pygame.draw.circle(blob, (120, 132, 156, int(peak * (1 - rr / r))), (r, r), rr)
        for ox in (-size, 0, size):                       # wrap so the texture tiles
            for oy in (-size, 0, size):
                tex.blit(blob, (x - r + ox, y - r + oy))
    return tex


def _blit_tiled(dst, tex, ox, oy):
    tw, th = tex.get_size()
    ox, oy = ox % tw, oy % th
    for x in range(int(ox) - tw, dst.get_width(), tw):
        for y in range(int(oy) - th, dst.get_height(), th):
            dst.blit(tex, (x, y))


def draw_fog(dst, tex, t):
    _blit_tiled(dst, tex, t * 14, t * 5)
    _blit_tiled(dst, tex, -t * 9 + 200, t * 11 + 90)


def make_vignette(size, color, max_alpha, power):
    """Screen-edge darkening (or tint) texture, built small then smooth-scaled."""
    sw, sh = 64, 44
    small = pygame.Surface((sw, sh), pygame.SRCALPHA)
    for y in range(sh):
        for x in range(sw):
            d = math.hypot((x / (sw - 1) - 0.5) * 2, (y / (sh - 1) - 0.5) * 2) / 1.2
            small.set_at((x, y), (*color, int(max_alpha * min(1.0, d ** power))))
    return pygame.transform.smoothscale(small, size)


# ----------------------------------------------------------------------------
# Particles / floating text / flashes
# ----------------------------------------------------------------------------
class ParticleSystem:
    def __init__(self):
        self.items = []                                   # [x, y, vx, vy, life, max_life, color, size]

    def burst(self, x, y, color, n=26, speed=130):
        for _ in range(n):
            a, s = random.uniform(0, math.tau), random.uniform(speed * 0.3, speed)
            life = random.uniform(0.4, 0.9)
            self.items.append([x, y, math.cos(a) * s, math.sin(a) * s, life, life, color,
                               random.uniform(2, 4)])

    def update(self, dt):
        for p in self.items:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= 0.96
            p[3] *= 0.96
            p[4] -= dt
        self.items = [p for p in self.items if p[4] > 0]

    def draw(self, surf):
        for x, y, _, _, life, max_life, color, size in self.items:
            pygame.draw.circle(surf, color, (int(x), int(y)), max(1, int(size * life / max_life)))


class FloatingText:
    def __init__(self, text, x, y, color, life=1.4):
        self.text, self.x, self.y, self.color = text, x, y, color
        self.life = self.max_life = life

    def update(self, dt):
        self.life -= dt
        self.y -= 28 * dt

    def draw(self, surf, font):
        img = font.render(self.text, True, self.color)
        img.set_alpha(int(255 * max(0.0, min(1.0, self.life / self.max_life * 1.5))))
        surf.blit(img, img.get_rect(center=(self.x, self.y)))
