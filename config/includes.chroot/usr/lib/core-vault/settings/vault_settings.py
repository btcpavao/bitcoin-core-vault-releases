"""Local Settings windows for the offline, RAM-only Vault desktop."""
import os
from pathlib import Path
import subprocess
import sys

from PySide6.QtCore import QPoint, Qt, QSize, QThread, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QMessageBox, QPushButton, QScrollArea, QStyle, QVBoxLayout, QWidget,
)

SETTINGS_HOVER_DELAY_MS = 380

ASSETS = Path('/usr/share/core-vault')
if not ASSETS.is_dir():
    ASSETS = Path(__file__).resolve().parents[3] / 'share/core-vault'

THEME_DIR = Path('/usr/lib/core-vault')
if not (THEME_DIR / 'theme.py').is_file():
    THEME_DIR = Path(__file__).resolve().parents[1]
if str(THEME_DIR) not in sys.path:
    sys.path.insert(0, str(THEME_DIR))
from theme import app_stylesheet, load_theme

# Same unified control/card styling across Dark and Light themes.
STYLE = app_stylesheet('dark')


class Job(QThread):
    success = Signal(object)
    failure = Signal(str)

    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.operation = operation

    def run(self):
        try:
            self.success.emit(self.operation())
        except (ValueError, RuntimeError) as error:
            self.failure.emit(str(error))
        except Exception:
            self.failure.emit('The local setting could not be applied. Please check the connected device and try again.')
        finally:
            self.operation = None


def open_window(home, key, factory):
    root = getattr(home, 'navigation_owner', None) or home
    if not hasattr(root, '_settings_windows'):
        root._settings_windows = {}
    current = root._settings_windows.get(key)
    if current is not None:
        if hasattr(current, 'reload_theme'):
            current.reload_theme()
        elif hasattr(current, 'setStyleSheet'):
            current.setStyleSheet(app_stylesheet())
        if current.isMinimized():
            current.showNormal()
        current.show(); current.raise_(); current.activateWindow()
        return current
    dialog = factory()
    dialog.setParent(None, Qt.Window)
    dialog.navigation_owner = root
    dialog.setWindowFlag(Qt.WindowMinimizeButtonHint, True)
    dialog.setWindowModality(Qt.NonModal)
    dialog.setModal(False)
    root._settings_windows[key] = dialog

    def finished(_):
        if root._settings_windows.get(key) is dialog:
            root._settings_windows.pop(key, None)
        dialog.deleteLater()

    dialog.finished.connect(finished)
    dialog.show(); dialog.raise_(); dialog.activateWindow()
    return dialog


def display_module():
    path = Path('/usr/share/core-desktop')
    if not path.is_dir():
        path = Path(__file__).resolve().parents[3] / 'share/core-desktop'
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    from core_display_settings import DisplaySettingsDialog
    return DisplaySettingsDialog


def show_display(home, imported_profile=None):
    return open_window(home, 'display_settings', lambda: display_module()(
        product='vault', parent=home, imported_profile=imported_profile))


def show_profiles(home, mode='export'):
    from device_profiles import DeviceProfilesDialog
    return open_window(home, 'device_profiles', lambda: DeviceProfilesDialog(
        'vault', home, initial_mode=mode))


class HintPushButton(QPushButton):
    def __init__(self, text, help_text, show_help, hide_help):
        super().__init__(text)
        self.help_text = help_text
        self.show_help_callback = show_help
        self.hide_help_callback = hide_help
        self.setAccessibleDescription(help_text)
        self.setCursor(Qt.PointingHandCursor)
        self.hover_timer = QTimer(self)
        self.hover_timer.setSingleShot(True)
        self.hover_timer.setInterval(SETTINGS_HOVER_DELAY_MS)
        self.hover_timer.timeout.connect(lambda: self.show_help_callback(self))

    def enterEvent(self, event):
        if self.show_help_callback is not None:
            self.hover_timer.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hover_timer.stop()
        if self.hide_help_callback is not None:
            self.hide_help_callback(self)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self.hover_timer.stop()
        if self.hide_help_callback is not None:
            self.hide_help_callback(self)
        super().mousePressEvent(event)


class Card(QPushButton):
    def __init__(self, title, detail, icon, action,
                 help_text=None, show_help=None, hide_help=None):
        super().__init__()
        self.help_text = help_text or detail
        self.show_help_callback = show_help
        self.hide_help_callback = hide_help
        self.setObjectName('ToolCard')
        self.setAccessibleName(title)
        self.setAccessibleDescription(self.help_text)
        if show_help is None:
            self.setToolTip(self.help_text)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumWidth(0)
        self.setFixedHeight(148)
        self.hover_timer = QTimer(self)
        self.hover_timer.setSingleShot(True)
        self.hover_timer.setInterval(SETTINGS_HOVER_DELAY_MS)
        if show_help is not None:
            self.hover_timer.timeout.connect(lambda: self.show_help_callback(self))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(7, 9, 7, 9)
        layout.setSpacing(3)
        image = QLabel()
        image.setFixedHeight(42)
        pix = icon.pixmap(QSize(84, 84))
        if not pix.isNull():
            pix = pix.scaled(84, 84, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pix.setDevicePixelRatio(2.0)
        image.setPixmap(pix)
        heading = QLabel(title)
        heading.setObjectName('CardTitle')
        heading.setWordWrap(True)
        heading.setMinimumHeight(45)
        heading.setMaximumHeight(55)
        text = QLabel(detail)
        text.setObjectName('CardDescription')
        text.setWordWrap(True)
        text.setMinimumHeight(28)
        for item in (image, heading, text):
            item.setAlignment(Qt.AlignCenter)
            item.setAttribute(Qt.WA_TransparentForMouseEvents)
            layout.addWidget(item)
        self.clicked.connect(action)

    def enterEvent(self, event):
        if self.show_help_callback is not None:
            self.hover_timer.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hover_timer.stop()
        if self.hide_help_callback is not None:
            self.hide_help_callback(self)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self.hover_timer.stop()
        if self.hide_help_callback is not None:
            self.hide_help_callback(self)
        super().mousePressEvent(event)


def icon(name, fallback):
    asset = QIcon(str(ASSETS / 'icons' / name))
    return asset if not asset.isNull() else QApplication.style().standardIcon(fallback)


class VaultSettingsDialog(QDialog):
    def __init__(self, home):
        super().__init__(home)
        self.home = home
        self.self_test = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        self.setWindowTitle('Settings')
        self.setWindowIcon(QIcon(str(ASSETS / 'icons/settings.svg')))
        self.setStyleSheet(app_stylesheet())
        screen = QApplication.primaryScreen()
        area = screen.availableGeometry() if screen else None
        self.resize(min(960, max(560, area.width()-40)) if area else 900,
                    min(555, max(440, area.height()-40)) if area else 555)
        box = QVBoxLayout(self); box.setContentsMargins(18, 15, 18, 13)
        box.addStretch(1)
        title = QLabel('Settings'); title.setObjectName('Title'); title.setAlignment(Qt.AlignCenter)
        box.addWidget(title)
        from vault_device_state import notice
        subtitle = QLabel('Configure displays, local devices, date and time, and wallet backups.\n' + notice())
        subtitle.setWordWrap(True); subtitle.setObjectName('Muted'); subtitle.setAlignment(Qt.AlignCenter)
        box.addWidget(subtitle); box.addSpacing(24)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.page = QWidget(); self.grid = QGridLayout(self.page)
        self.grid.setContentsMargins(0, 0, 0, 0); self.grid.setSpacing(14)
        self.scroll.setWidget(self.page); box.addWidget(self.scroll, 1)
        entries = [
            ('Display Settings',
             'Resolution, size and multiple displays',
             'Adjust screen resolution, interface scaling, Dark or Light appearance, and multi-monitor layout for this offline session, or save them to a USB device profile.',
             'settings-display.svg', QStyle.SP_ComputerIcon, lambda: show_display(home)),
            ('Keyboard and Mouse',
             'Typing, buttons, scrolling and speed',
             'Choose your keyboard layout, typing repeat rate and Num Lock preference, or adjust mouse and touchpad speed, button order and natural scrolling.',
             'settings-mouse.png', QStyle.SP_ComputerIcon, self.keyboard),
            ('Date & Time',
             'Manual clock and local time zone',
             'Set the local time zone and adjust the hardware clock manually on this permanently offline Vault computer.',
             'settings-date-time.png', QStyle.SP_FileDialogDetailedView, self.date_time),
            ('Backup and Restore',
             'Encrypted wallet backups and recovery',
             'Create a verified GPG-encrypted Bitcoin Core wallet backup to save on USB or optical media, or decrypt an existing backup into the RAM-only Private Workspace.',
             'settings-chain-backup.png', QStyle.SP_DialogSaveButton, self.backups),
        ]
        self.cards = {}
        self.card_order = tuple(entry[0] for entry in entries)
        for title, detail, help_text, filename, fallback, action in entries:
            self.cards[title] = Card(
                title, detail, icon(filename, fallback),
                lambda checked=False, a=action: self._trigger_action(a),
                help_text=help_text,
                show_help=self.show_card_help,
                hide_help=self.hide_card_help,
            )
        self.reflow()
        box.addStretch(1)
        row = QHBoxLayout()
        profile_help = {
            'export': 'Save your display, keyboard, mouse and time zone preferences to a USB drive so they can be re-applied in future RAM-only Vault sessions.',
            'import': 'Load previously saved display, keyboard, mouse and time zone preferences from a USB drive into this offline session.',
        }
        for text, mode in [('Export device settings…', 'export'), ('Import device settings…', 'import')]:
            button = HintPushButton(text, profile_help[mode], self.show_card_help, self.hide_card_help)
            button.setObjectName('SettingsExit')
            button.clicked.connect(lambda checked=False, m=mode: self._trigger_action(lambda: show_profiles(home, m)))
            row.addWidget(button)
        row.addStretch(1)
        self.exit_button = HintPushButton(
            'Exit', 'Close Settings and return to the Bitcoin Core Vault desktop.',
            self.show_card_help, self.hide_card_help)
        self.exit_button.setObjectName('SettingsExit')
        self.exit_button.setAccessibleName('Exit Settings'); self.exit_button.setFixedSize(78, 32)
        self.exit_button.clicked.connect(self.reject); row.addWidget(self.exit_button)
        box.addLayout(row)
        self.build_hover_popup()

    def build_hover_popup(self):
        self.hover_popup = QFrame(self)
        self.hover_popup.setObjectName('HoverPopup')
        self.hover_popup.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        popup_layout = QVBoxLayout(self.hover_popup)
        popup_layout.setContentsMargins(12, 10, 12, 10)
        self.hover_text = QLabel()
        self.hover_text.setObjectName('HoverText')
        self.hover_text.setWordWrap(True)
        self.hover_text.setFixedWidth(310)
        popup_layout.addWidget(self.hover_text)
        self.hover_popup.hide()
        self.hover_card = None

    def show_card_help(self, card):
        if not card.underMouse() and not self.self_test:
            return
        self.hover_card = card
        self.hover_text.setText(card.help_text)
        self.hover_popup.adjustSize()
        p = card.mapTo(self, QPoint(0, 0))
        x = p.x() + (card.width() - self.hover_popup.width()) // 2
        y = p.y() - self.hover_popup.height() - 10
        x = max(10, min(x, self.width() - self.hover_popup.width() - 10))
        if y < 10:
            y = p.y() + card.height() + 10
        y = max(10, min(y, self.height() - self.hover_popup.height() - 10))
        self.hover_popup.move(x, y)
        self.hover_popup.show()
        self.hover_popup.raise_()

    def hide_card_help(self, card=None):
        if card is None or card is self.hover_card:
            self.hover_popup.hide()
            self.hover_card = None

    def _trigger_action(self, action):
        self.hide_card_help()
        action()

    def reflow(self):
        columns = 4 if self.width() >= 740 else 2
        rows = (len(self.cards)+columns-1)//columns
        content_height = rows*148+(rows-1)*14
        visible_height = min(content_height, max(120, self.height()-210))
        self.scroll.setMinimumHeight(visible_height)
        self.scroll.setMaximumHeight(content_height)
        scrollbar = self.style().pixelMetric(QStyle.PM_ScrollBarExtent) if content_height>visible_height else 0
        card_width = max(104, (self.width()-36-scrollbar-(columns-1)*14)//columns)
        while self.grid.count():
            self.grid.takeAt(0)
        for i, card in enumerate(self.cards.values()):
            card.setFixedWidth(card_width)
            self.grid.addWidget(card, i//columns, i % columns)

    def resizeEvent(self, event):
        if hasattr(self, 'hover_popup'):
            self.hide_card_help()
        if hasattr(self, 'cards'):
            self.reflow()
        super().resizeEvent(event)

    def hideEvent(self, event):
        if hasattr(self, 'hover_popup'):
            self.hide_card_help()
        super().hideEvent(event)

    def reload_theme(self, mode=None):
        self.setStyleSheet(app_stylesheet(mode))
        self.update()

    def keyboard(self):
        from vault_input_ui import KeyboardMouseDialog
        return open_window(self.home, 'keyboard_mouse', lambda: KeyboardMouseDialog(self))

    def date_time(self):
        from vault_time_ui import VaultDateTimeDialog
        return open_window(self.home, 'date_time', lambda: VaultDateTimeDialog(self))

    def backups(self):
        return open_window(self.home, 'backup_restore', lambda: BackupRestoreDialog(self))


class BackupRestoreDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.home = getattr(parent, 'home', None)
        self.setWindowTitle('Backup and Restore'); self.setStyleSheet(app_stylesheet())
        self.resize(650, 440)
        box = QVBoxLayout(self)
        title = QLabel('Backup and Restore'); title.setObjectName('Title'); box.addWidget(title)
        text = QLabel('Create a verified encrypted wallet backup, or decrypt an existing backup into Private Workspace. Please save necessary backups to external media before ending the session.')
        text.setWordWrap(True); box.addWidget(text)
        for caption, command in (
            ('Wallet Backup', ['/usr/local/bin/core-vault-wallet-backup']),
            ('Decrypt Backup', ['/usr/bin/core-vault-backup', 'decrypt'])):
            button = QPushButton(caption)
            if caption == 'Wallet Backup':
                button.setObjectName('PrimaryButton')
            button.clicked.connect(lambda checked=False, c=command: self.launch(c))
            box.addWidget(button)
        recovery = QLabel('After decrypting a wallet backup, open Bitcoin Core and choose File → Restore Wallet. Select the recovered wallet.dat and give the wallet a name. The recovered wallet remains in the private RAM workspace.')
        recovery.setWordWrap(True); recovery.setObjectName('Muted'); box.addWidget(recovery)
        core = QPushButton('Open Bitcoin Core')
        core.clicked.connect(lambda: self.launch(['/usr/local/bin/core-vault-bitcoin']))
        box.addWidget(core)
        box.addStretch(1)
        back = QPushButton('Back to Settings'); back.clicked.connect(self.reject); box.addWidget(back, 0, Qt.AlignLeft)

    def reload_theme(self, mode=None):
        self.setStyleSheet(app_stylesheet(mode))
        self.update()

    def launch(self, command):
        try:
            refresh = getattr(self.home, 'refresh_launch_environment', None)
            if refresh is not None:
                refresh()
            subprocess.Popen(command, start_new_session=True)
        except OSError:
            QMessageBox.warning(self, 'Application unavailable', 'Please check the installed Vault application and try again.')
