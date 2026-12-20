# Mile High Nights progress repair

Skin 0.4.1 and Companion 1.1.0, prepared December 20, 2026.

## Observed problem

The user's Shield renders the custom Home screen, but its Next episode row has
one Crew Loading placeholder and Continue watching has two No-results
placeholders. The user confirms Crew is connected and **All my shows** displays
series. That confirms the native series list is available; next episodes still
need Crew's additional episode filtering and metadata requests.

Crew's deferred refresh can use `Container.Refresh` without changing the Home
properties used by this skin's content URLs. Those properties can also remain
unchanged after authorization. Separately, Crew returns placeholder ListItems,
so checking only `NumItems == 0` misses these empty/unavailable states.

## Changes

- **Refresh progress** on Home changes `widgetreload`, `widgetreload2`,
  `widgetreload-episodes` and `widgetreload-movies` to one new unique value. It
  requests the rows again without HTTP in the companion, a library scan, account
  changes, or a whole-skin reload.
- **Sync progress from Trakt** is a separate action in Trakt settings. It uses
  the installed Crew module's authenticated response function and stages fresh
  watched-show and paused-episode data before replacing their two local cache
  records. Failed/incomplete network responses preserve previous caches.
- Movie resume storage remains managed by Crew. Both actions refresh the movie
  widget, but the explicit TV progress sync does not rewrite movie resume data.
- Empty responses, request failure, backoff, cancellation and local storage
  problems have distinct status messages. The sync does not claim that every
  episode's poster/metadata has finished rendering.
- Home identifies whole placeholder rows by exact English status labels plus
  missing media type. It preserves real titles and mixed rows, keeps provider
  containers visible/updating, hides only placeholder card visuals, and skips
  these rows during remote navigation.
- Existing `ReloadSkin()` buttons are labeled **Reload skin** to distinguish
  interface reload from the new progress refresh.

No watched-state, history, collection, scrobbling, authorization or provider
settings are changed by these progress actions. Crew retains ownership of its
normal token-refresh behavior. The separate, existing scrobbling setup button
continues to apply the settings described in the setup guide.

## Build and verification

`progress-release.json` pins the immutable baseline skin ZIP. Text overrides in
`skin-source/` provide the modified source. `build_progress_release.py` combines
them into a complete, deterministic ZIP with the original assets and license
notices. Published package versions are immutable; old downloads are retained.

Run the setup package builder before the progress package builder, then the
companion, wizard and skin contract tests and repository validator. The workflow
publishes generated packages only after those checks pass. CI-generated commits
must be followed by a normal documentation commit for GitHub Pages to rebuild.

The tests use injected provider responses and Kodi doubles. They cover the
reported placeholder pattern and important failure paths. They are not a live
Trakt account, running Kodi engine, or Shield playback test. The new repair still
requires the user's on-device confirmation.

## Source references

- [Project source and release files](https://github.com/jwhitf4770-a11y/mile-high-nights)
- [Crew module 3.2.29](https://github.com/thecrewwh/zips/blob/master/matrix/_zip/script.module.thecrew/script.module.thecrew-3.2.29.zip)
- [Kodi dynamic list provider](https://github.com/xbmc/xbmc/blob/21.3-Omega/xbmc/guilib/listproviders/DirectoryProvider.cpp)
- [Kodi container visibility/provider updates](https://github.com/xbmc/xbmc/blob/21.3-Omega/xbmc/guilib/GUIBaseContainer.cpp)
- [Kodi boolean expression parser](https://github.com/xbmc/xbmc/blob/21.3-Omega/xbmc/interfaces/info/InfoExpression.cpp)

SPDX-License-Identifier: GPL-2.0-only
