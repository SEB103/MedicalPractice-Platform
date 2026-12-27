"""Admin accent colour from the website's "Erscheinungsbild" setting (buttons and links in Wagtail)."""

import colorsys

from .models import Appearance

PALETTE_PRIMARY = {"waldgruen": "#356653", "pflaume": "#725271", "stahlblau": "#3d5e7c"}
# The website's dark-mode shades of the palettes (frontend/src/services/appearance.ts, standardPrimary).
PALETTE_PRIMARY_DARK = {"#356653": "#9fd1ba", "#725271": "#d9b5da", "#3d5e7c": "#aacce8"}
# Wagtail's dark theme: panels, header, page, inactive fields (--w-color-grey-800 to -500).
DARK_SURFACES = ("#1d1d1d", "#222222", "#262626", "#333333")
MIN_CONTRAST = 4.5  # WCAG AA for normal text: white button labels on the accent colour, links on the page


def _luminance(hex_colour: str) -> float:
    def channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hex_colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def contrast_with_white(hex_colour: str) -> float:
    return contrast(hex_colour, "#ffffff")


def _lighten(hex_colour: str, percent: int) -> str:
    channels = (int(hex_colour[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(c + (255 - c) * percent / 100):02x}" for c in channels)


def admin_accent(appearance: Appearance) -> str:
    """The palette's light-mode primary; a custom colour only if white text stays readable on it."""
    if appearance.palette == Appearance.Palette.CUSTOM:
        custom = appearance.custom_primary or ""
        if len(custom) == 7 and contrast_with_white(custom) >= MIN_CONTRAST:
            return custom.lower()
        return PALETTE_PRIMARY["waldgruen"]
    return PALETTE_PRIMARY.get(appearance.palette, PALETTE_PRIMARY["waldgruen"])


def admin_accent_dark(appearance: Appearance) -> str:
    """Links and outlined buttons in the dark theme: the accent, lightened until it is readable there."""
    accent = admin_accent(appearance)
    if accent in PALETTE_PRIMARY_DARK:
        return PALETTE_PRIMARY_DARK[accent]
    shades = (_lighten(accent, percent) for percent in range(101))
    return next(s for s in shades if all(contrast(s, surface) >= MIN_CONTRAST for surface in DARK_SURFACES))


def accent_css(hex_colour: str, dark_colour: str) -> str:
    """Filled buttons keep the accent in both themes (white label); only text and outlines change."""
    r, g, b = (int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    dark = (
        f"--w-color-text-link-default:{dark_colour};"
        f"--w-color-text-link-hover:{_lighten(dark_colour, 40)};"
        f"--w-color-text-button-outline-default:{dark_colour};"
        f"--w-color-text-button-outline-hover:{dark_colour};"
        f"--w-color-border-button-outline-default:{dark_colour};"
        f"--w-color-border-button-outline-hover:{dark_colour};"
        # Selected-entries counter of the bulk actions bar.
        f"--w-color-secondary-100:{dark_colour};"
    )
    # Wagtail draws the outline with the filled button's colour, and a white tick on the (now light) switch.
    # :where() keeps the specificity low, so warning, disabled and message buttons stay as they are.
    rules = (
        ":where({theme}) .button.button-secondary{{border-color:var(--w-color-border-button-outline-default)}}"
        "{theme} .switch__icon{{color:var(--w-color-surface-page)}}"
    )
    return (
        ":root{"
        f"--w-color-secondary-hue:{hue * 360:.1f};"
        f"--w-color-secondary-saturation:{saturation * 100:.1f}%;"
        f"--w-color-secondary-lightness:{lightness * 100:.1f}%;"
        "}"
        f".w-theme-dark{{{dark}}}{rules.format(theme='.w-theme-dark')}"
        f"@media (prefers-color-scheme:dark){{.w-theme-system{{{dark}}}{rules.format(theme='.w-theme-system')}}}"
    )
