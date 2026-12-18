"""Material-inspired dark and light themes for the Python Android Calculator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    name: str
    bg: tuple[float, float, float, float]
    display_bg: tuple[float, float, float, float]
    surface_alt: tuple[float, float, float, float]
    text_primary: tuple[float, float, float, float]
    text_secondary: tuple[float, float, float, float]
    text_error: tuple[float, float, float, float]
    btn_digit_bg: tuple[float, float, float, float]
    btn_digit_fg: tuple[float, float, float, float]
    btn_op_bg: tuple[float, float, float, float]
    btn_op_fg: tuple[float, float, float, float]
    btn_func_bg: tuple[float, float, float, float]
    btn_func_fg: tuple[float, float, float, float]
    btn_clear_bg: tuple[float, float, float, float]
    btn_clear_fg: tuple[float, float, float, float]
    btn_equals_bg: tuple[float, float, float, float]
    btn_equals_fg: tuple[float, float, float, float]
    chip_bg: tuple[float, float, float, float]
    chip_active_bg: tuple[float, float, float, float]
    chip_fg: tuple[float, float, float, float]
    chip_active_fg: tuple[float, float, float, float]
    divider: tuple[float, float, float, float]


def _rgba(hex_color: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16) / 255.0
    g = int(hex_color[2:4], 16) / 255.0
    b = int(hex_color[4:6], 16) / 255.0
    return (r, g, b, alpha)


DARK_THEME = ThemePalette(
    name="dark",
    bg=_rgba("#111318"),
    display_bg=_rgba("#1B1F27"),
    surface_alt=_rgba("#232833"),
    text_primary=_rgba("#F1F3F9"),
    text_secondary=_rgba("#9AA3B5"),
    text_error=_rgba("#FF7B7B"),
    btn_digit_bg=_rgba("#1E232D"),
    btn_digit_fg=_rgba("#F1F3F9"),
    btn_op_bg=_rgba("#2B3B55"),
    btn_op_fg=_rgba("#B8D4FF"),
    btn_func_bg=_rgba("#262B36"),
    btn_func_fg=_rgba("#CBD5E8"),
    btn_clear_bg=_rgba("#4A2B36"),
    btn_clear_fg=_rgba("#FFD6E0"),
    btn_equals_bg=_rgba("#4D8EFF"),
    btn_equals_fg=_rgba("#081426"),
    chip_bg=_rgba("#1E232D"),
    chip_active_bg=_rgba("#314B73"),
    chip_fg=_rgba("#A8B2C5"),
    chip_active_fg=_rgba("#E5F0FF"),
    divider=_rgba("#2B313E"),
)

LIGHT_THEME = ThemePalette(
    name="light",
    bg=_rgba("#F4F6FA"),
    display_bg=_rgba("#E6ECF5"),
    surface_alt=_rgba("#DCE4F0"),
    text_primary=_rgba("#131821"),
    text_secondary=_rgba("#596375"),
    text_error=_rgba("#C93535"),
    btn_digit_bg=_rgba("#FFFFFF"),
    btn_digit_fg=_rgba("#131821"),
    btn_op_bg=_rgba("#D6E4FF"),
    btn_op_fg=_rgba("#113E82"),
    btn_func_bg=_rgba("#E2E8F2"),
    btn_func_fg=_rgba("#243042"),
    btn_clear_bg=_rgba("#FAD8DF"),
    btn_clear_fg=_rgba("#6E172B"),
    btn_equals_bg=_rgba("#2B6CE6"),
    btn_equals_fg=_rgba("#FFFFFF"),
    chip_bg=_rgba("#E4EAF3"),
    chip_active_bg=_rgba("#2B6CE6"),
    chip_fg=_rgba("#414C5E"),
    chip_active_fg=_rgba("#FFFFFF"),
    divider=_rgba("#CFD7E3"),
)

THEMES: dict[str, ThemePalette] = {
    "dark": DARK_THEME,
    "light": LIGHT_THEME,
}
