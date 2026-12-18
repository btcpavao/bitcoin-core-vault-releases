"""Structured card metadata, vector icons, and HTML section parser for Vault Guide."""
from __future__ import annotations

from html import escape, unescape
from html.parser import HTMLParser
import math
import re

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF


TONE_PALETTES = {
    'dark': {
        'alert': {'bg': '#2a120c', 'border': '#e0643a', 'text': '#ffd6c7'},
        'warn': {'bg': '#26140c', 'border': '#d97724', 'text': '#ffd9b3'},
        'accent': {'bg': '#26140c', 'border': '#d97724', 'text': '#ffd9b3'},
        'info': {'bg': '#131d29', 'border': '#4b86b4', 'text': '#cde6ff'},
        'ok': {'bg': '#102618', 'border': '#55d68b', 'text': '#b8f5cf'},
        'neutral': {'bg': '#181818', 'border': '#4a4a4a', 'text': '#f2f2f2'},
    },
    'light': {
        'alert': {'bg': '#fef2f2', 'border': '#dc2626', 'text': '#991b1b'},
        'warn': {'bg': '#fff6ed', 'border': '#e08b32', 'text': '#7c3a0a'},
        'accent': {'bg': '#fff6ed', 'border': '#d97706', 'text': '#7c3a0a'},
        'info': {'bg': '#eff6ff', 'border': '#2563eb', 'text': '#1e40af'},
        'ok': {'bg': '#ecfdf3', 'border': '#16a34a', 'text': '#166534'},
        'neutral': {'bg': '#f3f1ec', 'border': '#c2bfb6', 'text': '#161616'},
    },
}


def tone_colors(tone: str, mode: str = 'dark') -> dict[str, str]:
    """Return banner/pill colors for alert/warn/accent/info/ok/neutral tones."""
    pal = TONE_PALETTES['light' if mode == 'light' else 'dark']
    return dict(pal.get(tone, pal['accent']))


def _draw_vector(painter: QPainter, kind: str) -> None:
    """Draw a 24x24 logical monochrome stroke glyph using Qt vector primitives."""
    def ln(x1, y1, x2, y2):
        painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def rc(x, y, w, h, r=2.0):
        if r > 0:
            painter.drawRoundedRect(QRectF(x, y, w, h), r, r)
        else:
            painter.drawRect(QRectF(x, y, w, h))

    def el(cx, cy, rx, ry=None):
        ry = rx if ry is None else ry
        painter.drawEllipse(QPointF(cx, cy), rx, ry)

    if kind == 'unlock':
        rc(4, 11, 16, 10, 2.2)
        painter.drawArc(QRectF(7.5, 4, 9, 9), 20 * 16, 160 * 16)
        ln(7.5, 8.5, 7.5, 11)
        el(12, 16, 1.4)
    elif kind == 'lock':
        rc(4, 11, 16, 10, 2.2)
        painter.drawArc(QRectF(7.5, 4, 9, 9), 0, 180 * 16)
        ln(7.5, 8.5, 7.5, 11)
        ln(16.5, 8.5, 16.5, 11)
        el(12, 16, 1.4)
    elif kind == 'shield':
        poly = QPolygonF([
            QPointF(12, 2.5), QPointF(19.5, 5.5), QPointF(19.5, 11.5),
            QPointF(16.5, 17.5), QPointF(12, 21.5), QPointF(7.5, 17.5),
            QPointF(4.5, 11.5), QPointF(4.5, 5.5),
        ])
        painter.drawPolygon(poly)
        ln(9, 12.2, 11.2, 14.5)
        ln(11.2, 14.5, 15.5, 9.8)
    elif kind == 'eye':
        painter.drawArc(QRectF(2.5, 5.5, 19, 13), 20 * 16, 140 * 16)
        painter.drawArc(QRectF(2.5, 5.5, 19, 13), 200 * 16, 140 * 16)
        el(12, 12, 3.0)
    elif kind == 'chip':
        rc(5.5, 5.5, 13, 13, 2.0)
        rc(9.2, 9.2, 5.6, 5.6, 0.8)
        for x in (9, 15):
            ln(x, 2.2, x, 5.5)
            ln(x, 18.5, x, 21.8)
        for y in (9, 15):
            ln(2.2, y, 5.5, y)
            ln(18.5, y, 21.8, y)
    elif kind == 'usb':
        ln(12, 3, 12, 18.5)
        ln(12, 3, 9.5, 5.8)
        ln(12, 3, 14.5, 5.8)
        el(12, 20.2, 1.7)
        ln(12, 14, 16.5, 10.2)
        ln(16.5, 10.2, 16.5, 7.2)
        rc(15, 5, 3, 2.2, 0.4)
        ln(12, 12.2, 7.8, 9.2)
        ln(7.8, 9.2, 7.8, 7.0)
        el(7.8, 5.7, 1.2)
    elif kind == 'btc':
        el(12, 12, 9.2)
        ln(10.5, 6.5, 10.5, 17.5)
        ln(12.8, 6.5, 12.8, 17.5)
        ln(9.2, 8.2, 14.0, 8.2)
        ln(9.2, 12.0, 14.5, 12.0)
        ln(9.2, 15.8, 14.2, 15.8)
        ln(14.0, 8.2, 14.0, 12.0)
        ln(14.5, 12.0, 14.2, 15.8)
    elif kind == 'disc':
        el(12, 12, 9.0)
        el(12, 12, 2.6)
    elif kind == 'print':
        rc(6.5, 3.5, 11, 5.0, 0.8)
        rc(3.5, 8.5, 17, 8.5, 1.6)
        rc(6.5, 13.5, 11, 7.0, 0.8)
    elif kind == 'folder':
        poly = QPolygonF([
            QPointF(3.0, 6.0), QPointF(9.5, 6.0), QPointF(11.5, 8.2),
            QPointF(21.0, 8.2), QPointF(21.0, 19.0), QPointF(3.0, 19.0),
        ])
        painter.drawPolygon(poly)
    elif kind == 'edit':
        rc(4.5, 3.5, 15, 17, 1.8)
        ln(8.0, 8.5, 16.0, 8.5)
        ln(8.0, 12.2, 16.0, 12.2)
        ln(8.0, 15.9, 13.5, 15.9)
    elif kind == 'terminal':
        rc(3.2, 4.5, 17.6, 15.0, 2.0)
        ln(7.0, 9.0, 10.5, 12.0)
        ln(10.5, 12.0, 7.0, 15.0)
        ln(12.2, 15.0, 16.8, 15.0)
    elif kind == 'psbt':
        rc(4.5, 3, 15, 18, 1.8)
        ln(8, 8.5, 16, 8.5)
        ln(8, 12.2, 14, 12.2)
        ln(8, 16, 16, 16)
        ln(13.5, 13.5, 16, 16)
        ln(13.5, 18.5, 16, 16)
    elif kind == 'backup':
        ln(4.5, 15.5, 4.5, 19.5)
        ln(4.5, 19.5, 19.5, 19.5)
        ln(19.5, 19.5, 19.5, 15.5)
        ln(12, 4, 12, 15.5)
        ln(8.2, 11.7, 12, 15.5)
        ln(15.8, 11.7, 12, 15.5)
    elif kind == 'decrypt':
        ln(4.5, 15.5, 4.5, 19.5)
        ln(4.5, 19.5, 19.5, 19.5)
        ln(19.5, 19.5, 19.5, 15.5)
        ln(12, 15.5, 12, 4)
        ln(8.2, 7.8, 12, 4)
        ln(15.8, 7.8, 12, 4)
    elif kind == 'key':
        el(8.2, 12, 4.2)
        ln(12.4, 12, 20.5, 12)
        ln(17.5, 12, 17.5, 15.5)
        ln(20.5, 12, 20.5, 14.8)
    elif kind == 'power':
        ln(12, 3.5, 12, 11.5)
        painter.drawArc(QRectF(4.5, 5.0, 15, 15), 125 * 16, 290 * 16)
    elif kind == 'alert':
        poly = QPolygonF([QPointF(12, 3.2), QPointF(21, 19.5), QPointF(3, 19.5)])
        painter.drawPolygon(poly)
        ln(12, 9.2, 12, 14.2)
        el(12, 16.8, 0.7)
    elif kind == 'check':
        ln(4.5, 12.5, 9.5, 17.5)
        ln(9.5, 17.5, 19.5, 6.5)
    elif kind == 'settings':
        el(12, 12, 3.4)
        el(12, 12, 7.0)
        for i in range(8):
            a = i * (math.pi / 4.0)
            ln(12 + 7.2 * math.cos(a), 12 + 7.2 * math.sin(a),
               12 + 9.6 * math.cos(a), 12 + 9.6 * math.sin(a))
    else:
        el(12, 12, 8.5)
        ln(12, 8, 12, 12.5)
        el(12, 16, 0.8)


def vector_pixmap(kind: str, color_hex: str, logical_size: int = 18) -> QPixmap:
    """Render a crisp HiDPI 2x pixmap for monochrome vector glyphs."""
    scale = 2.0
    px = int(logical_size * scale)
    pix = QPixmap(px, px)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(px / 24.0, px / 24.0)
    pen = QPen(QColor(color_hex), 1.85, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    _draw_vector(painter, kind)
    painter.end()
    pix.setDevicePixelRatio(scale)
    return pix


def vector_icon(kind: str, color_hex: str, logical_size: int = 18) -> QIcon:
    return QIcon(vector_pixmap(kind, color_hex, logical_size))


CHAPTER_META = {
    'Start here: Vault & Node': {
        'num': '01', 'group': 'Workflow Overview', 'icon': 'shield',
        'badge': 'ESSENTIAL WORKFLOW', 'tone': 'accent',
        'hero_title': 'Vault signs offline in RAM; Node watches the blockchain and broadcasts online',
        'hero_body': 'Create and encrypt your signing wallet offline, verify independent external backups, export only the public watch-only wallet to Node, and sign PSBTs over removable transfer media.',
        'glance_title': 'The air-gapped division of work',
        'glance': [
            ('key', '1. Offline signing keys', 'Generate random passphrases in KeePassXC, create & encrypt the signing wallet in Core, and duplicate verified .gpg backups.'),
            ('eye', '2. Public watch-only pairing', 'Export watch-only.dat to a clearly labelled transfer USB and restore that public copy on your online Node.'),
            ('psbt', '3. PSBT prepare → sign → broadcast', 'Node creates an unsigned .psbt, Vault inspects outputs/change and signs offline, then Node broadcasts.'),
            ('chip', '4. RAM-only working memory', 'Active wallets and Private Workspace vanish at shutdown in both Live and installed Vault. Save copies before closing.'),
        ],
    },
    'Backup components & storage': {
        'num': '02', 'group': 'Workflow Overview', 'icon': 'backup',
        'badge': 'BACKUP ARCHITECTURE', 'tone': 'ok',
        'hero_title': 'One Core secret + one GPG passphrase + independent external .gpg files',
        'hero_body': 'Three logical components keep balances hidden and spending keys locked. Duplicating each component independently prevents a single lost drive or paper sheet from blocking recovery.',
        'glance_title': 'Three components & separation rules',
        'glance': [
            ('backup', '1. Encrypted .gpg file', 'Full wallet.dat wrapped in OpenPGP AES-256 CFB + MDC so addresses and history stay private at rest.'),
            ('lock', '2. GPG backup passphrase', 'Opens the .gpg archive and reveals wallet.dat. Keep copies separate from the file and Core passphrase.'),
            ('key', '3. Core wallet passphrase', 'Unlocks private keys inside Core when signing transactions. Never reuse the GPG phrase here.'),
            ('shield', 'Test recovery with small amounts', 'Always prove recovery and signing from actual external media before funding a long-term wallet.'),
        ],
    },
    'Home & keyboard': {
        'num': '03', 'group': 'Desktop & Storage', 'icon': 'settings',
        'badge': 'DESKTOP & RAM SESSION', 'tone': 'info',
        'hero_title': 'Use F12, Tab, and Settings while keeping all working files strictly in RAM',
        'hero_body': 'Press F12 to toggle between Home and active windows. On installed Vault, only allowlisted display, input, pointer, appearance, and time-zone choices persist.',
        'glance_title': 'Navigation, Settings & RAM reminder',
        'glance': [
            ('shield', 'RAM reminder below cards', 'Appears whenever files exist in Private Workspace or working folders. Never a substitute for checking USB copies.'),
            ('settings', 'Device Settings & Profiles', 'Export/Import keyboard, pointer, and display preferences on USB via Settings footer controls.'),
            ('power', 'F12 & Safe Shutdown', 'Tab/Shift+Tab navigate cards; Restart/Shutdown start two confirmations plus a cancellable 5-minute countdown.'),
            ('usb', 'Installed vs Live partition safety', 'Installer never auto-shrinks disks and keeps Private Workspace strictly RAM-backed in both modes.'),
        ],
    },
    'Bitcoin Core': {
        'num': '04', 'group': 'Core & Tools', 'icon': 'btc',
        'badge': 'SIGNING WALLET', 'tone': 'accent',
        'action_label': 'Open Bitcoin Core…', 'action_command': ['/usr/local/bin/core-vault-bitcoin'],
        'hero_title': 'Core runs offline inside a confined RAM bubble with zero network access',
        'hero_body': 'Create, encrypt, and restore signing wallets, verify receive addresses directly on Vault, export public watch-only copies, and review/sign PSBTs.',
        'glance_title': 'What Vault Bitcoin Core manages',
        'glance': [
            ('key', 'Two independent locks', 'Core Encrypt Wallet locks signing keys; external Wallet Backup GPG locks the full wallet database.'),
            ('shield', 'Confined RAM datadir', 'All active wallets, settings, and logs live in RAM and vanish when Restart or Shutdown finishes.'),
            ('usb', 'USB Media inside Save dialogs', 'Export watch-only.dat and signed .psbt directly to a mounted transfer USB or stage in Private Workspace.'),
            ('eye', 'Offline balance is historical', 'Vault never syncs blocks; rely on Node for live chain balances while trusting Vault for keys and addresses.'),
        ],
    },
    'KeePassXC': {
        'num': '05', 'group': 'Core & Tools', 'icon': 'key',
        'badge': 'PASSPHRASE GENERATOR', 'tone': 'ok',
        'action_label': 'Open KeePassXC…', 'action_command': ['/usr/local/bin/core-vault-keepassxc'],
        'hero_title': 'KeePassXC opens on the 6-word EFF random passphrase generator with 10s clipboard clear',
        'hero_body': 'Generate independent phrases for your Core wallet and GPG backup layers without modifying words or inventing quotations. You do not need a database just to generate phrases.',
        'glance_title': 'Safe generation & clipboard hygiene',
        'glance': [
            ('key', 'Independent EFF phrases', 'Each wallet lock and GPG layer must receive a newly generated random phrase, never a slight variation.'),
            ('alert', '10-second clipboard clear', 'Other apps can read the clipboard briefly after copying; Vault clears clipboards again on Finish.'),
            ('edit', 'Legible paper backups', 'Compare word order, spaces, and capitalization immediately before clearing or shutting down.'),
            ('chip', 'No persistent database on disk', 'KeePassXC databases saved inside the home folder stay in RAM unless explicitly exported to USB.'),
        ],
    },
    'Brasero': {
        'num': '06', 'group': 'Core & Tools', 'icon': 'disc',
        'badge': 'OPTICAL BACKUP MEDIA', 'tone': 'info',
        'action_label': 'Open Brasero…', 'action_command': ['/usr/bin/brasero'],
        'hero_title': 'Write verified encrypted .gpg archives to archival CD/DVD/M-DISC media',
        'hero_body': 'Optical discs offer durable physical backups alongside independent USB drives. Never burn plaintext wallet files or passphrases onto the same disc.',
        'glance_title': 'Burning & verifying backup discs',
        'glance': [
            ('disc', 'Burn .gpg files only', 'Choose Data project in Brasero and add the already-verified encrypted .gpg backup file.'),
            ('check', 'Read back & test recovery', 'A successful burn message does not guarantee readability; decrypt a copy from the finished disc.'),
            ('usb', 'Reader vs writer hardware', 'Read-only drives and M-DISC require matching writer/media support; prefer direct USB ports for external writers.'),
            ('terminal', 'Optical diagnostics helper', 'Run core-vault-optical-diagnostics in Terminal to inspect drive permissions without touching discs.'),
        ],
    },
    'Print & Labels': {
        'num': '07', 'group': 'Core & Tools', 'icon': 'print',
        'badge': 'PAPER & MEDIA LABELS', 'tone': 'neutral',
        'action_label': 'Open Print & Labels…', 'action_command': ['/usr/local/bin/core-vault-print'],
        'hero_title': 'Prepare discreet USB/disc labels and non-secret recovery instructions over local USB printers',
        'hero_body': 'Good labels prevent backup mix-ups. Keep printed recovery plans clear about file locations and component holders without printing passphrases or balances alongside files.',
        'glance_title': 'Label & printer precautions',
        'glance': [
            ('print', 'Local USB printing only', 'Vault disables network printing and keeps CUPS spools volatile in RAM.'),
            ('edit', 'Discreet identifiers', 'Name backup copies, creation dates, and layer structure without advertising Bitcoin balances.'),
            ('alert', 'Printers can retain buffers', 'Avoid printing passphrases unless your printer hardware/retention risk has been carefully evaluated.'),
            ('shield', 'Keep guides unencrypted', 'Store readable recovery instructions where heirs can locate the file and each secret holder.'),
        ],
    },
    'Files': {
        'num': '08', 'group': 'Core & Tools', 'icon': 'folder',
        'badge': 'FILES & REMOVABLE MEDIA', 'tone': 'info',
        'action_label': 'Open Private Workspace…', 'action_command': ['thunar', '/home/vault/Private Workspace'],
        'hero_title': 'Transfer exports via Private Workspace and removable media, encrypt selections, or shred RAM scratch files',
        'hero_body': 'Files, Core, KeePassXC, and Editor share wide Places sidebars pointing to Private Workspace and mounted USB volumes.',
        'glance_title': 'Core file manager workflows',
        'glance': [
            ('backup', 'Right-click Encrypt / Decrypt', 'Double-click any .gpg file or choose Create Encrypted Backup to wrap folders in verified OpenPGP.'),
            ('usb', 'Direct-wallet vs TAR rules', 'One valid wallet.dat encrypts directly without TAR; multi-file selections bundle into a validated TAR first.'),
            ('alert', 'Permanently Delete vs Trash', 'Quick Delete skips Trash immediately; Secure Delete overwrites regular files 3× (flash wear-leveling caveats apply).'),
            ('check', 'Always Eject / Unmount', 'Close open apps locking a drive and Eject cleanly in Files before unplugging any USB media.'),
        ],
    },
    'Editor': {
        'num': '09', 'group': 'Core & Tools', 'icon': 'edit',
        'badge': 'RECOVERY NOTES', 'tone': 'neutral',
        'action_label': 'Open Editor…', 'action_command': ['/usr/bin/mousepad'],
        'hero_title': 'Draft plain-text recovery checklists without consolidating every secret into one file',
        'hero_body': 'Anything saved to Private Workspace disappears on shutdown; notes intended to survive must be saved explicitly onto removable external storage.',
        'glance_title': 'Practical recovery documentation rules',
        'glance': [
            ('edit', 'Describe roles & holders cleanly', 'Document which backups, layer counts, and secret records are required for recovery.'),
            ('chip', 'Private Workspace stays temporary', 'Close/power-off discards unsaved editor tabs and Private Workspace notes automatically.'),
            ('lock', 'Encrypt sensitive notes before USB', 'Never write plaintext passphrases directly to a reusable transfer drive.'),
            ('shield', 'Separate instructions from secrets', 'Explain where components live so one stolen envelope cannot unlock everything.'),
        ],
    },
    'Terminal': {
        'num': '10', 'group': 'Core & Tools', 'icon': 'terminal',
        'badge': 'ADVANCED DIAGNOSTICS', 'tone': 'neutral',
        'action_label': 'Open Terminal…', 'action_command': ['/usr/bin/xfce4-terminal'],
        'hero_title': 'Optional command-line access for optical diagnostics and independent manual GPG recovery',
        'hero_body': 'Everyday Vault custody works graphically. When using Terminal for manual GPG commands, keep destinations in RAM and never pass secrets on command lines.',
        'glance_title': 'Safe Terminal boundaries',
        'glance': [
            ('terminal', 'Never put secrets in argv or env', 'Let gpg prompt interactively; shell history is /dev/null, but process arguments remain visible locally.'),
            ('chip', 'Work inside mode-0700 RAM dirs', 'Avoid persistent Downloads paths; use /home/vault/Private Workspace or verified 0700 tmpfs.'),
            ('disc', 'Hardware optical diagnostics', 'Inspect /dev/sr* drive visibility and permissions cleanly via core-vault-optical-diagnostics.'),
            ('alert', 'Verify every manual command', 'Check exit codes before using recovered files; GPG integrity errors invalidates partial output.'),
        ],
    },
    'Private Workspace': {
        'num': '11', 'group': 'Desktop & Storage', 'icon': 'chip',
        'badge': 'VOLATILE RAM BOUNDARY', 'tone': 'warn',
        'hero_title': 'Private Workspace lives exclusively in RAM and vanishes on Restart, Shutdown, or power loss',
        'hero_body': 'Even after installing Vault to an internal drive, /home/vault and Private Workspace remain tmpfs RAM mounts. Only files saved to USB or optical discs survive.',
        'glance_title': 'What stays vs what disappears',
        'glance': [
            ('chip', 'Disappears at session end', 'Wallets in ~/.bitcoin, decrypted recovery folders, KeePassXC state, notes, and unsigned/signed PSBTs in RAM.'),
            ('settings', 'Persists on installed Vault OS', 'Only Debian binaries plus allowlisted display, keyboard, pointer, appearance, and time-zone preferences.'),
            ('usb', 'Persists on external media', 'Verified .gpg backups, watch-only.dat transfers, and signed PSBTs intentionally written to USB or discs.'),
            ('alert', 'Security scope', 'RAM volatility reduces disk forensics after power-off; it never replaces physical machine security during operation.'),
        ],
    },
    'USB & optical media': {
        'num': '12', 'group': 'Desktop & Storage', 'icon': 'usb',
        'badge': 'EXTERNAL MEDIA SEPARATION', 'tone': 'info',
        'hero_title': 'Physically separate Transfer USB drives from Encrypted Backup media',
        'hero_body': 'Your transfer drive moves watch-only exports and PSBTs between offline Vault and online Node. Backup media carry encrypted signing backups offline only.',
        'glance_title': 'Keep media roles strictly separated',
        'glance': [
            ('usb', 'Transfer USB (Node ↔ Vault)', 'Holds public watch-only.dat and .psbt files. Expect it to touch your online Node.'),
            ('backup', 'Backup media (Offline only)', 'Multiple USB drives and optical discs in independent locations holding verified .gpg archives.'),
            ('alert', 'Never insert backups on Node', 'Keep signing-wallet files, decrypted recoveries, and passphrase records strictly away from online machines.'),
            ('check', 'Refresh / Mount / Eject cleanly', 'Click drives in Places sidebar to mount, check USB Media in Core dialogs, and Eject before unplugging.'),
        ],
    },
    'Create & encrypt a wallet': {
        'num': '13', 'group': 'Signing Keys & Backups', 'icon': 'key',
        'badge': 'WALLET CREATION', 'tone': 'accent',
        'hero_title': 'Generate two independent passphrases, encrypt the signing wallet in Core, then wrap in GPG',
        'hero_body': 'For a signing wallet, leave Disable Private Keys and Make Blank Wallet unchecked in Core, encrypt private keys with the Core passphrase, and immediately create a GPG backup.',
        'glance_title': 'Key creation & dual-encryption order',
        'glance': [
            ('key', 'Core passphrase first', 'Generate a 6-word random phrase in KeePassXC and apply it under Create Wallet → Encrypt Wallet.'),
            ('lock', 'Separate GPG passphrase', 'Generate an independent phrase for Wallet Backup so the whole exported database is unreadable without it.'),
            ('backup', 'Renew backup after changes', 'Encrypting an existing wallet or rotating its Core passphrase requires taking a fresh external backup.'),
            ('check', 'Verify recovery early', 'Prove Decrypt Backup → Restore Wallet → address match with small test funds first.'),
        ],
    },
    'Generate a passphrase': {
        'num': '14', 'group': 'Signing Keys & Backups', 'icon': 'key',
        'badge': 'RANDOM WORD GENERATION', 'tone': 'ok',
        'action_label': 'Open KeePassXC…', 'action_command': ['/usr/local/bin/core-vault-keepassxc'],
        'hero_title': 'True randomness requires an algorithmic generator using the full large EFF wordlist',
        'hero_body': 'KeePassXC opens ready for Passphrase generation with 6 random words from the 7,776-word EFF list (~77.5 bits). Never swap or personalize generated words.',
        'glance_title': 'Rules for generating strong phrases',
        'glance': [
            ('key', '6 words ≈ 77.5 bits; 8 ≈ 103.4', 'Choose length according to your asset value, time horizon, and written recovery discipline.'),
            ('alert', 'Do not edit random output', 'Replacing unfamiliar words or turning output into meaningful quotes collapses entropy drastically.'),
            ('lock', 'Independent phrase per layer', 'Never derive Layer B or Core passphrase via predictable variations of Layer A.'),
            ('edit', 'Placeholder warnings', 'Example word boxes in the Guide are strictly illustrations—always generate fresh words offline.'),
        ],
    },
    'How to choose a passphrase': {
        'num': '15', 'group': 'Signing Keys & Backups', 'icon': 'shield',
        'badge': 'ENTROPY & COST MODEL', 'tone': 'info',
        'hero_title': 'Balance offline brute-force resistance against transcription accuracy and recovery reliability',
        'hero_body': 'OpenPGP AES-256 CFB + iterated SHA-256 S2K slows offline guessing, while 6 random EFF words establish a high practical cost margin for long-term cold storage.',
        'glance_title': 'Entropy, cost & layer mechanics',
        'glance': [
            ('chip', 'Explicit GPU cost table', '4 random EFF words (~51.7 bits) illustrate ~US$30.5M average brute-force cost; 6 words push into ~1.84 quadrillion.'),
            ('alert', 'Sequential layers add, not multiply', 'Two 4-word GPG layers yield ~2× sequential effort rather than matching a single 8-word phrase.'),
            ('key', 'S2K: 65,011,712 SHA-256 iterations', 'Slows per-guess hardware rate per layer, though leaked filenames or small balances weaken information asymmetry.'),
            ('check', 'Multisig ≠ GPG layers', 'GPG protects backup confidentiality; multi-key spending control requires native Bitcoin descriptor multisig.'),
        ],
    },
    'Backup & verify': {
        'num': '16', 'group': 'Signing Keys & Backups', 'icon': 'backup',
        'badge': 'ENCRYPTED BACKUP', 'tone': 'ok',
        'action_label': 'Open Wallet Backup…', 'action_command': ['/usr/local/bin/core-vault-wallet-backup'],
        'hero_title': 'Every Vault backup snapshots consistently, encrypts with RFC 4880 AES-256 CFB+MDC, and re-verifies round-trip',
        'hero_body': 'Vault automatically uses Core backupwallet for loaded wallets or read-only SQLite snapshots for closed ones, verifies decryption against the snapshot, and checks destination bytes.',
        'glance_title': 'Container formats, bounds & verification',
        'glance': [
            ('backup', 'Direct wallet vs TAR package', 'One valid wallet.dat encrypts directly without TAR; multiple files pack into TAR before GPG layers (up to 16).'),
            ('lock', '256 MiB / 10,000 entries cap', 'Packages scale down dynamically when free RAM is constrained; existing target filenames are never overwritten.'),
            ('chip', 'Verification ≠ persistence', 'A green result in Private Workspace still vanishes at shutdown unless copied to external USB/optical media.'),
            ('check', 'Annual recovery & sign drills', 'Re-test full decryption, Restore Wallet, address comparison, and disposable signing periodically.'),
        ],
    },
    'Finish Private Session': {
        'num': '17', 'group': 'Desktop & Storage', 'icon': 'power',
        'badge': 'SHUTDOWN & RAM WIPE', 'tone': 'warn',
        'hero_title': 'Two deliberate confirmations plus a 5-minute countdown protect you from premature RAM loss',
        'hero_body': 'Finish never requests backup passphrases or verifies whether external copies exist—you confirm you saved what you need before Core stops and clipboards clear.',
        'glance_title': 'How Restart & Finish & Shut Down work',
        'glance': [
            ('alert', 'Two explicit confirmations', 'Defaults stay on Keep session open so accidental Enter/Esc keystrokes never terminate RAM storage.'),
            ('power', 'Cancellable 05:00 countdown', 'You can continue working during the timer, cancel back to desktop, or explicitly trigger Restart/Shut down now.'),
            ('shield', 'Clean Core stop before wipe', 'If Bitcoin Core refuses or fails to exit cleanly, the shutdown aborts and leaves Private Workspace accessible.'),
            ('chip', 'Limitations of volatile exit', 'Power loss ends RAM immediately without checks; live memory cannot resist a compromised host OS/firmware.'),
        ],
    },
    'Sign a PSBT offline': {
        'num': '18', 'group': 'Node Pairing & Spending', 'icon': 'psbt',
        'badge': 'AIR-GAPPED SIGNING', 'tone': 'accent',
        'hero_title': 'Keep private keys on Vault forever—move only public .psbt payment files on removable media',
        'hero_body': 'Restore the signing wallet from your GPG backup into RAM, load the unsigned .psbt, verify every recipient address, fee, and change output, sign with your Core passphrase, and save back.',
        'glance_title': 'End-to-end PSBT verification checklist',
        'glance': [
            ('psbt', 'Prepare Unsigned on Node', 'Node’s watch-only wallet creates the .psbt; creating it spends nothing until signed and broadcast.'),
            ('eye', 'Verify recipient, amount & change', 'Never blindly trust an arriving file—confirm Core recognizes change as your own wallet address.'),
            ('key', 'Sign Tx with Core passphrase', 'Signing uses the Core wallet lock (not the GPG backup phrase) completely inside offline RAM.'),
            ('usb', 'Broadcast signed file on Node', 'Save under a clear new filename (e.g. payment-signed.psbt), eject USB safely, and Broadcast Tx on Node.'),
        ],
    },
    'Recovery / inheritance': {
        'num': '19', 'group': 'Signing Keys & Backups', 'icon': 'shield',
        'badge': 'LONG-TERM RECOVERY', 'tone': 'warn',
        'hero_title': 'Recover via Vault Decrypt Backup or standard open-source GnuPG + Bitcoin Core anywhere',
        'hero_body': 'Your encrypted backups rely purely on standard RFC 4880 OpenPGP (AES-256 CFB+MDC) and TAR—no proprietary container lock-in prevents future heirs from recovering funds.',
        'glance_title': 'Inheritance & fallback recovery plan',
        'glance': [
            ('decrypt', 'Vault GUI accepts any layer order', 'Decrypt Backup automatically finds which supplied passphrase matches each outer GPG layer.'),
            ('terminal', 'Manual fallback: gpg + tar', 'Use trusted offline Linux in a mode-0700 tmpfs directory; decrypt layer-by-layer and verify TAR paths safely.'),
            ('edit', 'Store clear written guides outside', 'Document layer counts, component locations, and compatible software without putting all secrets inside one place.'),
            ('alert', 'Never proceed past GPG errors', 'Any integrity/authentication error renders recovered output untrusted—stop and switch to another physical copy.'),
        ],
    },
    'Decrypt Backup': {
        'num': '20', 'group': 'Core & Tools', 'icon': 'decrypt',
        'badge': 'BACKUP RECOVERY', 'tone': 'ok',
        'action_label': 'Open Decrypt Backup…', 'action_command': ['/usr/bin/core-vault-backup', 'decrypt'],
        'hero_title': 'Authenticate every GPG layer in RAM and inspect either direct wallet.dat or validated TAR payloads',
        'hero_body': 'Launch Decrypt Backup from Home or right-click any .gpg file in Files. Recover into a new folder inside Private Workspace or a writable USB volume.',
        'glance_title': 'Decryption targets & special modes',
        'glance': [
            ('chip', 'Private Workspace stays ephemeral', 'Recommended for normal signing sessions—decrypted wallet.dat vanishes automatically after Finish.'),
            ('alert', 'USB recovery strips GPG protection', 'Recovering onto a removable drive leaves plaintext unprotected on disk after shutdown.'),
            ('key', 'Ordinary single-layer mode', 'Decrypts third-party GPG files into recovered-file without assuming nested Vault layers or TAR archives.'),
            ('btc', 'Restore recovered wallet in Core', 'Select Bitcoin Core → File → Restore Wallet and choose the newly recovered wallet.dat.'),
        ],
    },
    'Watch-Only Wallet in Bitcoin Core': {
        'num': '21', 'group': 'Node Pairing & Spending', 'icon': 'eye',
        'badge': 'NODE PAIRING', 'tone': 'info',
        'hero_title': 'Export public descriptors directly from Core 32.1 so Node can watch balances with zero private keys',
        'hero_body': 'Use Bitcoin Core → File → Export watch-only wallet inside Vault to create watch-only.dat on your transfer USB, then restore it on an online Node (Core 32.1+).',
        'glance_title': 'Watch-only export privacy & setup',
        'glance': [
            ('eye', 'Public descriptors, zero private keys', 'Node cannot authorize transactions from watch-only.dat; all signing remains exclusively offline.'),
            ('alert', 'Check labels before exporting', 'watch-only.dat exports address labels, notes, and history—keep passphrases strictly out of wallet labels.'),
            ('btc', 'Compare receive addresses independently', 'Confirm Node’s generated receiving address matches Vault’s offline wallet before receiving substantial funds.'),
            ('chip', 'Rescan & pruned Node limits', 'Importing older active wallets on a heavily pruned Node may require restoring a fuller blockchain backup first.'),
        ],
    },
}


class _SectionParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.topics: list[dict] = []
        self.current_topic = {'title': 'Overview', 'blocks': []}
        self._in_h2 = False
        self._in_h3 = False
        self._h3_buf: list[str] = []
        self._p_buf: list[str] | None = None
        self._pre_buf: list[str] | None = None
        self._list_kind: str | None = None
        self._list_items: list[str] = []
        self._li_buf: list[str] | None = None
        self._table: dict | None = None
        self._row: list[tuple[str, str]] | None = None
        self._cell_buf: list[str] | None = None

    def _flush_topic(self):
        if self.current_topic['blocks']:
            self.topics.append(self.current_topic)

    def _append_inline(self, fragment: str):
        if self._pre_buf is not None:
            self._pre_buf.append(fragment)
        elif self._in_h3:
            self._h3_buf.append(fragment)
        elif self._cell_buf is not None:
            self._cell_buf.append(fragment)
        elif self._li_buf is not None:
            self._li_buf.append(fragment)
        elif self._p_buf is not None:
            self._p_buf.append(fragment)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == 'h2':
            self._in_h2 = True
        elif tag == 'h3':
            self._in_h3 = True
            self._h3_buf = []
        elif tag == 'p' and not self._in_h2:
            self._p_buf = []
        elif tag == 'pre':
            self._pre_buf = []
        elif tag in ('ol', 'ul'):
            self._list_kind = tag
            self._list_items = []
        elif tag == 'li' and self._list_kind:
            self._li_buf = []
        elif tag == 'table':
            self._table = {'headers': [], 'rows': []}
        elif tag == 'tr' and self._table is not None:
            self._row = []
        elif tag in ('th', 'td') and self._row is not None:
            self._cell_buf = []
        elif tag == 'br':
            self._append_inline('<br>' if self._pre_buf is None else '\n')
        elif tag in ('b', 'strong', 'i', 'em', 'code', 'sub', 'sup'):
            if self._pre_buf is None:
                self._append_inline(f'<{tag}>')

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == 'h2':
            self._in_h2 = False
        elif tag == 'h3':
            self._in_h3 = False
            heading = unescape(''.join(self._h3_buf)).strip()
            self._h3_buf = []
            if heading:
                self._flush_topic()
                self.current_topic = {'title': heading, 'blocks': []}
        elif tag == 'p' and self._p_buf is not None:
            html_text = ''.join(self._p_buf).strip()
            self._p_buf = None
            if html_text:
                self.current_topic['blocks'].append(('p', html_text))
        elif tag == 'pre' and self._pre_buf is not None:
            code_text = unescape(''.join(self._pre_buf)).strip('\n')
            self._pre_buf = None
            if code_text:
                self.current_topic['blocks'].append(('pre', code_text))
        elif tag == 'li' and self._li_buf is not None:
            html_text = ''.join(self._li_buf).strip()
            self._li_buf = None
            if html_text:
                self._list_items.append(html_text)
        elif tag in ('ol', 'ul') and self._list_kind == tag:
            if self._list_items:
                self.current_topic['blocks'].append((tag, list(self._list_items)))
            self._list_kind = None
            self._list_items = []
        elif tag in ('th', 'td') and self._cell_buf is not None and self._row is not None:
            html_text = ''.join(self._cell_buf).strip()
            self._row.append((tag, html_text))
            self._cell_buf = None
        elif tag == 'tr' and self._row is not None and self._table is not None:
            if self._row:
                if all(k == 'th' for k, _ in self._row) and not self._table['headers']:
                    clean_headers = []
                    for _, raw_hdr in self._row:
                        hdr = re.sub(r'\s*<br\s*/?>\s*', ' · ', raw_hdr, flags=re.IGNORECASE)
                        hdr = re.sub(r'<[^>]+>', '', hdr)
                        clean_headers.append(unescape(hdr).strip())
                    self._table['headers'] = clean_headers
                else:
                    self._table['rows'].append([v for _, v in self._row])
            self._row = None
        elif tag == 'table' and self._table is not None:
            if self._table['rows'] or self._table['headers']:
                self.current_topic['blocks'].append(('table', self._table))
            self._table = None
        elif tag in ('b', 'strong', 'i', 'em', 'code', 'sub', 'sup'):
            if self._pre_buf is None:
                self._append_inline(f'</{tag}>')

    def handle_data(self, data):
        if self._in_h2:
            return
        if self._pre_buf is not None:
            self._pre_buf.append(data)
        else:
            self._append_inline(escape(data))

    def handle_entityref(self, name):
        if self._in_h2:
            return
        if self._pre_buf is not None:
            self._pre_buf.append(unescape(f'&{name};'))
        else:
            self._append_inline(f'&{name};')

    def handle_charref(self, name):
        if self._in_h2:
            return
        if self._pre_buf is not None:
            self._pre_buf.append(unescape(f'&#{name};'))
        else:
            self._append_inline(f'&#{name};')

    def close(self):
        super().close()
        self._flush_topic()


def parse_section_blocks(html_source: str) -> list[dict]:
    """Parse one SECTIONS[chapter] HTML fragment into structured topic cards."""
    parser = _SectionParser()
    parser.feed(html_source)
    parser.close()
    return parser.topics
