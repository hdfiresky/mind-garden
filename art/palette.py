"""Mind Garden palette.

One family for every asset: warm ink outlines, moonlit teal shadows, lantern
warmth. Lanes may import these ramps but must not edit this file.
"""

from artkit import ramp

# Core ink / paper
INK = "#241b2f"
INK_SOFT = "#3b2f4a"
PAPER = "#f4ead8"
PAPER_DIM = "#cfc3b4"
SHADOW = "#00000055"  # the one allowed semi-transparent colour

# Night sky / atmosphere
SKY_TOP = "#14152e"
SKY_MID = "#232447"
SKY_LOW = "#3b3763"
MOON = "#f7e8bd"
STAR = "#fff6dc"
MIST = "#5a5680"

# Land
FAR = ramp("#3a3c68", 5)
NEAR = ramp("#233a3c", 5)
GRASS = ramp("#557d52", 5)
LEAF = ramp("#6faf6a", 5)
SOIL = ramp("#6b4a3a", 5)
WOOD = ramp("#8a5630", 5)
STONE = ramp("#7c8394", 5)
WATER = ramp("#3f7f8c", 5)

# Warm light
GOLD = ramp("#f2c96b", 5)
GLOW = ramp("#8fe3d0", 5)  # guide spirit / focus aura

# Skill families
MEMORY = ramp("#9a7bd6", 5)  # violet - recall
MATCH = ramp("#6fbf8c", 5)   # mint - pairing
FOCUS = ramp("#f0a95c", 5)   # amber - attention

# Soft error (never a punishing red)
CLAY = ramp("#d4736a", 5)

# UI surfaces
NIGHT = ramp("#2b2a4a", 5)
