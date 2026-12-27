# Mile High Nights — Seren edition setup

Release: skin **0.5.2**, companion **1.3.0**, setup wizard **1.2.0**.
Target: **Kodi 21.x / NVIDIA Shield / 16:9 TV**.

## Update an existing Shield

1. Open Kodi's **Add-ons** screen, open its left sidebar, and choose **Check for updates**.
2. Install the available **Mile High Nights Setup Wizard 1.2.0**, **Mile High Nights Companion 1.3.0**, and **Mile High Nights 0.5.2** updates. The repository bootstrap remains 1.0.0.
3. Open **Program add-ons → Mile High Nights Setup Wizard → Run → Start / Repair setup**. Finish Kodi's installation confirmations. Reopen the wizard if an add-on opens its own first-run dialog.
4. Connect **Seren to Trakt**, then connect **Real-Debrid** through the wizard. These are Seren's own account connections; Crew's accounts are not copied across.
5. Use **Seren Provider tools** to inspect or configure your provider packages in Seren. Provider packages are a separate Seren step; this skin does not bundle a provider pack or verify source availability.
6. Connect the **official Trakt add-on** and select **Configure official Trakt scrobbling**. This keeps one remote scrobbler for Seren playback.
7. Choose **Activate Mile High Nights skin**. If Kodi displays **Keep this skin?**, choose **Yes**. The wizard exits after the handoff.

The wizard installs the maintained Seren repository, Seren and its context-menu
dependency, Bugatsinho's repository and Sport HD, the official Trakt add-on, the
companion and the skin. It checks installed versions and enabled state. Existing
packages at the required minimum are retained; outdated packages use Kodi's
normal update screen. Installed Crew/ResolveURL data is left untouched.

## If the skin switches back

Open **Mile High Nights Setup Wizard → Check skin files** and photograph the
report. It shows the configured skin, installed manifest/version, declared
resolution folder, required Home/Font/Includes files and dependency versions.

The reported problem has not been reproduced on a connected Shield. A failed
switch does not prove that the user missed a confirmation: Kodi can fail to load
a skin before displaying that prompt. This release adds a useful diagnostic;
it does not claim the underlying on-device failure is fixed.

The wizard can also open **Kodi Settings → Interface → Skin** for a native
selection. Use the new **Exit Kodi** button for a normal application exit. It
closes Kodi; it does not turn off the NVIDIA Shield.

## First installation

Add this Kodi File manager source:

`https://jwhitf4770-a11y.github.io/mile-high-nights/`

Install `repository.milehighnights-1.0.0.zip` using **Install from zip file**,
then choose **Install from repository → Mile High Nights Repository → Program
add-ons → Mile High Nights Setup Wizard**. Run **Start / Repair setup** and follow
the account/setup steps above. The repository entry's Run button is not the
wizard. If Program add-ons is missing, refresh Kodi's repository catalog first.

## Screens and controls

- **Movies:** Trakt trending new releases, Trakt recommendations, selected poster/plot/rating, Search, watchlist and unfinished movies.
- **TV Shows:** My Shows, My Progress / Next Up, then Trakt trending. Episode selections use episode descriptions.
- **Home:** Next episodes and unfinished episodes/movies. Refresh progress reloads these rows.
- **Adult:** Opens Cumination (installed by the wizard from the Dobbelina repository). Adults only; site listings and playback come from the add-on.
- **Sports:** Sport HD's native categories. Available leagues and events come from Sport HD; the skin does not guarantee a particular NFL, UFC or MLB broadcast.
- **Watched:** An orange checkmark is shown only when the provider supplies a positive play count. Resume progress alone does not mark an item watched.
- **Background:** The supplied Broncos stadium portrait is bundled on Home and the main custom screens, with a dark overlay for readable controls.
- **Custom:** Choose an installed video add-on from the Home Custom button or **Settings → Choose custom add-on**. **Clear custom shortcut** resets it. Kodi's standard add-on installation remains available.
- **Exit Kodi:** Normal application quit, reachable from the top of Home.

Ratings read explicitly named Trakt metadata supplied by Seren. Missing ratings
remain unavailable; another provider's rating is never relabeled. The companion
also follows selections in native movie/TV browse and search views. Once a
Trakt sync finishes in Seren, return Home and choose **Refresh progress**.

## Distribution and validation

The public GitHub project is
https://github.com/jwhitf4770-a11y/mile-high-nights . Each Shield needs its own
installation and account authorization. Trakt shares account progress, while the
skin does not copy credentials or all device settings between Shields.

The repository preserves earlier versioned ZIPs. Current source, assets, license
notices and tests are included in the new packages. Automated checks cover
package integrity, metadata, routes, remote navigation and mocked Kodi behavior.
They do not replace an on-Shield check of activation, accounts, streams or resume.
