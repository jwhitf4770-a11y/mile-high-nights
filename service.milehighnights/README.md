# Mile High Nights Companion 1.3.0

Kodi 21.x integration for the Seren edition of Mile High Nights. Source and tests
are included under GPL-3.0-only. This project uses Trakt but is not endorsed or
certified by Trakt.

## Genuine Trakt ratings

The service reads the selected item's explicitly named `Rating(trakt)` and
`Votes(trakt)` metadata. Seren 3.0.81 publishes these with Kodi's `setRating`
API. Generic IMDb/TMDB ratings are never relabeled as Trakt. The service neither
imports Seren nor makes its own HTTP requests, reads account credentials or
opens a provider database.

Supported selection contexts:

- Home: Next episode and Continue watching (5100, 5200).
- Movies: Trending new releases, Recommended, Continue watching and Watchlist (6100, 6400, 6200, 6300).
- TV: My Shows, My Progress and Trending (7100, 7200, 7300).
- Native video browsing/search: views 50–55 and 500–502.

Complete display strings are published as `MHN.Trakt.HomeRating`,
`MHN.Trakt.MovieRating`, `MHN.Trakt.TVRating`, and `MHN.Trakt.VideoRating` on
Window(Home). For Seren items, its dedicated `Trakt_Rating`/`Trakt_Votes` properties are
also accepted when the named rating is absent. A named score on an episode is labeled **Trakt episode**. A missing
score says **Trakt rating unavailable**, or the episode equivalent. Scores clear
when focus changes; arriving metadata is picked up on the next poll. There is no
IMDb-ID prerequisite, network worker or five-minute failed-lookup cache.

The service polls at 200 ms with a supported selection and 500 ms otherwise. It
only reads media metadata when Mile High Nights is the configured skin and an
eligible row has focus. That setting is not independent proof that Kodi rendered
the skin successfully.

## Explicit actions

| Action | Behavior |
| --- | --- |
| `refresh_progress` | Sets four Home widget refresh properties to a new nonce. |
| `sync_progress` | Opens Seren's native Force Sync chooser. Seren owns the request and result dialogs. |
| `authorize_realdebrid` | Enables Seren's Real-Debrid service flag, then opens Seren's device authorization. |
| `configure_scrobbling` | Enables movie/episode tracking and plugin playback in the official Trakt add-on; disables Seren's duplicate scrobbler. |

Invoke an action with `RunScript(service.milehighnights,action=ACTION)`.

Opening sync or authorization is not reported as successful account connection
or completed synchronization. After Seren finishes syncing, select **Refresh
progress** to reload the home rows. No remote history is changed by the helper's
sync dispatcher. Seren owns its own local database and native sync process.

Account actions check that Seren is enabled and at least 3.0.81. Only the explicit
Real-Debrid button changes `realdebrid.enabled`; it does not read or copy tokens.
An immediate launch/settings failure attempts to restore the previous flag.
Canceling Seren's later asynchronous authorization does not roll back that flag.

Scrobbling setup changes only these preferences:

- Official Trakt: `scrobble_movie=true`, `scrobble_episode=true`,
  `ExcludeHTTP=false`, `ExcludePlugin=false`, `ExcludeScript=false`.
- Seren: `trakt.scrobbling=false`.

Each write is read back; an error attempts to restore prior values. Authorization
is still completed in each add-on. Seren continues to maintain its local watched
and resume metadata when its remote scrobbler is disabled. Existing Crew and
ResolveURL installations/settings are not migrated or removed.

## Validation and source

Run `python3 -m unittest discover -s tests -v` in this directory. Tests use
injected Kodi doubles and metadata to check selection changes, missing/invalid
scores, native browse coverage, explicit action dispatch and settings rollback.
They do not prove live Trakt connectivity or Shield playback.

Integration source: [Seren 3.0.81](https://github.com/klass-723/plugin.video.seren/tree/d546acd9ebb323981b5c3170a289db1cc589889c),
particularly `resources/lib/modules/globals.py`, `player.py`, `router.py`, and
`resources/lib/indexers/trakt.py`. Official scrobbler:
[razzeee/script.trakt](https://github.com/razzeee/script.trakt).
