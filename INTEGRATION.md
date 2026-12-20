# Integration notes — Mile High Nights 0.4.1

## Scope

Kodi GUI engine 5.17.0 minimum; 16:9 layout for Kodi 21.x. The skin opens existing The Crew and ResolveURL installations. Required dependencies are official `script.trakt` version 3.9.0 or later and `service.milehighnights` version 1.1.0 or later. The companion provides selected-title Trakt ratings and an explicit scrobbling setup action. No account credentials are bundled or migrated. Skin authorization actions are button-only; the official Trakt service can independently show its first-run authorization prompt.

## Brand and upgrade identity

Display name: **Mile High Nights**. Version: **0.4.1**. Package: `skin.whitfieldcinema-0.4.1.zip`. Setup guide: `Mile_High_Nights_Setup.md`.

The add-on ID remains `skin.whitfieldcinema` for upgrade compatibility. Version 0.4.0 added selected-title details on Home, Movies, and TV; selected episode descriptions; named Trakt community ratings; and official Trakt scrobbling setup. Movies' unfinished-title access moves to a header shortcut. The Crew provider routes and TV row order are retained. Version 0.4.1 adds Home refresh and explicit Trakt progress-sync actions plus placeholder handling. The target remains Kodi 21.x. Skin rendering and a populated native All my shows list have been confirmed by the user; the repair awaits an on-device check.

| Palette role | RGB hex |
| --- | --- |
| Orange | `FB4F14` |
| Navy | `002244` |
| Dark navy | `061425` |
| White | `FFFFFF` |
| Muted text | `B8C9DA` |

Active navigation uses an orange background with navy text. Progress bars and card outlines use orange. The settings title is `MILE HIGH NIGHTS SETTINGS`; the account-panel return label is `Back to settings`.

The editable home title uses `Skin.String(mhn.title)`, so the selected Mile High Nights name becomes the default even when an earlier build stored a custom `wc.title`. The add-on ID is retained. The default wordmark renders MILE HIGH in white and NIGHTS in orange.

The custom solid-orange focus buttons and playback icons use dark navy foregrounds. Inherited Estuary dialog/list textures have gray centers, which shade the orange; those keep white text. Focused full-strip list labels use white for selected text to avoid orange lettering on orange fill.

## Layout and source routes

Prefix the following queries with `plugin://plugin.video.thecrew/`.

| Feature | Query |
| --- | --- |
| Trending movies from Trakt | `?action=movies&url=trending` |
| Trending TV from Trakt | `?action=tvshows&url=trending` |
| My Shows | `?action=progress_shows` |
| My Progress / Next Episode | `?action=progress_next_episodes` |
| Unfinished episodes | `?action=progress_in_progress_episodes` |
| Unfinished movies | `?action=movieProgress` |
| Movie watchlist | `?action=movies&url=traktwatchlist` |
| TV watchlist | `?action=tvshows&url=traktwatchlist` |
| All sports | `?action=bluehat` |
| NFL | `?action=nfl` |
| UFC | `?action=ufc` |
| MLB | `?action=mlb` |

Movies window 1159 uses a selected-movie details area above its single Trakt trending row. The poster is 220 × 330 at y=220; the selected title, year, and synopsis come from `Container(6100).ListItem`. The header actions are Home, All trending, Movie watchlist, Continue watching, and Settings. Continue watching opens `plugin://plugin.video.thecrew/?action=movieProgress`. The previous Movies resume row, container 6200, has been removed.

Home retains the Next episode row (5100) and the combined unfinished episodes/movies row (5200). Its details area follows the selected item in these rows and displays a poster, title, and synopsis. Loading, empty-feed, and missing-plot fallbacks cover unavailable provider metadata.

TV window 1160 remains ordered My Shows (7100), My Progress / Next Episode (7200), Trending on Trakt (7300). A details panel beside the rows follows the focused container. Shows display their poster, title, year, and show plot; episodes use the show poster/name plus season, episode number, episode title, and the episode item's `ListItem.Plot`. An absent episode plot produces an episode-specific fallback, without substituting the show synopsis. Long descriptions scroll. Sports still exposes NFL, UFC, and MLB.

The actual Crew source maps `url=trending` to `/movies/trending` or `/shows/trending` on Trakt. Do not substitute `trakttrending`: that alias is not defined in the inspected source. Current movie trending is cached for six hours and sorted by year; TV trending is cached for four hours. Source labeling is accurate but exact live Trakt ranking is not guaranteed.

## Widgets and resume

Dynamic URLs explicitly include `widget=true`, which Crew recognizes on Android, and a reload parameter tied to `Window(Home).Property(widgetreload-episodes)` or `widgetreload-movies`. The provider owns the data, metadata, and selected-item action.

The progress display uses `ListItem.PercentPlayed` from native resume metadata. Crew writes that metadata for movies and episodes. Do not use the previous provider's custom WatchedProgress property.

Crew's movie progress list uses its local Trakt progress database; unfinished episodes use Trakt playback entries. The selected tracking service must be Trakt. The Home **Refresh progress** action changes all four provider refresh properties directly. The separate **Sync progress from Trakt** action requests fresh data using the installed Crew module. Neither action changes account settings or calls a fake library scan. **Reload skin** remains an interface reload only. Multiple content elements join Home's episode and movie rows without implying a cross-source chronological sort.

## Trakt community ratings

The required `service.milehighnights` companion retrieves named Trakt community ratings through The Crew's existing functions for the selected item. It performs conditional network lookups for validated IMDb identifiers and caches successful results for six hours, with a five-minute negative cache and a short focus debounce. Metadata without a usable identifier or response has an unavailable state. No generic provider rating is labeled as Trakt, and no account credentials are included in the package.

For current Crew episode items, the fallback lookup uses the show's IMDb identifier and labels the result `Trakt show`; it does not describe that score as the episode's rating. A provider-supplied `ListItem.Rating(trakt)` on an episode is separately labeled `Trakt episode`. While fetching, the helper shows a loading message; failures use `Trakt rating unavailable` or `Trakt show rating unavailable`. Movie, show, and episode description availability still depends on The Crew's item metadata.

## Exposed account controls

| Control | Action |
| --- | --- |
| Open Trakt panel | `ActivateWindow(1157)` |
| Refresh progress / Refresh home rows | `RunScript(service.milehighnights,action=refresh_progress)` |
| Sync progress from Trakt | `RunScript(service.milehighnights,action=sync_progress)` |
| Connect / reconnect Trakt add-on | `RunScript(script.trakt,action=auth_info)` |
| Use Trakt add-on for scrobbling | `RunScript(service.milehighnights,action=configure_scrobbling)` |
| Trakt add-on settings | `Addon.OpenSettings(script.trakt)` |
| Connect / reconnect The Crew to Trakt | `RunPlugin(plugin://plugin.video.thecrew/?action=authTrakt)` |
| The Crew Trakt and progress settings | `RunPlugin(plugin://plugin.video.thecrew/?action=openSettings&query=5.0)` |
| Back to settings | `ActivateWindow(1156)` |
| Open Real-Debrid panel | `ActivateWindow(1158)` |
| Connect / reconnect Real-Debrid | `RunPlugin(plugin://script.module.resolveurl/?mode=auth_rd)` |
| Advanced ResolveURL settings | `RunPlugin(plugin://plugin.video.thecrew/?action=urlResolver)` |
| Debrid account information | `RunPlugin(plugin://plugin.video.thecrew/?action=debridAccountManager)` |

The Trakt category index is verified in Crew's settings definition and its authorization return path. ResolveURL generates categories from its resolver list, so no fixed Real-Debrid tab index is assumed. Crew's `urlResolver` invokes ResolveURL's settings generation and display function. Its native Real-Debrid authorization entry uses the exact `mode=auth_rd` URL shown above.

Account panels and settings are reachable from Home and MILE HIGH NIGHTS SETTINGS. The Trakt panel retains official authorization, scrobbling setup, official settings, Crew authorization and Crew settings, and adds row refresh and explicit progress sync above Back to settings. Skin authorization actions are only on buttons, not window load or focus. Official `script.trakt` can request authorization when its service starts without a saved authorization. Account credentials remain in the relevant add-ons.

The explicit companion setup action applies the following settings; it does not execute on installation, service startup, or focus:

| Add-on | Setting | Value |
| --- | --- | --- |
| `script.trakt` | `scrobble_movie` | `true` |
| `script.trakt` | `scrobble_episode` | `true` |
| `script.trakt` | `ExcludeHTTP` | `false` |
| `script.trakt` | `ExcludePlugin` | `false` |
| `script.trakt` | `ExcludeScript` | `false` |
| `plugin.video.thecrew` | `tracker.service` | `0` (Trakt) |
| `plugin.video.thecrew` | `trakt.scrobble` | `false` |

This configures the official Trakt add-on as the scrobbler while retaining Crew authorization for lists/progress. Crew module 3.2.29 also has its own `trakt_official_status` guard that can skip Crew scrobble calls when the official add-on is authorized and configured for the media type; the explicit setup does not rely on that guard alone. End-to-end behavior still needs a Shield test.

The official authorization action is verified in `resources/settings.xml` and handled by its service through `auth_info`. Do not substitute a bare `RunScript(script.trakt)` as a settings shortcut: its default action is library synchronization.

## Distribution and installation

Project: https://github.com/jwhitf4770-a11y/mile-high-nights

Add `https://jwhitf4770-a11y.github.io/mile-high-nights/` as a Kodi File manager source named **Mile High Nights**. Install `repository.milehighnights-1.0.0.zip` from that source through Kodi's **Install from zip file**, then choose **Install from repository → Mile High Nights Repository → Look and feel → Skin → Mile High Nights**. This bootstrap step is performed on each Shield; later updates follow that device's Kodi add-on update setting.

The manual download is `skin.whitfieldcinema-0.4.1.zip`. Kodi's repository package uses the canonical ID/version filename `skin.whitfieldcinema-0.4.1.zip`. The Mile High Nights repository also supplies `service.milehighnights-1.1.0.zip`; official `script.trakt` is resolved from the official Kodi repository. Install the repository before the standalone skin ZIP so Kodi can resolve dependencies. Without the repository, install official Trakt first, then the companion ZIP, then the skin ZIP. The repository does not transfer account credentials or install The Crew/ResolveURL.

## Provenance

Inspected official Trakt version: 3.9.0, listed for Kodi Omega. Source checks include `addon.xml`, `resources/settings.xml`, `resources/lib/script.py`, `resources/lib/service.py`, `resources/lib/kodiUtilities.py`, and `resources/lib/traktapi.py`. The add-on declares Python 3.0.0 and runs a playback-monitoring service.

Inspected distributed versions: The Crew plugin 3.2.2, module 3.2.29. Source files: crew.py, navigator.py, progress.py, movies.py, tvshows.py, control.py, crewruntime.py, trakt.py, settings.xml, debrid_manager.py, and lists.py. ResolveURL 5.1.215 was inspected at commit `bdce66db779e99d1d66916a573d09130e38f0018`.

- https://github.com/thecrewwh/zips/blob/master/matrix/_zip/plugin.video.thecrew/plugin.video.thecrew-3.2.2.zip
- https://github.com/thecrewwh/zips/blob/master/matrix/_zip/script.module.thecrew/script.module.thecrew-3.2.29.zip
- https://github.com/Gujal00/ResolveURL/blob/bdce66db779e99d1d66916a573d09130e38f0018/script.module.resolveurl/lib/default.py
- https://github.com/Gujal00/ResolveURL/blob/bdce66db779e99d1d66916a573d09130e38f0018/script.module.resolveurl/lib/resolveurl/plugins/realdebrid.py
- https://github.com/Gujal00/ResolveURL/blob/bdce66db779e99d1d66916a573d09130e38f0018/script.module.resolveurl/lib/resolveurl/__init__.py
- https://kodi.wiki/view/Dynamic_List_Content
- https://kodi.tv/addons/omega/script.trakt/
- https://github.com/razzeee/script.trakt/blob/main/addon.xml
- https://github.com/razzeee/script.trakt/blob/main/resources/settings.xml
- https://github.com/razzeee/script.trakt/blob/main/resources/lib/script.py
- https://github.com/razzeee/script.trakt/blob/main/resources/lib/service.py
- https://github.com/razzeee/script.trakt/blob/main/resources/lib/kodiUtilities.py

Source verification is distinct from runtime testing. No account or playback requests were executed during development. The user has confirmed the native series list; new progress actions need an on-device check.
