# Mile High Nights 0.5.0 integration

## Scope

The skin is based on Estuary at Kodi tag `21.3-Omega`, commit
`a3a448d26b8d560a65655dab2cd122994dc4e146`. It keeps the
`skin.whitfieldcinema` add-on ID and targets Kodi 21.x. The current Android stable
download was verified as Kodi 21.3. No connected Shield or running Kodi instance
was available for native rendering/playback tests.

This release changes the primary movie/TV provider from Crew to **Seren** and the
sports entry to **Sport HD**, as requested. Historical packages remain intact;
legacy installed add-ons and their account data are not uninstalled or migrated.

## Seren source contract

Pinned source: `klass-723/plugin.video.seren` commit
`d546acd9ebb323981b5c3170a289db1cc589889c` (release 3.0.81).
This is the maintained Seren fork credited to Nixgates, bbviking and klass-723,
not Prism and not the older original Seren 3.0.1 build. The maintainer documents
Trakt progress/pagination and Real-Debrid fixes. This is source-level evidence,
not a claim that all playback services were tested here.

Movie and TV content routes are read from the pinned router/menu source. Trakt
trending remains the Movies focus. My Shows uses recently watched series,
My Progress uses Next Up, and TV trending appears lower. All my shows opens
Seren's full personal TV menu. Home joins unfinished episodes and unfinished
movies; it does not promise a single chronological ordering across both feeds.
Search opens Seren's native movie or show search.

Seren publishes item information, artwork, unique IDs, resume data and named
ratings through Kodi's ListItem API. The companion reads `Rating(trakt)` and
`Votes(trakt)` directly. It no longer imports Crew functions, does IMDb lookups,
opens SQLite provider databases, or maintains an independent ratings HTTP cache.
A named episode rating is labeled Trakt episode. Missing scores remain missing.
Watched checkmarks depend on positive provider play count, not resume percentage.

Explicit sync opens Seren's native `forceTraktSync` chooser. The companion says
that the chooser opened; Seren owns synchronization and reports its own result.
The separate home refresh action changes the four widget reload properties.
The skin never sends watch history to Trakt just because an item was highlighted.

Real-Debrid authorization is native Seren `authRealDebrid`. The explicit helper
first enables `realdebrid.enabled`, which Seren's auth action alone does not do.
The helper never reads or copies a token. Seren Trakt authorization uses
`authTrakt`; the official Trakt add-on has its own device-code authorization.

The user's explicit scrobbling setup action enables movie/episode tracking and
plugin playback in the official Trakt add-on and disables Seren's remote
`trakt.scrobbling` setting. Seren still maintains its local watched/bookmark
metadata and exposes `script.trakt.ids` for external scrobbling. Account
connection and end-to-end watched-state synchronization remain on-device checks.

## Sports and custom add-ons

Sport HD is installed from the maintainer's Bugatsinho repository. The live
catalog identifies the current add-on as `plugin.video.sporthdme` version 0.1.92.
Its own menu supplies available categories and listings; the skin does not add
streams, guarantee a game is carried, or invent unsupported league paths.

The Custom shortcut uses Kodi 21.3's native
`Skin.SetAddon(mhn.customaddon,xbmc.addon.video)` picker. The display label uses
`System.AddonTitle(Skin.String(mhn.customaddon))`, and the chosen add-on opens with
`RunAddon`. The skin provides Choose/Clear controls and leaves Kodi's normal
add-on manager available.

## Portrait, search, watched and exit controls

The bundled portrait is the supplied 1672×941 PNG, SHA-256
`b76d96e36cff6480196abd379c77a2d7edc5ec1e759b93d42d40eaac567ce3ff`.
It is displayed proportionally behind a dark translucent navy overlay on seven
custom screens. It is not a 4K source image. Selected poster and plot controls
remain above it.

Search buttons are separate for movies and TV. Watched badges use the existing
bundled `OverlayWatched.png` in an orange tile. Exit Kodi calls Kodi's `Quit()`
command; it does not issue device power-down or force-stop.

## Activation investigation

The user saw the custom Home screen previously but later reported reverting to
Estuary, including after a native Interface → Skin selection, without ever seeing
Keep this skin. The published 0.4.1 archive had the required resolution files and
parsed XML, and no startup/reset code was found that explained the failure.

Kodi 21.3's `ApplicationSkinHandling.cpp` can fail before the keep-confirmation
if the enabled skin lookup fails or the resolved Home.xml is missing. The new
wizard's **Check skin files** inspects installed metadata and paths. The
configured skin setting is not independently proof of successful rendering.
No missing-confirmation diagnosis or activation success is fabricated.

## Reproducible packaging

`build_progress_release.py` applies `skin-source/` text overrides and explicitly
pinned `skin-assets/` files to the immutable 0.4.0 baseline ZIP. The baseline is
only the retained Estuary source/assets base, not the installed release target.
Each new archive includes full source and original notices. A versioned published
archive cannot be overwritten with different bytes.

`build_setup_release.py` packages the wizard and checks the unmodified upstream
repository bootstraps listed in `setup-release.json`. The feed retires Crew's
repository as a current dependency, while its earlier ZIP remains archived.
The bootstrap for Mile High Nights remains version 1.0.0, with the original hash
and Kodi 21.x repository range.

## Primary references

- [Seren source](https://github.com/klass-723/plugin.video.seren/tree/d546acd9ebb323981b5c3170a289db1cc589889c)
- [Seren install guide](https://github.com/klass-723/plugin.video.seren/blob/d546acd9ebb323981b5c3170a289db1cc589889c/INSTALL.md)
- [Seren maintained repository](https://klass-723.github.io/packages/)
- [Sport HD repository source](https://github.com/bugatsinho/bugatsinho.github.io/tree/b10548439ace7929573e33a9ff3b3217d15acd0a)
- [Official Trakt service](https://github.com/razzeee/script.trakt)
- [Kodi Android download](https://kodi.tv/download/android/)
- [Kodi 21.3 source](https://github.com/xbmc/xbmc/tree/21.3-Omega)
