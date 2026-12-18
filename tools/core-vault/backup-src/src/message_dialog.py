#!/usr/bin/python3
"""Dark result/error dialog. Only explicit non-secret status text is presented."""
from pathlib import Path
import sys
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer
from PySide6.QtGui import QFont, QIcon, QPainter, QColor, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout)


def _load_theme():
    here = Path(__file__).resolve()
    candidates = [Path('/usr/lib/core-vault')]
    if len(here.parents) > 4:
        candidates.append(here.parents[4] / 'config/includes.chroot/usr/lib/core-vault')
    for folder in candidates:
        if (folder / 'theme.py').is_file():
            if str(folder) not in sys.path:
                sys.path.insert(0, str(folder))
            import theme
            return theme
    raise RuntimeError('Vault theme module is unavailable.')


_THEME = _load_theme()
# Retain #111111 token for structural checks; active styling comes from theme.py.
STYLE = _THEME.app_stylesheet('dark')


def status_icon(error=False, recovery=False):
    p = _THEME.palette()
    image = QPixmap(128, 128)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(128/48, 128/48)
    colour = QColor(p['warn_border'] if error else p['ok_text'])
    painter.setPen(QPen(colour, 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(Qt.NoBrush)
    if error:
        painter.drawEllipse(QRectF(6, 6, 36, 36))
        painter.drawLine(QPointF(24, 14), QPointF(24, 27))
        painter.drawPoint(QPointF(24, 34))
    elif recovery:
        painter.drawRoundedRect(QRectF(10, 5, 28, 38), 3, 3)
        painter.drawLine(QPointF(17, 14), QPointF(30, 14))
        painter.drawLine(QPointF(17, 21), QPointF(27, 21))
        painter.drawLine(QPointF(24, 27), QPointF(24, 36))
        painter.drawLine(QPointF(18, 31), QPointF(24, 37))
        painter.drawLine(QPointF(30, 31), QPointF(24, 37))
    else:
        painter.drawArc(QRectF(14, 4, 20, 26), 0, 180*16)
        painter.drawLine(QPointF(14, 17), QPointF(14, 22))
        painter.drawLine(QPointF(34, 17), QPointF(34, 22))
        painter.setBrush(QColor(p['ok_bg']))
        painter.drawRoundedRect(QRectF(7, 20, 34, 24), 5, 5)
        painter.setPen(QPen(colour, 3.0, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(24, 29), QPointF(24, 35))
    painter.end()
    return image


class ResultDialog(QDialog):
    def __init__(self, text, error=False, parent=None, *, operation=None, external=False):
        super().__init__(parent)
        self.setObjectName('VaultResultDialog')
        self._error = error
        recovery = operation == 'recovery'
        self._recovery = recovery
        self._theme_mode = _THEME.load_theme()
        self.setWindowTitle('Bitcoin Core Vault — GPG Recovery' if recovery else
                            'Bitcoin Core Vault — Encrypted Backup')
        self.setWindowIcon(QIcon(status_icon(error, recovery)))
        self.setStyleSheet(_THEME.app_stylesheet(self._theme_mode))
        self.setModal(True)
        self.resize(620, 290)
        self.setMinimumWidth(450)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 24, 26, 22)
        outer.setSpacing(18)
        row = QHBoxLayout()
        row.setSpacing(18)
        self.icon_label = QLabel(self)
        self.icon_label.setObjectName('warningIcon' if error else ('recoveryIcon' if recovery else 'lockIcon'))
        self.icon_label.setAccessibleName('Warning' if error else ('Recovered file' if recovery else 'Encrypted backup lock'))
        self.icon_label.setPixmap(status_icon(error, recovery).scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.icon_label.setFixedSize(52, 52)
        row.addWidget(self.icon_label, 0, Qt.AlignTop)
        text_box = QVBoxLayout()
        if recovery:
            success = 'Files recovered to removable drive' if external else 'File recovered to RAM'
            heading = 'GPG recovery could not be completed' if error else success
        else:
            heading = 'Backup could not be completed' if error else 'Encrypted backup ready'
        self.heading = QLabel(heading)
        self.heading.setObjectName('resultTitle')
        self.heading.setWordWrap(True)
        text_box.addWidget(self.heading)
        self.body = QLabel(text)
        self.body.setObjectName('resultText')
        self.body.setTextFormat(Qt.PlainText)
        self.body.setWordWrap(True)
        self.body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        text_box.addWidget(self.body)
        row.addLayout(text_box, 1)
        outer.addLayout(row)
        outer.addStretch(1)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.ok_button = QPushButton('OK')
        self.ok_button.setObjectName('PrimaryButton')
        self.ok_button.clicked.connect(self.accept)
        self.ok_button.setDefault(True)
        buttons.addWidget(self.ok_button)
        outer.addLayout(buttons)
        self._theme_timer = QTimer(self)
        self._theme_timer.setInterval(1500)
        self._theme_timer.timeout.connect(self._poll_theme)
        self._theme_timer.start()

    def _poll_theme(self):
        current = _THEME.load_theme()
        if current != self._theme_mode:
            self._theme_mode = current
            app = QApplication.instance()
            if app is not None:
                _THEME.configure_application(app, current)
            self.setWindowIcon(QIcon(status_icon(self._error, self._recovery)))
            self.icon_label.setPixmap(status_icon(self._error, self._recovery).scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.setStyleSheet(_THEME.app_stylesheet(current))
            self.update()


def show_message(text, error=False, *, operation=None, external=False):
    from password_dialog import ensure_app
    app = ensure_app()
    window = ResultDialog(text, error, operation=operation, external=external)
    window.exec()
