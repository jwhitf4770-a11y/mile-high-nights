# Mile High Nights

Kodi repository for **Mile High Nights 0.3.0**, a custom skin for **Kodi 21.x on NVIDIA Shield**. It uses Broncos navy, orange and white, puts personal watching progress first, and provides Movies, TV Shows, Sports, Trakt and Real-Debrid settings.

This repository distributes the Mile High Nights skin and its Kodi update feed. File integrity and repository structure have been checked. Installation and playback on an NVIDIA Shield still need runtime validation.

## Downloads

- GitHub repository: [jwhitf4770-a11y/mile-high-nights](https://github.com/jwhitf4770-a11y/mile-high-nights), branch `main`.
- Repository files: `https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/`.
- Bootstrap download: [repository.milehighnights-1.0.0.zip](https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/repository.milehighnights-1.0.0.zip).
- Optional GitHub Pages directory: `https://jwhitf4770-a11y.github.io/mile-high-nights/`.

Kodi reads the update feed from the public raw URLs without requiring a GitHub login. The optional GitHub Pages directory provides a shorter source URL for initial installation; the update feed itself uses raw GitHub files.

## Install on each Shield

1. Download **repository.milehighnights-1.0.0.zip** and make it accessible to Kodi on the Shield.
2. In Kodi, open **Add-ons → Install from zip file**, and select that repository ZIP. If Kodi prompts for the setting, allow installation from unknown sources for this installation.
3. Open **Install from repository → Mile High Nights Repository → Look and feel → Skin → Mile High Nights → Install**.
4. Select **Mile High Nights** when Kodi offers to switch skins, or select it through **Settings → Interface → Skin**.

The skin uses your existing The Crew and ResolveURL installations. Trakt and Real-Debrid account configuration is accessed through the skin's settings panels. This repository distributes the skin and its repository add-on.

## Repository contents

| Add-on ID | Version | Canonical package |
| --- | --- | --- |
| `repository.milehighnights` | `1.0.0` | `repository.milehighnights/repository.milehighnights-1.0.0.zip` |
| `skin.whitfieldcinema` | `0.3.0` | `skin.whitfieldcinema/skin.whitfieldcinema-0.3.0.zip` |

The skin retains its add-on ID so updates install over earlier custom builds. `addons.xml` advertises both packages. Its `.sha256` checksum and each ZIP's `.sha256` sidecar contain a plain SHA-256 digest. The root bootstrap ZIP is byte-for-byte identical to the canonical repository package.

## Local validation

Run from this directory:

```bash
python3 validate_repository.py
```

This verifies the index and package hashes, ZIP integrity, add-on IDs and versions, repository URLs and Kodi version range, matching metadata, preserved skin source/license files, and local download links. It performs no network requests and does not install or authorize add-ons.

The exact original skin ZIP SHA-256 is:

```text
883b43318365d503b3e79d507f4db3a1501a969df64a7613cf8b833a84525d6f
```

## Source and licenses

The skin ZIP contains its XML source and development scripts. Estuary is credited to **phil65 and Ichabod Fletchman**. Original GPL v2 code notices, CC BY-SA 4.0 artwork notices, font licenses and modification notices are preserved inside the ZIP. Repository metadata and the validator use GPL v2; see `repository.milehighnights/LICENSE.txt` and `COPYING-GPL-2.0.txt` in that directory.

The repository format follows [Kodi 21.3's repository extension](https://github.com/xbmc/xbmc/blob/21.3-Omega/addons/repository.xbmc.org/addon.xml). The validator checks the local distribution files. Shield rendering, playback and account sync require a separate on-device check.
