# Bitcoin Core Vault v1.0.1

## Release summary

Bitcoin Core Vault **v1.0.1** is an offline Debian 13 (Trixie) `amd64` operating system image for creating, encrypting, backing up, and restoring Bitcoin Core wallets on air-gapped hardware. Vault keeps user wallet workspaces volatile in RAM in both live and installed modes; deliberate encrypted backups are written to removable media with `core-vault-backup`.

- **ISO file**: `bitcoin-core-vault-v1.0.1-amd64.iso`
- **Byte size**: `1,202,388,992` bytes (`1.20 GB`)
- **SHA-256**: `9c4266738ade2446ca33e5385eff52cdf6d043fba0a6c6e0fd09e0dc9e0db3ff`
- **OpenPGP key fingerprint**: `787A 2AAF B0D1 19CA 0522 B2A5 B9C9 9AF8 5788 96D0` (`btcpavao`)
- **Git tag / branch**: `v1.0.1` (`release/vault-v1.0.1` / `main`)

## What changed in v1.0.1

1. **Crisp vector SVG and HiDPI logos**:
   - Replaced raster UI logos with vector SVG/HiDPI-aware rendering across `core-vault-home`, `theme.py`, settings dialogs, and the native Calamares installer (`3.3.14-1+corevault13sharp1`, `coreOfflineCrispPixmap`).
2. **Descriptive Settings hover help**:
   - Added distinct descriptive hover help popups (`QFrame#HoverPopup`) across Vault Settings cards so hovering explains what each panel configures instead of repeating its card subtitle.
3. **Updated Debian 13 (Trixie) OS and security packages**:
   - Upgraded all installed Debian 13 packages to the latest versions (`0 upgraded` against Debian 13 mirrors).
   - Updated the generic kernel to `linux-image-6.12.122+deb13-amd64` (`6.12.122-1`, purging the superseded `6.12.116+deb13-amd64` kernel) alongside the pinned Apple T2 kernel `6.18.64-1-t2-trixie` (`6.18.64-1`).
   - Preserved Vault's non-LUKS volatile-session architecture, unified Light/Dark themes, card-first Vault Guide, and multi-disk Calamares fixes introduced in `v1.0.0`.

## Included software inventory

| Component | Version |
| --- | --- |
| Base system | Debian 13 (Trixie) `amd64` (latest packages, `0 upgraded`) |
| Generic kernel | `linux-image-6.12.122+deb13-amd64` (`6.12.122-1`) |
| Apple T2 kernel | `linux-image-6.18.64-1-t2-trixie` (`6.18.64-1`, pinned) |
| Bitcoin Core | `32.1` |
| KeePassXC | `2.8.0` |
| Calamares (patched offline installer) | `3.3.14-1+corevault13sharp1` |
| `core-vault-backup` | `0.7.7` |
| Thunar (patched offline file manager) | `4.20.2-1+deb13u1+corevault2` |

## Verification and acceptance

- **Native Calamares Qt tests**: 6 native suites (`native_ui_test.py`, `partition_focus_test.py`, `selection_binding_test.py`, `advanced_layout_test.py` with `coreOfflineCrispPixmap`, plus installer lifecycle/safety tests) passed.
- **Final ISO content gates** (executed directly against the released ISO `9c4266738ade2446ca33e5385eff52cdf6d043fba0a6c6e0fd09e0dc9e0db3ff`):
  - `tools/core-vault/check-live-iso.py` — passed
  - `tools/core-vault/check-installer-iso.py` — passed (554 files, 40 ELFs, 31 critical ownership paths)
  - `tools/core-vault/check-backup-iso.py` — passed
  - `tools/core-vault/check-shred-iso.py` — passed
  - `tools/core-vault/check-private-session.py --iso` — passed
- **Hardware validation**:
  - Byte-exact USB flash readback SHA-256 verified (`9c4266738ade2446ca33e5385eff52cdf6d043fba0a6c6e0fd09e0dc9e0db3ff`) on `/dev/sda`, tested and approved by Pavao on physical hardware (`"vault je dobar"`).

## Release files, provenance, and limits

- `bitcoin-core-vault-v1.0.1-amd64.iso` — signed bootable live/installer image
- `SHA256SUMS` & `SHA256SUMS.asc` — signed SHA-256 manifest covering all release artifacts
- `bitcoin-core-vault-v1.0.1-amd64.iso.asc` — detached OpenPGP signature for the ISO
- `bitcoin-core-vault-v1.0.1-source.tar.gz` — tagged project source archive
- `bitcoin-core-vault-v1.0.1-calamares-source.tar.xz` — matching patched Calamares source and `.dsc`/orig materials
- `BUILD-PROVENANCE.json`, `BUILD-INFO.json`, `ACCEPTANCE.json`, `SOURCE-COMMIT.txt`, `image-packages.tsv`, `THIRD_PARTY_NOTICES.md`, `btcpavao-pgp.asc`

The published ISO was assembled locally on top of the verified `v1.0.0` base image (`ecb9a9a75902061b5a689740f152b4dbab2da684eca7ddf6200737aaf1dcf137`) with rebuilt `calamares_3.3.14-1+corevault13sharp1_amd64.deb`, latest Debian 13 OS package updates, and updated Vault desktop/SVG/tooltip overlays. **An independent byte-identical fresh rebuild of this complete `v1.0.1` ISO has not been demonstrated** (`cmp` byte equality is not claimed).
