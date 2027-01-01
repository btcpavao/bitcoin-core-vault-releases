#!/usr/bin/python3
"""Pin both official Core executables and reject the retired Vault exporter."""
import argparse, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {
    'bitcoin-qt': 'edc5afe012425e1bd0726bf5fe9d11b85f3c31016b5bee149d6032be9987b95b',
    'bitcoin-cli': '8e7fa660aeb88a1fdb1c1cb4be38ced75600d06e78a4368c7a9cd114d673fc27',
}
RETIRED = ('usr/local/bin/core-vault-watch-only',
           'usr/lib/core-vault/watch_only.py', 'usr/lib/core-vault/watch_only_dialog.py')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--squashfs', type=Path)
    args = parser.parse_args()
    if args.squashfs:
        def read(name):
            return subprocess.check_output(['unsquashfs', '-cat', str(args.squashfs), name], stderr=subprocess.PIPE)
        listing = subprocess.check_output(['unsquashfs', '-ll', str(args.squashfs)], text=True)
        for name in RETIRED: assert 'squashfs-root/'+name not in listing, name
    else:
        base = ROOT/'config/includes.chroot'
        def read(name): return (base/name).read_bytes()
        for tree in (base, ROOT/'tools/core-vault/runtime-template'):
            for name in RETIRED: assert not (tree/name).exists(), name
        manifest = json.loads((ROOT/'provenance/32.2/verification.json').read_text())
        assert manifest['version'] == '32.2' and manifest['binaries'] == EXPECTED
        assert len(set(manifest['verified_signers'])) >= 2
    for name, digest in EXPECTED.items():
        assert hashlib.sha256(read('usr/local/bin/'+name)).hexdigest() == digest, name
    home = read('usr/local/bin/core-vault-home').decode()
    assert 'WATCH_ONLY_TOOL' not in home and 'wallet_probe' not in home
    guide = read('usr/lib/core-vault/guide_content.py').decode()
    launcher = read('usr/local/bin/core-vault-guide').decode()
    assert 'guide_content' in launcher, 'The guide launcher must load the reviewed chapters.'
    assert 'File → Export watch-only wallet' in guide and 'File → Restore Wallet' in guide
    assert 'watch-only.json' not in guide + launcher
    print('VAULT CORE 32.2 IDENTITY AND NATIVE WATCH-ONLY CHECK PASSED')


if __name__ == '__main__': main()
