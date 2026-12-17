"""Player input: turns the keyboard state into a movement direction."""
import pygame

LEFT = (pygame.K_a, pygame.K_LEFT)
RIGHT = (pygame.K_d, pygame.K_RIGHT)
UP = (pygame.K_w, pygame.K_UP)
DOWN = (pygame.K_s, pygame.K_DOWN)


def read_movement():
    """Return (dx, dy) in the range -1..1. Diagonals are normalised so moving
    diagonally is not faster than moving straight."""
    keys = pygame.key.get_pressed()
    dx = int(any(keys[k] for k in RIGHT)) - int(any(keys[k] for k in LEFT))
    dy = int(any(keys[k] for k in DOWN)) - int(any(keys[k] for k in UP))
    if dx and dy:
        return dx * 0.70710678, dy * 0.70710678
    return float(dx), float(dy)
