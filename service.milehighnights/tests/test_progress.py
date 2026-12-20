"""Injected progress behavior checks. No Kodi, account or network access.

SPDX-License-Identifier: GPL-3.0-only
"""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from crew_progress import (CrewProgress, ProgressLock, RELOAD_PROPERTIES,
                           STATUS_PROPERTY, SyncResult, load_crew, refresh_progress)
from default import main


def watched(ident=1):
    return {'show': {'title': 'Test show', 'ids': {'trakt': ident, 'tmdb': ident}},
            'seasons': [{'number': 1, 'episodes': [{'number': 1}]}]}


def paused(ident=2):
    return {'id': ident, 'type': 'episode', 'progress': 25,
            'episode': {'season': 1, 'number': 2},
            'show': {'ids': {'trakt': 1, 'tmdb': 1}}}


def response(rows, page=1, pages=1, total=None, status=200, limit=100):
    return (json.dumps(rows), {'X-Pagination-Page': str(page),
                              'X-Pagination-Page-Count': str(pages),
                              'X-Pagination-Item-Count': str(len(rows) if total is None else total),
                              'X-Pagination-Limit': str(limit)}, status)


class FakeCrew:
    WATCHED_SHOWS_CACHE_KEY = 'trakt_watched_shows_extended'
    PLAYBACK_EPISODES_CACHE_KEY = 'trakt_playback_episodes_extended'

    def __init__(self, replies=()):
        self.replies = list(replies)
        self.requests, self.writes, self.setting_reads = [], [], []
        self.values = {self.WATCHED_SHOWS_CACHE_KEY: json.dumps(['old shows']),
                       self.PLAYBACK_EPISODES_CACHE_KEY: json.dumps(['old episodes'])}
        self.authorized, self.backoff, self.tracker = True, False, '0'
        self.invalidated = False
        self.c = SimpleNamespace(invalidate_settings_cache=self.invalidate,
                                 get_setting=self.get_setting)
        self.cache = SimpleNamespace(cache_insert=self.insert, cache_get=self.read)

    def invalidate(self):
        self.invalidated = True

    def get_setting(self, name):
        self.setting_reads.append(name)
        if name != 'tracker.service':
            raise AssertionError('No credentials may be read by the companion')
        return self.tracker

    def get_trakt_credentials_info(self):
        return self.authorized

    def is_trakt_rate_limited(self):
        return self.backoff

    def get_trakt(self, path):
        self.requests.append(path)
        if not self.replies:
            raise AssertionError('Unexpected request')
        reply = self.replies.pop(0)
        return reply() if callable(reply) else reply

    @staticmethod
    def watched_shows_has_episode_detail(rows):
        return not rows or any(season['number'] > 0 and season['episodes']
                               for item in rows for season in item['seasons'])

    def insert(self, key, value, table=None):
        if table != 'trakt':
            raise AssertionError('Wrong cache namespace')
        self.writes.append(key)
        self.values[key] = value

    def read(self, key, table=None):
        return {'value': self.values[key]}


class ProgressTests(unittest.TestCase):
    def run_job(self, provider, **kwargs):
        return CrewProgress(loader=lambda: provider, **kwargs).run()

    def test_immediate_refresh_changes_every_bound_property_with_unique_nonce(self):
        values = {}
        window = SimpleNamespace(setProperty=values.__setitem__)
        with patch('crew_progress.load_crew', side_effect=AssertionError('No provider work')):
            first = refresh_progress(window)
            second = refresh_progress(window)
        self.assertNotEqual(first, second)
        self.assertTrue(all(values[name] == second for name in RELOAD_PROPERTIES))
        self.assertEqual(values[STATUS_PROPERTY], 'Progress refresh requested.')

    def test_explicit_dispatch_keeps_refresh_and_sync_separate(self):
        values = {}
        modules = {
            'xbmc': SimpleNamespace(), 'xbmcaddon': SimpleNamespace(),
            'xbmcgui': SimpleNamespace(
                Window=lambda ident: SimpleNamespace(setProperty=values.__setitem__),
                Dialog=lambda: SimpleNamespace(notification=lambda *args, **kwargs: None)),
        }
        with patch.dict(sys.modules, modules), patch('progress_ui.run_sync_progress', return_value=True) as sync:
            self.assertTrue(main(['action=refresh_progress']))
            sync.assert_not_called()
            self.assertTrue(main(['action=sync_progress']))
            sync.assert_called_once_with()

    def test_complete_pagination_uses_returned_pages_despite_smaller_effective_limit(self):
        provider = FakeCrew([response([watched(1)], page=1, pages=2, total=2, limit=1),
                             response([watched(2)], page=2, pages=2, total=2, limit=1),
                             response([paused()])])
        result = self.run_job(provider)
        self.assertTrue(result.ok)
        self.assertTrue(provider.invalidated)
        self.assertIn('2 shows, 1 paused episodes', result.message)
        self.assertIn('Movie resumes unchanged', result.message)
        self.assertEqual(json.loads(provider.values[provider.WATCHED_SHOWS_CACHE_KEY]),
                         [watched(1), watched(2)])
        self.assertEqual(provider.writes, [provider.WATCHED_SHOWS_CACHE_KEY, provider.PLAYBACK_EPISODES_CACHE_KEY])
        self.assertEqual(provider.setting_reads, ['tracker.service'])
        self.assertTrue(all(path.startswith('/sync/') and '&page=' in path for path in provider.requests))
        self.assertFalse(any('movies' in path or 'history' in path for path in provider.requests))

    def test_successful_empty_data_is_preserved_as_empty_not_unavailable(self):
        provider = FakeCrew([response([], pages=0), response([], pages=0)])
        result = self.run_job(provider)
        self.assertTrue(result.ok)
        self.assertIn('0 shows, 0 paused episodes', result.message)
        self.assertEqual(len(provider.requests), 2)
        self.assertTrue(all(json.loads(value) == [] for value in provider.values.values()))

    def test_second_required_endpoint_failure_preserves_both_previous_caches(self):
        provider = FakeCrew([response([watched()]), response([], status=503)])
        before = dict(provider.values)
        result = self.run_job(provider)
        self.assertFalse(result.ok)
        self.assertIn('unavailable', result.message)
        self.assertEqual(provider.values, before)
        self.assertEqual(provider.writes, [])

    def test_partial_pagination_and_missing_count_never_overwrite_cache(self):
        failures = [response([], page=2, pages=2, total=2),
                    response([watched(2)], page=2, pages=2, total=3),
                    response([watched(1)], page=2, pages=2, total=2),
                    None]
        for second in failures:
            with self.subTest(second=second):
                provider = FakeCrew([response([watched(1)], pages=2, total=2), second])
                before = dict(provider.values)
                result = self.run_job(provider)
                self.assertFalse(result.ok)
                self.assertEqual(provider.values, before)
                self.assertEqual(provider.writes, [])

    def test_pagination_bound_stops_without_truncating_cached_history(self):
        provider = FakeCrew([response([watched()], pages=2, total=2)])
        result = self.run_job(provider, max_pages=1)
        self.assertFalse(result.ok)
        self.assertEqual(len(provider.requests), 1)
        self.assertEqual(provider.writes, [])

    def test_no_header_pagination_waits_for_empty_page_instead_of_assuming_short_page_is_last(self):
        provider = FakeCrew([(json.dumps([watched(1)]), {}, 200),
                             (json.dumps([watched(2)]), {}, 200), ('[]', {}, 200),
                             response([])])
        result = self.run_job(provider)
        self.assertTrue(result.ok)
        self.assertEqual(len(provider.requests), 4)
        self.assertIn('2 shows', result.message)

    def test_missing_auth_tracker_and_backoff_do_not_make_requests(self):
        for field, value, expected in [('authorized', False, 'Connect'),
                                       ('tracker', '1', 'Select Trakt'),
                                       ('backoff', True, 'wait')]:
            with self.subTest(field=field):
                provider = FakeCrew()
                setattr(provider, field, value)
                result = self.run_job(provider)
                self.assertFalse(result.ok)
                self.assertIn(expected, result.message)
                self.assertEqual(provider.requests, [])
                self.assertEqual(provider.writes, [])

    def test_cancel_during_inflight_request_stops_next_request_and_preserves_cache(self):
        cancelled = Event()
        def first_reply():
            cancelled.set()
            return response([watched()])
        provider = FakeCrew([first_reply])
        result = self.run_job(provider, cancelled=cancelled.is_set)
        self.assertFalse(result.ok)
        self.assertIn('cancelled', result.message)
        self.assertEqual(len(provider.requests), 1)
        self.assertEqual(provider.writes, [])

    def test_cancel_before_start_does_not_load_crew(self):
        result = CrewProgress(loader=lambda: self.fail('must not load'), cancelled=lambda: True).run()
        self.assertFalse(result.ok)
        self.assertIn('cancelled', result.message)

    def test_cancel_after_last_response_keeps_both_previous_caches(self):
        cancelled = Event()
        def last_reply():
            cancelled.set()
            return response([paused()])
        provider = FakeCrew([response([watched()]), last_reply])
        before = dict(provider.values)
        result = self.run_job(provider, cancelled=cancelled.is_set)
        self.assertFalse(result.ok)
        self.assertEqual(len(provider.requests), 2)
        self.assertEqual(provider.writes, [])
        self.assertEqual(provider.values, before)

    def test_invalid_or_detail_free_payload_is_not_a_zero_result(self):
        missing = watched()
        missing.pop('seasons')
        no_details = watched()
        no_details['seasons'] = []
        cases = [('not json', {}, 200), response([missing]), response([no_details]),
                 response([watched()], pages=0)]
        for reply in cases:
            with self.subTest(reply=reply):
                provider = FakeCrew([reply])
                result = self.run_job(provider)
                self.assertFalse(result.ok)
                self.assertNotIn('0 shows', result.message)
                self.assertEqual(provider.writes, [])

    def test_http_auth_failure_does_not_reauthorize_or_clear_credentials(self):
        provider = FakeCrew([response([], status=401)])
        result = self.run_job(provider)
        self.assertFalse(result.ok)
        self.assertIn('connection needs attention', result.message)
        self.assertEqual(provider.setting_reads, ['tracker.service'])
        self.assertEqual(provider.writes, [])

    def test_silent_cache_write_failure_does_not_claim_success(self):
        provider = FakeCrew([response([watched()]), response([paused()])])
        provider.cache.cache_insert = lambda *args, **kwargs: None
        result = self.run_job(provider)
        self.assertFalse(result.ok)
        self.assertIn('could not be verified', result.message)

    def test_second_cache_storage_failure_is_honestly_partial(self):
        provider = FakeCrew([response([watched()]), response([paused()])])
        def insert(key, value, table=None):
            if key == provider.PLAYBACK_EPISODES_CACHE_KEY:
                raise RuntimeError('A local write failed')
            provider.insert(key, value, table=table)
        provider.cache.cache_insert = insert
        result = self.run_job(provider)
        self.assertFalse(result.ok)
        self.assertTrue(result.changed)
        self.assertNotIn('Previous progress kept', result.message)
        self.assertEqual(json.loads(provider.values[provider.WATCHED_SHOWS_CACHE_KEY]), [watched()])
        self.assertEqual(json.loads(provider.values[provider.PLAYBACK_EPISODES_CACHE_KEY]), ['old episodes'])

    def test_old_module_version_is_rejected_before_import(self):
        addon = SimpleNamespace(getAddonInfo=lambda key: '3.2.28')
        with patch.dict(sys.modules, {'xbmcaddon': SimpleNamespace(Addon=lambda ident: addon)}), \
                patch('crew_ratings.CrewRatings._load') as loader:
            with self.assertRaisesRegex(Exception, 'Update The Crew'):
                load_crew()
            loader.assert_not_called()

    def test_lock_serializes_separate_connections_and_releases_cleanly(self):
        with TemporaryDirectory() as folder:
            first, second = (ProgressLock(Path(folder) / 'sync.lock') for _ in range(2))
            try:
                self.assertTrue(first.acquire())
                self.assertFalse(second.acquire())
                first.release()
                self.assertTrue(second.acquire())
            finally:
                first.release()
                second.release()


class ProgressUITests(unittest.TestCase):
    def test_cancel_closes_modal_while_worker_finishes_and_mutex_remains_held(self):
        import progress_ui
        with TemporaryDirectory() as folder:
            values, notices, observations = {}, [], []
            dialog = SimpleNamespace(create=lambda *args: None,
                                     update=lambda *args: None,
                                     iscanceled=lambda: True,
                                     close=lambda: observations.append('closed'))
            class Job:
                def __init__(self, cancelled, progress):
                    self.cancelled = cancelled
                def run(self):
                    import time
                    for _ in range(100):
                        if self.cancelled():
                            break
                        time.sleep(0.01)
                    other = ProgressLock(Path(folder) / 'progress-sync.lock')
                    held = not other.acquire()
                    other.release()
                    observations.append(('worker', self.cancelled(), held))
                    return SyncResult(False, 'Progress sync cancelled.')
            modules = {
                'xbmc': SimpleNamespace(Monitor=lambda: SimpleNamespace(abortRequested=lambda: False)),
                'xbmcaddon': SimpleNamespace(Addon=lambda ident: SimpleNamespace(getAddonInfo=lambda key: folder)),
                'xbmcgui': SimpleNamespace(Window=lambda ident: SimpleNamespace(setProperty=values.__setitem__),
                                          DialogProgress=lambda: dialog,
                                          Dialog=lambda: SimpleNamespace(notification=lambda *a, **k: notices.append(a))),
                'xbmcvfs': SimpleNamespace(translatePath=lambda path: path),
            }
            with patch.dict(sys.modules, modules), patch.object(progress_ui, 'CrewProgress', Job):
                self.assertFalse(progress_ui.run_sync_progress())
            self.assertEqual(observations, ['closed', ('worker', True, True)])
            self.assertEqual(values[STATUS_PROPERTY], 'Progress sync cancelled.')
            final = ProgressLock(Path(folder) / 'progress-sync.lock')
            self.assertTrue(final.acquire())
            final.release()


if __name__ == '__main__':
    unittest.main()
