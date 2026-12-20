# Mile High Nights — The Crew edition

Custom Kodi skin for Justin's NVIDIA Shield. Skin 0.4.1 with Setup Wizard 1.0.0; setup guide updated December 20, 2026.

## Your layout

- **Home:** Next episode first, followed by Continue watching for unfinished episodes and movies. Highlight a title in either row to see its poster, title, and synopsis.
- **Movies:** Highlight a movie in Trending on Trakt to see its poster, title, year, and description above the row. The header contains Home, All trending, Movie watchlist, Continue watching, and Settings. Continue watching opens The Crew's unfinished-movie list.
- **TV Shows:** My Shows first (shows you are already watching), then My Progress / Next Episode, with Trending on Trakt farther down. The details panel follows your highlighted show or episode. Episodes show the show name, season and episode numbers, episode title, and episode description when supplied by The Crew. TV watchlist is a direct shortcut.
- **Sports:** NFL, UFC, MLB, and All sports, using the existing The Crew menus.
- **Trakt:** Its own panel, reachable from Home and MILE HIGH NIGHTS SETTINGS, with official Trakt add-on authorization, an explicit scrobbling setup button, official Trakt settings, and The Crew's separate Trakt connection and progress settings. Trakt community ratings appear alongside selected-title details when a verified rating is available.
- **Real-Debrid:** Its own account panel, reachable from Home and MILE HIGH NIGHTS SETTINGS, with Connect / reconnect, advanced ResolveURL settings, and debrid account information.
- **Settings:** Change the home-screen name, open The Crew settings or Kodi settings, select another skin, or refresh the home screen.

The Crew now supplies Movies, TV, and watching progress as well as Sports. The build does not use Umbrella. Supporting playback, subtitle, keyboard, and Kodi settings screens retain Estuary's layout with a darker palette.

## Colors and settings labels

The palette uses orange **#FB4F14**, navy **#002244**, dark navy **#061425**, white **#FFFFFF**, and muted text **#B8C9DA**. Selected navigation buttons are orange with navy text. Progress bars and card outlines use orange.

The settings screen is titled **MILE HIGH NIGHTS SETTINGS**. Account panels use **Back to settings** for their return button.

## Install or update

The project is hosted at [Mile High Nights on GitHub](https://github.com/jwhitf4770-a11y/mile-high-nights). Use **Mile High Nights Setup Wizard** for a fresh Shield or to repair a missing provider. The skin by itself requires Trakt and the companion, but does not install The Crew. The wizard adds that installation step and verifies the required packages before reporting success.

### Repository installation

1. In Kodi, open **Settings → File manager → Add source**. Enter `https://jwhitf4770-a11y.github.io/mile-high-nights/` and name the source **Mile High Nights**.
2. Enable **Settings → System → Add-ons → Unknown sources** if needed for ZIP installation.
3. Open **Settings → Add-ons → Install from zip file → Mile High Nights** and select `repository.milehighnights-1.0.0.zip`.
4. Open **Install from repository → Mile High Nights Repository → Program add-ons → Mile High Nights Setup Wizard → Install**. Choose **Run**, then **Start / Repair setup**.
5. Accept Kodi's native installation confirmations. The wizard installs and enables The Crew repository, waits for its catalogue, installs The Crew, verifies its module and ResolveURL, and installs Trakt, the companion and the skin if missing. Kodi resolves each add-on's dependencies from its own repository.
6. Use the wizard's Trakt authorization buttons for the official add-on and The Crew. Connect both to the same account. Each button closes the wizard to keep the account prompt visible; reopen the wizard afterward. The official Trakt service may also prompt when first installed.
7. Choose the wizard's scrobbling setup action. This explicit action enables official Trakt movie and episode tracking, permits the playback sources used here, selects Trakt in The Crew, and turns off The Crew's separate scrobbler.
8. Use the wizard's Real-Debrid connection button if needed. Complete its normal device-code flow on your own device, then reopen the wizard.
9. Choose **Activate Mile High Nights**. When Kodi asks whether to keep the skin, choose **Yes** before its countdown ends. The wizard checks the selection after the confirmation period; restarting Kodi alone does not select the skin.
10. Return Home and allow The Crew's lists and artwork to load. Use **Refresh progress** on Home to request the episode and movie rows again.

If the repository is already installed, start at step 4. If **Program add-ons** does not appear, open the add-on browser's sidebar and select **Check for updates**, wait for the refresh, then reopen the repository. The repository information page's **Run** button does not run this wizard.

### If All my shows works but Home stays on Loading

1. Update **Mile High Nights to 0.4.1** and **Mile High Nights Companion to 1.1.0** using Kodi's add-on update screen. Use **Check for updates** in the add-on browser sidebar if these versions have not appeared.
2. Return Home and select the new **Refresh progress** button at the bottom right. This changes the signals used by the episode and movie rows, without reloading the entire skin.
3. If the rows still have no usable results, open **Trakt settings → Sync progress from Trakt**. Read its result, then return Home. This uses The Crew's existing Trakt connection; it is separate from the official Trakt scrobbler.

The normal **All my shows** list confirms series are available in The Crew. Next episodes need additional episode filtering and metadata, and Continue watching needs actual paused playback. An empty Continue watching row can be valid when no titles are paused. A watched-show count is not a next-episode count.

**Reload skin** remains available for reloading the interface. It has a different purpose from **Refresh progress**. Keep your existing account connections while checking these controls.

### Repair and status

The wizard skips enabled packages that meet its required minimum, enables required disabled packages, and verifies the installed version after each native installation. It reports a cancelled or incomplete install without calling it successful. It also stops if a required repository catalogue cannot be loaded. The status screen shows installed versions, enabled state and the current skin; account connections remain unverified until checked in their own add-ons.

An already-installed package below the required version needs Kodi's update process. The wizard opens **Available updates** for this case and preserves global and per-add-on update settings. Kodi's **InstallAddon** action cannot update an installed add-on, so the wizard does not retry it as an update. After completing a native update, reopen the wizard and choose **Start / Repair setup**.

Repeat the repository installation on each Shield. Later skin updates follow Kodi's **Settings → System → Add-ons → Updates** setting; choose **Install updates automatically** or use Kodi's **Check for updates** command to check manually.

If the online source is unavailable, download `repository.milehighnights-1.0.0.zip` from the GitHub project and copy it to local storage or an existing network share, then select that ZIP in Kodi. Keep the ZIP intact. For a computer-to-Shield transfer, NVIDIA documents **Shield Settings → Device Preferences → Storage → Transfer files over local network**. Use the connection details shown there to copy the ZIP into an accessible folder. If Kodi cannot see local files on Android TV 11 or later, set **Shield Settings → Apps → Kodi → Permissions → Files and Media → Allow all the time**.

### Manual ZIP installation

For a direct skin update, copy `skin.whitfieldcinema-0.4.1.zip` to an accessible location and select it using Kodi's **Install from zip file** command. Install the Mile High Nights repository first so Kodi can resolve the companion dependency. If installing without that repository, install **Trakt 3.9.0 or later** from the official Kodi repository, then `service.milehighnights-1.1.0.zip`, and finally the skin ZIP. The skin ZIP alone does not contain either dependency. Repository installation is the recommended route on multiple Shields.

The skin keeps the `skin.whitfieldcinema` add-on ID used by earlier versions, so version 0.4.1 installs as an update. The displayed skin name is **Mile High Nights**. This version adds poster and description details for highlighted movies, shows, and episodes; Trakt community ratings; and the official Trakt scrobbling setup. It retains The Crew for browsing/playback and ResolveURL for Real-Debrid.

If you need the default interface, use **Settings → Interface · choose a skin**, then select **Estuary**.

## Where the accounts live

**The official Trakt add-on handles scrobbling after you connect it and choose the setup button.** Scrobbling reports playback and watched progress to Trakt. **The Crew keeps a separate connection to the same Trakt account** for personal lists and progress widgets. Connecting one add-on does not automatically authorize the other.

The **Use Trakt add-on for scrobbling** button enables movie and episode scrobbling in the official add-on, disables its HTTP/plugin/script exclusions, selects Trakt as The Crew's tracking service, and disables The Crew's own scrobbling. It changes those settings only when selected. Use **Trakt add-on settings** to review or change the official add-on's behavior; use **The Crew Trakt and progress settings** for the provider's personal-list configuration.

**Real-Debrid belongs to ResolveURL in this setup.** The Real-Debrid panel offers a direct Real-Debrid authorization action. Its advanced settings button opens the full ResolveURL settings dialog. Locate Real-Debrid under Universal Resolvers there; the exact tab number can change as ResolveURL's resolver list changes.

Account authorization remains on each Shield in the relevant add-on. The package contains no account credentials and does not migrate tokens between add-ons or devices. The skin's connection actions are on explicit buttons; the official Trakt service can independently show a first-run authorization prompt. Existing Crew and ResolveURL connections can be retained.

## Watching and discovery behavior

Highlighting a title shows its details before playback. Home follows the selection in Next episode or Continue watching. Movies shows the highlighted trending movie's poster, title, year, and synopsis above its single Trending on Trakt row. TV keeps its details panel beside the three rows: My Shows and Trending use show descriptions, while My Progress uses the selected episode's description. A missing episode plot shows an episode-specific unavailable message. Loading and empty-list messages cover unavailable feeds. Posters and descriptions depend on metadata supplied by The Crew.

The companion retrieves **Trakt community ratings** through The Crew's existing Trakt functions when the highlighted item has the required validated identifier. These are community scores, not your personal rating. With current Crew episode items, the lookup uses the show's identifier and explicitly labels the result **Trakt show**, rather than presenting it as an episode score. A genuine named Trakt episode rating can be shown if the provider supplies one. Successful lookups are cached for six hours; unavailable identifiers, ratings, or network responses have loading/unavailable messages. A generic IMDb/TMDb/provider rating is never relabeled as Trakt. The companion does not bundle account credentials.

- **My Shows** displays The Crew's shows-in-progress list.
- **My Progress / Next Episode** follows the next episode based on the selected tracking service.
- **Continue watching on Home** uses The Crew's unfinished episodes and movies. The Movies header's **Continue watching** shortcut opens the unfinished-movie list; Movies no longer has a second Continue watching row. The movie list relies on The Crew's local Trakt progress database and its sync state.
- Progress bars use the native Kodi resume metadata supplied by The Crew. The skin preserves the add-on's selected-item action and leaves playback/resume handling with it.
- A watchlist is separate from viewing history and paused-title progress.
- Movie and TV trending feeds are verified to use Trakt endpoints. The Crew caches and orders the returned items, so the skin does not promise an identical live Trakt ranking. In the inspected source, movie trending is cached for six hours and TV trending for four; movie results are reordered by release year.
- The combined Home Continue watching row joins the episode and movie feeds; it does not promise one global chronological order.

The Crew exposes widget refresh properties used by the skin. Updates still depend on the provider's sync and caching. If a row is stale, check the corresponding list inside The Crew and choose **Refresh progress**. The separate Trakt sync action can request fresh progress data through Crew. Reloading the skin cannot repair a failed login or failed provider sync.

NFL, UFC, and MLB open their existing The Crew directories. The add-on supplies actual event listings, source availability, and playback. This build does not include a schedule, content, subscriptions, or source lists.

## Compatibility target

The base is Team Kodi's Estuary at tag **21.3-Omega**, commit `a3a448d26b8d560a65655dab2cd122994dc4e146`. It targets **Kodi 21.x**, a 16:9 TV, and remote navigation. Kodi's official Android download page listed **21.3 Omega** when checked.

The user's photo confirms that the custom Home screen renders on the Shield, and the user reports that All my shows displays series. Its exact Kodi version was described as “Latest.” Check **Settings → System information** before installation. A different major version, including a Kodi 22 prerelease, needs a separate compatibility check.

Integration source checks used **The Crew 3.2.2**, **script.module.thecrew 3.2.29**, **ResolveURL 5.1.215**, and the official **Trakt 3.9.0** add-on. The user's installed add-on versions were not inspected. The wizard uses these as required minimum versions and installs missing packages. A displayed minimum-version check is not a claim that no newer release exists.

## First Shield check

1. On Home, move between titles in Next episode and Continue watching. Confirm the selected poster, title, and synopsis change with the selection.
2. Open Movies and highlight several trending movies. Confirm the poster, title, year, and description above the row match each highlighted movie, including any missing-description message.
3. From the Movies header, open Continue watching and confirm it opens The Crew's unfinished-movie list.
4. Open TV Shows: confirm My Shows, My Progress, and then Trending on Trakt appear in that order. Highlight an episode and confirm its season/episode, title, and episode description appear; check the missing-description fallback if metadata is absent.
5. Highlight movies and shows and confirm a Trakt community rating or its unavailable state appears. A rating lookup may need a network request before it is cached. Crew episodes should identify the fallback score as **Trakt show**.
6. Open Trakt and Real-Debrid from Home and confirm their account panels are accessible. Complete the official Trakt connection, explicit scrobbling setup, and Crew connection steps above.
7. Play one movie and one episode using the existing Real-Debrid setup. Check the same Trakt account afterward to confirm the official add-on records the expected playback/watched state.
8. Stop a title partway through, reopen it, and verify the resume position. Finish an episode and verify the next-episode row updates after provider sync/refresh.
9. Open NFL, UFC, and MLB and confirm the expected The Crew directories.

## Validation and source

Offline checks cover XML parsing, authored screen bounds, referenced assets, navigation targets, empty-feed navigation, account action routes, and package integrity. The wizard adds mocked regression checks for missing/disabled packages, incomplete installs, repository timeouts, updates, unsupported Kodi versions and skin confirmation/reversion. These checks do not establish end-to-end account synchronization, source availability, or playback. The user has confirmed skin rendering and a working All my shows list; the 0.4.1 progress repair still needs confirmation on the Shield. No running Kodi instance or NVIDIA Shield is connected to this workspace.

The ZIP contains the complete skin XML and assets, integration notes, validation results, development scripts, and upstream license notices. Estuary is credited to phil65 and Ichabod Fletchman. Its code and artwork retain their original GPL v2 and CC BY-SA 4.0 licenses, and font licenses remain included. Custom code is GPL-2.0-only.

Primary references:

- Mile High Nights project: https://github.com/jwhitf4770-a11y/mile-high-nights
- Kodi add-on installation and updates: https://kodi.wiki/view/Add-on_manager
- Official Kodi Omega Trakt add-on: https://kodi.tv/addons/omega/script.trakt/
- Official Trakt add-on source: https://github.com/razzeee/script.trakt
- Trakt settings and scrobbling controls: https://github.com/razzeee/script.trakt/blob/main/resources/settings.xml
- Kodi Android file permissions: https://kodi.wiki/view/HOW-TO:Install_Kodi_for_Android
- NVIDIA Shield file transfer: https://www.nvidia.com/en-us/shield/support/shield-tv/
- Kodi Android download: https://kodi.tv/download/android/
- Estuary source: https://github.com/xbmc/xbmc/tree/21.3-Omega/addons/skin.estuary
- Kodi skinning manual: https://kodi.wiki/view/Skinning_Manual
- Kodi dynamic content: https://kodi.wiki/view/Dynamic_List_Content
- The Crew plugin: https://github.com/thecrewwh/zips/blob/master/matrix/_zip/plugin.video.thecrew/plugin.video.thecrew-3.2.2.zip
- The Crew module: https://github.com/thecrewwh/zips/blob/master/matrix/_zip/script.module.thecrew/script.module.thecrew-3.2.29.zip
- ResolveURL: https://github.com/Gujal00/ResolveURL
