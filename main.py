"""Pure-Python Kivy Android Calculator application (zero .kv files)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.utils import platform

from controller import CalculatorController, HistoryEntry
from theme import THEMES, ThemePalette
from widgets import BackspaceButton, ChipButton, HistoryItemCard, RoundedButton

_MAIN_KEYPAD_ROWS: list[list[tuple[str, str]]] = [
    [("AC", "clear"), ("( )", "func"), ("%", "func"), ("÷", "op")],
    [("7", "digit"), ("8", "digit"), ("9", "digit"), ("×", "op")],
    [("4", "digit"), ("5", "digit"), ("6", "digit"), ("−", "op")],
    [("1", "digit"), ("2", "digit"), ("3", "digit"), ("+", "op")],
    [("0", "digit"), (".", "digit"), ("BACKSPACE", "func"), ("=", "equals")],
]

_SCI_KEYPAD_ROWS: list[list[tuple[str, str]]] = [
    [("sin", "func"), ("cos", "func"), ("tan", "func"), ("log", "func"), ("ln", "func")],
    [("asin", "func"), ("acos", "func"), ("atan", "func"), ("√", "func"), ("^", "func")],
    [("(", "func"), (")", "func"), ("π", "func"), ("e", "func"), ("!", "func")],
]

_KEY_MAP: dict[str, str] = {
    "+": "+",
    "-": "−",
    "*": "×",
    "/": "÷",
    "^": "^",
    "%": "%",
    "(": "(",
    ")": ")",
    "!": "!",
    ".": ".",
    "=": "=",
}


class AndroidCalculatorApp(App):
    """Material-inspired scientific calculator built 100% in Python with Kivy."""

    title = "PyCalc"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.controller = CalculatorController()
        self._keypad_buttons: list[RoundedButton] = []
        self._sci_buttons: list[RoundedButton] = []
        self._history_cards: list[HistoryItemCard] = []

    def build(self) -> BoxLayout:
        if platform not in ("android", "ios") and os.environ.get("CALC_NO_RESIZE") != "1":
            Window.size = (400, 820)
            Window.minimum_width = 320
            Window.minimum_height = 560

        self._load_state()

        self.root_layout = BoxLayout(
            orientation="vertical",
            padding=(dp(14), dp(14), dp(14), dp(14)),
            spacing=dp(10),
        )

        # Top action bar
        self.top_bar = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(36),
            spacing=dp(8),
        )
        self.deg_chip = ChipButton(
            text=self.controller.angle_mode,
            size_hint=(None, 1),
            width=dp(58),
            on_tap=self._on_toggle_angle,
        )
        self.sci_chip = ChipButton(
            text="SCI",
            size_hint=(None, 1),
            width=dp(56),
            on_tap=self._on_toggle_sci,
        )
        self.hist_chip = ChipButton(
            text="HIST",
            size_hint=(None, 1),
            width=dp(62),
            on_tap=self._on_toggle_history,
        )
        self.theme_chip = ChipButton(
            text=self._theme_chip_label(),
            size_hint=(None, 1),
            width=dp(68),
            on_tap=self._on_toggle_theme,
        )

        self.top_bar.add_widget(self.deg_chip)
        self.top_bar.add_widget(self.sci_chip)
        self.top_bar.add_widget(Widget())
        self.top_bar.add_widget(self.hist_chip)
        self.top_bar.add_widget(self.theme_chip)
        self.root_layout.add_widget(self.top_bar)

        # Display card
        self.display_card = BoxLayout(
            orientation="vertical",
            size_hint_y=0.28,
            padding=(dp(18), dp(14), dp(18), dp(14)),
            spacing=dp(4),
        )
        with self.display_card.canvas.before:
            self._display_bg_color = Color(0.1, 0.1, 0.1, 1)
            self._display_bg_rect = RoundedRectangle(
                pos=self.display_card.pos,
                size=self.display_card.size,
                radius=[dp(24)],
            )
        self.display_card.bind(pos=self._sync_display_rect, size=self._sync_display_rect)

        self.expr_scroll = ScrollView(
            size_hint=(1, 0.65),
            do_scroll_x=True,
            do_scroll_y=False,
            bar_width=dp(2),
            bar_inactive_color=(0, 0, 0, 0),
        )
        self.expr_row = BoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
        )
        self.expr_spacer = Widget(size_hint_x=1)
        self.expr_label = Label(
            text="0",
            font_size=sp(44),
            bold=True,
            size_hint=(None, 1),
        )
        self.expr_label.bind(texture_size=self._sync_expr_width)
        self.expr_scroll.bind(width=self._sync_expr_width)
        self.expr_row.add_widget(self.expr_spacer)
        self.expr_row.add_widget(self.expr_label)
        self.expr_scroll.add_widget(self.expr_row)

        self.preview_label = Label(
            text="",
            font_size=sp(22),
            halign="right",
            valign="middle",
            size_hint=(1, 0.35),
            shorten=True,
            shorten_from="left",
        )
        self.preview_label.bind(
            size=lambda inst, sz: setattr(inst, "text_size", sz)
        )

        self.display_card.add_widget(self.expr_scroll)
        self.display_card.add_widget(self.preview_label)
        self.root_layout.add_widget(self.display_card)

        # Body container (holds either keypad + optional scientific grid, OR history panel)
        self.body_container = BoxLayout(
            orientation="vertical",
            size_hint_y=0.72,
            spacing=dp(10),
        )
        self.root_layout.add_widget(self.body_container)

        self.sci_grid = self._build_sci_grid()
        self.main_grid = self._build_main_grid()
        self.history_panel = self._build_history_panel()

        Window.bind(on_key_down=self._on_key_down)

        self._rebuild_body()
        self._apply_theme()
        self._refresh_display()
        return self.root_layout

    def _build_sci_grid(self) -> GridLayout:
        grid = GridLayout(
            cols=5,
            rows=3,
            spacing=dp(8),
            size_hint_y=0.40,
        )
        for row in _SCI_KEYPAD_ROWS:
            for token, role in row:
                btn = RoundedButton(
                    text=token,
                    role=role,
                    font_size=sp(15),
                    bold=True,
                    pill_radius=dp(16),
                    on_tap=self._on_button_tap,
                )
                self._sci_buttons.append(btn)
                grid.add_widget(btn)
        return grid

    def _build_main_grid(self) -> GridLayout:
        grid = GridLayout(
            cols=4,
            rows=5,
            spacing=dp(10),
            size_hint_y=1.0,
        )
        for row in _MAIN_KEYPAD_ROWS:
            for token, role in row:
                if token == "BACKSPACE":
                    btn: RoundedButton = BackspaceButton(
                        on_tap=lambda _: self._on_button_tap("BACKSPACE")
                    )
                else:
                    btn = RoundedButton(
                        text=token,
                        role=role,
                        font_size=sp(26) if role in {"digit", "op", "equals"} else sp(20),
                        bold=(role in {"op", "equals", "clear"}),
                        on_tap=self._on_button_tap,
                    )
                self._keypad_buttons.append(btn)
                grid.add_widget(btn)
        return grid

    def _build_history_panel(self) -> BoxLayout:
        panel = BoxLayout(orientation="vertical", spacing=dp(8))

        header = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(36))
        self.history_title = Label(
            text="Calculation History",
            font_size=sp(16),
            bold=True,
            halign="left",
            valign="middle",
        )
        self.history_title.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        self.clear_hist_chip = ChipButton(
            text="CLEAR",
            size_hint=(None, 1),
            width=dp(72),
            on_tap=self._on_clear_history,
        )
        header.add_widget(self.history_title)
        header.add_widget(self.clear_hist_chip)
        panel.add_widget(header)

        self.history_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        self.history_list = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
            padding=(0, dp(4)),
        )
        self.history_list.bind(minimum_height=self.history_list.setter("height"))
        self.history_scroll.add_widget(self.history_list)
        panel.add_widget(self.history_scroll)
        return panel

    def _rebuild_body(self) -> None:
        self.body_container.clear_widgets()
        if self.controller.history_open:
            self._populate_history_list()
            self.body_container.add_widget(self.history_panel)
        else:
            if self.controller.sci_open:
                self.sci_grid.size_hint_y = 0.36
                self.main_grid.size_hint_y = 0.64
                self.body_container.add_widget(self.sci_grid)
            else:
                self.main_grid.size_hint_y = 1.0
            self.body_container.add_widget(self.main_grid)

        self.sci_chip.active = self.controller.sci_open
        self.hist_chip.active = self.controller.history_open
        self._apply_chip_colors(self._current_theme())

    def _populate_history_list(self) -> None:
        self.history_list.clear_widgets()
        self._history_cards.clear()
        theme = self._current_theme()

        if not self.controller.history:
            empty_label = Label(
                text="No calculations yet",
                font_size=sp(15),
                color=theme.text_secondary,
                size_hint_y=None,
                height=dp(120),
            )
            self.history_list.add_widget(empty_label)
            return

        for entry in self.controller.history:
            card = HistoryItemCard(
                expression=entry.expression,
                result=entry.result,
                on_select=lambda expr, res, e=entry: self._on_select_history(e),
            )
            card.apply_colors(theme.surface_alt, theme.text_secondary, theme.text_primary)
            self._history_cards.append(card)
            self.history_list.add_widget(card)

    def _on_button_tap(self, token: str) -> None:
        self.controller.press_token(token)
        self._refresh_display()
        if token == "=":
            self._save_state()

    def _on_toggle_angle(self, _text: str) -> None:
        mode = self.controller.toggle_angle_mode()
        self.deg_chip.set_text(mode)
        self._refresh_display()
        self._save_state()

    def _on_toggle_sci(self, _text: str) -> None:
        self.controller.sci_open = not self.controller.sci_open
        if self.controller.sci_open:
            self.controller.history_open = False
        self._rebuild_body()
        self._save_state()

    def _on_toggle_history(self, _text: str) -> None:
        self.controller.history_open = not self.controller.history_open
        self._rebuild_body()

    def _on_toggle_theme(self, _text: str) -> None:
        self.controller.toggle_theme()
        self.theme_chip.set_text(self._theme_chip_label())
        self._apply_theme()
        self._save_state()

    def _on_clear_history(self, _text: str) -> None:
        self.controller.clear_history()
        self._populate_history_list()
        self._save_state()

    def _on_select_history(self, entry: HistoryEntry) -> None:
        self.controller.select_history(entry)
        self._rebuild_body()
        self._refresh_display()

    def _on_key_down(self, _window, key: int, _scancode: int, codepoint: str, _modifiers) -> bool:
        if key in (13, 271):  # Enter / Numpad Enter
            self._on_button_tap("=")
            return True
        if key == 8:  # Backspace
            self._on_button_tap("BACKSPACE")
            return True
        if key in (27, 127):  # Escape / Delete
            self._on_button_tap("AC")
            return True
        if codepoint:
            if codepoint.isdigit():
                self._on_button_tap(codepoint)
                return True
            mapped = _KEY_MAP.get(codepoint)
            if mapped:
                self._on_button_tap(mapped)
                return True
        return False

    def _refresh_display(self) -> None:
        expr = self.controller.expression
        display_text = expr if expr else "0"
        length = len(display_text)
        if length <= 10:
            self.expr_label.font_size = sp(44)
        elif length <= 16:
            self.expr_label.font_size = sp(34)
        else:
            self.expr_label.font_size = sp(26)

        self.expr_label.text = display_text
        self.expr_label.texture_update()
        self._sync_expr_width()
        self.expr_scroll.scroll_x = 1.0

        theme = self._current_theme()
        if self.controller.error_message:
            self.preview_label.text = self.controller.error_message
            self.preview_label.color = theme.text_error
        else:
            self.preview_label.text = self.controller.preview
            self.preview_label.color = theme.text_secondary

    def _sync_expr_width(self, *args) -> None:
        tex_w = self.expr_label.texture_size[0]
        self.expr_label.width = tex_w
        self.expr_row.width = max(self.expr_scroll.width, tex_w)

    def _sync_display_rect(self, *args) -> None:
        self._display_bg_rect.pos = self.display_card.pos
        self._display_bg_rect.size = self.display_card.size

    def _current_theme(self) -> ThemePalette:
        return THEMES.get(self.controller.theme_name, THEMES["dark"])

    def _theme_chip_label(self) -> str:
        return "LIGHT" if self.controller.theme_name == "dark" else "DARK"

    def _apply_theme(self) -> None:
        theme = self._current_theme()
        Window.clearcolor = theme.bg
        self._display_bg_color.rgba = theme.display_bg
        self.expr_label.color = theme.text_primary
        self.preview_label.color = (
            theme.text_error if self.controller.error_message else theme.text_secondary
        )
        self.history_title.color = theme.text_primary

        role_map = {
            "digit": (theme.btn_digit_bg, theme.btn_digit_fg),
            "op": (theme.btn_op_bg, theme.btn_op_fg),
            "func": (theme.btn_func_bg, theme.btn_func_fg),
            "clear": (theme.btn_clear_bg, theme.btn_clear_fg),
            "equals": (theme.btn_equals_bg, theme.btn_equals_fg),
        }
        for btn in self._keypad_buttons + self._sci_buttons:
            bg, fg = role_map[btn.role]
            btn.apply_colors(bg, fg)

        self._apply_chip_colors(theme)
        for card in self._history_cards:
            card.apply_colors(theme.surface_alt, theme.text_secondary, theme.text_primary)

    def _apply_chip_colors(self, theme: ThemePalette) -> None:
        for chip in (self.deg_chip, self.sci_chip, self.hist_chip, self.theme_chip, self.clear_hist_chip):
            if chip.active:
                chip.apply_colors(theme.chip_active_bg, theme.chip_active_fg)
            else:
                chip.apply_colors(theme.chip_bg, theme.chip_fg)

    def _state_file(self) -> Path:
        data_dir = Path(self.user_data_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir / "calculator_state.json"

    def _load_state(self) -> None:
        path = self._state_file()
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return

        if data.get("angle_mode") in {"DEG", "RAD"}:
            self.controller.angle_mode = data["angle_mode"]
        if data.get("theme_name") in THEMES:
            self.controller.theme_name = data["theme_name"]
        if isinstance(data.get("sci_open"), bool):
            self.controller.sci_open = data["sci_open"]

        raw_history = data.get("history", [])
        if isinstance(raw_history, list):
            for item in raw_history[: self.controller.max_history]:
                if (
                    isinstance(item, dict)
                    and isinstance(item.get("expression"), str)
                    and isinstance(item.get("result"), str)
                ):
                    self.controller.history.append(
                        HistoryEntry(expression=item["expression"], result=item["result"])
                    )

    def _save_state(self) -> None:
        payload = {
            "angle_mode": self.controller.angle_mode,
            "theme_name": self.controller.theme_name,
            "sci_open": self.controller.sci_open,
            "history": [
                {"expression": h.expression, "result": h.result}
                for h in self.controller.history
            ],
        }
        try:
            self._state_file().write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass

    def on_stop(self) -> None:
        self._save_state()


if __name__ == "__main__":
    AndroidCalculatorApp().run()
