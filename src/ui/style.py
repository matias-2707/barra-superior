"""Centralized Design System for Cinnamon Modular Status Bar.

Modern Dark 'Hacker/Cyber' aesthetic tokens, color palettes, and QSS
stylesheets.
"""

# Color Palette Tokens
COLOR_BG_DARK = "#0F141C"
COLOR_BG_CARD = "#161D2A"
COLOR_BG_CARD_HOVER = "#1E293B"
COLOR_BORDER = "#26334A"
COLOR_BORDER_HOVER = "#00F0FF"

COLOR_TEXT_PRIMARY = "#E2E8F0"
COLOR_TEXT_SECONDARY = "#94A3B8"
COLOR_TEXT_MUTED = "#64748B"

COLOR_ACCENT_CYAN = "#00F0FF"
COLOR_ACCENT_PURPLE = "#8B5CF6"

# Status Indicators
COLOR_STATUS_NORMAL = "#00FF66"
COLOR_STATUS_WARNING = "#FFB000"
COLOR_STATUS_CRITICAL = "#FF0055"
COLOR_STATUS_ERROR = "#F43F5E"

# Context Menu & Dialog QSS
QSS_CONTEXT_MENU = f"""
QMenu {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    padding: 6px 0px;
    font-family: 'Inter', 'Segoe UI', 'Roboto', sans-serif;
    font-size: 13px;
}}
QMenu::item {{
    padding: 6px 20px 6px 12px;
    border-radius: 4px;
    margin: 2px 4px;
}}
QMenu::item:selected {{
    background-color: #1E293B;
    color: {COLOR_ACCENT_CYAN};
}}
QMenu::separator {{
    height: 1px;
    background-color: {COLOR_BORDER};
    margin: 4px 8px;
}}
QMenu::indicator {{
    width: 14px;
    height: 14px;
}}
"""

QSS_MODULE_CARD = f"""
QFrame#ModuleCard {{
    background-color: {COLOR_BG_CARD};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 2px 8px;
}}
QFrame#ModuleCard:hover {{
    border: 1px solid {COLOR_BORDER_HOVER};
}}
QFrame#ModuleCard[error="true"] {{
    border: 1px solid {COLOR_STATUS_ERROR};
    background-color: #271217;
}}
"""

QSS_DIALOG = f"""
QDialog {{
    background-color: {COLOR_BG_DARK};
    color: {COLOR_TEXT_PRIMARY};
    font-family: 'Inter', 'Segoe UI', 'Roboto', sans-serif;
}}
QLabel {{
    color: {COLOR_TEXT_PRIMARY};
    font-size: 13px;
}}
QPushButton {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: 500;
    font-size: 13px;
}}
QPushButton:hover {{
    background-color: #1E293B;
    border-color: {COLOR_ACCENT_CYAN};
    color: {COLOR_ACCENT_CYAN};
}}
QPushButton:pressed {{
    background-color: #0F172A;
}}
QPushButton:disabled {{
    color: {COLOR_TEXT_MUTED};
    border-color: #1E293B;
}}
QSlider::groovy:horizontal {{
    height: 6px;
    background: {COLOR_BG_CARD};
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: {COLOR_ACCENT_CYAN};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: {COLOR_ACCENT_CYAN};
    border: none;
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 7px;
}}
QComboBox {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 13px;
}}
QComboBox:hover {{
    border-color: {COLOR_ACCENT_CYAN};
}}
QComboBox QAbstractItemView {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    selection-background-color: #1E293B;
    selection-color: {COLOR_ACCENT_CYAN};
    border: 1px solid {COLOR_BORDER};
}}
QCheckBox {{
    color: {COLOR_TEXT_PRIMARY};
    font-size: 13px;
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {COLOR_BORDER};
    border-radius: 4px;
    background-color: {COLOR_BG_CARD};
}}
QCheckBox::indicator:checked {{
    background-color: {COLOR_ACCENT_CYAN};
    border-color: {COLOR_ACCENT_CYAN};
}}
"""
