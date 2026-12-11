# Copyright (C) 2022-2026 The MIO-KITCHEN-SOURCE Project
#
# Licensed under the GNU AFFERO GENERAL PUBLIC LICENSE, Version 3.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      https://www.gnu.org/licenses/agpl-3.0.en.html#license-text
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Material 3 Expressive theme for MIO Kitchen.

The palette follows the Material 3 colour roles used by Android 17 and the
Material 3 Expressive shape language (large, friendly radii, tonal surfaces and
vivid primary containers).  qfluentwidgets paints most of its controls itself,
so the module extends the QSS sources loaded by the library instead of trying
to fight its widget-level style sheets.
"""
from __future__ import annotations

import functools
from dataclasses import dataclass, asdict
from string import Template

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication
from qfluentwidgets import Theme, isDarkTheme, qconfig, setTheme, setThemeColor
from qfluentwidgets.common.style_sheet import FluentStyleSheet


@dataclass(frozen=True)
class MaterialPalette:
    """Material 3 colour roles (Android 17 / Material You inspired)."""

    primary: str
    on_primary: str
    primary_container: str
    on_primary_container: str
    secondary: str
    on_secondary: str
    secondary_container: str
    on_secondary_container: str
    tertiary: str
    on_tertiary: str
    tertiary_container: str
    on_tertiary_container: str
    error: str
    on_error: str
    error_container: str
    on_error_container: str
    background: str
    on_background: str
    surface: str
    on_surface: str
    surface_variant: str
    on_surface_variant: str
    surface_container_lowest: str
    surface_container_low: str
    surface_container: str
    surface_container_high: str
    surface_container_highest: str
    outline: str
    outline_variant: str
    inverse_surface: str
    inverse_on_surface: str
    inverse_primary: str
    scrim: str
    surface_dim: str


LIGHT = MaterialPalette(
    primary="#00696E",
    on_primary="#FFFFFF",
    primary_container="#9CF1F7",
    on_primary_container="#001F21",
    secondary="#4A6365",
    on_secondary="#FFFFFF",
    secondary_container="#CCE8EA",
    on_secondary_container="#061F21",
    tertiary="#525D83",
    on_tertiary="#FFFFFF",
    tertiary_container="#DAE2FF",
    on_tertiary_container="#0E193C",
    error="#BA1A1A",
    on_error="#FFFFFF",
    error_container="#FFDAD6",
    on_error_container="#410002",
    background="#F4FBFB",
    on_background="#171D1D",
    surface="#F4FBFB",
    on_surface="#171D1D",
    surface_variant="#DAE4E5",
    on_surface_variant="#3F4849",
    surface_container_lowest="#FFFFFF",
    surface_container_low="#EDF4F5",
    surface_container="#E7EEEF",
    surface_container_high="#E1E9E9",
    surface_container_highest="#DBE3E4",
    outline="#6F797A",
    outline_variant="#BEC8C9",
    inverse_surface="#2B3232",
    inverse_on_surface="#ECF2F2",
    inverse_primary="#00D9E3",
    scrim="#000000",
    surface_dim="#D5DCDD",
)

DARK = MaterialPalette(
    primary="#52DFB0",
    on_primary="#00201A",
    primary_container="#123B2E",
    on_primary_container="#B8F5DE",
    secondary="#2DD4BF",
    on_secondary="#00201C",
    secondary_container="#123B36",
    on_secondary_container="#CCFBF1",
    tertiary="#84C9FF",
    on_tertiary="#003251",
    tertiary_container="#004977",
    on_tertiary_container="#CFE5FF",
    error="#FFB4AB",
    on_error="#690005",
    error_container="#93000A",
    on_error_container="#FFDAD6",
    background="#0F1416",
    on_background="#DEE3E1",
    surface="#0F1416",
    on_surface="#DEE3E1",
    surface_variant="#3F4945",
    on_surface_variant="#BFC9C4",
    surface_container_lowest="#0A0F11",
    surface_container_low="#171C1E",
    surface_container="#1B2022",
    surface_container_high="#222729",
    surface_container_highest="#2C3133",
    outline="#89938F",
    outline_variant="#3F4945",
    inverse_surface="#DEE3E1",
    inverse_on_surface="#2B3232",
    inverse_primary="#8FF0CE",
    scrim="#000000",
    surface_dim="#0A0F11",
)

MATERIAL_FONT_FAMILIES = [
    "Google Sans Flex",
    "Google Sans",
    "Roboto",
    "Noto Sans",
    "Segoe UI",
    "Microsoft YaHei",
    "PingFang SC",
    "DejaVu Sans",
]


def material_palette(theme: Theme | None = None) -> MaterialPalette:
    """Return the palette for *theme* (or the currently active theme)."""
    if theme is None:
        return DARK if isDarkTheme() else LIGHT
    if theme == Theme.AUTO:
        return DARK if isDarkTheme() else LIGHT
    return DARK if theme == Theme.DARK else LIGHT


def material_tokens(theme: Theme | None = None) -> dict[str, str]:
    return asdict(material_palette(theme))


def _q(template: str, palette: MaterialPalette) -> str:
    """Render a QSS template with Material colour tokens."""
    return Template(template).safe_substitute(asdict(palette))


# ---------------------------------------------------------------------------
# qfluentwidgets QSS extensions
# ---------------------------------------------------------------------------
# Each entry is appended to the QSS file the library loads for that component.
# Appending (instead of replacing) keeps the original layout metrics while the
# later rules swap colours, shapes and typography to Material 3.

_COMPONENT_QSS: dict[str, str] = {
    "label": """
FluentLabelBase { color: $on_surface; }
HyperlinkLabel { color: $primary; }
HyperlinkLabel:hover { color: $primary; }
HyperlinkLabel:pressed { color: $on_primary_container; }
""",
    "button": """
PushButton, ToolButton, ToggleButton, ToggleToolButton {
    color: $on_surface_variant;
    background-color: transparent;
    border: 1px solid $outline_variant;
    border-radius: 20px;
    padding: 8px 20px 8px 20px;
    font: 500 14px --FontFamilies;
}
ToolButton { padding: 8px 10px 8px 10px; }
PushButton[hasIcon=true] { padding: 8px 20px 8px 40px; }
PushButton[hasIcon=false] { padding: 8px 20px 8px 20px; }
PushButton:hover, ToolButton:hover, ToggleButton:hover, ToggleToolButton:hover {
    color: $on_primary_container;
    background-color: $primary_container;
    border: 1px solid $outline_variant;
}
PushButton:pressed, ToolButton:pressed, ToggleButton:pressed, ToggleToolButton:pressed {
    color: $on_secondary_container;
    background-color: $secondary_container;
    border: 1px solid $secondary;
}
PushButton:checked, ToolButton:checked {
    color: $on_secondary_container;
    background-color: $secondary_container;
    border: 1px solid $outline_variant;
}
PushButton:disabled, ToolButton:disabled, ToggleButton:disabled, ToggleToolButton:disabled {
    color: $on_surface;
    background-color: $surface_container_low;
    border: 1px solid transparent;
}
PrimaryPushButton, PrimaryToolButton, ToggleButton:checked, ToggleToolButton:checked {
    color: $on_primary;
    background-color: $primary;
    border: 1px solid transparent;
    border-radius: 20px;
    font: 600 14px --FontFamilies;
}
PrimaryPushButton:hover, PrimaryToolButton:hover,
ToggleButton:checked:hover, ToggleToolButton:checked:hover {
    background-color: $inverse_primary;
    border-color: transparent;
}
PrimaryPushButton:pressed, PrimaryToolButton:pressed,
ToggleButton:checked:pressed, ToggleToolButton:checked:pressed {
    color: $on_primary_container;
    background-color: $primary_container;
    border-color: $primary_container;
}
PrimaryPushButton:disabled, PrimaryToolButton:disabled {
    color: $on_surface;
    background-color: $surface_container_highest;
    border: 1px solid transparent;
}
""",
    "line_edit": """
LineEdit, TextEdit, PlainTextEdit, TextBrowser {
    color: $on_surface;
    background-color: $surface_container_highest;
    border: 1px solid transparent;
    border-bottom: 2px solid $outline;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 14px;
}
TextEdit, PlainTextEdit, TextBrowser { border-bottom-width: 1px; border-radius: 12px; }
LineEdit:hover, TextEdit:hover, PlainTextEdit:hover, TextBrowser:hover {
    background-color: $surface_dim;
}
LineEdit:focus, LineEdit[transparent=false]:focus,
TextEdit:focus, PlainTextEdit:focus, TextBrowser:focus {
    background-color: $surface_container_lowest;
    border: 1px solid $primary;
    border-bottom: 2px solid $primary;
}
LineEdit:disabled, TextEdit:disabled, PlainTextEdit:disabled, TextBrowser:disabled {
    color: $on_surface_variant;
    background-color: $surface_container_low;
    border: 1px solid $outline_variant;
}
""",
    "combo_box": """
ComboBox, ModelComboBox {
    color: $on_surface_variant;
    background-color: transparent;
    border: 1px solid $outline_variant;
    border-radius: 16px;
    padding: 8px 32px 8px 14px;
}
ComboBox:hover, ModelComboBox:hover {
    color: $on_primary_container;
    background-color: $primary_container;
    border: 1px solid $outline_variant;
}
ComboBox:pressed, ModelComboBox:pressed {
    color: $on_secondary_container;
    background-color: $secondary_container;
    border: 1px solid $secondary;
}
ComboBox:disabled, ModelComboBox:disabled {
    color: $on_surface_variant;
    background-color: $surface_container_low;
    border: 1px solid transparent;
}
ComboBox[isPlaceholderText=true], ModelComboBox[isPlaceholderText=true] {
    color: $on_surface_variant;
}
""",
    "spin_box": """
SpinBox, DoubleSpinBox, DateEdit, DateTimeEdit, TimeEdit,
CompactSpinBox, CompactDoubleSpinBox, CompactDateEdit,
CompactDateTimeEdit, CompactTimeEdit {
    color: $on_surface;
    background-color: $surface_container_highest;
    border: 1px solid $outline_variant;
    border-bottom: 1px solid $outline;
    border-radius: 12px;
}
SpinBox:hover, DoubleSpinBox:hover, DateEdit:hover, DateTimeEdit:hover,
TimeEdit:hover, CompactSpinBox:hover, CompactDoubleSpinBox:hover,
CompactDateEdit:hover, CompactDateTimeEdit:hover, CompactTimeEdit:hover {
    background-color: $surface_container_high;
}
""",
    "check_box": """
CheckBox { color: $on_surface; }
CheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 7px;
    border: 2px solid $outline;
    background-color: transparent;
}
CheckBox::indicator:hover { border-color: $primary; }
CheckBox::indicator:checked {
    background-color: $primary;
    border-color: $primary;
}
CheckBox:disabled { color: $on_surface_variant; }
""",
    "switch_button": """
SwitchButton > QLabel { color: $on_surface; font: 500 14px --FontFamilies; }
SwitchButton > QLabel:disabled { color: $on_surface_variant; }
""",
    "slider": """
QSlider::groove:horizontal { height: 6px; background-color: $surface_container_highest; border-radius: 3px; }
QSlider::sub-page:horizontal { background: $primary; height: 6px; border-radius: 3px; }
QSlider::handle:horizontal {
    border: none;
    width: 22px;
    min-height: 22px;
    margin: -8px 0;
    border-radius: 11px;
    background-color: $primary;
}
QSlider::handle:horizontal:hover { background-color: $inverse_primary; }
QSlider::groove:vertical { width: 6px; background-color: $surface_container_highest; border-radius: 3px; }
QSlider::add-page:vertical { background: $primary; width: 6px; border-radius: 3px; }
QSlider::handle:vertical {
    border: none;
    height: 22px;
    min-width: 22px;
    margin: 0 -8px;
    border-radius: 11px;
    background-color: $primary;
}
""",
    "menu": """
MenuActionListWidget {
    background-color: $surface_container;
    border: 1px solid $outline_variant;
    border-radius: 18px;
    color: $on_surface;
}
MenuActionListWidget::item {
    color: $on_surface;
    border-radius: 12px;
    margin: 2px 6px;
    padding: 8px 10px;
}
MenuActionListWidget::item:hover { background-color: $surface_container_high; }
MenuActionListWidget::item:selected {
    background-color: $secondary_container;
    color: $on_secondary_container;
}
MenuActionListWidget::item:selected:active {
    background-color: $secondary_container;
    color: $on_secondary_container;
}
MenuActionListWidget::item:disabled { color: $on_surface_variant; }
""",
    "list_view": """
ListView, ListWidget {
    background: transparent;
    color: $on_surface;
    outline: none;
}
ListView::item, ListWidget::item {
    border-radius: 12px;
    padding-left: 12px;
    padding-right: 12px;
}
ListView::item:hover, ListWidget::item:hover { background-color: $surface_container_high; }
ListView::item:selected, ListWidget::item:selected {
    background-color: $secondary_container;
    color: $on_secondary_container;
}
ListView::indicator, ListWidget::indicator { border-radius: 7px; }
""",
    "tree_view": """
QTreeView {
    color: $on_surface;
    background-color: transparent;
    border-radius: 16px;
    outline: 0;
}
QTreeView::item {
    padding: 6px;
    margin: 2px 3px;
    border-radius: 10px;
}
QTreeView::item:hover { background-color: $surface_container_high; }
QTreeView::item:selected {
    background-color: $secondary_container;
    color: $on_secondary_container;
}
QHeaderView::section {
    color: $on_surface_variant;
    background-color: $surface_container;
    border: none;
    border-bottom: 1px solid $outline_variant;
    font: 500 12px --FontFamilies;
}
""",
    "table_view": """
QTableView { color: $on_surface; background: transparent; }
QTableView::item { color: $on_surface; border-bottom: 1px solid $outline_variant; }
QTableView::item:hover { background-color: $surface_container_high; }
QTableView::item:selected {
    background-color: $secondary_container;
    color: $on_secondary_container;
}
QHeaderView::section {
    color: $on_surface_variant;
    background-color: $surface_container;
    border: none;
    border-bottom: 1px solid $outline_variant;
    font: 500 12px --FontFamilies;
}
""",
    "setting_card": """
QLabel { color: $on_surface; font: 14px --FontFamilies; }
QLabel#contentLabel { color: $on_surface_variant; font: 12px --FontFamilies; }
RangeSettingCard > QLabel#valueLabel { color: $on_surface_variant; }
QLabel:disabled, QLabel#contentLabel:disabled,
RangeSettingCard>QLabel#valueLabel:disabled { color: $on_surface_variant; }
""",
    "setting_card_group": """
SettingCardGroup > QLabel { color: $on_surface; }
""",
    "expand_setting_card": """
ExpandSettingCard { border: none; border-radius: 22px; background-color: transparent; }
#view {
    background-color: $surface_container_low;
    border: 1px solid $outline_variant;
    border-bottom-left-radius: 20px;
    border-bottom-right-radius: 20px;
}
QLabel#titleLabel { color: $on_surface; font: 600 14px --FontFamilies; }
QLabel#contentLabel { color: $on_surface_variant; font: 12px --FontFamilies; }
""",
    "dialog": """
QDialog { background-color: $surface_container_high; }
#buttonGroup {
    background-color: transparent;
    border: none;
}
#centerWidget {
    border: none;
    border-radius: 28px;
    background-color: $surface_container_high;
}
QLabel { color: $on_surface; background-color: transparent; border: none; }
QLabel#titleLabel { font: 600 22px --FontFamilies; color: $on_surface; }
#contentLabel { color: $on_surface_variant; font: 14px --FontFamilies; }
#cancelButton {
    color: $on_primary;
    background-color: transparent;
    border: 1px solid $outline_variant;
    border-radius: 20px;
    font: 500 14px --FontFamilies;
    padding: 8px 18px;
}
#cancelButton:hover {
    color: $on_primary_container;
    background-color: $primary_container;
}
#cancelButton:pressed {
    color: $on_secondary_container;
    background-color: $secondary_container;
}
#primaryButton {
    color: $on_primary;
    background-color: $primary;
    border: 1px solid transparent;
    border-radius: 20px;
    font: 600 14px --FontFamilies;
    padding: 8px 18px;
}
#primaryButton:hover { background-color: $inverse_primary; border-color: transparent; }
#primaryButton:pressed {
    color: $on_primary_container;
    background-color: $primary_container;
    border-color: $primary_container;
}
""",
    "message_dialog": """
QWidget {
    background-color: $surface_container_high;
    border: none;
    border-radius: 28px;
}
QWidget#windowMask { background-color: rgba(0, 0, 0, 0.55); border: none; }
QLabel { background-color: transparent; color: $on_surface; border: none; }
QLabel#titleLabel { font: 600 18px --FontFamilies; }
QLabel#contentLabel { color: $on_surface_variant; font: 14px --FontFamilies; }
QPushButton {
    color: $on_primary;
    background-color: transparent;
    border: 1px solid $outline_variant;
    border-radius: 20px;
    font: 500 14px --FontFamilies;
    padding: 8px 18px;
}
QPushButton:hover {
    color: $on_primary_container;
    background-color: $primary_container;
}
QPushButton:pressed { background-color: $secondary_container; color: $on_secondary_container; }
QPushButton:disabled { color: $on_surface_variant; background-color: transparent; border-color: $outline_variant; }
""",
    "info_bar": """
InfoBar {
    border: 1px solid $outline_variant;
    border-left: 4px solid $primary;
    border-radius: 20px;
    background-color: $surface_container_high;
}
#titleLabel { color: $on_surface; font: 600 14px --FontFamilies; }
#contentLabel { color: $on_surface_variant; font: 13px --FontFamilies; }
InfoBar[type="Info"] { background-color: $surface_container_high; border-left-color: $tertiary; }
InfoBar[type="Success"] { background-color: $primary_container; border-left-color: $primary; }
InfoBar[type="Warning"] { background-color: $surface_container_high; border-left-color: #F2B84B; }
InfoBar[type="Error"] { background-color: $error_container; border-left-color: $error; }
InfoBar[type="Success"] #titleLabel { color: $on_primary_container; }
InfoBar[type="Success"] #contentLabel { color: $on_primary_container; }
InfoBar[type="Error"] #titleLabel { color: $on_error_container; }
InfoBar[type="Error"] #contentLabel { color: $on_error_container; }
InfoBarCloseButton { background-color: transparent; border-radius: 12px; }
InfoBarCloseButton:hover { background-color: $surface_container_highest; }
""",
    "tool_tip": """
ToolTip { border-radius: 12px; }
ToolTip > #container {
    background-color: $inverse_surface;
    border: none;
    border-radius: 12px;
}
ToolTip > #container QLabel { color: $inverse_on_surface; font: 12px --FontFamilies; }
""",
    "teaching_tip": """
#titleLabel { color: $on_surface; font: 600 14px --FontFamilies; }
#contentLabel { color: $on_surface_variant; font: 13px --FontFamilies; }
""",
    "state_tool_tip": """
StateToolTip, ToastToolTip {
    background-color: $surface_container_highest;
    border: 1px solid $outline_variant;
    border-radius: 18px;
}
QLabel { color: $on_surface; }
QLabel#titleLabel { font: 600 14px --FontFamilies; }
QLabel#contentLabel { color: $on_surface_variant; font: 13px --FontFamilies; }
""",
    "pivot": """
PivotItem { color: $on_surface_variant; font: 500 14px --FontFamilies; }
PivotItem[isSelected=true] { color: $on_surface; }
SegmentedWidget, SegmentedToolWidget {
    background-color: $surface_container_high;
    border: 1px solid $outline_variant;
    border-radius: 20px;
}
SegmentedItem[isSelected=false], SegmentedToolItem[isSelected=false] {
    color: $on_surface_variant;
    border-radius: 16px;
}
SegmentedItem[isSelected=false]:hover,
SegmentedToolItem[isSelected=false]:hover { background-color: $surface_container_highest; }
SegmentedItem[isSelected=true], SegmentedToolItem[isSelected=true] {
    color: $on_secondary_container;
    background-color: $secondary_container;
    border-radius: 16px;
}
""",
    "navigation_interface": """
NavigationPanel[menu=true] {
    background-color: $surface_container_low;
    border: 1px solid $outline_variant;
    border-top-right-radius: 22px;
    border-bottom-right-radius: 22px;
}
NavigationPanel[menu=false] {
    background-color: transparent;
    border: 1px solid transparent;
    border-top-right-radius: 22px;
    border-bottom-right-radius: 22px;
}
NavigationPanel[transparent=true] { background-color: transparent; }
""",
    "fluent_window": """
FluentWindowBase { background-color: $surface; }
StackedWidget {
    background-color: $surface;
    border: none;
    border-top-left-radius: 18px;
}
StackedWidget[isTransparent=true] { background-color: transparent; border: none; }
FluentTitleBar, SplitTitleBar { background-color: transparent; }
FluentTitleBar > QLabel#titleLabel,
SplitTitleBar > QLabel#titleLabel {
    color: $on_surface;
    background: transparent;
    font: 600 13px --FontFamilies;
}
TitleBarButton {
    qproperty-normalColor: $on_surface;
    qproperty-hoverColor: $on_surface;
    qproperty-pressedColor: $on_surface;
    qproperty-normalBackgroundColor: transparent;
    qproperty-hoverBackgroundColor: $surface_container_high;
    qproperty-pressedBackgroundColor: $surface_container_highest;
}
""",
}


def _install_qfluentwidgets_theme_bridge() -> None:
    """Append Material 3 overrides to qfluentwidgets' internal QSS files."""
    if getattr(FluentStyleSheet, "_material3_bridge", False):
        return

    original_content = FluentStyleSheet.content

    def material_content(self, theme=Theme.AUTO):
        base = original_content(self, theme)
        template = _COMPONENT_QSS.get(self.value)
        if not template:
            return base
        palette = material_palette(theme)
        return f"{base}\n{_q(template, palette)}"

    FluentStyleSheet.content = material_content
    FluentStyleSheet._material3_bridge = True


def _install_widget_paint_bridge() -> None:
    """Give the few custom-painted qfluentwidgets cards M3 surfaces."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QPainter
        from qfluentwidgets.components.settings.setting_card import SettingCard
        from qfluentwidgets.components.widgets.card_widget import CardWidget
    except ImportError:
        return

    if not getattr(SettingCard, "_material3_paint", False):
        def paint_setting_card(self, event):
            palette = material_palette()
            painter = QPainter(self)
            painter.setRenderHints(QPainter.RenderHint.Antialiasing)
            painter.setBrush(QColor(palette.surface_container_low))
            painter.setPen(QColor(palette.outline_variant))
            painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 20, 20)
            painter.end()

        SettingCard.paintEvent = paint_setting_card
        SettingCard._material3_paint = True

    if not getattr(CardWidget, "_material3_paint", False):
        CardWidget._normalBackgroundColor = lambda self: QColor(material_palette().surface_container_low)
        CardWidget._hoverBackgroundColor = lambda self: QColor(material_palette().surface_container)
        CardWidget._pressedBackgroundColor = lambda self: QColor(material_palette().surface_container_high)
        CardWidget._material3_paint = True


def _app_stylesheet(palette: MaterialPalette) -> str:
    return _q("""
QMainWindow, QDialog { background-color: $surface; }
QWidget#HomePage, QWidget#ProjectsPage, QWidget#PluginPage, QWidget#ConnectPage,
QWidget#ApkManagerPage, QFrame#AboutPage, QScrollArea#SettingsPage {
    background-color: $surface;
}
QScrollArea, QAbstractScrollArea { background: transparent; border: none; }
QLabel { color: $on_surface; }
QWidget { selection-background-color: $primary; selection-color: $on_primary; }
QToolTip {
    color: $inverse_on_surface;
    background-color: $inverse_surface;
    border: none;
    border-radius: 10px;
    padding: 6px 10px;
}
QMenu {
    color: $on_surface;
    background-color: $surface_container;
    border: 1px solid $outline_variant;
    border-radius: 16px;
    padding: 6px;
}
QMenu::item { padding: 8px 22px; border-radius: 10px; }
QMenu::item:selected { background-color: $secondary_container; color: $on_secondary_container; }
QStatusBar { background-color: $surface_container_low; color: $on_surface_variant; }
""", palette)


def _material_workspace_qss(palette: MaterialPalette) -> str:
    """Render the compact Material 3 workspace sheet with live colour tokens.

    The sheet lives in ``expressive_compact_dark.qss`` but every hard-coded
    dark-mode hex value is re-mapped to its Material 3 colour role, so the
    same layout looks correct in light mode too and follows theme changes.
    """
    from pathlib import Path

    tokens = asdict(palette)
    # Legacy literals used by the original hand-tuned sheet -> M3 roles.
    legacy_map = {
        "#52DFB0": tokens["primary"],
        "#74E9C2": tokens["inverse_primary"],
        "#8FF0CE": tokens["inverse_primary"],
        "#3FC79A": tokens["primary_container"],
        "#0B1914": tokens["on_primary"],
        "#121517": tokens["surface"],
        "#181C1F": tokens["surface_container_low"],
        "#202529": tokens["surface_container"],
        "#141A1D": tokens["surface_container"],
        "#1A1F22": tokens["surface_container_high"],
        "#262C30": tokens["outline_variant"],
        "#2E353A": tokens["outline_variant"],
        "#3A4247": tokens["outline"],
        "#3A424D": tokens["outline"],
        "#4A5562": tokens["outline"],
        "#6B737D": tokens["on_surface_variant"],
        "#8A939E": tokens["on_surface_variant"],
        "#9AA5B1": tokens["on_surface_variant"],
        "#9AA6B3": tokens["on_surface_variant"],
        "#BFE9D8": tokens["on_primary_container"],
        "#C9D5E1": tokens["on_surface"],
        "#C9D6E2": tokens["on_surface"],
        "#D7DEE7": tokens["on_surface"],
        "#DCE4EE": tokens["on_surface"],
        "#E6EDF5": tokens["on_surface"],
        "#EAF6FF": tokens["on_primary_container"],
        "#0D1012": tokens["surface_container_lowest"],
        "#123B2E": tokens["primary_container"],
        "#233A32": tokens["primary_container"],
        "#7E9A8F": tokens["on_surface_variant"],
        "#1B1F24": tokens["surface_container_high"],
    }
    try:
        qss_path = Path(__file__).with_name("expressive_compact_dark.qss")
        sheet = qss_path.read_text(encoding="utf-8")
    except OSError:
        return _app_stylesheet(palette)
    for old, new in legacy_map.items():
        sheet = sheet.replace(old, new)
        sheet = sheet.replace(old.upper(), new)
    return f"{_app_stylesheet(palette)}\n{sheet}"


def _apply_qt_palette(app: QApplication, palette: MaterialPalette) -> None:
    qt_palette = QPalette()
    window = QColor(palette.surface)
    text = QColor(palette.on_surface)
    base = QColor(palette.surface_container_lowest)
    alternate = QColor(palette.surface_container)
    button = QColor(palette.surface_container_high)
    highlight = QColor(palette.primary)
    highlighted_text = QColor(palette.on_primary)

    qt_palette.setColor(QPalette.ColorRole.Window, window)
    qt_palette.setColor(QPalette.ColorRole.WindowText, text)
    qt_palette.setColor(QPalette.ColorRole.Base, base)
    qt_palette.setColor(QPalette.ColorRole.AlternateBase, alternate)
    qt_palette.setColor(QPalette.ColorRole.Text, text)
    qt_palette.setColor(QPalette.ColorRole.Button, button)
    qt_palette.setColor(QPalette.ColorRole.ButtonText, text)
    qt_palette.setColor(QPalette.ColorRole.Highlight, highlight)
    qt_palette.setColor(QPalette.ColorRole.HighlightedText, highlighted_text)
    qt_palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(palette.inverse_surface))
    qt_palette.setColor(QPalette.ColorRole.ToolTipText, QColor(palette.inverse_on_surface))
    qt_palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(palette.on_surface_variant))
    qt_palette.setColor(QPalette.ColorRole.Link, QColor(palette.primary))
    app.setPalette(qt_palette)


def install_material_theme() -> None:
    """Install the QSS/paint bridges.  Safe to call more than once."""
    _install_qfluentwidgets_theme_bridge()
    _install_widget_paint_bridge()



@functools.lru_cache(maxsize=1)
def _load_slate_qss() -> str:
    from pathlib import Path
    # Material 3 Expressive compact dark is the unified app theme; the Slate
    # sheet remains as a fallback for older checkouts.
    for name in ("expressive_compact_dark.qss", "slate_theme.qss"):
        qss_path = Path(__file__).with_name(name)
        try:
            return qss_path.read_text(encoding="utf-8")
        except OSError:
            continue
    return ""


def apply_slate_theme(theme: Theme | None = None) -> MaterialPalette:
    """Apply the Material 3 workspace theme on top of QtWidgets.

    The compact workspace sheet is rendered with live Material 3 colour
    tokens, so light/dark switching (and any future dynamic colour source)
    restyles every page instead of only the qfluentwidgets components.
    """
    install_material_theme()
    try:
        if qconfig.fontFamilies.value != MATERIAL_FONT_FAMILIES:
            qconfig.set(qconfig.fontFamilies, MATERIAL_FONT_FAMILIES, save=False)
    except Exception:
        pass

    if theme is None:
        theme = qconfig.get(qconfig.themeMode)
    if theme == Theme.LIGHT:
        setTheme(Theme.LIGHT, save=False, lazy=True)
        palette = material_palette(Theme.LIGHT)
    else:
        setTheme(Theme.DARK, save=False, lazy=True)
        palette = material_palette(Theme.DARK)

    setThemeColor(palette.primary, save=False, lazy=True)
    app = QApplication.instance()
    if app is not None:
        font = QFont()
        font.setFamilies(["Inter", "Segoe UI", "Noto Sans", "DejaVu Sans"])
        font.setPointSize(10)
        app.setFont(font)
        _apply_qt_palette(app, palette)
        app.setStyleSheet(_material_workspace_qss(palette))
    return palette


def apply_material_theme(theme: Theme | None = None) -> MaterialPalette:
    """Apply the Material 3 Expressive theme (light or dark aware)."""
    return apply_slate_theme(theme)
