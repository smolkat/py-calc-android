"""Pure-Python Kivy custom widgets for the Android Calculator UI (no .kv files)."""

from __future__ import annotations

from typing import Callable

from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label


def _blend(
    color: tuple[float, float, float, float],
    factor: float,
) -> tuple[float, float, float, float]:
    """Slightly brighten or darken an RGBA color for touch feedback."""
    r, g, b, a = color
    return (
        min(1.0, max(0.0, r * factor)),
        min(1.0, max(0.0, g * factor)),
        min(1.0, max(0.0, b * factor)),
        a,
    )


class RoundedButton(ButtonBehavior, BoxLayout):
    """Tactile rounded-pill button drawn purely via Kivy canvas instructions."""

    def __init__(
        self,
        text: str = "",
        role: str = "digit",
        font_size: float | None = None,
        bold: bool = False,
        on_tap: Callable[[str], None] | None = None,
        pill_radius: float | None = None,
        **kwargs,
    ) -> None:
        super().__init__(orientation="vertical", **kwargs)
        self.role = role
        self.value = text
        self._on_tap = on_tap
        self._pill_radius = pill_radius
        self._base_bg: tuple[float, float, float, float] = (0.2, 0.2, 0.2, 1.0)
        self._fg: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
        self._pressed = False

        self.label = Label(
            text=text,
            font_size=font_size if font_size is not None else sp(24),
            bold=bold,
            halign="center",
            valign="middle",
        )
        self.label.bind(size=self._sync_label_text_size)
        self.add_widget(self.label)

        with self.canvas.before:
            self._bg_color_instr = Color(*self._base_bg)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(24)])

        self.bind(pos=self._update_canvas, size=self._update_canvas)

    def _sync_label_text_size(self, instance: Label, size: tuple[float, float]) -> None:
        instance.text_size = size

    def apply_colors(
        self,
        bg: tuple[float, float, float, float],
        fg: tuple[float, float, float, float],
    ) -> None:
        self._base_bg = bg
        self._fg = fg
        self.label.color = fg
        self._refresh_bg()

    def _refresh_bg(self) -> None:
        if self._pressed:
            # Darken light buttons or brighten dark buttons on press.
            luminance = (
                0.299 * self._base_bg[0]
                + 0.587 * self._base_bg[1]
                + 0.114 * self._base_bg[2]
            )
            factor = 0.86 if luminance > 0.5 else 1.28
            self._bg_color_instr.rgba = _blend(self._base_bg, factor)
        else:
            self._bg_color_instr.rgba = self._base_bg

    def _update_canvas(self, *args) -> None:
        radius = (
            self._pill_radius
            if self._pill_radius is not None
            else min(self.width, self.height) * 0.48
        )
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [radius]

    def on_press(self) -> None:
        self._pressed = True
        self._refresh_bg()

    def on_release(self) -> None:
        self._pressed = False
        self._refresh_bg()
        if self._on_tap is not None:
            self._on_tap(self.value)


class BackspaceButton(RoundedButton):
    """Rounded button with a crisp vector-drawn backspace icon."""

    def __init__(self, on_tap: Callable[[str], None] | None = None, **kwargs) -> None:
        super().__init__(text="", role="func", on_tap=on_tap, **kwargs)
        with self.canvas.after:
            self._icon_color = Color(1, 1, 1, 1)
            self._outline = Line(points=[], width=dp(1.8), close=True, joint="round")
            self._cross_a = Line(points=[], width=dp(1.8), cap="round")
            self._cross_b = Line(points=[], width=dp(1.8), cap="round")
        self.bind(pos=self._update_icon, size=self._update_icon)

    def apply_colors(
        self,
        bg: tuple[float, float, float, float],
        fg: tuple[float, float, float, float],
    ) -> None:
        super().apply_colors(bg, fg)
        self._icon_color.rgba = fg

    def _update_icon(self, *args) -> None:
        cx, cy = self.center_x, self.center_y
        w = min(self.width, self.height) * 0.36
        h = w * 0.68
        tip_x = cx - w * 0.58
        left_x = cx - w * 0.20
        right_x = cx + w * 0.58
        top_y = cy + h * 0.50
        bot_y = cy - h * 0.50

        self._outline.points = [
            tip_x, cy,
            left_x, top_y,
            right_x, top_y,
            right_x, bot_y,
            left_x, bot_y,
        ]
        x_cx = (left_x + right_x) * 0.52
        d = h * 0.25
        self._cross_a.points = [x_cx - d, cy - d, x_cx + d, cy + d]
        self._cross_b.points = [x_cx - d, cy + d, x_cx + d, cy - d]


class ChipButton(RoundedButton):
    """Compact pill chip for top bar toggles (DEG/RAD, SCI, HIST, THEME)."""

    def __init__(self, text: str, on_tap: Callable[[str], None] | None = None, **kwargs) -> None:
        super().__init__(
            text=text,
            role="chip",
            font_size=sp(12),
            bold=True,
            on_tap=on_tap,
            pill_radius=dp(14),
            **kwargs,
        )
        self.active = False

    def set_text(self, text: str) -> None:
        self.value = text
        self.label.text = text


class HistoryItemCard(ButtonBehavior, BoxLayout):
    """Clickable history card showing expression and evaluated result."""

    def __init__(
        self,
        expression: str,
        result: str,
        on_select: Callable[[str, str], None],
        **kwargs,
    ) -> None:
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=dp(68),
            padding=(dp(14), dp(8)),
            spacing=dp(2),
            **kwargs,
        )
        self.expression = expression
        self.result = result
        self._on_select = on_select
        self._base_bg: tuple[float, float, float, float] = (0.2, 0.2, 0.2, 1.0)
        self._pressed = False

        self.expr_label = Label(
            text=expression,
            font_size=sp(14),
            halign="right",
            valign="middle",
            shorten=True,
            shorten_from="left",
        )
        self.expr_label.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))

        self.res_label = Label(
            text=f"= {result}",
            font_size=sp(20),
            bold=True,
            halign="right",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        self.res_label.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))

        self.add_widget(self.expr_label)
        self.add_widget(self.res_label)

        with self.canvas.before:
            self._bg_color = Color(*self._base_bg)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
        self.bind(pos=self._update_rect, size=self._update_rect)

    def apply_colors(
        self,
        bg: tuple[float, float, float, float],
        expr_fg: tuple[float, float, float, float],
        res_fg: tuple[float, float, float, float],
    ) -> None:
        self._base_bg = bg
        self._bg_color.rgba = bg
        self.expr_label.color = expr_fg
        self.res_label.color = res_fg

    def _update_rect(self, *args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    def on_press(self) -> None:
        self._pressed = True
        self._bg_color.rgba = _blend(self._base_bg, 1.18)

    def on_release(self) -> None:
        self._pressed = False
        self._bg_color.rgba = self._base_bg
        self._on_select(self.expression, self.result)
