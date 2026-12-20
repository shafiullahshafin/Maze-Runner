"""Colour themes. Every drawable reads its colours from the active theme.

The palettes follow a restrained, flat style: neutral surfaces, a single
accent colour for interactive elements, and saturated colour reserved for
gameplay objects that must stand out (snake, food, hazards).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    bg_top: tuple
    bg_bottom: tuple
    panel: tuple
    panel_border: tuple
    button: tuple
    text: tuple
    text_dim: tuple
    text_dark: tuple      # text drawn on top of the accent colour
    accent: tuple
    accent2: tuple        # secondary accent (title highlight, subtle states)
    snake_head: tuple
    snake_tail: tuple
    food: tuple
    gold: tuple
    wall: tuple
    wall_edge: tuple
    danger: tuple
    portal: tuple
    success: tuple = (63, 185, 120)
    grid: tuple = (255, 255, 255)
    grid_alpha: int = 6
    vignette: int = 120
    light: bool = False


THEMES = {
    "Midnight": Theme(
        "Midnight",
        bg_top=(15, 17, 22), bg_bottom=(11, 13, 17),
        panel=(22, 25, 32), panel_border=(46, 52, 64), button=(30, 34, 43),
        text=(232, 235, 240), text_dim=(139, 147, 161), text_dark=(255, 255, 255),
        accent=(56, 132, 255), accent2=(56, 132, 255),
        snake_head=(102, 212, 140), snake_tail=(36, 128, 88),
        food=(232, 84, 84), gold=(240, 180, 41),
        wall=(34, 39, 50), wall_edge=(64, 73, 90),
        danger=(232, 84, 84), portal=(150, 128, 245),
    ),
    "Graphite": Theme(
        "Graphite",
        bg_top=(28, 29, 31), bg_bottom=(22, 23, 25),
        panel=(36, 37, 40), panel_border=(60, 62, 66), button=(44, 46, 50),
        text=(236, 236, 236), text_dim=(150, 152, 156), text_dark=(18, 18, 18),
        accent=(46, 204, 138), accent2=(46, 204, 138),
        snake_head=(140, 220, 120), snake_tail=(60, 140, 80),
        food=(236, 96, 80), gold=(238, 186, 52),
        wall=(48, 50, 54), wall_edge=(84, 87, 93),
        danger=(236, 96, 80), portal=(110, 170, 255),
    ),
    "Daylight": Theme(
        "Daylight",
        bg_top=(246, 247, 249), bg_bottom=(236, 238, 242),
        panel=(255, 255, 255), panel_border=(214, 218, 225), button=(242, 244, 247),
        text=(24, 29, 38), text_dim=(96, 105, 120), text_dark=(255, 255, 255),
        accent=(37, 99, 235), accent2=(37, 99, 235),
        snake_head=(40, 170, 96), snake_tail=(22, 112, 72),
        food=(220, 52, 52), gold=(214, 150, 0),
        wall=(203, 209, 219), wall_edge=(160, 169, 184),
        danger=(220, 52, 52), portal=(124, 58, 237),
        success=(22, 150, 90), grid=(0, 0, 0), grid_alpha=8, vignette=0, light=True,
    ),
    "High Contrast": Theme(
        "High Contrast",
        bg_top=(0, 0, 0), bg_bottom=(0, 0, 0),
        panel=(12, 12, 12), panel_border=(210, 210, 210), button=(24, 24, 24),
        text=(255, 255, 255), text_dim=(205, 205, 205), text_dark=(0, 0, 0),
        accent=(255, 214, 10), accent2=(255, 214, 10),
        snake_head=(64, 196, 255), snake_tail=(24, 120, 220),   # blue/orange: colour-blind safe
        food=(255, 140, 0), gold=(255, 236, 120),
        wall=(70, 70, 70), wall_edge=(235, 235, 235),
        danger=(255, 96, 64), portal=(230, 120, 255),
        success=(64, 220, 140), grid_alpha=10, vignette=0,
    ),
}

THEME_NAMES = list(THEMES)
DEFAULT_THEME = "Midnight"


def get_theme(name):
    return THEMES.get(name, THEMES[DEFAULT_THEME])
