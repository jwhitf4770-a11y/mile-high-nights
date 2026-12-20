# Mile High Nights

Kodi repository for **Mile High Nights 0.5.1**, a custom skin for **Kodi 21.x on NVIDIA Shield**. It uses Broncos navy, orange and white, puts personal watching progress first, and provides Movies, TV Shows, Sports, Adult (Cumination), Trakt and Real-Debrid settings.

**Mile High Nights Setup Wizard 1.0.0** installs missing add-ons in the correct order and checks their actual installed/enabled status. It supplies the missing Crew installation step that the skin alone did not perform. Package integrity, repository structure and mocked installer behavior are checked; installation, account authorization and playback on an NVIDIA Shield still need runtime validation.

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
3. Open **Install from repository → Mile High Nights Repository → Program add-ons → Mile High Nights Setup Wizard → Install**.
4. Choose **Run**, then **Start / Repair setup**. Accept Kodi's native installation confirmations. The wizard installs The Crew repository, refreshes its catalogue, installs The Crew and checks its module and ResolveURL. It also installs the official Trakt add-on, Mile High Nights Companion and the skin if missing.
5. Use the wizard's account buttons to open Trakt, The Crew's separate Trakt connection, and Real-Debrid authorization as needed. Each account action closes the wizard so the sign-in screen stays visible; reopen the wizard afterward.
6. Choose the scrobbling setup action, then **Activate Mile High Nights**. When Kodi asks whether to keep the skin, choose **Yes** before the countdown ends.

If this repository is already installed, start at step 3. If Program add-ons is missing, use Kodi's add-on browser sidebar **Check for updates**, allow the refresh to finish, then reopen this repository. The repository's own **Run** button is not the setup wizard.

**Start / Repair setup** preserves account settings and skips add-ons that already meet the minimum version and are enabled. It enables required disabled add-ons, verifies every installation, and stops with a specific message if a repository has not loaded or an install did not complete. An installed add-on that is below the required version is directed to Kodi's update screen; the wizard does not mistake an install command for an update. Global and per-add-on update preferences are preserved.

The status screen reports package versions, enabled state and the active skin. It does not treat opening an authorization screen as proof that an account is connected. The official Trakt service may independently show its own sign-in prompt when first installed.

If you prefer local files, install the repository bootstrap first, then install [script.milehighnights.setup-1.0.0.zip](https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/script.milehighnights.setup-1.0.0.zip) through Kodi's **Install from zip file**. Keep the ZIP intact. The repository must be installed and enabled so the wizard can find its packages.

### Connect Trakt and enable scrobbling

From Home, choose **Trakt settings**:

1. Select **Connect / reconnect Trakt add-on** and finish Trakt's device-code login. It may also prompt when first installed.
2. Select **Use Trakt add-on for scrobbling**. This enables movie/episode tracking for streamed playback in the Trakt add-on, keeps Trakt selected as The Crew's tracking service, and disables The Crew's separate scrobbler.
3. If needed, select **Connect / reconnect The Crew to Trakt** using the same account. This connection supplies your lists and progress.

Open **Real-Debrid** on Home to connect ResolveURL if it is not already configured. Account authorization happens on each Shield; no credentials are included in these downloads.

### Progress rows that stay on Loading or No results found

Skin **0.4.1** with Companion **1.1.0** adds a **Refresh progress** button on Home. It immediately changes the refresh signals bound to the episode and movie rows. It does not reconnect accounts or run a Kodi library scan.

If The Crew's **All my shows** already displays your series, choose **Refresh progress** after installing this update. The native show list and the Next episode widget have different work to do: next episodes also require episode filtering and metadata. An available series list does not prove that the next-episode request finished.

For stale progress that remains after a row refresh, open **Trakt settings → Sync progress from Trakt**. This is a separate, explicit request through The Crew's existing connection. Its status distinguishes returned data, empty responses, unavailable data and cancellation. It does not change your account settings or remote watched history. A successful data response still needs The Crew to render the episode metadata.

Whole rows of Crew placeholder cards are replaced by useful status text. Empty rows remain active so they can recover after a refresh, and the remote skips their placeholder items. Mixed rows containing real media remain usable.

To update an existing Shield, open Kodi's **Add-ons**, use the sidebar's **Check for updates**, then select **Mile High Nights 0.5.1** and **Mile High Nights Companion 1.1.0** from available updates. Keep the existing repository and account connections. Home should then show the new **Refresh progress** button.

### Updates

Install the repository once on each Shield. Later releases are delivered through Kodi's normal add-on update process, according to your update preferences. Trakt supplies shared account progress; other per-device settings are not automatically copied between Shields.

## Repository contents

| Add-on ID | Version | Canonical package |
| --- | --- | --- |
| `repository.milehighnights` | `1.0.0` | `repository.milehighnights/repository.milehighnights-1.0.0.zip` |
| `skin.whitfieldcinema` | `0.5.1` | `skin.whitfieldcinema/skin.whitfieldcinema-0.5.1.zip` |
| `service.milehighnights` | `1.2.0` | `service.milehighnights/service.milehighnights-1.2.0.zip` |
| `script.milehighnights.setup` | `1.0.0` | `script.milehighnights.setup/script.milehighnights.setup-1.0.0.zip` |
| `repository.thecrew` | `0.3.8` | `repository.thecrew/repository.thecrew-0.3.8.zip` (unmodified upstream bootstrap) |

The skin retains its add-on ID so updates install over earlier custom builds. `addons.xml` advertises the current packages. Its `.sha256` checksum and each ZIP's `.sha256` sidecar contain a plain SHA-256 digest. The root bootstrap ZIP is byte-for-byte identical to the canonical repository package.

## Local validation

Run from this directory:

```bash
python3 validate_repository.py
python3 -m unittest discover -s script.milehighnights.setup/tests -v
python3 -m unittest discover -s service.milehighnights/tests -v
python3 -m unittest discover -s tests -v
```

This verifies the index and package hashes, ZIP integrity, add-on IDs and versions, repository URLs and Kodi version range, matching metadata, preserved source/license files, and Kodi-compatible local download links. The wizard tests exercise missing and disabled add-ons, incomplete installs, catalogue timeouts, unsupported Kodi versions, update handling and skin confirmation/reversion using mocked Kodi calls. These checks do not install or authorize add-ons.

`build_setup_release.py` creates deterministic setup ZIPs, verifies the pinned original Crew repository download and updates the feed. The **Publish Mile High Nights packages** GitHub Actions workflow tests, builds and validates a release before committing generated packages. Source changes need a new wizard version once that version has been published. `--rebuild-development` is for local pre-publication work only.

`build_progress_release.py` applies the text overrides in `skin-source/` to the immutable, checksum-pinned baseline package named in `progress-release.json`. It builds the complete skin and companion deterministically, updates the repository feed and preserves earlier releases. The complete XML, source, assets and license notices remain in each skin ZIP. For an unpublished draft, use `--stage-dir /path/to/empty-directory`; this does not change repository metadata. Published versions cannot be overwritten with different bytes.

The progress repair passed **68 checks**: 30 companion tests, 31 wizard tests and seven packaged-skin contracts. The release workflow succeeded, and the live raw feed, both new ZIPs and their checksum sidecars match the locally validated bytes. These are build and download checks; the 0.4.1 repair still needs an on-Shield confirmation. See [PROGRESS_VALIDATION.json](PROGRESS_VALIDATION.json).

The current skin ZIP SHA-256 is:

```text
d739d22ebadb5b9ce58c2b4ee34eb8baeb3314d5794725a61a4d89215f62401b
```

## Source and licenses

The skin ZIP contains its XML source and development scripts. Estuary is credited to **phil65 and Ichabod Fletchman**. Original GPL v2 code notices, CC BY-SA 4.0 artwork notices, font licenses and modification notices are preserved inside the ZIP. The companion and setup wizard include their Python source, tests and GPL v3 license. The companion calls the installed Crew module for rating lookups. The original Crew repository bootstrap is redistributed byte-for-byte with its upstream attribution; Crew and ResolveURL packages are installed by Kodi from the upstream feeds. See [UPSTREAM_SETUP.md](UPSTREAM_SETUP.md) for provenance. No account credentials are bundled or uploaded by the wizard. Repository metadata and the validator use GPL v2; see `repository.milehighnights/LICENSE.txt` and `COPYING-GPL-2.0.txt` in that directory.

The repository format follows [Kodi 21.3's repository extension](https://github.com/xbmc/xbmc/blob/21.3-Omega/addons/repository.xbmc.org/addon.xml). The validator checks the local distribution files. Shield rendering, playback and account sync require a separate on-device check.
