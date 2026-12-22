"""Admin accent colour from the website's "Erscheinungsbild" setting (buttons and links in Wagtail)."""

import colorsys

from .models import Appearance

PALETTE_PRIMARY = {"waldgruen": "#356653", "pflaume": "#725271", "stahlblau": "#3d5e7c"}
MIN_CONTRAST = 4.5  # WCAG AA for normal text: white button labels on the accent colour


def _luminance(hex_colour: str) -> float:
    def channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hex_colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_with_white(hex_colour: str) -> float:
    return 1.05 / (_luminance(hex_colour) + 0.05)


def admin_accent(appearance: Appearance) -> str:
    """The palette's light-mode primary; a custom colour only if white text stays readable on it."""
    if appearance.palette == Appearance.Palette.CUSTOM:
        custom = appearance.custom_primary or ""
        if len(custom) == 7 and contrast_with_white(custom) >= MIN_CONTRAST:
            return custom.lower()
        return PALETTE_PRIMARY["waldgruen"]
    return PALETTE_PRIMARY.get(appearance.palette, PALETTE_PRIMARY["waldgruen"])


def accent_css(hex_colour: str) -> str:
    r, g, b = (int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    return (
        ":root{"
        f"--w-color-secondary-hue:{hue * 360:.1f};"
        f"--w-color-secondary-saturation:{saturation * 100:.1f}%;"
        f"--w-color-secondary-lightness:{lightness * 100:.1f}%;"
        "}"
    )
