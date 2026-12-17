"""Tunable constants for PHANTOM. Change values here to rebalance the game."""

# --- Window / world ----------------------------------------------------------
TILE = 32
MAZE_W, MAZE_H = 31, 21            # must be odd numbers
HUD_H = 44
WORLD_W, WORLD_H = MAZE_W * TILE, MAZE_H * TILE
SCREEN_W, SCREEN_H = WORLD_W, WORLD_H + HUD_H
FPS = 60
FONT_NAMES = "consolas,menlo,dejavusansmono,couriernew,monospace"

# --- Procedural generation ---------------------------------------------------
EXTRA_OPENINGS = 28                # walls removed after carving, to create loops
CARDS_REQUIRED = 3
CARD_MIN_START_DIST = 8            # path steps from the player's start
CARD_SPACING = 12                  # preferred minimum spacing between cards
CARD_MIN_PHANTOM_DIST = 10         # path steps between any card and the Phantom's spawn
PHANTOM_MIN_START_DIST = 20        # path steps between Phantom spawn and player
MAX_GENERATION_ATTEMPTS = 50

# --- Player ------------------------------------------------------------------
PLAYER_SIZE = 18
PLAYER_SPEED = 150.0               # pixels / second
PLAYER_ACCEL = 1300.0              # smooth start
PLAYER_FRICTION = 1800.0           # smooth stop
COLLECT_RADIUS = 16                # pixels from a card / exit centre

# --- Phantom -----------------------------------------------------------------
PHANTOM_BASE_SPEED = 95.0          # speed with 0 cards
PHANTOM_SPEED_PER_CARD = 0.14      # +14% per card -> 95, 108, 122, 135 px/s
PHANTOM_GRACE = 4.0                # seconds asleep at the start
PHANTOM_REPLAN_INTERVAL = 0.12     # re-run A* this often even between tiles
CATCH_DISTANCE = 20                # pixels

# --- Atmosphere --------------------------------------------------------------
AMBIENT_DARKNESS = 241             # 0-255 alpha of the darkness layer
DANGER_RANGE_TILES = 8             # Phantom closer than this -> heartbeat/flicker

# --- Colours -----------------------------------------------------------------
BLACK = (0, 0, 0)
TEXT = (225, 225, 232)
GREY = (120, 122, 136)
CARD_COL = (255, 205, 60)
BLOOD = (190, 28, 44)
EXIT_LOCKED = (170, 44, 44)
EXIT_OPEN = (70, 235, 130)
PLAYER_COL = (140, 210, 255)
