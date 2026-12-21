import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mhn_seren import SEREN_SETTINGS, apply_seren_playback  # noqa: E402


class Monitor:
    def __init__(self, abort=False):
        self.abort = abort

    def waitForAbort(self, _delay):
        return self.abort


class Addon:
    def __init__(self):
        self.values = {}

    def setSetting(self, key, value):
        self.values[key] = value


class SerenPlaybackTests(unittest.TestCase):
    def run_it(self, addon=None, done=False, abort=False):
        marks = []

        def get_addon(_id):
            if addon is None:
                raise RuntimeError('not installed')
            return addon
        result = apply_seren_playback(get_addon, Monitor(abort), lambda: done, lambda: marks.append(1), delay=0)
        return result, marks

    def test_sets_auto_play_and_skip_source_once(self):
        addon = Addon()
        result, marks = self.run_it(addon)
        self.assertTrue(result)
        self.assertEqual(marks, [1])
        self.assertEqual(addon.values, dict(SEREN_SETTINGS))
        self.assertEqual(addon.values['general.resolvefailurehandling'], '0')

    def test_does_not_override_after_first_time(self):
        addon = Addon()
        result, marks = self.run_it(addon, done=True)
        self.assertFalse(result)
        self.assertEqual((addon.values, marks), ({}, []))

    def test_waits_for_seren_without_marking_done(self):
        result, marks = self.run_it(None)
        self.assertFalse(result)
        self.assertEqual(marks, [])

    def test_stops_when_kodi_closes(self):
        addon = Addon()
        result, _ = self.run_it(addon, abort=True)
        self.assertFalse(result)
        self.assertEqual(addon.values, {})


if __name__ == '__main__':
    unittest.main()
