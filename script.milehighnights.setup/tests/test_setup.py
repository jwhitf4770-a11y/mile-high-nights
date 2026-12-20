"""Meaningful setup state-machine tests; no Kodi/add-on/network execution.

SPDX-License-Identifier: GPL-3.0-only
"""
import copy
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from resources.lib.setup_core import (
    COMPANION, CREW, CREW_MODULE, CREW_REPOSITORY, OWN_REPOSITORY, REQUIREMENTS,
    RESOLVEURL, SKIN, STATUS_REQUIREMENTS, TRAKT, Report, SetupController,
    version_at_least,
)


def addon(requirement, **overrides):
    value = {"addonid": requirement.addonid, "name": requirement.name,
             "version": requirement.minimum, "enabled": True}
    value.update(overrides)
    return value


class Backend:
    def __init__(self):
        self.installed = {r.addonid: addon(r) for r in STATUS_REQUIREMENTS}
        self.catalog = {r.addonid: addon(r) for r in REQUIREMENTS}
        self.installs = []
        self.enables = []
        self.refreshes = 0
        self.major = 21
        self.clock = 0
        self.abort_at = None
        self.cancel_install = None
        self.fail_enable = None
        self.on_catalog = None
        self.on_install = None
        self.skin = "skin.estuary"
        self.skin_change_at = None
        self.skin_accept = True
        self.skin_rollback = False
        self.skin_reads = []
        self.modal = False
        self.update_preference = 2

    def kodi_major(self):
        return self.major

    def addon(self, addonid):
        value = self.installed.get(addonid)
        return copy.deepcopy(value) if value else None

    def available_addons(self):
        if self.on_catalog:
            self.on_catalog(self)
        return [copy.deepcopy(value) for key, value in self.catalog.items() if key not in self.installed]

    def install_addon(self, addonid):
        self.installs.append(addonid)
        if addonid != self.cancel_install:
            self.installed[addonid] = copy.deepcopy(self.catalog[addonid])
        if self.on_install:
            self.on_install(self, addonid)

    def enable_addon(self, addonid):
        self.enables.append(addonid)
        if addonid != self.fail_enable:
            self.installed[addonid]["enabled"] = True

    def refresh_repositories(self):
        self.refreshes += 1

    def monotonic(self):
        return self.clock

    def abort_requested(self):
        return self.abort_at is not None and self.clock >= self.abort_at

    def wait_for_abort(self, seconds):
        self.clock += seconds
        return self.abort_requested()

    def native_dialog_open(self):
        return self.modal

    def update_mode(self):
        return self.update_preference

    def active_skin(self):
        self.skin_reads.append((self.clock, self.skin_change_at))
        if self.skin_change_at is not None and self.skin_rollback and self.clock - self.skin_change_at >= 10:
            self.skin = "skin.estuary"
        return self.skin

    def set_skin(self, addonid):
        if not self.skin_accept:
            return False
        self.skin_change_at = self.clock
        self.skin = addonid
        return True


class Progress:
    def __init__(self, backend, cancel_at=None):
        self.backend = backend
        self.cancel_at = cancel_at
        self.is_open = False

    def open(self, message):
        self.is_open = True

    def update(self, percent, message):
        pass

    def cancelled(self):
        return self.cancel_at is not None and self.backend.clock >= self.cancel_at

    def close(self):
        self.is_open = False


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.backend = Backend()
        self.progress = Progress(self.backend)
        self.controller = SetupController(self.backend, self.progress)

    def test_missing_crew_installs_even_with_trakt_present(self):
        del self.backend.installed[CREW.addonid]
        report = self.controller.run()
        self.assertEqual(report.code, "ready")
        self.assertEqual(self.backend.installs, [CREW.addonid])
        self.assertIn(TRAKT.addonid, self.backend.installed)

    def test_fresh_sequence_installs_missing_dependencies_in_order(self):
        self.backend.installed = {OWN_REPOSITORY.addonid: addon(OWN_REPOSITORY)}
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, [r.addonid for r in REQUIREMENTS])
        self.assertEqual(self.backend.refreshes, 2)

    def test_transitive_crew_dependencies_are_verified_not_reinstalled(self):
        for requirement in (CREW, CREW_MODULE, RESOLVEURL):
            del self.backend.installed[requirement.addonid]
        def native_dependencies(backend, addonid):
            if addonid == CREW.addonid:
                for requirement in (CREW_MODULE, RESOLVEURL):
                    backend.installed[requirement.addonid] = addon(requirement)
        self.backend.on_install = native_dependencies
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, [CREW.addonid])

    def test_cancelled_native_install_stops_before_other_addons(self):
        for requirement in (CREW, TRAKT):
            del self.backend.installed[requirement.addonid]
        self.backend.cancel_install = CREW.addonid
        report = self.controller.run()
        self.assertEqual(report.code, "install_incomplete")
        self.assertIn("canceled or failed", report.message)
        self.assertEqual(self.backend.installs, [CREW.addonid])
        self.assertFalse(self.progress.is_open)

    def test_native_install_exception_is_not_reported_as_success(self):
        del self.backend.installed[CREW.addonid]
        self.backend.install_addon = Mock(side_effect=RuntimeError("native failure"))
        self.assertEqual(self.controller.run().code, "kodi_error")

    def test_progress_closed_before_native_install(self):
        del self.backend.installed[CREW.addonid]
        self.backend.on_install = lambda backend, addonid: self.assertFalse(self.progress.is_open)
        self.assertTrue(self.controller.run().ok)

    def test_disabled_existing_addon_is_enabled_and_verified(self):
        self.backend.installed[CREW.addonid]["enabled"] = False
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.enables, [CREW.addonid])
        self.assertEqual(self.backend.installs, [])

    def test_enable_failure_stops_setup(self):
        self.backend.installed[CREW.addonid]["enabled"] = False
        self.backend.fail_enable = CREW.addonid
        self.assertEqual(self.controller.run().code, "enable_failed")
        self.assertEqual(self.backend.installs, [])

    def test_old_existing_addon_needs_update_without_installaddon(self):
        self.backend.installed[CREW.addonid]["version"] = "3.1.0"
        report = self.controller.run()
        self.assertEqual(report.code, "needs_update")
        self.assertEqual(report.requirement, CREW)
        self.assertEqual(self.backend.installs, [])
        self.assertEqual(self.backend.update_preference, 2)

    def test_catalog_wait_is_bounded_and_does_not_install_unknown_addon(self):
        del self.backend.installed[CREW.addonid]
        del self.backend.catalog[CREW.addonid]
        self.assertEqual(self.controller.run().code, "catalog_timeout")
        self.assertEqual(self.backend.clock, 60)
        self.assertEqual(self.backend.installs, [])

    def test_catalog_old_version_does_not_satisfy_minimum(self):
        del self.backend.installed[CREW.addonid]
        self.backend.catalog[CREW.addonid]["version"] = "3.0.0"
        self.assertEqual(self.controller.run().code, "catalog_timeout")
        self.assertEqual(self.backend.installs, [])

    def test_catalog_wait_can_be_canceled(self):
        del self.backend.installed[CREW.addonid]
        del self.backend.catalog[CREW.addonid]
        self.progress.cancel_at = 2
        self.assertEqual(self.controller.run().code, "cancelled")
        self.assertEqual(self.backend.clock, 2)

    def test_shutdown_during_catalog_wait_stops(self):
        del self.backend.installed[CREW.addonid]
        del self.backend.catalog[CREW.addonid]
        self.backend.abort_at = 1
        self.assertEqual(self.controller.run().code, "cancelled")
        self.assertEqual(self.backend.installs, [])

    def test_background_install_during_catalog_wait_is_not_reinstalled(self):
        del self.backend.installed[CREW.addonid]
        def concurrent_install(backend):
            backend.installed[CREW.addonid] = addon(CREW)
        self.backend.on_catalog = concurrent_install
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, [])

    def test_wrong_kodi_major_has_no_setup_side_effects(self):
        self.backend.major = 22
        self.assertEqual(self.controller.run().code, "unsupported_kodi")
        self.assertEqual(self.backend.installs, [])
        self.assertEqual(self.backend.enables, [])
        self.assertEqual(self.backend.refreshes, 0)

    def test_missing_own_repository_has_clear_prerequisite(self):
        del self.backend.installed[OWN_REPOSITORY.addonid]
        report = self.controller.run()
        self.assertEqual(report.code, "missing_repository")
        self.assertIn("Repository first", report.message)
        self.assertEqual(self.backend.installs, [])

    def test_first_run_auth_dialog_pauses_setup(self):
        del self.backend.installed[TRAKT.addonid]
        del self.backend.installed[COMPANION.addonid]
        self.backend.on_install = lambda backend, addonid: setattr(backend, "modal", True)
        self.assertEqual(self.controller.run().code, "native_dialog_active")
        self.assertEqual(self.backend.installs, [TRAKT.addonid])

    def test_skin_activation_waits_then_reports_confirmed_state(self):
        self.assertEqual(self.controller.activate_skin().code, "skin_active")
        self.assertGreaterEqual(self.backend.clock, 12)
        after_change_reads = [clock - change for clock, change in self.backend.skin_reads if change is not None]
        self.assertTrue(after_change_reads)
        self.assertTrue(all(elapsed >= 12 for elapsed in after_change_reads))

    def test_skin_reverts_without_keep_and_is_not_success(self):
        self.backend.skin_rollback = True
        report = self.controller.activate_skin()
        self.assertEqual(report.code, "skin_reverted")
        self.assertFalse(report.ok)

    def test_delayed_skin_modal_is_not_covered_or_declared_successful(self):
        original_set_skin = self.backend.set_skin
        def delayed_keep(addonid):
            result = original_set_skin(addonid)
            self.backend.modal = True
            return result
        self.backend.set_skin = delayed_keep
        report = self.controller.activate_skin()
        self.assertEqual(report.code, "native_dialog_active")
        self.assertFalse(report.ok)
        self.assertEqual(len(self.backend.skin_reads), 1)

    def test_already_active_skin_reports_observed_state_without_change(self):
        self.backend.skin = SKIN.addonid
        self.assertEqual(self.controller.activate_skin().code, "skin_active")
        self.assertIsNone(self.backend.skin_change_at)

    def test_rejected_skin_change_is_not_success(self):
        self.backend.skin_accept = False
        self.assertEqual(self.controller.activate_skin().code, "skin_change_failed")

    def test_status_is_read_only_and_does_not_claim_authorization(self):
        before = copy.deepcopy(self.backend.installed)
        result = self.controller.status_text()
        self.assertIn("Account authorization: not verified", result)
        self.assertIn("not a claim that they are the latest", result)
        self.assertEqual(self.backend.installed, before)
        self.assertEqual(self.backend.installs, [])
        self.assertEqual(self.backend.refreshes, 0)

    def test_version_release_and_prerelease_cases(self):
        for version in ("3.9", "3.9.0", "3.9.0+omega.1", "3.10.0"):
            self.assertTrue(version_at_least(version, "3.9.0"), version)
        for version in ("3.8.9", "3.9.0~beta1", "3.9.0-rc1", "unknown", "3.9.0unknown"):
            self.assertFalse(version_at_least(version, "3.9.0"), version)


class NativeUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xbmc = types.SimpleNamespace(executebuiltin=Mock(), getCondVisibility=Mock(return_value=False))
        spec = importlib.util.spec_from_file_location("mhn_setup_native_ui", Path(__file__).resolve().parents[1] / "default.py")
        cls.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"xbmc": cls.xbmc, "xbmcgui": types.SimpleNamespace()}):
            spec.loader.exec_module(cls.module)

    def setUp(self):
        self.xbmc.executebuiltin.reset_mock()
        self.dialog = Mock()
        self.dialog.yesno.return_value = True

    def test_auth_handoff_exits_without_claiming_connected(self):
        backend = Backend()
        command = "RunScript(script.trakt,action=auth_info)"
        self.assertTrue(self.module.launch_account_action(backend, self.dialog, (TRAKT,), "Finish Trakt, then reopen setup.", command))
        self.xbmc.executebuiltin.assert_called_once_with(command, True)
        self.dialog.ok.assert_called_once()

    def test_delayed_keep_handoff_does_not_show_ok_dialog(self):
        controller = Mock()
        controller.activate_skin.return_value = Report("native_dialog_active", "Paused")
        self.assertTrue(self.module.activate(controller, self.dialog))
        self.dialog.ok.assert_not_called()

    def test_ready_result_propagates_native_activation_exit(self):
        controller = Mock()
        controller.activate_skin.return_value = Report("native_dialog_active", "Paused")
        self.assertTrue(self.module.show_setup_result(Report("ready", "Ready"), controller, Backend(), self.dialog))
        self.dialog.ok.assert_called_once_with(self.module.TITLE, "Ready")

    def test_native_dialog_pause_never_covers_addon_auth(self):
        report = Report("native_dialog_active", "Paused")
        self.assertTrue(self.module.show_setup_result(report, Mock(), Backend(), self.dialog))
        self.dialog.ok.assert_not_called()
        self.dialog.yesno.assert_not_called()

    def test_updates_open_native_window_and_preserve_never_check_setting(self):
        backend = Backend()
        self.module.open_updates(backend)
        self.assertEqual(backend.update_preference, 2)
        self.assertEqual(backend.refreshes, 1)
        self.xbmc.executebuiltin.assert_called_once_with("ActivateWindow(addonbrowser,addons://outdated/,return)")

    def test_main_direct_activation_exits_for_native_keep_dialog(self):
        backend = Backend()
        controller = Mock()
        controller.activate_skin.return_value = Report("native_dialog_active", "Paused")
        self.dialog.select.return_value = 6
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module, "SetupController", return_value=controller), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        self.dialog.select.assert_called_once()
        self.dialog.ok.assert_not_called()

    def test_main_does_not_overlay_an_existing_native_modal(self):
        backend = Backend()
        backend.modal = True
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        self.dialog.select.assert_not_called()
        self.dialog.ok.assert_not_called()


if __name__ == "__main__":
    unittest.main()
