"""Canonical dual-theme design system for Bitcoin Core Vault (Dark default + Light)."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QApplication

THEMES = ('dark', 'light')
DEFAULT_THEME = 'dark'

PALETTES = {
    'dark': {
        'canvas': '#000000',
        'window': '#0b0b0b',
        'modal': '#111111',
        'card': '#151515',
        'card_hover': '#202020',
        'card_pressed': '#101010',
        'card_disabled': '#101010',
        'card_border': '#333333',
        'card_border_hover': '#555555',
        'input': '#151515',
        'input_border': '#4a4a4a',
        'modal_border': '#3a3a3a',
        'divider': '#242424',
        'popup': '#121212',
        'popup_selected': '#242424',
        'table_header': '#141414',
        'table_alt': '#121212',
        'text': '#f2f2f2',
        'muted': '#b5b5b5',
        'hint': '#888888',
        'disabled_text': '#777777',
        'disabled_bg': '#151515',
        'disabled_border': '#303030',
        'accent': '#f7931a',
        'cta_bg': '#f2f2f2',
        'cta_hover': '#ffffff',
        'cta_text': '#0b0b0b',
        'sec_bg': '#181818',
        'sec_hover': '#262626',
        'sec_border': '#4a4a4a',
        'sec_text': '#f2f2f2',
        'danger_bg': '#9a302c',
        'danger_hover': '#b13a34',
        'danger_border': '#c45b55',
        'danger_text': '#ffffff',
        'warn_bg': '#26140c',
        'warn_border': '#d97724',
        'warn_text': '#ffd9b3',
        'ok_bg': '#102618',
        'ok_border': '#55d68b',
        'ok_text': '#55d68b',
        'scroll_track': '#111111',
        'scroll_thumb': '#666666',
        'scroll_thumb_hover': '#9a9a9a',
        'hover_popup_bg': '#191919',
        'hover_popup_border': '#484848',
        'credit_text': '#999999',
        'footer_btn_bg': '#151515',
        'footer_btn_border': '#303030',
        'footer_btn_hover': '#202020',
        'footer_btn_text': '#f2f2f2',
        'footer_shutdown_bg': '#1d1110',
        'footer_shutdown_border': '#4a2624',
        'footer_shutdown_text': '#f2b8b5',
        'taskbar_bg': '#111111',
        'taskbar_border': '#333333',
        'taskbar_btn_text': '#cccccc',
        'taskbar_btn_hover': '#202020',
        'taskbar_btn_pressed': '#171717',
        'taskbar_btn_active': '#272727',
        'taskbar_btn_active_text': '#ffffff',
        'taskbar_btn_minimized': '#999999',
        'doc_bg': '#111111',
        'doc_caption': '#c4c4c4',
        'doc_table_border': '#3a3a3a',
        'chevron': 'chevron-down-dark.svg',
        'openbox_theme': 'CoreVault',
    },
    'light': {
        'canvas': '#f2f1ed',
        'window': '#f7f6f3',
        'modal': '#ffffff',
        'card': '#ffffff',
        'card_hover': '#f8f7f4',
        'card_pressed': '#eae8e2',
        'card_disabled': '#eae8e2',
        'card_border': '#d4d2cc',
        'card_border_hover': '#a8a59c',
        'input': '#ffffff',
        'input_border': '#b8b5ad',
        'modal_border': '#c6c3ba',
        'divider': '#e2dfd7',
        'popup': '#ffffff',
        'popup_selected': '#efede6',
        'table_header': '#eae8e3',
        'table_alt': '#faf9f6',
        'text': '#161616',
        'muted': '#575550',
        'hint': '#73706a',
        'disabled_text': '#96938c',
        'disabled_bg': '#eceae4',
        'disabled_border': '#d6d3cb',
        'accent': '#d97706',
        'cta_bg': '#161616',
        'cta_hover': '#2b2b2b',
        'cta_text': '#ffffff',
        'sec_bg': '#ffffff',
        'sec_hover': '#eeece6',
        'sec_border': '#c2bfb6',
        'sec_text': '#161616',
        'danger_bg': '#b42318',
        'danger_hover': '#981b12',
        'danger_border': '#912018',
        'danger_text': '#ffffff',
        'warn_bg': '#fff6ed',
        'warn_border': '#e08b32',
        'warn_text': '#7c3a0a',
        'ok_bg': '#ecfdf3',
        'ok_border': '#16a34a',
        'ok_text': '#15803d',
        'scroll_track': '#efede7',
        'scroll_thumb': '#c4c1b8',
        'scroll_thumb_hover': '#9a968c',
        'hover_popup_bg': '#ffffff',
        'hover_popup_border': '#c6c3ba',
        'credit_text': '#575550',
        'footer_btn_bg': '#ffffff',
        'footer_btn_border': '#d4d2cc',
        'footer_btn_hover': '#eeece6',
        'footer_btn_text': '#161616',
        'footer_shutdown_bg': '#fef2f2',
        'footer_shutdown_border': '#fca5a5',
        'footer_shutdown_text': '#b42318',
        'taskbar_bg': '#eae8e3',
        'taskbar_border': '#cfccc4',
        'taskbar_btn_text': '#3a3834',
        'taskbar_btn_hover': '#e2dfd7',
        'taskbar_btn_pressed': '#d4d1c8',
        'taskbar_btn_active': '#dcd9d0',
        'taskbar_btn_active_text': '#161616',
        'taskbar_btn_minimized': '#73706a',
        'doc_bg': '#ffffff',
        'doc_caption': '#575550',
        'doc_table_border': '#d4d2cc',
        'chevron': 'chevron-down-light.svg',
        'openbox_theme': 'CoreVault-Light',
    },
}


def branding_path(name: str) -> Path:
    installed = Path('/usr/share/core-vault') / name
    if installed.exists():
        return installed
    return Path(__file__).resolve().parents[2] / 'share/core-vault' / name


def appearance_path() -> Path:
    return Path.home() / '.config/bitcoin-core-vault/appearance.json'


def normalize_theme(value) -> str:
    return value if value in THEMES else DEFAULT_THEME


def load_theme() -> str:
    path = appearance_path()
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return DEFAULT_THEME
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 4096:
            return DEFAULT_THEME
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            data = json.loads(stream.read(4096).decode('utf-8'))
        if isinstance(data, dict):
            return normalize_theme(data.get('theme'))
    except (OSError, UnicodeError, ValueError, TypeError):
        return DEFAULT_THEME
    finally:
        os.close(fd)
    return DEFAULT_THEME


def _atomic_write_text(path: Path, content: str, *, mode: int = 0o600) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError(f'Refusing symbolic-link preference path: {path}')
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _persist_installed_theme(mode: str) -> None:
    settings_dir = Path('/usr/lib/core-vault/settings')
    if not settings_dir.is_dir():
        settings_dir = Path(__file__).resolve().parent / 'settings'
    if settings_dir.is_dir() and str(settings_dir) not in sys.path:
        sys.path.insert(0, str(settings_dir))
    try:
        import vault_device_state
        vault_device_state.persist_component('appearance', {'schema': 1, 'theme': mode})
    except (ImportError, OSError, ValueError):
        pass


def save_theme(mode: str, *, persist: bool = True) -> str:
    mode = normalize_theme(mode)
    payload = json.dumps({'schema': 1, 'theme': mode}, sort_keys=True) + '\n'
    _atomic_write_text(appearance_path(), payload)
    if persist:
        _persist_installed_theme(mode)
    return mode


def palette(mode: str | None = None) -> dict[str, str]:
    return PALETTES[normalize_theme(load_theme() if mode is None else mode)]


def app_stylesheet(mode: str | None = None) -> str:
    mode = normalize_theme(load_theme() if mode is None else mode)
    p = PALETTES[mode]
    chevron = str(branding_path(f"icons/{p['chevron']}"))
    return f"""
QWidget {{ background:{p['window']}; color:{p['text']}; font-family:"DejaVu Sans"; font-size:14px; }}
QDialog, QScrollArea, QWidget#layers {{ background:{p['window']}; color:{p['text']}; }}
QDialog#VaultResultDialog {{ background:{p['modal']}; color:{p['text']}; }}
QLabel {{ background:transparent; color:{p['text']}; border:none; }}
QLabel#Title, QLabel#heading, QLabel#resultTitle {{ font-size:24px; font-weight:700; color:{p['text']}; }}
QLabel#Subtitle, QLabel#Muted, QLabel#note, QLabel#status, QLabel#resultText, QLabel#Status {{ color:{p['muted']}; }}
QLabel#countdown {{ font-size:48px; font-weight:600; color:{p['accent']}; }}
QLabel#WarningBanner, QLabel#PrivateKeyWarning {{
    background:{p['warn_bg']}; color:{p['warn_text']};
    border:1px solid {p['warn_border']}; border-radius:7px; padding:8px 12px; font-weight:600;
}}
QFrame#HubCard {{
    background:{p['card']}; border:1px solid {p['card_border']}; border-radius:9px;
}}
QFrame#Metric {{ background:{p['card']}; border:1px solid {p['card_border']}; border-radius:10px; }}
QFrame#Metric QLabel {{ background:transparent; border:none; }}
QLabel#Value {{ font-size:23px; font-weight:600; color:{p['text']}; }}
QGroupBox {{
    border:1px solid {p['card_border']}; border-radius:8px; margin-top:12px;
    padding:14px 12px 10px; font-weight:600; color:{p['text']};
}}
QGroupBox::title {{ subcontrol-origin:margin; left:12px; padding:0 5px; }}
QScrollArea, QScrollArea#LauncherScroll {{ border:none; background:transparent; }}
QPushButton#ToolCard {{
    background:{p['card']}; border:1px solid {p['card_border']}; border-radius:10px; padding:0;
}}
QPushButton#ToolCard:hover {{ background:{p['card_hover']}; border-color:{p['card_border_hover']}; }}
QPushButton#ToolCard:pressed {{ background:{p['card_pressed']}; }}
QPushButton#ToolCard:focus {{ border:2px solid {p['accent']}; }}
QPushButton#ToolCard:disabled {{ background:{p['card_disabled']}; border-color:{p['disabled_border']}; }}
QPushButton#ToolCard QLabel {{ background:transparent; border:none; }}
QLabel#CardTitle {{ font-size:14px; font-weight:600; color:{p['text']}; }}
QLabel#CardDescription {{ font-size:11px; color:{p['muted']}; }}
QLabel#CardTitle:disabled, QLabel#CardDescription:disabled {{ color:{p['disabled_text']}; }}

QPushButton {{
    background:{p['sec_bg']}; color:{p['sec_text']}; border:1px solid {p['sec_border']};
    border-radius:7px; padding:7px 15px; font-weight:500;
}}
QPushButton:hover {{ background:{p['sec_hover']}; border-color:{p['card_border_hover']}; }}
QPushButton:focus {{ border:2px solid {p['accent']}; padding:6px 14px; }}
QPushButton:disabled {{
    color:{p['disabled_text']}; border-color:{p['disabled_border']}; background:{p['disabled_bg']};
}}
QPushButton:checked {{
    background:{p['warn_bg']}; border:2px solid {p['accent']}; color:{p['warn_text']};
    font-weight:600; padding:6px 14px;
}}

QPushButton#PrimaryButton, QPushButton#DisplayApply, QPushButton#DisplayKeep, QPushButton#Apply, QPushButton#create {{
    background:{p['cta_bg']}; color:{p['cta_text']}; border:1px solid {p['cta_bg']}; font-weight:700;
}}
QPushButton#PrimaryButton:hover, QPushButton#DisplayApply:hover, QPushButton#DisplayKeep:hover, QPushButton#Apply:hover, QPushButton#create:hover {{
    background:{p['cta_hover']}; border-color:{p['cta_hover']};
}}
QPushButton#PrimaryButton:focus, QPushButton#DisplayApply:focus, QPushButton#DisplayKeep:focus, QPushButton#Apply:focus, QPushButton#create:focus {{
    border:2px solid {p['accent']}; padding:6px 14px;
}}
QPushButton#PrimaryButton:disabled, QPushButton#DisplayApply:disabled, QPushButton#DisplayKeep:disabled, QPushButton#Apply:disabled, QPushButton#create:disabled {{
    color:{p['disabled_text']}; border-color:{p['disabled_border']}; background:{p['disabled_bg']};
}}

QPushButton#DangerButton, QPushButton#delete {{
    background:{p['danger_bg']}; color:{p['danger_text']}; border:1px solid {p['danger_border']}; font-weight:600;
}}
QPushButton#DangerButton:hover, QPushButton#delete:hover {{ background:{p['danger_hover']}; }}
QPushButton#DangerButton:focus, QPushButton#delete:focus {{ border:2px solid {p['accent']}; padding:6px 14px; }}
QPushButton#DangerButton:disabled, QPushButton#delete:disabled {{
    color:{p['disabled_text']}; border-color:{p['disabled_border']}; background:{p['disabled_bg']};
}}

QPushButton#SettingsExit {{ padding:4px 12px; font-size:12px; border-radius:6px; min-width:0; }}

QLineEdit, QComboBox, QSpinBox, QDateTimeEdit, QPlainTextEdit, QListWidget, QTableWidget, QTextBrowser {{
    background:{p['input']}; color:{p['text']}; border:1px solid {p['input_border']};
    border-radius:7px; padding:7px 10px;
    selection-background-color:{p['popup_selected']}; selection-color:{p['text']};
}}
QLineEdit, QComboBox, QSpinBox, QDateTimeEdit {{ min-height:20px; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateTimeEdit:focus, QPlainTextEdit:focus, QListWidget:focus, QTableWidget:focus {{
    border:2px solid {p['accent']}; padding:6px 9px;
}}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDateTimeEdit:disabled {{
    color:{p['disabled_text']}; border-color:{p['disabled_border']}; background:{p['disabled_bg']};
}}

QComboBox {{ combobox-popup:0; padding-right:28px; }}
QComboBox:focus {{ padding-right:27px; }}
QComboBox::drop-down {{
    subcontrol-origin:padding; subcontrol-position:center right;
    width:24px; border:none; background:transparent;
}}
QComboBox::down-arrow {{ image:url({chevron}); width:12px; height:8px; }}
QComboBoxPrivateContainer {{ background:{p['popup']}; border:none; padding:0px; margin:0px; }}
QComboBox QAbstractItemView {{
    background:{p['popup']}; color:{p['text']}; border:1px solid {p['input_border']};
    border-radius:7px; padding:4px; outline:0;
    selection-background-color:{p['popup_selected']}; selection-color:{p['text']};
}}
QComboBox QAbstractItemView::item {{ min-height:28px; padding:4px 8px; border-radius:4px; }}
QComboBox QAbstractItemView::item:selected {{ background:{p['popup_selected']}; color:{p['text']}; }}

QListWidget::item {{ padding:8px 8px; border-radius:5px; }}
QListWidget::item:selected {{ background:{p['popup_selected']}; color:{p['text']}; }}

QTableWidget {{ gridline-color:{p['divider']}; padding:0px; }}
QTableWidget::item {{ padding:6px 8px; }}
QTableWidget::item:selected {{ background:{p['popup_selected']}; color:{p['text']}; }}
QHeaderView::section {{
    background:{p['table_header']}; color:{p['muted']}; font-weight:600;
    border:none; border-bottom:1px solid {p['card_border']}; padding:7px 10px;
}}

QCheckBox, QRadioButton {{ spacing:8px; color:{p['text']}; background:transparent; }}
QCheckBox::indicator, QAbstractItemView::indicator {{
    width:18px; height:18px; border:2px solid {p['muted']}; border-radius:4px; background:{p['input']};
}}
QCheckBox::indicator:checked, QAbstractItemView::indicator:checked {{
    background:{p['accent']}; border-color:{p['text']};
}}
QCheckBox::indicator:disabled, QAbstractItemView::indicator:disabled {{
    border-color:{p['disabled_border']}; background:{p['disabled_bg']};
}}
QCheckBox:focus {{ outline:1px solid {p['accent']}; }}
QRadioButton::indicator {{
    width:18px; height:18px; border:2px solid {p['muted']}; border-radius:10px; background:{p['input']};
}}
QRadioButton::indicator:checked {{
    border-color:{p['accent']};
    background:qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
      stop:0 {p['accent']}, stop:0.48 {p['accent']}, stop:0.56 {p['input']}, stop:1 {p['input']});
}}

QProgressBar {{
    border:1px solid {p['input_border']}; border-radius:6px; background:{p['input']};
    text-align:center; color:{p['text']}; min-height:18px;
}}
QProgressBar::chunk {{ background:{p['accent']}; border-radius:5px; }}

QTabWidget::pane {{ border:1px solid {p['card_border']}; border-radius:8px; background:{p['window']}; }}
QTabBar::tab {{
    background:{p['sec_bg']}; color:{p['muted']}; border:1px solid {p['card_border']};
    border-bottom:none; border-top-left-radius:7px; border-top-right-radius:7px;
    padding:7px 14px; margin-right:4px;
}}
QTabBar::tab:selected {{ background:{p['card']}; color:{p['text']}; font-weight:600; border-color:{p['accent']}; }}

QScrollBar:vertical {{
    background:{p['scroll_track']}; border:none; border-radius:7px; width:14px; margin:0px;
}}
QScrollBar:horizontal {{
    background:{p['scroll_track']}; border:none; border-radius:7px; height:14px; margin:0px;
}}
QScrollBar::handle:vertical {{
    background:{p['scroll_thumb']}; border:3px solid {p['scroll_track']}; border-radius:7px; min-height:28px;
}}
QScrollBar::handle:horizontal {{
    background:{p['scroll_thumb']}; border:3px solid {p['scroll_track']}; border-radius:7px; min-width:28px;
}}
QScrollBar::handle:hover {{ background:{p['scroll_thumb_hover']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width:0px; height:0px; border:none; background:none; }}
QScrollBar::up-arrow, QScrollBar::down-arrow, QScrollBar::left-arrow, QScrollBar::right-arrow {{
    image:none; width:0px; height:0px; border:none; background:none;
}}
QScrollBar::add-page, QScrollBar::sub-page {{ background:none; border:none; }}
QAbstractScrollArea::corner {{ background:{p['scroll_track']}; border:none; }}

QMessageBox {{ background:{p['modal']}; color:{p['text']}; }}
QMessageBox QLabel {{ background:transparent; color:{p['text']}; }}
QMessageBox QPushButton {{ min-width:96px; }}
QFrame#HoverPopup {{
    background:{p['hover_popup_bg']}; border:1px solid {p['hover_popup_border']}; border-radius:8px;
}}
QLabel#HoverText {{ background:transparent; color:{p['text']}; font-size:12px; }}
QToolTip {{ background:{p['hover_popup_bg']}; color:{p['text']}; border:1px solid {p['hover_popup_border']}; }}
"""


def desktop_stylesheet(mode: str | None = None) -> str:
    p = palette(mode)
    return f"""
QWidget#VaultSurface {{ background-color:{p['canvas']}; }}
QLabel {{ background:transparent; border:none; color:{p['text']}; }}
QWidget#CenterBody, QWidget#Header, QWidget#CardGrid, QWidget#Footer,
QWidget#CreditBox, QWidget#FooterSpacer, QWidget#PowerControls,
QWidget#PowerInfo, QWidget#PowerIconRow {{ background:transparent; }}
QScrollArea#CenterScroll {{ background:transparent; border:none; }}
QLabel#MainTitle {{ font-size:28px; font-weight:700; color:{p['text']}; }}
QLabel#MainSubtitle {{ font-size:14px; color:{p['muted']}; }}
QPushButton#ToolCard {{
    background:{p['card']}; border:1px solid {p['card_border']}; border-radius:10px; padding:0px;
}}
QPushButton#ToolCard:hover {{ background:{p['card_hover']}; border-color:{p['card_border_hover']}; }}
QPushButton#ToolCard:pressed {{ background:{p['card_pressed']}; }}
QPushButton#ToolCard:focus {{ border:2px solid {p['accent']}; }}
QPushButton#ToolCard:disabled {{ background:{p['card_disabled']}; border-color:{p['disabled_border']}; }}
QPushButton#ToolCard QLabel {{ background:transparent; border:none; }}
QLabel#CardTitle {{ font-size:14px; font-weight:600; color:{p['text']}; }}
QLabel#CardDescription {{ font-size:11px; color:{p['muted']}; }}
QLabel#CardTitle:disabled, QLabel#CardDescription:disabled {{ color:{p['disabled_text']}; }}
QFrame#HoverPopup {{
    background:{p['hover_popup_bg']}; border:1px solid {p['hover_popup_border']}; border-radius:8px;
}}
QLabel#HoverText {{ background:transparent; color:{p['text']}; font-size:12px; }}
QLabel#Credit {{ font-size:12px; color:{p['credit_text']}; }}
QPushButton#SettingsControl, QPushButton#Restart {{
    background:{p['footer_btn_bg']}; border:1px solid {p['footer_btn_border']};
    border-radius:10px; padding:0px;
}}
QPushButton#SettingsControl:hover, QPushButton#Restart:hover {{
    background:{p['footer_btn_hover']}; border-color:{p['card_border_hover']};
}}
QPushButton#Shutdown {{
    background:{p['footer_shutdown_bg']}; border:1px solid {p['footer_shutdown_border']};
    border-radius:10px; padding:0px;
}}
QPushButton#Shutdown:hover {{ border-color:{p['danger_bg']}; }}
QPushButton#Shutdown:focus, QPushButton#Restart:focus, QPushButton#SettingsControl:focus {{
    border:2px solid {p['accent']};
}}
QPushButton#SystemClock {{
    background:transparent; color:{p['muted']}; border:1px solid transparent;
    border-radius:7px; padding:2px 7px; font-size:12px;
}}
QPushButton#SystemClock:hover {{ background:{p['footer_btn_hover']}; border-color:{p['card_border']}; }}
QPushButton#SystemClock:focus {{ border-color:{p['accent']}; color:{p['text']}; }}
QMessageBox {{ background-color:{p['modal']}; color:{p['text']}; }}
QMessageBox QLabel {{ background:transparent; color:{p['text']}; }}
QMessageBox QPushButton {{ min-width:88px; }}
"""


def taskbar_stylesheet(mode: str | None = None) -> str:
    p = palette(mode)
    return f"""
QWidget#VaultTaskbar {{ background:{p['taskbar_bg']}; border-top:1px solid {p['taskbar_border']}; }}
QPushButton {{ background:transparent; border:none; border-radius:5px; color:{p['taskbar_btn_text']}; padding:3px 8px; text-align:left; }}
QPushButton:hover {{ background:{p['taskbar_btn_hover']}; }}
QPushButton:pressed {{ background:{p['taskbar_btn_pressed']}; }}
QPushButton:focus {{ border:1px solid {p['accent']}; }}
QPushButton[active="true"] {{ background:{p['taskbar_btn_active']}; color:{p['taskbar_btn_active_text']}; }}
QPushButton[minimized="true"] {{ color:{p['taskbar_btn_minimized']}; }}
QPushButton[compact="true"] {{ padding:0px; text-align: center; }}
QPushButton#HomeButton {{ padding:0px; border-radius:4px; text-align: center; }}
QMenu {{ background:{p['modal']}; border:1px solid {p['modal_border']}; color:{p['text']}; padding:4px; }}
QMenu::item {{ padding:7px 28px 7px 14px; border-radius:4px; }}
QMenu::item:selected {{ background:{p['popup_selected']}; color:{p['text']}; }}
QMenu::item:disabled {{ color:{p['disabled_text']}; }}
"""


def guide_document_style(mode: str | None = None) -> str:
    p = palette(mode)
    return f"""
body {{ color:{p['text']}; }}
h2 {{ font-size:22pt; font-weight:700; margin-top:0; margin-bottom:24px; color:{p['text']}; }}
h3 {{ font-size:17pt; font-weight:700; margin-top:32px; margin-bottom:14px; color:{p['text']}; }}
p, li {{ line-height:150%; color:{p['text']}; }}
p {{ margin-top:0; margin-bottom:20px; }}
ol, ul {{ margin-top:8px; margin-bottom:24px; }}
li {{ margin-bottom:10px; }}
pre {{ font-family:'DejaVu Sans Mono'; font-size:13pt; white-space:pre-wrap; }}
table {{ border-color:{p['doc_table_border']}; }}
th {{ background:{p['table_header']}; color:{p['text']}; }}
th, td {{ padding:9px; border-color:{p['doc_table_border']}; }}
"""


def window_icon() -> QIcon:
    svg = branding_path('bitcoin-ui.svg')
    path = svg if svg.is_file() else branding_path('bitcoin-ui.png')
    return QIcon(str(path)) if path.is_file() else QIcon()


def footer_vector_icon(kind: str, mode: str | None = None) -> QIcon:
    """Render crisp HiDPI vector icons for Home footer Settings/Restart/Shutdown/Clock."""
    p = palette(mode)
    if kind == 'clock':
        size = 36
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(2.0, 2.0)
        painter.setPen(QPen(QColor(p['muted']), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QRectF(2.2, 2.2, 13.6, 13.6))
        painter.drawLine(QPointF(9.0, 5.0), QPointF(9.0, 9.0))
        painter.drawLine(QPointF(9.0, 9.0), QPointF(12.2, 10.6))
        painter.end()
        pixmap.setDevicePixelRatio(2.0)
        return QIcon(pixmap)

    size = 96
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(2.0, 2.0)
    color = QColor(p['footer_shutdown_text'] if kind == 'shutdown' else p['footer_btn_text'])
    painter.setPen(QPen(color, 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(Qt.NoBrush)

    if kind == 'settings':
        cx, cy = 24.0, 24.0
        for i in range(8):
            angle = i * (math.pi / 4.0)
            painter.drawLine(
                QPointF(cx + 11.2 * math.cos(angle), cy + 11.2 * math.sin(angle)),
                QPointF(cx + 14.4 * math.cos(angle), cy + 14.4 * math.sin(angle)),
            )
        painter.drawEllipse(QPointF(cx, cy), 9.6, 9.6)
        painter.drawEllipse(QPointF(cx, cy), 3.8, 3.8)
    elif kind == 'restart':
        painter.drawArc(QRectF(12, 12, 24, 24), 45 * 16, 275 * 16)
        painter.drawLine(QPointF(33.0, 12.5), QPointF(33.5, 19.5))
        painter.drawLine(QPointF(33.5, 19.5), QPointF(26.8, 18.8))
    elif kind == 'shutdown':
        painter.drawLine(QPointF(24.0, 11.5), QPointF(24.0, 22.0))
        painter.drawArc(QRectF(12.5, 12.5, 23, 23), 128 * 16, 284 * 16)

    painter.end()
    pixmap.setDevicePixelRatio(2.0)
    return QIcon(pixmap)


def build_palette(mode: str | None = None) -> QPalette:
    p = palette(mode)
    pal = QPalette()
    for role, color in [
        ('Window', p['window']), ('WindowText', p['text']), ('Base', p['input']),
        ('AlternateBase', p['sec_bg']), ('Text', p['text']), ('Button', p['sec_bg']),
        ('ButtonText', p['sec_text']), ('ToolTipBase', p['hover_popup_bg']),
        ('ToolTipText', p['text']), ('Highlight', p['accent']),
        ('HighlightedText', p['cta_text']), ('PlaceholderText', p['hint']),
        ('Light', p['sec_border']), ('Mid', p['card_border']),
        ('Dark', p['window']), ('Shadow', p['canvas']),
    ]:
        pal.setColor(getattr(QPalette, role), QColor(color))
    for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor(p['disabled_text']))
    return pal


def configure_application(app: QApplication, mode: str | None = None) -> None:
    mode = normalize_theme(load_theme() if mode is None else mode)
    app.setStyle('Fusion')
    paths = [str(branding_path('').parent / 'icons'), '/usr/share/icons', '/usr/local/share/icons', ':/icons']
    QIcon.setThemeSearchPaths(list(dict.fromkeys(paths)))
    QIcon.setThemeName('Adwaita')
    QIcon.setFallbackThemeName('hicolor')
    app.setPalette(build_palette(mode))
    icon = window_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)


def _gtk3_css(mode: str) -> str:
    p = PALETTES[mode]
    return f"""/* VAULT_WIDE_FILE_PLACES_V1: same readable Places width as Node. */
placessidebar {{ min-width: 300px; }}

entry:focus,
spinbutton:focus,
combobox button:focus,
button:focus {{
    outline-color: {p['accent']};
}}

row:selected,
treeview.view:selected,
iconview.view:selected {{
    background-color: {p['warn_bg']};
    color: {p['warn_text']};
}}
"""


def _gtk4_css(mode: str) -> str:
    p = PALETTES[mode]
    return f"""/* VAULT_NATIVE_POPOVER_OPAQUE_V1
 * Openbox deliberately runs without a compositor. GTK4 menu surfaces must
 * paint their whole rectangle, including the space around the arrow/content.
 * Keep the native palette and menu behavior; avoid alpha shadows/corners.
 */
popover.background {{
    background-color: @popover_bg_color;
    background-image: none;
    border-radius: 0;
    box-shadow: none;
    margin: 0;
}}
popover.background > contents {{
    border-radius: 0;
    box-shadow: none;
    margin: 0;
}}

/* VAULT_WIDE_FILE_PLACES_V1: same readable Places width as Node. */
placessidebar {{ min-width: 300px; }}

entry:focus,
button:focus {{
    outline-color: {p['accent']};
}}
"""


def _sync_keepassxc_theme(home: Path, mode: str) -> None:
    cfg = home / '.config/keepassxc/keepassxc.ini'
    if cfg.is_symlink():
        return
    try:
        kpx_theme = 'classic' if mode == 'light' else 'dark'
        target = f'ApplicationTheme={kpx_theme}'
        if cfg.is_file():
            st = cfg.lstat()
            if st.st_uid != os.getuid() or (st.st_mode & 0o077) != 0:
                return
            raw = cfg.read_text(encoding='utf-8')
        else:
            skel = Path('/etc/skel/.config/keepassxc/keepassxc.ini')
            if not skel.is_file() or skel.is_symlink():
                return
            raw = skel.read_text(encoding='utf-8')
        lines = raw.splitlines()
        if any(line.startswith('ApplicationTheme=') for line in lines):
            new_lines = [target if line.startswith('ApplicationTheme=') else line for line in lines]
        elif '[GUI]' in lines:
            idx = lines.index('[GUI]') + 1
            new_lines = lines[:idx] + [target] + lines[idx:]
        else:
            new_lines = lines + ['', '[GUI]', target]
        _atomic_write_text(cfg, '\n'.join(new_lines) + '\n', mode=0o600)
    except (OSError, ValueError):
        pass


def sync_desktop_theme(mode: str) -> None:
    """Best-effort live sync for GTK3/4, Terminal, KeePassXC, and Openbox."""
    mode = normalize_theme(mode)
    p = PALETTES[mode]
    prefer_dark = '1' if mode == 'dark' else '0'
    gtk_theme = 'Adwaita-dark' if mode == 'dark' else 'Adwaita'
    home = Path.home()

    try:
        _atomic_write_text(
            home / '.config/gtk-3.0/settings.ini',
            f'[Settings]\ngtk-theme-name={gtk_theme}\n'
            f'gtk-application-prefer-dark-theme={prefer_dark}\n'
            'gtk-icon-theme-name=Adwaita\ngtk-recent-files-enabled=false\n'
            'gtk-recent-files-max-age=0\n',
            mode=0o600,
        )
        _atomic_write_text(home / '.config/gtk-3.0/gtk.css', _gtk3_css(mode), mode=0o600)
        _atomic_write_text(
            home / '.config/gtk-4.0/settings.ini',
            f'[Settings]\ngtk-theme-name={gtk_theme}\n'
            f'gtk-application-prefer-dark-theme={prefer_dark}\n'
            'gtk-icon-theme-name=Adwaita\ngtk-recent-files-enabled=false\n',
            mode=0o600,
        )
        _atomic_write_text(home / '.config/gtk-4.0/gtk.css', _gtk4_css(mode), mode=0o600)
        term_fg = '#e5e5e5' if mode == 'dark' else '#161616'
        term_bg = '#0a0a0a' if mode == 'dark' else '#faf9f6'
        term_sel_bg = '#343434' if mode == 'dark' else '#e2dfd7'
        _atomic_write_text(
            home / '.config/xfce4/terminal/terminalrc',
            f'[Configuration]\nColorForeground={term_fg}\nColorBackground={term_bg}\n'
            f"ColorCursor={p['accent']}\nColorSelectionUseDefault=FALSE\n"
            f'ColorSelectionBackground={term_sel_bg}\nColorSelection={term_fg}\n'
            'ScrollingBar=TERMINAL_SCROLLBAR_RIGHT\nMiscMenubarDefault=TRUE\n',
            mode=0o600,
        )
    except (OSError, ValueError):
        pass

    _sync_keepassxc_theme(home, mode)

    ob_cfg = home / '.config/bitcoin-core-vault/openbox.xml'
    base_ob = Path('/usr/share/core-vault/openbox.xml')
    if base_ob.is_file() and not ob_cfg.is_symlink():
        try:
            text = ob_cfg.read_text(encoding='utf-8') if ob_cfg.is_file() else base_ob.read_text(encoding='utf-8')
            new_text = text.replace('<name>CoreVault-Light</name>', f"<name>{p['openbox_theme']}</name>")
            new_text = new_text.replace('<name>CoreVault</name>', f"<name>{p['openbox_theme']}</name>")
            if new_text != text or not ob_cfg.exists():
                _atomic_write_text(ob_cfg, new_text, mode=0o644)
                subprocess.run(['/usr/bin/openbox', '--reconfigure'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               check=False, timeout=3)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
