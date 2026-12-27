"""Keep Seren's own list cache warm and refresh Home rows after playback.

Nothing here reads credentials, watch history or provider databases, and there
is no HTTP. The warm-up asks Kodi to open the same public Seren list pages the
skin uses (Files.GetDirectory), so Seren answers from its own cache and only
contacts Trakt when that cache has gone stale.
SPDX-License-Identifier: GPL-3.0-only
"""

import json

SEREN_BASE = 'plugin://plugin.video.seren/?action='
# The same routes the skin's rows and screens open, without the skin's
# 'reload' value so that Seren's normal cache rules apply.
WARM_ROUTES = (
    SEREN_BASE + 'showsNextUp',
    SEREN_BASE + 'onDeckShows',
    SEREN_BASE + 'onDeckMovies',
    SEREN_BASE + 'movieTrendingRecent',
    SEREN_BASE + 'moviesRecommended',
    SEREN_BASE + 'genericEndpoint&mediatype=shows&endpoint=trending',
    SEREN_BASE + 'showsRecentlyWatched',
    SEREN_BASE + 'moviesMyWatchlist',
    SEREN_BASE + 'showsMyWatchlist',
)

DEFAULT_INTERVAL_MIN = 30
VALID_INTERVALS_MIN = (15, 30, 60, 120)
STARTUP_DELAY = 90.0       # let Kodi, Seren and the network settle first
ROUTE_GAP = 4.0            # pause between pages so the Shield is never busy
MAX_BACKOFF = 4 * 3600.0


def interval_seconds(minutes):
    """Accept only the offered intervals; anything else uses the default."""
    try:
        value = int(minutes)
    except (TypeError, ValueError):
        value = DEFAULT_INTERVAL_MIN
    if value not in VALID_INTERVALS_MIN:
        value = DEFAULT_INTERVAL_MIN
    return value * 60.0


def get_directory_request(route):
    return json.dumps({
        'jsonrpc': '2.0', 'id': 1, 'method': 'Files.GetDirectory',
        'params': {'directory': route, 'media': 'video',
                   'limits': {'start': 0, 'end': 1}},
    })


class WarmupScheduler:
    """Decides, tick by tick, whether to open one Seren page now.

    All outside effects are injected so this logic is tested without Kodi.
    """

    def __init__(self, clock, is_busy, is_enabled, fetch, interval_minutes,
                 routes=WARM_ROUTES):
        self.clock = clock
        self.is_busy = is_busy        # video playing or a modal dialog open
        self.is_enabled = is_enabled  # setting on, Seren usable, skin active
        self.fetch = fetch            # returns True on success
        self.routes = tuple(routes)
        self.base = interval_seconds(interval_minutes)
        self.delay = self.base
        self.next_round = clock() + STARTUP_DELAY
        self.pending = []
        self.failed = False
        self.next_step = 0.0

    def set_interval(self, minutes):
        self.base = interval_seconds(minutes)
        if not self.pending:
            self.delay = self.base

    def tick(self):
        """Do at most one page. Returns the route fetched, or None."""
        now = self.clock()
        if not self.is_enabled() or self.is_busy():
            return None
        if not self.pending:
            if now < self.next_round:
                return None
            self.pending = list(self.routes)
            self.failed = False
        if now < self.next_step:
            return None
        route = self.pending.pop(0)
        ok = False
        try:
            ok = bool(self.fetch(route))
        except Exception:
            ok = False
        if not ok:
            self.failed = True
        self.next_step = self.clock() + ROUTE_GAP
        if not self.pending:
            if self.failed:
                # Back off: a Seren/Trakt/network problem must not be hammered.
                self.delay = min(self.delay * 2, MAX_BACKOFF)
            else:
                self.delay = self.base
            self.next_round = self.clock() + self.delay
        return route


EPISODE_SIGNAL = 'widgetreload-episodes'
MOVIE_SIGNAL = 'widgetreload-movies'


def playback_refresh_properties(data):
    """Map a Player.OnStop notification to the Home row signals to bump.

    Streams opened from a plugin often report no library type, so an unknown
    type refreshes both rows rather than leaving one stale.
    """
    try:
        item = (data or {}).get('item') or {}
    except AttributeError:
        return ()
    kind = item.get('type')
    if kind == 'episode':
        return (EPISODE_SIGNAL,)
    if kind == 'movie':
        return (MOVIE_SIGNAL,)
    return (EPISODE_SIGNAL, MOVIE_SIGNAL)
