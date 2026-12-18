# Bitcoin Core Vault v1.0.0

## Release summary

Bitcoin Core Vault **v1.0.0** is an offline Debian 13 (Trixie) `amd64` operating system image for creating, encrypting, backing up, and restoring Bitcoin Core wallets on air-gapped hardware. Vault keeps user wallet workspaces volatile in RAM in both live and installed modes; deliberate encrypted backups are written to removable media with `core-vault-backup`.

- **ISO file**: `bitcoin-core-vault-v1.0.0-amd64.iso`
- **Byte size**: `1,133,379,584` bytes (`1.13 GB`)
- **SHA-256**: `ecb9a9a75902061b5a689740f152b4dbab2da684eca7ddf6200737aaf1dcf137`
- **OpenPGP key fingerprint**: `787A 2AAF B0D1 19CA 0522 B2A5 B9C9 9AF8 5788 96D0` (`btcpavao`)
- **Git tag / branch**: `v1.0.0` (`release/vault-v1.0.0` / `main`)

## What changed in v1.0.0

1. **Unified visual system and Light/Dark themes**:
   - Unified typography, spacing, controls, dialogs, taskbar, and power/finish workflows across all Vault desktop components (`core-vault-home`, `core-vault-taskbar`, `core-vault-guide`, `core-vault-print`, `core-vault-shred`, `core-vault-finish`, `core-vault-keepassxc`, `core-vault-backup`, and Device Settings).
   - Added live Dark and Light theme support driven from Display Settings (`core-display-settings`), propagating theme switches cleanly across open Vault applications, GTK, Qt, and Openbox (`CoreVault-Light` / Dark theme).
2. **Card-first visually enriched Vault Guide**:
   - Redesigned `core-vault-guide` (`usr/lib/core-vault/guide_cards.py`) around structured visual cards and enriched the 13-step *Start Here* wallet workflow and companion chapters while preserving clear offline security boundaries.
3. **Multi-disk Calamares installer fix (`3.3.14-1+corevault12multidisk1`)**:
   - Fixed `Install to disk` target binding when multiple internal drives are present so selecting any listed drive binds the intended destination cleanly and enables confirmation on the Review screen.
   - Separated the `Advanced partitioning` action buttons (`Create Layout`, `Edit`, `Erase Selected Disk`, `Revert Changes`) from the partition form container.
   - Kept Vault's non-LUKS volatile-session architecture intact.

## Included software inventory

| Component | Version |
| --- | --- |
| Base system | Debian 13 (Trixie) `amd64` |
| Bitcoin Core | `32.1` |
| KeePassXC | `2.8.0` |
| Calamares (patched offline installer) | `3.3.14-1+corevault12multidisk1` |
| `core-vault-backup` | `0.7.7` |
| Thunar (patched offline file manager) | `4.20.2-1+deb13u1+corevault2` |
| Apple T2 kernel & firmware | Pinned packages retained from Vault `v0.9.0` base |

## Verification and acceptance

- **Native Calamares Qt tests**: 6 native suites (`native_ui_test.py`, `partition_focus_test.py`, `selection_binding_test.py`, `advanced_layout_test.py`, plus installer lifecycle/safety tests) passed.
- **Unit & source gates**: `test-settings-local.py`, `test-guide-visuals.py`, `check-installer.py --prebuild`, and all 16 source gates passed.
- **Final ISO content gates** (executed directly against the released ISO `ecb9a9a75902061b5a689740f152b4dbab2da684eca7ddf6200737aaf1dcf137`):
  - `tools/core-vault/check-live-iso.py` — passed
  - `tools/core-vault/check-installer-iso.py` — passed
  - `tools/core-vault/check-backup-iso.py` — passed
  - `tools/core-vault/check-shred-iso.py` — passed
  - `tools/core-vault/check-private-session.py --iso` — passed
- **QEMU/KVM & Hardware validation**:
  - Verified in 2-disk QEMU/KVM VMs under both UEFI and Legacy BIOS firmware.
  - Verified on physical ThinkPad T550 multi-disk hardware after byte-exact USB flash and SHA-256 readback verification (`ecb9a9a75902061b5a689740f152b4dbab2da684eca7ddf6200737aaf1dcf137`).

## Release files, provenance, and limits

- `bitcoin-core-vault-v1.0.0-amd64.iso` — signed bootable live/installer image
- `SHA256SUMS` & `SHA256SUMS.asc` — signed SHA-256 manifest covering all release artifacts
- `bitcoin-core-vault-v1.0.0-amd64.iso.asc` — detached OpenPGP signature for the ISO
- `bitcoin-core-vault-v1.0.0-source.tar.gz` — tagged project source archive
- `bitcoin-core-vault-v1.0.0-calamares-source.tar.xz` — matching patched Calamares source and `.dsc`/orig materials
- `BUILD-PROVENANCE.json`, `BUILD-INFO.json`, `ACCEPTANCE.json`, `SOURCE-COMMIT.txt`, `image-packages.tsv`, `THIRD_PARTY_NOTICES.md`, `btcpavao-pgp.asc`

The published ISO was assembled locally on top of the tested `v0.9.0` base image (`615067c09f573a4476c7039adc90e58f75a46bdf20a028fd3c58f3e300c832fe`) with rebuilt `calamares_3.3.14-1+corevault12multidisk1_amd64.deb`, `core-vault-backup_0.7.7_all.deb`, and updated Vault runtime overlays. **An independent byte-identical fresh rebuild of this complete `v1.0.0` ISO has not been demonstrated** (`cmp` byte equality is not claimed).
