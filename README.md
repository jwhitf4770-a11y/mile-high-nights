# Mile High Nights

Kodi repository for **Mile High Nights 0.4.0**, a custom skin for **Kodi 21.x on NVIDIA Shield**. It uses Broncos navy, orange and white, puts personal watching progress first, and provides Movies, TV Shows, Sports, Trakt and Real-Debrid settings.

This repository distributes the Mile High Nights skin and its Kodi update feed. File integrity and repository structure have been checked. Installation and playback on an NVIDIA Shield still need runtime validation.

## Downloads

- GitHub repository: [jwhitf4770-a11y/mile-high-nights](https://github.com/jwhitf4770-a11y/mile-high-nights), branch `main`.
- Repository files: `https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/`.
- Bootstrap download: [repository.milehighnights-1.0.0.zip](https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/repository.milehighnights-1.0.0.zip).
- Kodi installation source: **https://jwhitf4770-a11y.github.io/mile-high-nights/**.

Kodi reads the update feed from the public raw URLs without requiring a GitHub login. The GitHub Pages directory provides the source URL for initial installation; the update feed itself uses raw GitHub files.

## Your screens

- **Movies:** Trending on Trakt, with the highlighted movie's poster, title, year, description and Trakt community rating above the row. Continue watching and watchlist have direct shortcuts.
- **TV Shows:** My Shows, My Progress / Next Episode, then Trending on Trakt. A selected-item panel displays the poster, show and episode information, and the episode description when an episode is highlighted.
- **Home:** Next episodes and unfinished movies/episodes, with details for the highlighted title.
- **Sports:** NFL, UFC and MLB menus in The Crew.
- **Accounts:** Dedicated Trakt and Real-Debrid panels, plus exposed Kodi and Crew settings.

Rating labels use actual Trakt community scores and vote counts. The companion caches lookups; unavailable ratings are labeled honestly. An episode's parent-show score is labeled **Trakt show**, and is separate from an episode score.

## Install on each Shield

1. In Kodi, open **Settings → File manager → Add source**. Enter `https://jwhitf4770-a11y.github.io/mile-high-nights/` and name it **Mile High Nights**.
2. Open **Settings → Add-ons → Install from zip file → Mile High Nights**, and select **repository.milehighnights-1.0.0.zip**. If Kodi prompts for the setting, allow installation from unknown sources for this installation.
3. Open **Install from repository → Mile High Nights Repository → Look and feel → Skin → Mile High Nights → Install**.
4. Select **Mile High Nights** when Kodi offers to switch skins, or select it through **Settings → Interface → Skin**.

Kodi also installs **Mile High Nights Companion** from this repository and the **Trakt add-on** from Kodi's official repository as required dependencies. The skin uses your existing The Crew and ResolveURL installations.

If you prefer a local file, download the bootstrap ZIP above, copy it to a USB drive or network location Kodi can browse, and install it from that location. Use the repository for the skin installation so its dependencies can be resolved.

### Connect Trakt and enable scrobbling

From Home, choose **Trakt settings**:

1. Select **Connect / reconnect Trakt add-on** and finish Trakt's device-code login. It may also prompt when first installed.
2. Select **Use Trakt add-on for scrobbling**. This enables movie/episode tracking for streamed playback in the Trakt add-on, keeps Trakt selected as The Crew's tracking service, and disables The Crew's separate scrobbler.
3. If needed, select **Connect / reconnect The Crew to Trakt** using the same account. This connection supplies your lists and progress.

Open **Real-Debrid** on Home to connect ResolveURL if it is not already configured. Account authorization happens on each Shield; no credentials are included in these downloads.

### Updates

Install the repository once on each Shield. Later releases are delivered through Kodi's normal add-on update process, according to your update preferences. Trakt supplies shared account progress; other per-device settings are not automatically copied between Shields.

## Repository contents

| Add-on ID | Version | Canonical package |
| --- | --- | --- |
| `repository.milehighnights` | `1.0.0` | `repository.milehighnights/repository.milehighnights-1.0.0.zip` |
| `skin.whitfieldcinema` | `0.4.0` | `skin.whitfieldcinema/skin.whitfieldcinema-0.4.0.zip` |
| `service.milehighnights` | `1.0.0` | `service.milehighnights/service.milehighnights-1.0.0.zip` |

The skin retains its add-on ID so updates install over earlier custom builds. `addons.xml` advertises the current packages. Its `.sha256` checksum and each ZIP's `.sha256` sidecar contain a plain SHA-256 digest. The root bootstrap ZIP is byte-for-byte identical to the canonical repository package.

## Local validation

Run from this directory:

```bash
python3 validate_repository.py
```

This verifies the index and package hashes, ZIP integrity, add-on IDs and versions, repository URLs and Kodi version range, matching metadata, preserved skin source/license files, and local download links. It performs no network requests and does not install or authorize add-ons.

The current skin ZIP SHA-256 is:

```text
c710ab9fb096691432056699c7f13e60bd31fc832e6eb6e12a382dcf521bc6b0
```

## Source and licenses

The skin ZIP contains its XML source and development scripts. Estuary is credited to **phil65 and Ichabod Fletchman**. Original GPL v2 code notices, CC BY-SA 4.0 artwork notices, font licenses and modification notices are preserved inside the ZIP. The separate companion includes its Python source and GPL v3 license. It calls the existing Crew module for rating lookups; no Crew code, API keys or account tokens are copied into this repository. Repository metadata and the validator use GPL v2; see `repository.milehighnights/LICENSE.txt` and `COPYING-GPL-2.0.txt` in that directory.

The repository format follows [Kodi 21.3's repository extension](https://github.com/xbmc/xbmc/blob/21.3-Omega/addons/repository.xbmc.org/addon.xml). The validator checks the local distribution files. Shield rendering, playback and account sync require a separate on-device check.
