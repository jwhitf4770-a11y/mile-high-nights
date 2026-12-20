# Mile High Nights Companion 1.1.0

This Kodi 21.x companion supplies real Trakt community ratings to the Mile High
Nights skin and provides explicit progress refresh, TV progress sync and
scrobbling setup actions. It is licensed
under GPL-3.0-only; all source is included. Mile High Nights uses Trakt but is not
endorsed or certified by Trakt.

## Ratings

The service runs rating lookups only while `skin.whitfieldcinema` is active and
one of its supported rows has focus. Movies uses 6100; TV uses 7100, 7200 and
7300; Home uses 5100 and 5200. It publishes full display strings on Window(Home):

- `MHN.Trakt.MovieRating`
- `MHN.Trakt.TVRating`
- `MHN.Trakt.HomeRating`

Named `ListItem.Rating(trakt)` metadata is preferred. The generic Kodi rating is
never relabeled as Trakt. Otherwise the companion validates an IMDb identifier
and calls the installed Crew module's existing `get_community_rating_movie` or
`get_community_rating_show` function. Crew's progress rows provide the show's
IMDb identifier for episodes, so those results say `Trakt show 8.1 / 10 · 10,000
votes`. A named rating attached to an episode is explicitly labeled `Trakt
episode`. Votes are omitted when they are unavailable.

The previous selection's score clears immediately on the next poll. Requests
wait for a stable selection for 600 ms and run on one background worker. The
service polls every 200 ms while the skin is active and otherwise once a second.
It caches successful results in memory for six hours, missing/error results for
five minutes, and keeps at most 512 entries. Restarting Kodi clears this cache.
Late responses never overwrite a different current selection. There is no API
request per frame and no HTTP work on Kodi's UI thread.

Loading says `Loading Trakt rating…` (or `Loading Trakt show rating…`). Missing
IDs, unavailable services, missing/disabled Crew, invalid responses, or missing
scores say `Trakt rating unavailable` (or `Trakt show rating unavailable`). The
service does not fabricate ratings or substitute another provider's score.

Crew's own request code controls credentials, rate limits and any existing token
refresh. The companion does not copy, read, store or log account tokens or API
keys. A slow Crew request can delay a later rating lookup but not navigation.
No account authorization is initiated by the ratings service.

## Explicit progress controls

```text
RunScript(service.milehighnights,action=refresh_progress)
RunScript(service.milehighnights,action=sync_progress)
```

`refresh_progress` changes all four Home widget reload properties to one unique
value, then publishes `MHN.Progress.Status`. It does not import Crew, request
Trakt data, modify a database, run a Kodi library scan, or reload the skin. The
skin's existing content URLs react to the changed episode/movie properties.

`sync_progress` is a separate, explicit request for fresh TV data. It validates
the installed Crew module, active tracker, credentials and backoff state, then
uses Crew's authenticated `get_trakt` function. It stages watched shows with
episode details and paused episodes, validating HTTP status, schema and complete
pagination before writing either of the two current Crew cache records. Fresh
empty results are distinguished from unavailable or incomplete results. A cache
readback verifies the values written. A local storage failure after a write is
reported as incomplete rather than claiming the previous state was preserved.

The user can cancel the dialog while an in-flight Crew request completes. No
subsequent request starts after cancellation. An SQLite lock in this companion's
own profile prevents concurrent explicit sync jobs and remains held until the
worker finishes. Crew owns HTTP retry and timeout behavior; the action does not
promise a fixed total network deadline.

Only the two TV cache records are updated. Movie resume storage remains managed
by Crew; the movie widget still gets its normal content refresh. No remote watch
state, history, collection, account settings or scrobbling configuration is
changed. Counts describe the response received, not the number of next episodes
that Crew will render after metadata lookup. The action never runs on startup,
focus, or a timer.

## Explicit scrobbling setup

The skin's button runs:

```text
RunScript(service.milehighnights,action=configure_scrobbling)
```

Only this explicit action enables movie and episode scrobbling in `script.trakt`
and permits HTTP/plugin/script playback there. When Crew is enabled, it also
selects Trakt as Crew's tracker and turns Crew's own scrobbling off, avoiding
duplicate reports by two scrobblers. It changes no credentials and performs no
network or authorization call itself. Existing playback services may react to
their new settings; use the setup button before starting a video.

Authorization is separate:

```text
RunScript(script.trakt,action=auth_info)
```

Crew still needs its own Trakt authorization to supply personal progress rows.
The official scrobbler's authorization belongs to `script.trakt`. The skin
requires the official Trakt add-on; this companion handles its absence cleanly.

## Validation

Run `python3 -m unittest discover -s tests -v` for isolated mocked checks of
selection changes, stale results, caching, identifier validation, missing data,
the explicit configuration action, refresh isolation, pagination, cancellation,
auth/backoff handling, local-cache readback and cross-interpreter locking.
These checks make no network calls or
account changes. NVIDIA Shield playback and live account behavior require
runtime validation on the device.
