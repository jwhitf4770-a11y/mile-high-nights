"""Injected installed-file checks; never read a user's real Kodi profile.

SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from resources.lib.setup_core import COMPANION, SKIN, TRAKT
from resources.lib.skin_diagnostics import skin_file_report


MANIFEST = '''<addon id="skin.whitfieldcinema" version="0.5.0">
<requires><import addon="xbmc.gui" version="5.17.0"/>
<import addon="script.trakt" version="3.9.0"/>
<import addon="service.milehighnights" version="1.2.0"/></requires>
<extension point="xbmc.gui.skin"><res folder="xml" default="true"/></extension>
</addon>'''
ROOT = "/installed/skin.whitfieldcinema"


class File:
    def __init__(self, data):
        self.data = data
        self.closed = False

    def read(self, maximum):
        return self.data[:maximum]

    def close(self):
        self.closed = True


class Vfs:
    def __init__(self, manifest=MANIFEST):
        self.files = {ROOT + "/addon.xml": manifest}
        self.present = set(self.files) | {ROOT + "/xml/" + name for name in ("Home.xml", "Font.xml", "Includes.xml")}
        self.reads = []
        self.checks = []
        self.handles = []

    def translatePath(self, path):
        return path

    def exists(self, path):
        self.checks.append(path)
        return path in self.present

    def File(self, path, mode):
        if mode != "r":
            raise AssertionError("Diagnostic attempted a write")
        self.reads.append(path)
        handle = File(self.files[path])
        self.handles.append(handle)
        return handle


class SkinDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.backend = Mock()
        self.backend.kodi_major.return_value = 21
        self.backend.active_skin.return_value = "skin.estuary"
        self.addons = {
            SKIN.addonid: {"version": "0.5.0", "enabled": True},
            TRAKT.addonid: {"version": "3.9.0", "enabled": True},
            COMPANION.addonid: {"version": "1.2.0", "enabled": True},
        }
        self.backend.addon.side_effect = lambda ident: self.addons.get(ident)
        self.vfs = Vfs()
        self.installed = Mock()
        self.installed.getAddonInfo.return_value = ROOT
        self.gui = Mock()
        self.gui.getAddonInfo.return_value = "5.17.0"
        self.factory = Mock(side_effect=lambda ident: {
            SKIN.addonid: self.installed, "xbmc.gui": self.gui,
        }[ident])

    def report(self):
        return skin_file_report(self.backend, self.factory, self.vfs)

    def test_complete_file_set_reports_configuration_without_claiming_activation(self):
        self.backend.active_skin.return_value = SKIN.addonid
        result = self.report()
        self.assertIn("Configured skin: skin.whitfieldcinema", result)
        self.assertIn("Live skin loading: not independently verified by this check", result)
        self.assertIn("Declared skin files and dependency versions passed", result)
        self.assertNotIn("Actually loaded skin", result)
        self.assertNotIn("not the configured skin", result)
        self.assertIn("failure remains unconfirmed", result)
        self.assertEqual(self.vfs.reads, [ROOT + "/addon.xml"])
        self.assertTrue(all(handle.closed for handle in self.vfs.handles))
        self.assertEqual([call.args[0] for call in self.factory.call_args_list],
                         [SKIN.addonid, "xbmc.gui"])
        self.installed.getAddonInfo.assert_called_once_with("path")
        self.gui.getAddonInfo.assert_called_once_with("version")
        self.assertIn("Kodi GUI: 5.17.0; enabled; minimum 5.17.0", result)
        self.assertEqual([call.args[0] for call in self.backend.addon.call_args_list],
                         [SKIN.addonid, TRAKT.addonid, COMPANION.addonid])

    def test_missing_home_is_explicit_but_does_not_claim_confirmed_root_cause(self):
        self.vfs.present.remove(ROOT + "/xml/Home.xml")
        result = self.report()
        self.assertIn("xml/Home.xml: MISSING", result)
        self.assertIn("The installed xml/Home.xml is missing.", result)
        self.assertNotIn("passed these checks", result)
        self.assertIn("failure remains unconfirmed", result)

    def test_absent_skin_does_not_open_any_files(self):
        del self.addons[SKIN.addonid]
        result = self.report()
        self.assertIn("Installed Mile High Nights: Not installed", result)
        self.factory.assert_called_once_with("xbmc.gui")
        self.assertEqual(self.vfs.reads, [])

    def test_invalid_manifest_is_reported_and_handle_is_closed(self):
        self.vfs.files[ROOT + "/addon.xml"] = "<addon"
        result = self.report()
        self.assertIn("XML could not be read", result)
        self.assertTrue(self.vfs.handles[0].closed)
        self.assertFalse(any(path.endswith("Home.xml") for path in self.vfs.checks))

    def test_version_mismatch_disabled_or_old_dependencies_are_readable(self):
        self.addons[SKIN.addonid]["version"] = "0.4.1"
        self.addons[TRAKT.addonid]["enabled"] = False
        self.addons[COMPANION.addonid]["version"] = "1.0.0"
        result = self.report()
        self.assertIn("manifest version differs", result)
        self.assertIn("below this setup's required version", result)
        self.assertIn("Trakt: 3.9.0; disabled", result)
        self.assertIn("Companion: 1.0.0; enabled; minimum 1.2.0 — update needed", result)

    def test_unsafe_resolution_folder_is_not_followed_outside_installed_addon(self):
        self.vfs.files[ROOT + "/addon.xml"] = MANIFEST.replace('folder="xml"', 'folder="../userdata"')
        result = self.report()
        self.assertIn("could not be checked safely", result)
        self.assertEqual(self.vfs.checks, [ROOT + "/addon.xml"])
        self.assertEqual(self.vfs.reads, [ROOT + "/addon.xml"])

    def test_read_error_does_not_expose_exception_text(self):
        self.factory.side_effect = RuntimeError("private-account-detail")
        result = self.report()
        self.assertIn("could not complete", result)
        self.assertNotIn("private-account-detail", result)


if __name__ == "__main__":
    unittest.main()
