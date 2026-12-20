"""Warm-up scheduling checks. No Kodi, Seren, accounts or network.

SPDX-License-Identifier: GPL-3.0-only
"""

import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mhn_warmup as w
from mhn_warmup import WarmupScheduler, interval_seconds, playback_refresh_properties


class Clock:
    def __init__(self):
        self.now = 1000.0
    def __call__(self):
        return self.now


def make(fetch=None, busy=False, enabled=True, minutes=30, routes=w.WARM_ROUTES):
    clock = Clock()
    state = {'busy': busy, 'enabled': enabled}
    calls = []

    def default_fetch(route):
        calls.append(route)
        return True

    scheduler = WarmupScheduler(clock, lambda: state['busy'], lambda: state['enabled'],
                                fetch or default_fetch, minutes, routes)
    return scheduler, clock, state, calls


def run_round(scheduler, clock, limit=50):
    """Tick until the scheduler goes idle again; returns the routes it opened."""
    seen = []
    for _ in range(limit):
        route = scheduler.tick()
        if route:
            seen.append(route)
        elif not scheduler.pending:
            break
        clock.now += w.ROUTE_GAP + 0.1
    return seen


class WarmupTests(unittest.TestCase):
    def test_waits_for_startup_delay(self):
        s, clock, _, calls = make()
        self.assertIsNone(s.tick())
        clock.now += w.STARTUP_DELAY - 1
        self.assertIsNone(s.tick())
        clock.now += 2
        self.assertIsNotNone(s.tick())
        self.assertEqual(len(calls), 1)

    def test_round_opens_every_route_once_with_gaps(self):
        s, clock, _, calls = make()
        clock.now += w.STARTUP_DELAY + 1
        first = s.tick()
        self.assertIsNone(s.tick())  # still inside the gap between pages
        clock.now += w.ROUTE_GAP + 0.1
        seen = [first] + run_round(s, clock)
        self.assertEqual(seen, list(w.WARM_ROUTES))
        self.assertEqual(calls, list(w.WARM_ROUTES))

    def test_next_round_after_interval_not_before(self):
        s, clock, _, calls = make(minutes=30)
        clock.now += w.STARTUP_DELAY + 1
        run_round(s, clock)
        done = len(calls)
        clock.now += 29 * 60
        self.assertIsNone(s.tick())
        clock.now += 2 * 60
        self.assertIsNotNone(s.tick())
        self.assertGreater(len(calls), done)

    def test_never_runs_while_playing_or_dialog_open(self):
        s, clock, state, calls = make(busy=True)
        clock.now += w.STARTUP_DELAY + 10
        for _ in range(5):
            self.assertIsNone(s.tick())
            clock.now += 10
        self.assertEqual(calls, [])
        state['busy'] = False
        self.assertIsNotNone(s.tick())

    def test_disabled_does_nothing(self):
        s, clock, _, calls = make(enabled=False)
        clock.now += 10 * 3600
        self.assertIsNone(s.tick())
        self.assertEqual(calls, [])

    def test_stops_midround_when_playback_starts(self):
        s, clock, state, calls = make()
        clock.now += w.STARTUP_DELAY + 1
        s.tick()
        state['busy'] = True
        clock.now += w.ROUTE_GAP + 1
        self.assertIsNone(s.tick())
        self.assertEqual(len(calls), 1)
        state['busy'] = False
        self.assertIsNotNone(s.tick())  # resumes the same round

    def test_failures_back_off_and_success_recovers(self):
        ok = {'value': False}
        s, clock, _, _ = make(fetch=lambda route: ok['value'], minutes=15)
        clock.now += w.STARTUP_DELAY + 1
        run_round(s, clock)
        self.assertEqual(s.delay, 30 * 60.0)
        clock.now = s.next_round + 1
        run_round(s, clock)
        self.assertEqual(s.delay, 60 * 60.0)
        ok['value'] = True
        clock.now = s.next_round + 1
        run_round(s, clock)
        self.assertEqual(s.delay, 15 * 60.0)

    def test_backoff_is_capped(self):
        s, clock, _, _ = make(fetch=lambda route: False, minutes=120)
        clock.now += w.STARTUP_DELAY + 1
        for _ in range(8):
            run_round(s, clock)
            clock.now = s.next_round + 1
        self.assertEqual(s.delay, w.MAX_BACKOFF)

    def test_exception_in_fetch_counts_as_failure_not_crash(self):
        def boom(route):
            raise RuntimeError('seren unavailable')
        s, clock, _, _ = make(fetch=boom, routes=w.WARM_ROUTES[:2])
        clock.now += w.STARTUP_DELAY + 1
        self.assertEqual(len(run_round(s, clock)), 2)
        self.assertGreater(s.delay, s.base)

    def test_interval_values(self):
        self.assertEqual(interval_seconds('15'), 900.0)
        self.assertEqual(interval_seconds(120), 7200.0)
        for bad in (None, 'abc', 0, 7, -5, '1'):
            self.assertEqual(interval_seconds(bad), 1800.0)

    def test_routes_are_public_seren_pages_without_reload_or_credentials(self):
        for route in w.WARM_ROUTES:
            self.assertTrue(route.startswith('plugin://plugin.video.seren/?action='))
            self.assertNotIn('reload', route)
            self.assertNotIn('token', route.lower())

    def test_directory_request_is_a_small_read_only_listing(self):
        request = json.loads(w.get_directory_request(w.WARM_ROUTES[0]))
        self.assertEqual(request['method'], 'Files.GetDirectory')
        self.assertEqual(request['params']['limits'], {'start': 0, 'end': 1})

    def test_playback_refresh_targets_the_right_row(self):
        self.assertEqual(playback_refresh_properties({'item': {'type': 'episode'}}), (w.EPISODE_SIGNAL,))
        self.assertEqual(playback_refresh_properties({'item': {'type': 'movie'}}), (w.MOVIE_SIGNAL,))
        both = (w.EPISODE_SIGNAL, w.MOVIE_SIGNAL)
        self.assertEqual(playback_refresh_properties({'item': {'type': 'unknown'}}), both)
        self.assertEqual(playback_refresh_properties({}), both)
        self.assertEqual(playback_refresh_properties(None), both)
        self.assertEqual(playback_refresh_properties('junk'), ())


if __name__ == '__main__':
    unittest.main()
