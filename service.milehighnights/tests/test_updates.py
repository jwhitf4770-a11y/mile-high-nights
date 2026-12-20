import json
import unittest
from unittest.mock import Mock

from mhn_updates import AUTO_INSTALL, run_launch_update


class Kodi:
    def __init__(self, value):
        self.value = value
        self.calls = []
        self.builtins = []

    def executeJSONRPC(self, request):
        call = json.loads(request)
        self.calls.append(call)
        if call['method'] == 'Settings.GetSettingValue':
            return json.dumps({'result': {'value': self.value}})
        return json.dumps({'result': True})

    def executebuiltin(self, command):
        self.builtins.append(command)


class LaunchUpdateTests(unittest.TestCase):
    def monitor(self, aborted=False):
        monitor = Mock()
        monitor.waitForAbort.return_value = aborted
        return monitor

    def test_turns_on_automatic_installs_and_refreshes_repositories(self):
        kodi, notify = Kodi(1), Mock()
        self.assertTrue(run_launch_update(kodi, self.monitor(), notify, delay=1))
        setter = [c for c in kodi.calls if c['method'] == 'Settings.SetSettingValue']
        self.assertEqual(setter[0]['params'], {'setting': 'general.addonupdates', 'value': AUTO_INSTALL})
        self.assertEqual(kodi.builtins, ['UpdateAddonRepos'])
        notify.assert_called_once()

    def test_leaves_the_setting_alone_when_already_automatic(self):
        kodi = Kodi(AUTO_INSTALL)
        run_launch_update(kodi, self.monitor(), Mock(), delay=1)
        self.assertEqual([c['method'] for c in kodi.calls], ['Settings.GetSettingValue'])
        self.assertEqual(kodi.builtins, ['UpdateAddonRepos'])

    def test_does_nothing_when_kodi_quits_or_the_setting_is_off(self):
        kodi = Kodi(1)
        self.assertFalse(run_launch_update(kodi, self.monitor(True), Mock(), delay=1))
        self.assertFalse(run_launch_update(kodi, self.monitor(), Mock(), delay=1, enabled=lambda: False))
        self.assertEqual(kodi.builtins, [])
        self.assertEqual(kodi.calls, [])


if __name__ == '__main__':
    unittest.main()
