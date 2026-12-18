#!/usr/bin/python3
"""Render the Guide with synthetic illustrations; never launch custody tools."""
import argparse
import importlib.machinery
import importlib.util
import json
import hashlib
import os
from pathlib import Path
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QTextDocument, QTextTable, QIcon, QTextCursor
from PySide6.QtWidgets import QApplication


def load_source(path):
    loader = importlib.machinery.SourceFileLoader('vault_guide_preview', str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = args.project.resolve()
    app = QApplication.instance() or QApplication([])
    app.setStyle('Fusion')
    QIcon.setThemeName('Adwaita')
    QIcon.setFallbackThemeName('hicolor')
    guide = load_source(root / 'config/includes.chroot/usr/local/bin/core-vault-guide')
    app.setFont(guide.UI_FONT)
    assert set(guide.SECTIONS) == set(guide.SECTION_ICONS), 'Every chapter needs an icon'
    assert len(guide.SECTIONS) == 21, 'Preserve existing chapters plus tutorial and component plan'
    for relative in ('usr/local/bin/core-vault-guide', 'usr/lib/core-vault/guide_cards.py', 'usr/lib/core-vault/guide_visuals.py'):
        assert (root / 'config/includes.chroot' / relative).read_bytes() == (root / 'tools/core-vault/runtime-template' / relative).read_bytes()
    license_root = root / 'config/includes.chroot/usr/share/core-vault/licenses/elementary-xfce'
    assets = json.loads((license_root / 'guide-icons.json').read_text())
    assert (license_root / 'GUIDE-ICONS-NOTICE.txt').is_file()
    assert (license_root / 'copyright').is_file() and (license_root / 'GPL-3.txt').is_file()
    for asset in assets['assets']:
        active = root / 'config/includes.chroot/usr/share/core-vault' / asset['file']
        template = root / 'tools/core-vault/runtime-template/usr/share/core-vault' / asset['file']
        assert hashlib.sha256(active.read_bytes()).hexdigest() == asset['sha256']
        assert active.read_bytes() == template.read_bytes()
    for section, (asset, _, _) in guide.SECTION_ICONS.items():
        if asset:
            assert (guide.ASSETS / asset).is_file(), (section, 'missing chapter artwork')
    assert 'mounted transfer drive in the save dialog' in guide.SECTIONS['Watch-Only Wallet in Bitcoin Core']
    assert 'USB Media' in guide.SECTIONS['Files'] and 'signed PSBT directly' in guide.SECTIONS['Files']
    assert 'core-vault-optical-diagnostics' in guide.SECTIONS['Brasero']
    assert 'does not read files from the disc or test burning' in guide.SECTIONS['Brasero']
    assert 'single supported wallet.dat is encrypted directly' in guide.SECTIONS['Files']
    assert 'AES-256 CFB with MDC integrity protection' in guide.SECTIONS['How to choose a passphrase']
    assert 'There is no TAR extraction for this direct-wallet format' in guide.SECTIONS['Recovery / inheritance']
    assert 'Vault backups always use a standard TAR package' not in ''.join(guide.SECTIONS.values())
    from PySide6.QtWidgets import QFrame, QLabel
    window = guide.Guide()
    assert len(guide.CHAPTER_META) == len(guide.SECTIONS) == 21
    for row in range(window.nav.count()):
        assert not window.nav.item(row).icon().isNull()
        assert not window.section_picker.itemIcon(row).isNull()
    output = args.output
    if output:
        output.mkdir(parents=True, exist_ok=True)

    def settle():
        for _ in range(6):
            app.processEvents()
            time.sleep(.015)
        window.render_section()
        app.processEvents()

    def reader_text():
        host = window.viewer.widget()
        if host is None:
            return ''
        return '\n'.join(lbl.text() for lbl in host.findChildren(QLabel))

    records = []
    for width, height in ((800, 600), (1024, 768), (1366, 768), (1920, 1080)):
        window.resize(width, height)
        window.show()
        settle()
        assert window.section_picker.isVisible() == (width < 1000)
        for row, section in enumerate(guide.SECTIONS):
            window.nav.setCurrentRow(row)
            settle()
            assert window.viewer.horizontalScrollBar().maximum() == 0, (width, section, 'horizontal overflow')
            assert not window.nav.horizontalScrollBar().isVisible(), (width, section, 'horizontal chapter navigation')
            if window.nav.isVisible():
                assert window.nav.visualItemRect(window.nav.item(row)).width() <= window.nav.viewport().width()
            text = reader_text()
            meta = guide.CHAPTER_META[section]
            assert meta['hero_title'] in text, (section, 'missing hero banner')
            assert window.viewer.widget().findChild(QFrame, 'GuideHeroBanner') is not None, (section, 'missing hero frame')
            assert window.viewer.widget().findChild(QFrame, 'GuideDiagramCanvas') is None, (section, 'legacy diagram canvas present')
            assert not hasattr(window, 'demo') and not hasattr(window, 'layer_buttons'), 'legacy layer toolbar present'
            hub_cards = window.viewer.widget().findChildren(QFrame, 'HubCard')
            assert len(hub_cards) >= 5, (section, 'expected glance + topic cards')
            if section == 'Start here: Vault & Node':
                assert window.viewer.widget().findChild(QFrame, 'GuideJumpStrip') is not None
                assert len(window.viewer.widget().findChildren(QFrame, 'GuidePhaseStrip')) == 4
                assert len(window.viewer.widget().findChildren(QFrame, 'GuideCallout')) >= 8
                for scope_lbl in ('OFFLINE VAULT · RAM', 'ONLINE NODE', 'COMPARE: VAULT ↔ NODE'):
                    assert scope_lbl in text, (section, 'missing scope pill', scope_lbl)
            else:
                assert window.viewer.widget().findChild(QFrame, 'GuideVisualSummary') is not None, (section, 'missing visual summary card')
            if output and width == 1366:
                slug = section.lower().replace(' / ', '-').replace(' & ', '-').replace(' ', '-')
                window.grab().save(str(output / (slug + '.png')))
            if output and width == 800:
                slug = section.lower().replace(' / ', '-').replace(' & ', '-').replace(' ', '-')
                window.grab().save(str(output / ('compact-' + slug + '.png')))
            focus = {
                'Watch-Only Wallet in Bitcoin Core': ('The save dialog starts', 'watch-only-default-location'),
                'Brasero': ('If an external writer is missing', 'brasero-troubleshooting'),
                'Recovery / inheritance': ('Example: two-layer single-wallet backup', 'recovery-direct-wallet'),
                'Files': ('The same Places in your applications', 'files-shared-sidebar'),
                'How to choose a passphrase': ('Brute force', 'passphrase-cost-model'),
            }
            if output and width in (800, 1366) and section in focus:
                phrase, label = focus[section]
                assert phrase in text, (section, 'required guidance not found')
                window.grab().save(str(output / (label + '-' + str(width) + '.png')))
            records.append({'viewport':[width,height], 'section':section, 'status':'PASS'})
        # The compact chapter selector changes the same content as the sidebar.
        window.section_picker.setCurrentIndex(0)
        settle()
        assert window.nav.currentRow() == 0

    # Test search filter, Next/Previous navigation, and Dark <-> Light live reload
    window.search.setText('PSBT')
    settle()
    visible = [i for i in range(window.nav.count()) if not window.nav.item(i).isHidden()]
    assert visible, 'Search for PSBT yielded no chapters'
    window.search.clear()
    settle()
    window.nav.setCurrentRow(0)
    settle()
    window.next_button.click()
    settle()
    assert window.nav.currentRow() == 1
    window.prev_button.click()
    settle()
    assert window.nav.currentRow() == 0
    window.reload_theme('light')
    settle()
    assert window.viewer.horizontalScrollBar().maximum() == 0
    assert window.viewer.widget().findChild(QFrame, 'GuideDiagramCanvas') is None
    assert window.viewer.widget().findChild(QFrame, 'GuideJumpStrip') is not None
    # Verify jump button scrolls to Phase 4 cleanly
    from PySide6.QtWidgets import QPushButton
    p4_btn = next(b for b in window.viewer.widget().findChildren(QPushButton) if 'Phase 4' in b.text())
    p4_btn.click()
    settle()
    assert window.viewer.verticalScrollBar().value() > 0, 'Phase 4 jump did not scroll'
    window.reload_theme('dark')
    settle()

    if output:
        (output / 'checks.json').write_text(json.dumps(records, indent=2) + '\n')
    window.close()
    print(f'PASS: {len(guide.SECTIONS)} chapters × 4 sizes, pure card-first layout, compact navigation, search/theme toggle, no legacy diagram canvas, no horizontal overflow')
    print('VAULT GUIDE VISUALS QT CHECK PASSED')


if __name__ == '__main__':
    main()
