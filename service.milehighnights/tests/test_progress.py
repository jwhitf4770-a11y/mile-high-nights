"""Seren handoff checks. No accounts, provider database, HTTP or real Kodi.

SPDX-License-Identifier: GPL-3.0-only
"""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from default import main
from seren_actions import RD_AUTH_COMMAND, SYNC_COMMAND, authorize_realdebrid, require_seren
from seren_progress import RELOAD_PROPERTIES, STATUS_PROPERTY, SYNC_LAUNCHED_MESSAGE, refresh_progress, request_sync


class Addon:
    def __init__(self, version='3.0.81'):
        self.version = version
        self.values = {'realdebrid.enabled': 'false', 'rd.auth': 'unchanged', 'trakt.auth': 'unchanged'}
        self.reads, self.writes = [], []
    def getAddonInfo(self, key):
        if key != 'version':
            raise AssertionError('Only the provider version is needed')
        return self.version
    def getSetting(self, key):
        if key != 'realdebrid.enabled':
            raise AssertionError('Credentials must not be read')
        self.reads.append(key)
        return self.values[key]
    def setSetting(self, key, value):
        if key != 'realdebrid.enabled':
            raise AssertionError('Only the Real-Debrid enable flag may be changed')
        self.writes.append((key, value))
        self.values[key] = value


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.values, self.notices, self.commands = {}, [], []
        self.window = SimpleNamespace(setProperty=self.values.__setitem__)
        self.addon = Addon()

    def request(self, enabled=True, execute=None):
        return request_sync(self.window, lambda ident: self.addon, lambda ident: enabled,
                            execute or self.commands.append, self.notices.append)

    def test_local_refresh_changes_every_bound_key_without_provider_work(self):
        first = refresh_progress(self.window)
        second = refresh_progress(self.window)
        self.assertNotEqual(first, second)
        self.assertTrue(all(self.values[name] == second for name in RELOAD_PROPERTIES))
        self.assertEqual(self.values[STATUS_PROPERTY], 'Home row refresh requested.')

    def test_sync_opens_native_choice_without_claiming_completion(self):
        before = dict(self.addon.values)
        self.assertTrue(self.request())
        self.assertEqual(self.commands, [SYNC_COMMAND])
        self.assertEqual(self.addon.values, before)
        self.assertEqual(self.addon.reads, [])
        self.assertEqual(self.addon.writes, [])
        self.assertEqual(self.values[STATUS_PROPERTY], SYNC_LAUNCHED_MESSAGE)
        self.assertIn('after it finishes', self.values[STATUS_PROPERTY])
        self.assertEqual(self.notices, [])  # No dialog/notification over Seren's UI.
        self.assertFalse(any(key in self.values for key in RELOAD_PROPERTIES))

    def test_missing_or_disabled_seren_does_not_launch(self):
        self.assertFalse(self.request(enabled=False))
        self.assertEqual(self.commands, [])
        self.assertIn('Enable Seren', self.values[STATUS_PROPERTY])

    def test_outdated_or_invalid_seren_does_not_launch(self):
        for version in ('3.0.1', '3.0.62', '3.0.80', '', 'unknown', '3.0'):
            with self.subTest(version=version):
                self.addon.version = version
                self.assertFalse(self.request())
                self.assertIn('3.0.81', self.values[STATUS_PROPERTY])
        self.assertEqual(self.commands, [])

    def test_newer_seren_version_can_open_its_native_sync(self):
        self.addon.version = '3.0.82'
        self.assertTrue(self.request())
        self.assertEqual(self.commands, [SYNC_COMMAND])

    def test_launch_failure_is_reported_without_provider_exception_details(self):
        def failure(command):
            raise RuntimeError('private account data must not be displayed')
        self.assertFalse(self.request(execute=failure))
        self.assertEqual(self.values[STATUS_PROPERTY], 'Seren sync could not open.')
        self.assertNotIn('private', ' '.join(self.notices))

    def test_disabled_seren_is_rejected_before_reading_the_addon(self):
        with self.assertRaisesRegex(RuntimeError, 'Enable Seren'):
            require_seren(lambda ident: self.fail('must not read addon'), lambda ident: False)

    def test_explicit_dispatch_keeps_refresh_and_sync_separate(self):
        modules = {
            'xbmc': SimpleNamespace(), 'xbmcaddon': SimpleNamespace(),
            'xbmcgui': SimpleNamespace(Window=lambda ident: self.window,
                                      Dialog=lambda: SimpleNamespace(notification=lambda *a, **k: None)),
        }
        with patch.dict(sys.modules, modules), patch('progress_ui.run_sync_progress', return_value=True) as sync:
            self.assertTrue(main(['action=refresh_progress']))
            sync.assert_not_called()
            self.assertTrue(main(['action=sync_progress']))
            sync.assert_called_once_with()

    def test_kodi_adapter_uses_enabled_state_and_only_native_sync_command(self):
        import progress_ui
        checks = []
        def visible(condition):
            checks.append(condition)
            return condition == 'System.AddonIsEnabled(plugin.video.seren)'
        modules = {
            'xbmc': SimpleNamespace(getCondVisibility=visible, executebuiltin=self.commands.append),
            'xbmcaddon': SimpleNamespace(Addon=lambda ident: self.addon),
            'xbmcgui': SimpleNamespace(Window=lambda ident: self.window,
                                      Dialog=lambda: SimpleNamespace(
                                          notification=lambda *a, **k: self.notices.append(a))),
        }
        with patch.dict(sys.modules, modules):
            self.assertTrue(progress_ui.run_sync_progress())
        self.assertEqual(self.commands, [SYNC_COMMAND])
        self.assertEqual(checks, ['System.AddonIsEnabled(plugin.video.seren)'])


class RealDebridTests(unittest.TestCase):
    def setUp(self):
        self.addon = Addon()
        self.notices, self.commands = [], []

    def authorize(self, enabled=True, execute=None):
        return authorize_realdebrid(lambda ident: self.addon, lambda ident: enabled,
                                    execute or self.commands.append, self.notices.append)

    def test_explicit_auth_sets_only_enable_flag_then_opens_seren(self):
        self.assertTrue(self.authorize())
        self.assertEqual(self.commands, [RD_AUTH_COMMAND])
        self.assertEqual(self.addon.values, {'realdebrid.enabled': 'true',
                                            'rd.auth': 'unchanged', 'trakt.auth': 'unchanged'})
        self.assertEqual(self.addon.writes, [('realdebrid.enabled', 'true')])
        self.assertEqual(self.notices, [])

    def test_existing_enabled_state_and_authorization_are_preserved(self):
        self.addon.values['realdebrid.enabled'] = 'true'
        self.assertTrue(self.authorize())
        self.assertEqual(self.addon.values['rd.auth'], 'unchanged')
        self.assertEqual(self.addon.values['realdebrid.enabled'], 'true')

    def test_launch_failure_restores_enable_flag_and_hides_exception_details(self):
        def failure(command):
            raise RuntimeError('private account data')
        self.assertFalse(self.authorize(execute=failure))
        self.assertEqual(self.addon.values['realdebrid.enabled'], 'false')
        self.assertEqual(self.addon.values['rd.auth'], 'unchanged')
        self.assertEqual(self.notices, ['Seren authorization could not open.'])

    def test_disabled_or_old_seren_leaves_settings_unchanged(self):
        self.assertFalse(self.authorize(enabled=False))
        self.addon.version = '3.0.62'
        self.assertFalse(self.authorize())
        self.assertEqual(self.addon.writes, [])
        self.assertEqual(self.commands, [])

    def test_unsaved_enable_flag_prevents_authorization_launch(self):
        self.addon.setSetting = lambda key, value: None
        self.assertFalse(self.authorize())
        self.assertEqual(self.commands, [])
        self.assertIn('Could not enable', self.notices[-1])

    def test_explicit_auth_dispatch_uses_wrapper(self):
        modules = {
            'xbmc': SimpleNamespace(getCondVisibility=lambda condition: True,
                                    executebuiltin=self.commands.append),
            'xbmcaddon': SimpleNamespace(Addon=lambda ident: self.addon),
            'xbmcgui': SimpleNamespace(Dialog=lambda: SimpleNamespace(
                notification=lambda *a, **k: self.notices.append(a))),
        }
        with patch.dict(sys.modules, modules):
            self.assertTrue(main(['action=authorize_realdebrid']))
        self.assertEqual(self.commands, [RD_AUTH_COMMAND])


if __name__ == '__main__':
    unittest.main()
