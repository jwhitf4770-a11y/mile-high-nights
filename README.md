# Mile High Nights

**Mile High Nights 0.5.13** is a custom Kodi 21.x skin for NVIDIA Shield, using
Broncos navy, orange and white. **Seren supplies Movies and TV; Sport HD supplies
the sports entry.** This release includes the requested stadium portrait,
selected posters/descriptions, Trakt ratings, watched checkmarks, movie and TV
search, a configurable Custom shortcut and Exit Kodi.

| Package | Version |
| --- | --- |
| Mile High Nights skin | 0.5.13 |
| Mile High Nights Companion | 1.4.5 |
| Mile High Nights Setup Wizard | 1.4.2 |

The source, packages and installation source are public. The repository bootstrap
stays at 1.0.0; its version does not represent the current skin version.

## Install or update

**New to this? Send people to the step-by-step page:** <https://jwhitf4770-a11y.github.io/mile-high-nights/start/>

**Existing installation:** use Kodi's **Add-ons → sidebar → Check for updates**,
then update the three Mile High Nights packages above. Run **Program add-ons →
Mile High Nights Setup Wizard → Start / Repair setup**.

**First installation:** add this address in Kodi's File manager:

`https://jwhitf4770-a11y.github.io/mile-high-nights/`

Install [repository.milehighnights-1.0.0.zip](https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/repository.milehighnights-1.0.0.zip)
through **Install from zip file**, then open **Install from repository → Mile High
Nights Repository → Program add-ons → Mile High Nights Setup Wizard**.

The wizard installs missing Seren/Sport HD repositories and add-ons, their needed
context/dependency packages, official Trakt, the companion and the skin through
Kodi. It verifies installed versions and enabled state, preserves existing
accounts/update preferences, and hands off to native add-on prompts.

Use the wizard to connect **Seren to Trakt** and **Real-Debrid in Seren**. Connect
the **official Trakt add-on** separately, then choose **Configure official Trakt
scrobbling** to keep one remote scrobbler. The wizard's **Install Seren providers** step
installs the maintained a4kScrapers provider package into Seren from its GitHub page
(Seren does the download and asks you to confirm); the skin does not bundle one or verify
playback sources. Existing Crew/ResolveURL installations are not removed and
their account tokens are not copied into Seren.

If the wizard needs a direct update, install
[script.milehighnights.setup-1.2.1.zip](https://raw.githubusercontent.com/jwhitf4770-a11y/mile-high-nights/main/script.milehighnights.setup-1.2.1.zip)
with **Install from zip file**, after installing the repository.

See [Mile_High_Nights_Setup.md](Mile_High_Nights_Setup.md) for the complete sequence.

## Skin selection still switching back

The reported on-device failure is **not yet proven fixed**. A missing Keep this
skin prompt can mean Kodi did not load the skin; it does not prove the user missed
a countdown. The packaged XML and required resolution files pass static checks.

Run **Mile High Nights Setup Wizard → Check skin files** and photograph the report
if the skin switches back. It reports the configured skin, installed manifest,
required Home/Font/Includes files and dependency versions. It reads no account
settings or Kodi logs and uploads nothing. Configured skin is not independent
proof of successful rendering.

## Your screens

- **Movies:** Trakt trending new releases (this year and last) first, then Recommended for you from your Trakt account; highlight a title for its poster, synopsis and Trakt score. Search, unfinished movies and watchlist have direct buttons.
- **TV Shows:** My Shows, My Progress / Next Up, then Trakt trending. Highlighting an episode shows its episode description.
- **Home:** Next episodes and unfinished movies/episodes, plus explicit refresh and account buttons.
- **Sports:** Open Sport HD and choose its native Live Events menu. NFL, UFC and MLB remain the requested focus; actual coverage comes from Sport HD. Unsupported league routes are not invented.
- **Watched checkmarks:** An orange badge appears for positive provider play count. Partly watched titles remain unfinished. Seren's percentage property supplies progress bars when native percentage metadata is absent.
- **Custom:** Choose an installed video add-on from Home or **Settings → Choose custom add-on**. Clear it through **Clear custom shortcut**. Kodi's regular add-on manager remains available.
- **Exit Kodi:** A normal app quit from Home. It does not power off the Shield.
- **Background:** The requested Broncos stadium portrait is bundled in the skin, with shading for readable menus.

The companion reads explicitly named Trakt metadata, including Seren's dedicated
Trakt properties. No IMDb/TMDB/default rating is relabeled. There is no independent
ratings HTTP lookup, missing-ID requirement or failed-lookup cache. Missing scores
stay unavailable. A genuine episode score is labeled **Trakt episode**.

**Sync progress from Trakt** requests Seren's native sync chooser. After it
finishes, choose **Refresh progress** to reload the home rows. The helper does not
claim a completed sync or a connected account just because an action was launched.

## Current repository packages

| Add-on ID | Version | Canonical package |
| --- | --- | --- |
| `repository.milehighnights` | `1.0.0` | `repository.milehighnights/repository.milehighnights-1.0.0.zip` |
| `skin.whitfieldcinema` | `0.5.13` | `skin.whitfieldcinema/skin.whitfieldcinema-0.5.13.zip` |
| `service.milehighnights` | `1.4.5` | `service.milehighnights/service.milehighnights-1.4.5.zip` |
| `script.milehighnights.setup` | `1.2.1` | `script.milehighnights.setup/script.milehighnights.setup-1.2.1.zip` |
| `repository.seren.maintained` | `1.0.0` | `repository.seren.maintained/repository.seren.maintained-1.0.0.zip` |
| `repository.bugatsinho` | `2.8` | `repository.bugatsinho/repository.bugatsinho-2.8.zip` |

Seren's checked version is **3.0.81** from the maintained klass-723 fork. The
current Sport HD catalog ID is **plugin.video.sporthdme 0.1.92**. These add-ons
are installed from their upstream repositories, not repackaged in this project.
Repository bootstrap bytes and provenance are recorded in [UPSTREAM_SETUP.md](UPSTREAM_SETUP.md).

## Verification and source

The local release passed **130 automated checks**: 61 wizard tests, 34 companion
tests and 35 packaged-skin contracts. The repository validator checks six current
add-ons, ZIP integrity, matching manifests/versions, checksums, original package
preservation and Kodi-compatible local directory links. Publication/download
results are recorded in [SEREN_VALIDATION.json](SEREN_VALIDATION.json).

These are source, package and mocked-Kodi checks. No connected NVIDIA Shield or
running Kodi instance was available to verify native activation, account access,
playback or resume behavior. See [INTEGRATION.md](INTEGRATION.md) for contracts and
remaining device checks.

Run locally:

```bash
python3 -B -m unittest discover -s script.milehighnights.setup/tests -v
python3 -B -m unittest discover -s service.milehighnights/tests -v
python3 -B build_setup_release.py
python3 -B build_progress_release.py
python3 -B -m unittest discover -s tests -v
python3 -B validate_repository.py
```

The skin builder applies reviewed text and a checksum-pinned PNG to the retained,
immutable 0.4.0 Estuary base. It does not regenerate older releases. Each published
version has immutable bytes; the complete skin XML, assets, modification notices
and licenses are included in its archive.

The current skin ZIP SHA-256 is:

```text
f9dcbf9b4ccf555f2cdf00bc133a554f6f8683434d615880fd12d962c25fbaff
```

Estuary remains credited to **phil65 and Ichabod Fletchman**. Original GPL v2,
CC BY-SA 4.0 and font notices are retained. The companion and wizard include their
GPL v3 source and tests. [Seren source](https://github.com/klass-723/plugin.video.seren/tree/d546acd9ebb323981b5c3170a289db1cc589889c)
and [Sport HD repository](https://github.com/bugatsinho/bugatsinho.github.io/tree/b10548439ace7929573e33a9ff3b3217d15acd0a)
provide the integration references. Historical Crew packages and validation
reports remain archived as historical releases, not current setup instructions.
