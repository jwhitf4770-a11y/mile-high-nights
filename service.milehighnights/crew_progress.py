"""Explicit progress refresh through the installed Crew module.

No credentials are copied, no remote watch state is written, and failed or
incomplete fetches never replace Crew's existing TV progress cache.
SPDX-License-Identifier: GPL-3.0-only
"""

from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sqlite3
from uuid import uuid4


STATUS_PROPERTY = 'MHN.Progress.Status'
RELOAD_PROPERTIES = ('widgetreload', 'widgetreload2',
                     'widgetreload-episodes', 'widgetreload-movies')
MIN_CREW_VERSION = (3, 2, 29)
PAGE_LIMIT = 100
MAX_PAGES = 50
MAX_ROWS = 5000


def refresh_progress(window, message='Progress refresh requested.', nonce_factory=None):
    """Re-evaluate the Home feeds immediately; no provider, HTTP or DB work."""
    nonce = (nonce_factory or (lambda: uuid4().hex))()
    for name in RELOAD_PROPERTIES:
        window.setProperty(name, nonce)
    window.setProperty(STATUS_PROPERTY, message)
    return nonce


@dataclass
class SyncResult:
    ok: bool
    message: str
    changed: bool = False


class SyncFailure(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def load_crew():
    """Validate installed version/path without reading account settings here."""
    import xbmcaddon
    from crew_ratings import CrewRatings
    version = xbmcaddon.Addon('script.module.thecrew').getAddonInfo('version')
    match = re.match(r'^(\d+)\.(\d+)\.(\d+)', version or '')
    if not match or tuple(map(int, match.groups())) < MIN_CREW_VERSION:
        raise SyncFailure('version', 'Update The Crew before syncing progress.')
    module = CrewRatings()._load()
    if module is None:
        raise SyncFailure('missing', 'Enable The Crew, then try syncing progress again.')
    return module


def _integer(value, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError('Invalid integer')
    number = int(value)
    if number < minimum:
        raise ValueError('Invalid integer')
    return number


def _number(value):
    if isinstance(value, bool):
        raise ValueError('Invalid number')
    number = float(value)
    if not math.isfinite(number):
        raise ValueError('Invalid number')
    return number


def _watched_identity(item):
    """Require the episode detail Crew needs, not the newer detail-free form."""
    if not isinstance(item, dict) or not isinstance(item.get('show'), dict):
        raise ValueError('Missing show')
    identity = _integer(item['show'].get('ids', {}).get('trakt'), 1)
    seasons = item.get('seasons')
    if isinstance(seasons, dict):
        seasons = list(seasons.values())
    if not isinstance(seasons, list):
        raise ValueError('Missing season progress')
    for season in seasons:
        if not isinstance(season, dict):
            raise ValueError('Invalid season')
        _integer(season.get('number'))
        episodes = season.get('episodes')
        if not isinstance(episodes, list):
            raise ValueError('Missing episode progress')
        for episode in episodes:
            if not isinstance(episode, dict):
                raise ValueError('Invalid episode')
            _integer(episode.get('number'))
    return identity


def _playback_identity(item, kind):
    if not isinstance(item, dict) or item.get('type') != kind:
        raise ValueError('Invalid playback type')
    media = item.get(kind)
    if not isinstance(media, dict):
        raise ValueError('Missing playback item')
    progress = _number(item.get('progress'))
    if not 0 <= progress <= 100:
        raise ValueError('Invalid progress')
    if kind == 'episode':
        _integer(media.get('season'))
        _integer(media.get('number'), 1)
        show = item.get('show')
        if not isinstance(show, dict):
            raise ValueError('Missing show')
        _integer(show.get('ids', {}).get('trakt'), 1)
    else:
        _integer(media.get('ids', {}).get('trakt'), 1)
    return _integer(item.get('id'), 1)


class CrewProgress:
    """One user-requested sync. All dependencies and account responses are local.

    Network requests run through Crew's existing authenticated get_trakt(); the
    caller supplies a worker thread and cancellation signal. There are no passive
    retries. Crew itself owns HTTP timeouts, token refresh and server backoff.
    """
    def __init__(self, loader=load_crew, cancelled=lambda: False,
                 progress=lambda percent, message: None, max_pages=MAX_PAGES):
        self.loader = loader
        self.cancelled = cancelled
        self.progress = progress
        self.max_pages = max_pages
        self.module = None
        self.changed = False

    def _check_cancel(self):
        if self.cancelled():
            raise SyncFailure('cancelled', 'Progress sync cancelled.')

    def _request(self, path):
        self._check_cancel()
        if self.module.is_trakt_rate_limited():
            raise SyncFailure('backoff', 'Trakt asked The Crew to wait. Try syncing later.')
        result = self.module.get_trakt(path)
        self._check_cancel()
        if not isinstance(result, tuple) or len(result) < 3:
            if self.module.is_trakt_rate_limited():
                raise SyncFailure('backoff', 'Trakt asked The Crew to wait. Try syncing later.')
            raise SyncFailure('unavailable', 'Trakt could not be reached through The Crew.')
        body, headers, status = result[:3]
        try:
            status = int(status)
        except (TypeError, ValueError):
            status = 0
        if status in (401, 403):
            raise SyncFailure('auth', "The Crew's Trakt connection needs attention.")
        if status == 423:
            raise SyncFailure('locked', 'Trakt reports that this account is locked.')
        if status == 429:
            raise SyncFailure('backoff', 'Trakt asked The Crew to wait. Try syncing later.')
        if status != 200:
            raise SyncFailure('unavailable', 'Trakt progress is unavailable right now.')
        try:
            data = json.loads(body) if isinstance(body, str) else body
            if not isinstance(data, list):
                raise ValueError('Expected list')
            headers = {str(key).lower(): value for key, value in dict(headers or {}).items()}
        except (ValueError, TypeError):
            raise SyncFailure('invalid', 'Trakt returned incomplete progress data.')
        return data, headers

    def _fetch_pages(self, path, identity, label, percent):
        merged, seen = [], set()
        expected_pages = expected_items = None
        for page in range(1, self.max_pages + 1):
            self.progress(percent, 'Reading {} (page {})...'.format(label, page))
            rows, headers = self._request('{}&page={}&limit={}'.format(path, page, PAGE_LIMIT))
            try:
                current = headers.get('x-pagination-page')
                if current is not None and _integer(current, 1) != page:
                    raise ValueError('Repeated page')
                pages = headers.get('x-pagination-page-count')
                count = headers.get('x-pagination-item-count')
                if pages is not None:
                    pages = _integer(pages)
                    if pages == 0 and rows:
                        raise ValueError('Invalid page total')
                    if expected_pages is not None and pages != expected_pages:
                        raise ValueError('Dataset changed while paging')
                    expected_pages = pages
                    if pages > self.max_pages:
                        raise ValueError('Too many pages for one explicit sync')
                if count is not None:
                    count = _integer(count)
                    if expected_items is not None and count != expected_items:
                        raise ValueError('Dataset changed while paging')
                    expected_items = count
                    if count > MAX_ROWS:
                        raise ValueError('Too many records')
                for row in rows:
                    key = identity(row)
                    if key in seen:
                        raise ValueError('Duplicate page or unstable dataset')
                    seen.add(key)
                    merged.append(row)
                if len(merged) > MAX_ROWS:
                    raise ValueError('Too many records')
                complete = (not rows) or (expected_pages is not None and page >= expected_pages)
                if complete:
                    if expected_items is not None and len(merged) != expected_items:
                        raise ValueError('Incomplete response')
                    if not rows and expected_pages is not None and page < expected_pages:
                        raise ValueError('Missing page')
                    return merged
            except (ValueError, TypeError, AttributeError):
                raise SyncFailure('incomplete', 'Trakt returned incomplete {}.'.format(label))
            # Without totals, continue to an empty page; a short/clamped page is
            # not sufficient evidence that a complete dataset was received.
        raise SyncFailure('incomplete', 'This progress list needs more pages than one sync can read.')

    def _store(self, key, rows):
        # Once a write is attempted, do not claim every previous cache value was
        # preserved if the provider reports an ambiguous local-storage failure.
        self.changed = True
        self.module.cache.cache_insert(key, json.dumps(rows, separators=(',', ':')), table='trakt')
        cached = self.module.cache.cache_get(key, table='trakt')
        value = cached.get('value') if isinstance(cached, dict) else None
        value = json.loads(value) if isinstance(value, str) else value
        if value != rows:
            raise SyncFailure('storage', 'Some local progress updates could not be verified. Try again.')

    def run(self):
        try:
            self._check_cancel()
            self.progress(5, 'Checking The Crew...')
            self.module = self.loader()
            needed = ('get_trakt', 'get_trakt_credentials_info', 'is_trakt_rate_limited',
                      'watched_shows_has_episode_detail')
            if self.module is None or any(not callable(getattr(self.module, name, None)) for name in needed):
                raise SyncFailure('version', 'Update The Crew before syncing progress.')
            runtime, cache = self.module.c, self.module.cache
            runtime.invalidate_settings_cache()
            if str(runtime.get_setting('tracker.service')).strip() not in ('', '0'):
                raise SyncFailure('tracker', 'Select Trakt as the tracker in The Crew settings.')
            if not self.module.get_trakt_credentials_info():
                raise SyncFailure('auth', 'Connect The Crew to Trakt before syncing progress.')
            if not callable(getattr(cache, 'cache_insert', None)) or not callable(getattr(cache, 'cache_get', None)):
                raise SyncFailure('version', 'Update The Crew before syncing progress.')
            watched_key = self.module.WATCHED_SHOWS_CACHE_KEY
            playback_key = self.module.PLAYBACK_EPISODES_CACHE_KEY
            watched = self._fetch_pages('/sync/watched/shows?extended=progress',
                                        _watched_identity, 'watched shows', 15)
            if watched and not self.module.watched_shows_has_episode_detail(watched):
                raise SyncFailure('incomplete', 'Trakt did not return usable watched-episode details.')
            episodes = self._fetch_pages('/sync/playback/episodes?extended=full',
                                         lambda row: _playback_identity(row, 'episode'),
                                         'paused episodes', 45)
            # Both required datasets are complete before any cache is changed.
            self._check_cancel()
            self.progress(85, 'Updating progress on this device...')
            self._store(watched_key, watched)
            self._store(playback_key, episodes)
            # Crew 3.2.29's resume INSERT OR REPLACE shares one Trakt-ID primary
            # key across movies and episodes. Do not risk overwriting an episode
            # resume while repairing these TV widgets. Movie widgets still get
            # their normal content refresh; their resume DB is untouched.
            message = 'TV progress received: {} shows, {} paused episodes. Movie resumes unchanged.'.format(
                len(watched), len(episodes))
            return SyncResult(True, message, self.changed)
        except SyncFailure as failure:
            suffix = '' if self.changed else ' Previous progress kept.'
            return SyncResult(False, failure.message + suffix, self.changed)
        except Exception:
            # Do not duplicate provider exception text: it may contain account
            # settings, request headers, filenames or media information.
            suffix = '' if self.changed else ' Previous progress kept.'
            return SyncResult(False, 'Progress sync could not be completed.' + suffix, self.changed)


class ProgressLock:
    """Crash-safe cross-interpreter mutex in MHN's own profile directory.

    SQLite's file lock works on Shield without optional flock modules. There is
    no schema and no Crew database access; closing the connection releases it.
    """
    def __init__(self, path):
        self.path = Path(path)
        self.connection = None

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.path), timeout=0, isolation_level=None)
        try:
            connection.execute('BEGIN EXCLUSIVE')
        except sqlite3.OperationalError as error:
            connection.close()
            if 'locked' in str(error).lower() or 'busy' in str(error).lower():
                return False
            raise
        self.connection = connection
        return True

    def release(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None
