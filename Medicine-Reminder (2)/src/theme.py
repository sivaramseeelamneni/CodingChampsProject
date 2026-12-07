"""Design tokens for Medicine Reminder."""
import flet as ft

SEED = "#1678B8"
NAVY = "#123A63"
TEAL = "#13A89E"
PALE_BLUE = "#EAF5FC"
PALE_TEAL = "#E7F7F4"
SURFACE = "#FFFFFF"

class Space:
    XS = 4
    S = 8
    M = 12
    L = 16
    XL = 24
    XXL = 32

class Radius:
    S = 10
    M = 16
    L = 22

class Text:
    DISPLAY = ft.TextThemeStyle.DISPLAY_SMALL
    TITLE = ft.TextThemeStyle.TITLE_MEDIUM
    BODY = ft.TextThemeStyle.BODY_MEDIUM
    LABEL = ft.TextThemeStyle.LABEL_MEDIUM

MAX_CONTENT_WIDTH = 760
COMPACT_BREAKPOINT = 640

def build_theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=SEED, use_material3=True)

def build_dark_theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=SEED, use_material3=True)
