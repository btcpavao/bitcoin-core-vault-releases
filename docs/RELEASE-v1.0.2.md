# Bitcoin Core Vault v1.0.2

## Release summary

Bitcoin Core Vault **v1.0.2** is an offline Debian 13 (Trixie) `amd64` operating system image for creating, encrypting, backing up, and restoring Bitcoin Core wallets on air-gapped hardware. Vault keeps user wallet workspaces volatile in RAM in both live and installed modes; deliberate encrypted backups are written to removable media with `core-vault-backup`.

- **ISO file**: `bitcoin-core-vault-v1.0.2-amd64.iso`
- **Byte size**: `1,452,490,752` bytes (`1.45 GB`)
- **SHA-256**: `bd2f2e4d10e51297ba002f6ea8807d550fdbddc00fc8e5f43354e45d06776975`
- **OpenPGP key fingerprint**: `787A 2AAF B0D1 19CA 0522 B2A5 B9C9 9AF8 5788 96D0` (`btcpavao`)
- **Git tag / branch**: `v1.0.2` (`release/vault-v1.0.2` / `main`)
- **ISO build commit**: `95ce07449ea15332689eace29425dd68bc58d646`

## What changed in v1.0.2

1. **Upgraded Bitcoin Core to `32.2`** (`provenance/32.2/`):
   - Replaced unmodified upstream `bitcoin-qt` (`edc5afe012425e1bd0726bf5fe9d11b85f3c31016b5bee149d6032be9987b95b`) and `bitcoin-cli` (`8e7fa660aeb88a1fdb1c1cb4be38ced75600d06e78a4368c7a9cd114d673fc27`) from the cryptographically verified `bitcoin-32.2-x86_64-linux-gnu.tar.gz` archive (6 valid non-expired primary Core release signers, 0 `BADSIG`).
   - Core `32.2` restores PSBT v0 as the default in Bitcoin Core GUI (improving compatibility with older nodes and signers), reduces mempool witness memory overhead, and carries upstream networking/index fixes.
2. **Updated Debian 13 (Trixie) OS and security packages (clean `live-build` from pinned January 1, 2027 snapshots)**:
   - Built cleanly from scratch via `tools/core-vault/build-live-iso.sh` inside an isolated Debian 13 `unshare`/`chroot` builder against pinned Debian snapshots (`debian/20270101T082749Z`, `debian-security/20270101T053011Z`), matching live Debian 13 mirrors (`0` additional upgrades available).
   - Upgraded the generic kernel from `linux-image-6.12.122+deb13-amd64` (`6.12.122-1`) to **`linux-image-6.12.124+deb13-amd64` (`6.12.124-1`)** alongside the pinned Apple T2 kernel `6.18.64-1-t2-trixie` (`6.18.64-1`).
   - Upgraded **`sudo`** from `1.9.16p2-3+deb13u5` to **`1.9.16p2-3+deb13u9`**.
   - Exact package count preserved (`761` packages, with only `linux-image-amd64`/`linux-image-6.12.124+deb13-amd64` and `sudo` changed relative to `v1.0.1`).
3. **Immutable versioned Apple T2 kernel release URL**:
   - Updated `t2-hardware-release.json` to fetch `linux-image-6.18.64-1-t2-trixie_6.18.64-1_amd64.deb` from its immutable GitHub release tag (`t2linux/T2-Debian-and-Ubuntu-Kernel/releases/download/v6.18.64-1/...`, identical byte size `161,318,840` and SHA-256 `188c208c...`).

## Included software inventory

| Component | Version |
| --- | --- |
| Base system | Debian 13 (Trixie) `amd64` (`debian/20270101T082749Z`, `debian-security/20270101T053011Z`) |
| Generic kernel | `linux-image-6.12.124+deb13-amd64` (`6.12.124-1`) |
| Apple T2 kernel | `linux-image-6.18.64-1-t2-trixie` (`6.18.64-1`, pinned) |
| Bitcoin Core | `32.2` (unmodified upstream `bitcoin-qt` & `bitcoin-cli`) |
| KeePassXC | `2.8.0` (verified upstream AppImage) |
| Calamares (patched offline installer) | `3.3.14-1+corevault13sharp1` |
| `core-vault-backup` | `0.7.7` |
| Thunar (patched offline file manager) | `4.20.2-1+deb13u1+corevault2` |
| `sudo` | `1.9.16p2-3+deb13u9` |

## Verification and test scope

- **Source, package, and real Core `32.2` regtest suites** (on commit `95ce07449ea15332689eace29425dd68bc58d646`):
  - All 17 prebuild source/package gates (`check-core-release.py`, `check-backup.py`, `check-private-session.py`, `check-live.py`, `check-media.py`, `check-home-suite.py`, `check-files-recovery.py`, `check-places-v2.py`, `check-core-file-dialogs.py`, `check-core-startup-v4.py`, `test-core-media-view.py`, `test-public-export.py`, `test-optical-diagnostics.py`, `check-shred.py`, `check-bleachbit.py`, `check-installer.py --prebuild`) — passed.
  - `tools/core-vault/test-native-watch-only.py` against real Bitcoin Core `32.2` — passed.
  - `tools/core-vault/test-core-wallet-export.py --core-root config/includes.chroot --regtest` (11/11 wallet export, GPG backup/restore, and PSBT signing checks against real Core `32.2`) — passed.
- **Final ISO content gates** (executed directly against `bd2f2e4d10e51297ba002f6ea8807d550fdbddc00fc8e5f43354e45d06776975`):
  - `tools/core-vault/check-live-iso.py` — passed (includes `check-core-release.py --squashfs`, `check-backup-iso.py --squashfs`, `check-shred-iso.py --squashfs`)
  - `tools/core-vault/check-installer-iso.py` — passed (`554` installer payload files, `40` staged Calamares ELFs, `31` critical ownership paths)
  - `tools/core-vault/check-private-session.py --iso` — passed
  - Direct SquashFS verification confirmed exact official Core `32.2` SHA-256 digests (`bitcoin-qt`, `bitcoin-cli`) and `/etc/core-vault/kernel-profile.json` (`6.12.124+deb13-amd64` / `6.18.64-1-t2-trixie`).
- **Explicit limits**:
  - Physical hardware boot/installation testing and BIOS/UEFI VM boot acceptance were **not** re-run on this `v1.0.2` ISO (prior physical hardware acceptance was performed on `v1.0.1`, SHA-256 `9c426673...`, and prior VM acceptance on `v0.4.0`).
  - An independent byte-identical fresh rebuild of this complete `v1.0.2` ISO has not been demonstrated (`cmp` byte equality is not claimed).
  - Physical T2 Macs, Secure Boot, external optical burners, and Apple Silicon Macs remain outside the demonstrated test scope.

## Release files

- `bitcoin-core-vault-v1.0.2-amd64.iso` — signed bootable live/installer image
- `SHA256SUMS` & `SHA256SUMS.asc` — signed SHA-256 manifest covering all release artifacts
- `bitcoin-core-vault-v1.0.2-amd64.iso.asc` — detached OpenPGP signature for the ISO
- `bitcoin-core-vault-v1.0.2-source.tar.gz` — tagged project source archive
- `bitcoin-core-vault-v1.0.2-calamares-source.tar.xz` — matching patched Calamares `3.3.14-1+corevault13sharp1` source and `.dsc`/orig materials
- `BUILD-PROVENANCE.json`, `BUILD-INFO.json`, `ACCEPTANCE.json`, `SOURCE-COMMIT.txt`, `image-packages.tsv`, `THIRD_PARTY_NOTICES.md`, `btcpavao-pgp.asc`
