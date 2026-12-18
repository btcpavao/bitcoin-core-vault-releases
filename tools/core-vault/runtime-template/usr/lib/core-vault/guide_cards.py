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


START_HERE_PHASES = {
    '1. Prepare the two computers and backup media': {
        'id': 'phase1', 'num': 1, 'total': 4,
        'title': 'Offline Setup, Keys & Encrypted Signing Wallet',
        'subtitle': 'Steps 01–04 · Offline Vault',
        'tone': 'accent',
    },
    '5. Create the whole-file encrypted backup': {
        'id': 'phase2', 'num': 2, 'total': 4,
        'title': 'Whole-File GPG Backup & Recovery Verification',
        'subtitle': 'Steps 05–07 · Offline Vault',
        'tone': 'ok',
    },
    '8. Export a public watch-only wallet from Vault': {
        'id': 'phase3', 'num': 3, 'total': 4,
        'title': 'Watch-Only Pairing & Address Verification',
        'subtitle': 'Steps 08–10 · Vault → Transfer USB → Node',
        'tone': 'info',
    },
    '11. Prepare an unsigned PSBT on Node': {
        'id': 'phase4', 'num': 4, 'total': 4,
        'title': 'Air-Gapped PSBT Signing & Broadcast',
        'subtitle': 'Steps 11–13 · Node ↔ Vault',
        'tone': 'accent',
    },
}

START_HERE_TOPICS = {
    'Overview': {
        'icon': 'shield',
        'clean_title': 'Overview — How Offline Vault & Online Node Split the Work',
        'pill': ('TWO-COMPUTER MODEL', 'accent'),
        'anchor': 'overview',
        'split_cards': [
            ('accent', 'lock', 'Offline Bitcoin Core Vault',
             '• Holds private spending keys only in RAM\n'
             '• Creates & GPG-encrypts wallet backups\n'
             '• Reviews recipients/change & signs PSBTs'),
            ('neutral', 'usb', 'Removable Media Bridge',
             '• Transfer USB: public watch-only.dat & .psbt\n'
             '• Backup USB / Disc: offline .gpg archives only'),
            ('info', 'eye', 'Online Bitcoin Core Node',
             '• Syncs blockchain & checks balances\n'
             '• Imports public watch-only.dat\n'
             '• Builds unsigned PSBTs & broadcasts'),
        ],
        'callout': ('alert', 'alert', 'Golden Separation Rule',
                    'Never copy an original signing wallet.dat, a decrypted signing backup, or Core/GPG passphrases onto the Transfer USB or the online Node.'),
    },
    '1. Prepare the two computers and backup media': {
        'step_num': '01', 'icon': 'chip',
        'clean_title': 'Prepare the two computers and backup media',
        'scope': 'vault',
        'tiles': [
            (None, 'backup', '2+ Backup Media', 'Independent USB drives, or USB + CD/DVD/M-DISC. Two folders on one USB are not independent redundancy.'),
            (None, 'edit', 'Separate Secret Records', 'Keep redundant paper/offline records for Core passphrase and GPG passphrase separately from files.'),
            (None, 'usb', '1 Dedicated Transfer USB', 'Clearly labelled drive used exclusively to move public watch-only.dat and .psbt files.'),
        ],
        'callout': ('warn', 'shield', 'RAM Session & Physical Boot Boundary',
                    'Active wallets and Private Workspace stay in RAM in both Live and installed Vault. Installed Vault boots from disk without Secure Boot verification — keep the machine physically secure or boot a verified image on write-protected media. Always test end-to-end with a disposable test wallet first.'),
    },
    '2. Generate the Bitcoin Core wallet passphrase': {
        'step_num': '02', 'icon': 'key',
        'clean_title': 'Generate the Bitcoin Core wallet passphrase',
        'scope': 'vault',
        'action': ('Open KeePassXC…', ['/usr/local/bin/core-vault-keepassxc']),
        'menu': (('Home', 'KeePassXC', 'Passphrase Generator'), '6 EFF Words · ~77.5 bits'),
        'tiles': [
            ('ok', 'check', 'Role: Core Passphrase', 'Unlocks private keys for signing in Core. Copy exact words, order, spaces & case onto 2+ legible paper copies before clearing clipboard.'),
            ('alert', 'alert', 'Keep Isolated', 'Never store this phrase alongside your .gpg files or your GPG backup passphrase records. Creating a KeePassXC database is optional.'),
        ],
    },
    '3. Create and encrypt the signing wallet in Core': {
        'step_num': '03', 'icon': 'btc',
        'clean_title': 'Create and encrypt the signing wallet in Core',
        'scope': 'vault',
        'action': ('Open Bitcoin Core…', ['/usr/local/bin/core-vault-bitcoin']),
        'menu': (('Bitcoin Core', 'File', 'Create Wallet'), 'Signing Wallet (Offline)'),
        'tiles': [
            ('ok', 'check', '[✓] Encrypt Wallet', 'Locks private signing keys with your Step 02 Core passphrase.'),
            (None, None, '[☐] Disable Private Keys', 'Leave UNCHECKED for a signing wallet.'),
            (None, None, '[☐] Make Blank Wallet', 'Leave UNCHECKED for normal wallet creation.'),
        ],
        'callout': ('info', 'lock', 'Existing Wallet Note & Core Encryption Scope',
                    'For an existing unencrypted wallet, use Settings → Encrypt Wallet and take a new backup afterwards. Core encryption locks private keys only — addresses and history remain readable inside raw wallet.dat until Step 05 wraps the whole file in GPG.'),
    },
    '4. Generate a different GPG passphrase': {
        'step_num': '04', 'icon': 'lock',
        'clean_title': 'Generate a different GPG passphrase',
        'scope': 'vault',
        'action': ('Open KeePassXC…', ['/usr/local/bin/core-vault-keepassxc']),
        'tiles': [
            (None, 'key', 'SECRET A · STEP 02', 'Core Passphrase → Unlocks signing keys inside Core.'),
            ('accent', 'lock', 'SECRET B · NEW INDEPENDENT PHRASE', 'GPG Passphrase → Opens outer .gpg backup archive.'),
        ],
        'callout': ('alert', 'alert', 'Strict Secret Separation',
                    'Generate a brand-new random phrase — never reuse Secret A or make a minor variation of it. Make redundant written copies labelled by role, and never leave the only copy inside RAM.'),
    },
    '5. Create the whole-file encrypted backup': {
        'step_num': '05', 'icon': 'backup',
        'clean_title': 'Create the whole-file encrypted backup',
        'scope': 'vault',
        'action': ('Open Wallet Backup…', ['/usr/local/bin/core-vault-wallet-backup']),
        'menu': (('Home', 'Wallet Backup', '1 GPG Layer'), 'Neutral filename: archive-01.gpg'),
        'pipeline': ('ok', [
            ('1', 'Consistent Snapshot', 'Core backupwallet or RO SQLite copy'),
            ('2', 'AES-256 CFB + MDC', 'Encrypts complete wallet.dat payload'),
            ('3', 'RAM Round-Trip Check', 'Decrypts & byte-compares copy'),
            ('4', 'Destination Check', 'Verifies saved USB / RAM bytes'),
        ]),
        'callout': ('ok', 'shield', 'Result = 3 Separate Logical Components',
                    '1) Encrypted .gpg file  ·  2) GPG passphrase (opens .gpg to still-Core-encrypted wallet.dat)  ·  3) Core passphrase (unlocks signing inside Core).'),
    },
    '6. Duplicate the encrypted file on independent media': {
        'step_num': '06', 'icon': 'usb',
        'clean_title': 'Duplicate the encrypted file on independent media',
        'scope': 'media',
        'action': ('Open Files…', ['thunar', '/home/vault/Private Workspace']),
        'tiles': [
            (None, 'usb', 'Path A: Independent USB Drives', 'Use Files to copy the verified .gpg onto 2+ physical drives, verify filename & size, and Eject before unplugging.'),
            (None, 'disc', 'Path B: Optical Disc (Brasero)', 'Use Brasero → Data project, burn verified .gpg only, then read disc back and test decryption.'),
        ],
        'callout': ('warn', 'alert', 'Private Workspace Is Temporary',
                    'A verified backup left solely in Private Workspace disappears at shutdown. Place file copies and passphrase groups in independent physical locations.'),
    },
    '7. Prove recovery before sending significant funds': {
        'step_num': '07', 'icon': 'decrypt',
        'clean_title': 'Prove recovery before sending significant funds',
        'scope': 'vault',
        'action': ('Open Decrypt Backup…', ['/usr/bin/core-vault-backup', 'decrypt']),
        'pipeline': ('ok', [
            ('1', 'Decrypt External Copy', 'Decrypt Backup → GPG phrase → Private Workspace'),
            ('2', 'Restore in Core', 'File → Restore Wallet under new test name'),
            ('3', 'Match & Sign Test', 'Verify receive addresses & test signing in Step 11–13'),
        ]),
    },
    '8. Export a public watch-only wallet from Vault': {
        'step_num': '08', 'icon': 'eye',
        'clean_title': 'Export a public watch-only wallet from Vault',
        'scope': 'vault',
        'action': ('Open Bitcoin Core…', ['/usr/local/bin/core-vault-bitcoin']),
        'menu': (('Vault Bitcoin Core', 'File', 'Export watch-only wallet'), 'watch-only.dat (0 private keys)'),
        'callout': ('warn', 'alert', 'Privacy & Filename Check Before Transfer',
                    'Save directly to the Transfer USB or stage in Private Workspace. watch-only.dat exports address labels, notes & history — keep passphrases out of labels and confirm you copied watch-only.dat, NOT the signing wallet.dat.'),
    },
    '9. Import the public wallet on Bitcoin Core Node': {
        'step_num': '09', 'icon': 'btc',
        'clean_title': 'Import the public wallet on Bitcoin Core Node',
        'scope': 'node',
        'menu': (('Online Node (Core 32.1+)', 'File', 'Restore Wallet', 'watch-only.dat'), 'Public Watch-Only'),
        'tiles': [
            (None, 'check', '1. Blockchain Validation', 'Let Node sync headers and validate blocks to the chain tip.'),
            (None, 'eye', '2. Complete Wallet Scan', 'Unfinished scans or pruned history ≠ verified balance. Never enter Vault passphrases on Node.'),
        ],
    },
    '10. Obtain and verify a receiving address': {
        'step_num': '10', 'icon': 'shield',
        'clean_title': 'Obtain and verify a receiving address',
        'scope': 'both',
        'tiles': [
            ('info', 'eye', 'On Online Node', 'Open Receive → Create new receiving address (verify network and selected wallet name).'),
            ('accent', 'lock', 'Compare on Offline Vault', 'Independently match every character at the exact same address index before depositing significant funds.'),
        ],
        'callout': ('alert', 'alert', 'Diverged Address Counters Rule',
                    'If extra requests advanced the address index on one side, stop and reconcile the matching address/index rather than assuming two different addresses are equivalent. Start with a small test deposit.'),
    },
    '11. Prepare an unsigned PSBT on Node': {
        'step_num': '11', 'icon': 'psbt',
        'clean_title': 'Prepare an unsigned PSBT on Node',
        'scope': 'node',
        'menu': (('Node Watch-Only Wallet', 'Send', 'Create Unsigned', 'Save .psbt'), 'Transfer only .psbt to Vault'),
        'callout': ('info', 'psbt', 'Zero Spending Authority Online',
                    'Create Unsigned packages proposed recipients, amounts, UTXOs, and fee into a portable .psbt without spending or broadcasting. Copy the file to the Transfer USB before shutting down RAM.'),
    },
    '12. Review and sign the PSBT offline in Vault': {
        'step_num': '12', 'icon': 'key',
        'clean_title': 'Review and sign the PSBT offline in Vault',
        'scope': 'vault',
        'action': ('Open Bitcoin Core…', ['/usr/local/bin/core-vault-bitcoin']),
        'menu': (('Restore Signing Wallet', 'File › Load PSBT from file…', 'Sign Tx (Core Phrase)', 'payment-signed.psbt'), 'Offline RAM Only'),
        'tiles': [
            ('alert', 'eye', '1. Recipients', 'Verify exact addresses against independent payment source'),
            ('alert', 'btc', '2. Amounts', 'Verify exact amounts leaving your wallet'),
            ('alert', 'chip', '3. Miner Fee', 'Inspect exact fee before signing'),
            ('alert', 'shield', '4. Change Output', 'Confirm Core recognizes change as your own wallet'),
        ],
        'callout': ('alert', 'alert', 'Never Trust an Unsigned Online File Blindly',
                    'A file arriving from your Node is not a reason to skip review. Sign with your Core passphrase only after inspecting every output, save onto the Transfer USB, and keep signing keys strictly offline.'),
    },
    '13. Return to Node and broadcast': {
        'step_num': '13', 'icon': 'check',
        'clean_title': 'Return to Node and broadcast',
        'scope': 'node',
        'menu': (('Online Node Core', 'File › Load PSBT from file…', 'Review', 'Broadcast Tx'), 'Track Block Confirmations'),
        'callout': ('warn', 'power', 'Broadcast ≠ Finality & Vault RAM Cleanup',
                    'Follow the transaction in Node Core until it reaches required confirmations. On Vault, save any new backup or notes outside RAM before Restart or Finish & Shut Down (warnings do not prove a recoverable backup exists).'),
    },
    'Which tool does which part?': {
        'icon': 'settings',
        'clean_title': 'Which tool does which part?',
        'pill': ('TOOL ROLES', 'neutral'),
        'anchor': 'tools',
    },
}

CHAPTER_VISUALS = {
    'Backup components & storage': {
        'type': 'components',
        'matrix_title': 'Six Physical Copies Across Three Independent Logical Components',
        'matrix_rows': [
            ('backup', '1. Encrypted .gpg File', 'F1 (Loc A) + F2 (Loc B)', 'Complete wallet database wrapped in AES-256 CFB + MDC'),
            ('lock', '2. GPG Passphrase', 'G1 (Loc C) + G2 (Loc D)', 'Unlocks outer .gpg container to reveal inner wallet.dat'),
            ('key', '3. Core Passphrase', 'C1 (Loc E) + C2 (Loc F)', 'Unlocks private spending keys for Sign Tx after recovery'),
        ],
        'compare_left': ('ok', 'shield', 'What One Isolated Component Hides', [
            'Encrypted .gpg file alone exposes zero addresses, balances, or history',
            'Isolated passphrase reveals no wallet, address, balance, or key',
            'No single component alone enables spending',
        ]),
        'compare_right': ('info', 'lock', 'Why GPG + Core Together?', [
            'Core encrypts ONLY private keys — public addresses/labels stay readable in raw wallet.dat',
            'Outer GPG locks the ENTIRE file with RFC 4880 AES-256 CFB+MDC',
            'Adding a 2nd GPG layer creates 4 logical components (outer file + GPG A + GPG B + Core)',
        ]),
    },
    'Home & keyboard': {
        'type': 'keycaps',
        'title': 'Keyboard Shortcuts & Desktop Controls',
        'keys': [
            ('F12', 'Toggle Home / return to open tool windows'),
            ('Tab / Shift+Tab', 'Move keyboard focus across launcher cards & footer'),
            ('Space', 'Activate highlighted launcher or footer button'),
            ('Esc', 'Cancel power prompt & stay safely on desktop'),
        ],
        'callout': ('warn', 'alert', 'Live RAM Reminder Notice Behavior',
                    'Appears below cards whenever files exist in ~/.bitcoin, Private Workspace, or working folders. Clearing an app or taking a backup never removes the reminder while RAM files remain — and no reminder never proves editor tabs were saved.'),
        'tiles': [
            ('settings', 'Display Settings', 'Resolution, mirror/extend screens, scale, Dark/Light appearance (15s Revert safety).'),
            ('edit', 'Keyboard & Mouse', 'Layout, key repeat, Num Lock startup, pointer acceleration/natural scrolling.'),
            ('power', 'Date & Time', 'Offline timezone & manual hardware clock adjustment (zero NTP / network calls).'),
            ('backup', 'Export / Import Device JSON', 'Transfer display, keyboard & pointer preferences on USB without wallets or timestamps.'),
        ],
    },
    'Bitcoin Core': {
        'type': 'pipeline',
        'callout': ('info', 'shield', 'Bubblewrap + Read-Only Root Sandbox (/usr/local/bin/bitcoin-qt)',
                    'Bitcoin Core runs inside bwrap with / mounted read-only, networking disabled (-networkactive=0 -maxconnections=0 -dns=0), and writable storage restricted solely to RAM under /home/vault/.bitcoin.'),
        'flow': [
            ('1', 'Create / Restore Wallet', 'Signing wallet database lives in volatile RAM'),
            ('2', 'Encrypt Keys (Core)', 'Lock signing authority with Core passphrase'),
            ('3', 'Export watch-only.dat', 'Public copy goes to Node over Transfer USB'),
            ('4', 'Review & Sign PSBTs', 'Verify every output offline before signing'),
        ],
    },
    'KeePassXC': {
        'type': 'pipeline',
        'callout': ('ok', 'key', '10-Second Clipboard Auto-Clear & No-Database Generator Mode',
                    'Vault launches KeePassXC ready on the 6-word EFF Diceware passphrase generator with network checks/history disabled and 120s database lock.'),
        'flow': [
            ('1', 'Choose Word Count', '6 EFF words (~77.5 bits) default'),
            ('2', 'Generate Fresh Phrase', 'Do not edit or personalize random words'),
            ('3', 'Paste Within 10s', 'Clipboard auto-clears after 10 seconds'),
            ('4', 'Verify Paper Copies', 'Write 2+ legible records before closing'),
        ],
    },
    'Brasero': {
        'type': 'pipeline',
        'callout': ('warn', 'disc', 'Diagnostic Command If External Writer Is Missing',
                    'Connect external writers directly to powered USB ports and run core-vault-optical-diagnostics > "$HOME/Private Workspace/optical-report.json" in Terminal.'),
        'flow': [
            ('1', 'Verify .gpg Backup', 'Never burn decrypted wallets or passphrases'),
            ('2', 'Brasero → Data project', 'Add already-verified encrypted .gpg files'),
            ('3', 'Burn CD / DVD / M-DISC', 'Use matching writer and archival media'),
            ('4', 'Read Back & Test', 'Test actual Decrypt Backup from finished disc'),
        ],
    },
    'Print & Labels': {
        'type': 'pipeline',
        'callout': ('alert', 'alert', 'Templates Omit Secrets Intentionally',
                    'Built-in labels provide Backup Name, Date, Copy # and Location fields. Printers can retain internal memory/spools — avoid printing secrets casually.'),
        'flow': [
            ('1', 'Select Template', 'Recovery Instructions or Media Label'),
            ('2', 'Neutral Identifiers', 'Label copies/dates without wallet balances'),
            ('3', 'Local USB Printer Only', 'Network printing is disabled; spools stay in RAM'),
            ('4', 'Store Outside .gpg', 'Keep clear guide reachable by trusted heirs'),
        ],
    },
    'Files': {
        'type': 'components',
        'matrix_title': 'Shared Places Sidebar Across Files, Core, KeePassXC & Editor',
        'matrix_rows': [
            ('btc', 'Bitcoin Core (RAM)', '/home/vault/.bitcoin', 'Active Core wallets & settings — temporary RAM storage'),
            ('folder', 'Private Workspace (RAM)', '/home/vault/Private Workspace', 'Staging folder for decrypted backups, PSBTs & notes — cleared at shutdown'),
            ('usb', 'USB Media', 'Mounted removable drives', 'Persistent external transfer & backup drives (always Eject before unplugging)'),
        ],
        'compare_left': ('ok', 'backup', 'Encrypt Packaging Rules (Right-Click)', [
            'Single supported wallet.dat → encrypted directly without TAR',
            'Folders or multi-file selections → validated TAR first, then GPG',
            'Double-click any .gpg → launches Decrypt Backup directly',
        ]),
        'compare_right': ('alert', 'alert', 'Quick Delete vs Secure Delete', [
            'Quick Delete: unlinks immediately without overwriting',
            'Secure Delete: 3× random overwrite before unlinking regular files',
            'Flash/SSD wear-leveling may keep older data blocks outside OS control',
        ]),
    },
    'Editor': {
        'type': 'pipeline',
        'callout': ('info', 'edit', 'Plain-Text Inheritance Guide Checklist',
                    'Describe backup filenames (.gpg), GPG layer counts, required open-source tools, and physical locations without putting every required secret in one file.'),
        'flow': [
            ('1', 'Draft Instructions in RAM', 'List components & independent holders'),
            ('2', 'Keep Secrets Separate', 'Never put all passphrases inside the guide'),
            ('3', 'Encrypt Sensitive Notes', 'Wrap sensitive drafts before saving externally'),
            ('4', 'Copy to External Media', 'Private Workspace disappears on power-off'),
        ],
    },
    'Terminal': {
        'type': 'pipeline',
        'callout': ('neutral', 'terminal', 'Everyday Custody Requires Zero Terminal Usage',
                    'Use Terminal only for optical diagnostics or rehearsing manual GnuPG + TAR fallback recovery inside Private Workspace (mode 0700 tmpfs).'),
        'flow': [
            ('1', 'umask 077 Always', 'Keep temporary recovered files owner-only'),
            ('2', 'Work in RAM tmpfs', 'Avoid persistent Downloads/host paths'),
            ('3', 'Interactive GPG Prompts', 'Never pass secrets in CLI flags or env vars'),
            ('4', 'Check Exit Codes (&&)', 'Stop immediately if GPG reports any error'),
        ],
    },
    'Private Workspace': {
        'type': 'components',
        'matrix_title': 'Vault Storage Boundary — Volatile RAM vs Installed Disk vs External Media',
        'matrix_rows': [
            ('chip', '/home/vault & Private Workspace', 'tmpfs (RAM, no swap)', 'Active wallets, decrypted files, KeePassXC, PSBTs — wiped on power-off'),
            ('settings', 'Internal SSD (Installed Vault)', 'Persistent allowlist only', 'Read-only OS image + validated display/input/appearance/timezone prefs ONLY'),
            ('usb', 'Removable USB / Optical Disc', 'External media', 'Persistent .gpg backups, watch-only.dat & signed .psbt files'),
        ],
        'compare_left': ('alert', 'power', 'Lost on Restart / Shutdown / Power Cut', [
            '~/.bitcoin/wallets (active Core wallet.dat)',
            'Recovered files & folders in Private Workspace',
            'Unsaved Editor notes & KeePassXC clipboard state',
        ]),
        'compare_right': ('ok', 'usb', 'Survives Session End', [
            'Verified .gpg backups copied to external USB / discs',
            'Signed .psbt & watch-only.dat saved onto Transfer USB',
            'Confirmed Display/Theme/Input settings (installed Vault)',
        ]),
    },
    'USB & optical media': {
        'type': 'pipeline',
        'callout': ('accent', 'usb', 'Physically Separate Transfer Media from Encrypted Backups',
                    'Transfer USBs move public watch-only.dat and .psbt files between Node and Vault; Encrypted Backup USBs/Discs remain strictly offline forever.'),
        'flow': [
            ('1', 'Transfer USB (Node ↔ Vault)', 'Public watch-only.dat & .psbt files only'),
            ('2', 'Backup Media (Offline)', 'Multiple .gpg copies on separate drives/discs'),
            ('3', 'Refresh via USB Media', 'Reopen Qt file choosers or pick USB Media'),
            ('4', 'Files → Eject/Unmount', 'Close locking apps before unplugging drives'),
        ],
    },
    'Create & encrypt a wallet': {
        'type': 'pipeline',
        'callout': ('ok', 'check', 'Signing Wallet Dialog Options (Bitcoin Core → File → Create Wallet)',
                    'Keep [✓] Encrypt Wallet checked (Core passphrase) and leave [☐] Disable Private Keys and [☐] Make Blank Wallet unchecked.'),
        'flow': [
            ('1', 'Generate Core Phrase', '6+ random EFF words in KeePassXC'),
            ('2', 'Create & Encrypt in Core', 'Or Settings → Encrypt Wallet on existing'),
            ('3', 'Generate GPG Phrase', 'Independent secret, never a minor variation'),
            ('4', 'Wallet Backup + Drill', 'Create verified .gpg & test recovery'),
        ],
    },
    'Generate a passphrase': {
        'type': 'pipeline',
        'callout': ('ok', 'key', 'Word Count Quick Reference (Large EFF Wordlist · 7,772–7,776 words)',
                    '6 random words (~77.5 bits) is Vault’s starting default; 8 random words (~103.4 bits) adds extra offline brute-force margin. Never replace random words with quotes.'),
        'flow': [
            ('1', 'Open KeePassXC', 'Starts ready on 6-word EFF Passphrase mode'),
            ('2', 'Generate Algorithmically', 'Keep exact word order, spaces & capitalization'),
            ('3', 'Copy Promptly (<10s)', 'KeePassXC clears clipboard after 10 seconds'),
            ('4', 'Record Redundantly', 'Separate phrase per GPG layer & Core wallet'),
        ],
    },
    'How to choose a passphrase': {
        'type': 'entropy',
        'title': 'Visual Brute-Force Attack Model (10,000 GPUs · 14,800 guesses/s · US$0.89/GPU-hr)',
        'bars': [
            ('4 random words', '51.7 bits', 48, '~142 days · ~US$30.5M avg', 'Illustrated vs $100k', 'warn'),
            ('5 random words', '64.6 bits', 70, '~3,036 years · ~US$237B avg', 'Strong margin', 'info'),
            ('6 random words', '77.5 bits', 95, '~23.6M years · ~US$1.84Q avg', 'VAULT DEFAULT', 'ok'),
        ],
        'compare_left': ('warn', 'alert', '2× Four-Word Layers = Work ADDS (~2×)', [
            'Attacker solves outer 4-word layer (~US$30.5M) first',
            'Extracts inner layer, then solves inner 4-word layer (~US$30.5M)',
            'Total ≈ US$61M / 285 days — NOT equal to one 8-word phrase',
        ]),
        'compare_right': ('ok', 'shield', 'Technical Format & Cryptographic Guardrails', [
            'RFC 4880 AES-256 CFB with MDC integrity protection',
            'Iterated-and-salted SHA-256 S2K count: 65,011,712 bytes',
            'GPG layers guard confidentiality; use Bitcoin Multisig for spending policy',
        ]),
    },
    'Backup & verify': {
        'type': 'pipeline',
        'callout': ('ok', 'check', 'Automatic End-to-End Verification Pipeline',
                    'Consistent snapshot (Core RPC or RO SQLite) → OpenPGP AES-256 CFB+MDC → RAM round-trip decrypt & byte compare → destination verification without overwriting existing files.'),
        'flow': [
            ('1', 'Snapshot Wallet', 'Single wallet.dat direct or validated TAR'),
            ('2', 'Encrypt Layers (1–16)', 'Max 256 MiB / 10,000 entries bounded to RAM'),
            ('3', 'Round-Trip Verify', 'Decrypt & compare bytes in RAM before saving'),
            ('4', 'Copy Outside RAM', 'USB/disc copies survive; test recovery yearly'),
        ],
    },
    'Finish Private Session': {
        'type': 'pipeline',
        'callout': ('alert', 'power', 'Warning Process Only — NOT a Backup Verification Check',
                    'Finish Private Session never asks for passphrases or inspects external media. Only you confirm backups are saved before restarting or shutting down.'),
        'flow': [
            ('1', 'Warning 1: RAM Notice', 'Keep session open is default safe choice'),
            ('2', 'Warning 2: Final Confirm', 'Explains power/restart ends volatile workspace'),
            ('3', '05:00 Cancellable Timer', 'Keep working, Cancel (Esc), or Act Now'),
            ('4', 'Clean Core Stop + Wipe', 'Aborts cleanly if Core cannot exit yet'),
        ],
    },
    'Sign a PSBT offline': {
        'type': 'pipeline',
        'callout': ('alert', 'eye', 'Mandatory 4-Point Inspection Before Clicking Sign Tx',
                    'Never blindly trust an unsigned PSBT arriving from Node: inspect 1) Recipient addresses, 2) Exact amounts, 3) Fee, and 4) Every Change output belongs to YOUR own wallet.'),
        'flow': [
            ('1', 'Node: Create Unsigned', 'Build .psbt cleanly on watch-only wallet'),
            ('2', 'USB → Private Workspace', 'Restore signing wallet in Vault offline RAM'),
            ('3', 'Vault: Inspect & Sign Tx', 'Unlock with Core passphrase (not GPG phrase)'),
            ('4', 'Node: Load & Broadcast', 'Save payment-signed.psbt & track confirmations'),
        ],
    },
    'Recovery / inheritance': {
        'type': 'components',
        'matrix_title': 'Vault GUI Recovery vs Standard Open-Source GnuPG + Bitcoin Core Fallback',
        'matrix_rows': [
            ('decrypt', 'With Vault (Recommended GUI)', 'Decrypt Backup · Any Layer Order', 'Automatically matches supplied phrases per layer, checks integrity, writes wallet.dat to Private Workspace'),
            ('terminal', 'Without Vault (Offline Linux)', 'mode-0700 tmpfs + gpg + tar', 'umask 077 && gpg --decrypt per layer; inspect tar --list paths for no ../ before extracting'),
        ],
        'compare_left': ('ok', 'check', 'Direct Single-Wallet Recovery (No TAR)', [
            'Current single wallet.dat backups decrypt directly via gpg',
            'Use Core → File → Restore Wallet on the final wallet.dat',
            'Keep Core signing passphrase separately accessible for heirs',
        ]),
        'compare_right': ('warn', 'alert', 'Strict Validation & Paper Instructions', [
            'Reject absolute paths, ../ traversal, or unexpected links in TAR',
            'Stop immediately on ANY GPG authentication/integrity error',
            'Store layer counts & locations outside the encrypted archive',
        ]),
    },
    'Decrypt Backup': {
        'type': 'pipeline',
        'callout': ('ok', 'decrypt', 'Any-Order Passphrase Matching & Safe Destination Guards',
                    'Existing destinations are never overwritten; failed or cancelled runs discard partial files automatically. Saving directly to USB writes unencrypted plaintext onto removable storage.'),
        'flow': [
            ('1', 'Add Passphrases', 'Enter external GPG secrets in any order'),
            ('2', 'Private Workspace Target', 'Use ephemeral RAM for normal signing sessions'),
            ('3', 'Check Every Layer', 'Direct wallet.dat, validated TAR, or 1-layer mode'),
            ('4', 'Core → Restore Wallet', 'Select recovered wallet.dat in Bitcoin Core'),
        ],
    },
    'Watch-Only Wallet in Bitcoin Core': {
        'type': 'pipeline',
        'callout': ('info', 'eye', 'Native Core 32.1 Export Replaces Legacy JSON Exporters',
                    'Exports public descriptors, labels & transaction records with zero private keys into watch-only.dat on your Transfer USB.'),
        'flow': [
            ('1', 'Vault Core: Select Wallet', 'Choose the offline signing wallet'),
            ('2', 'Export watch-only wallet', 'Check labels contain zero secret passphrases'),
            ('3', 'Node Core: Restore Wallet', 'Import watch-only.dat (Bitcoin Core 32.1+)'),
            ('4', 'Verify First Address', 'Match exact address index directly on Vault'),
        ],
    },
}


def topic_icon_for(title: str, default_icon: str = 'shield') -> str:
    """Return a clean monochrome glyph id matching a topic heading."""
    low = title.lower()
    checks = (
        ('psbt', 'psbt'),
        ('watch-only', 'eye'),
        ('receiving address', 'eye'),
        ('passphrase', 'key'),
        ('entropy', 'shield'),
        ('brute force', 'alert'),
        ('gpg', 'lock'),
        ('encrypt', 'lock'),
        ('decrypt', 'decrypt'),
        ('backup', 'backup'),
        ('recovery', 'decrypt'),
        ('without vault', 'terminal'),
        ('terminal', 'terminal'),
        ('brasero', 'disc'),
        ('optical', 'disc'),
        ('printer', 'print'),
        ('label', 'print'),
        ('usb', 'usb'),
        ('places', 'folder'),
        ('delete', 'alert'),
        ('eject', 'usb'),
        ('clipboard', 'alert'),
        ('keyboard', 'settings'),
        ('settings', 'settings'),
        ('reminder', 'chip'),
        ('device preferences', 'usb'),
        ('ram', 'chip'),
        ('core', 'btc'),
    )
    for needle, icon in checks:
        if needle in low:
            return icon
    return default_icon


def table_row_icon_for(lead_text: str) -> str | None:
    """Return an optional vector glyph id for a parsed table row lead cell."""
    low = re.sub(r'<[^>]+>', '', lead_text).lower()
    if 'bitcoin core' in low:
        return 'btc'
    if 'keepassxc' in low or 'core passphrase' in low or 'words' in low:
        return 'key'
    if 'gpg passphrase' in low:
        return 'lock'
    if '.gpg file' in low or 'wallet backup' in low:
        return 'backup'
    if 'files' in low or 'private workspace' in low:
        return 'folder'
    if 'brasero' in low or 'print' in low or 'editor' in low:
        return 'disc'
    if 'terminal' in low:
        return 'terminal'
    return None
