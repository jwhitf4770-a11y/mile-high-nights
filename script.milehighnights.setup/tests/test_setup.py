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
    ADULT_REPOSITORY, COMPANION, CUMINATION, SEREN, SEREN_CONTEXT, SEREN_REPOSITORY, OWN_REPOSITORY, REQUIREMENTS,
    SKIN, SPORTS_REPOSITORY, SPORT_HD, STATUS_REQUIREMENTS, TRAKT, Report, SetupController,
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
        self.lookups = []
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
        self.lookups.append(addonid)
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

    def test_missing_seren_installs_even_with_trakt_present(self):
        del self.backend.installed[SEREN.addonid]
        report = self.controller.run()
        self.assertEqual(report.code, "ready")
        self.assertEqual(self.backend.installs, [SEREN.addonid])
        self.assertIn(TRAKT.addonid, self.backend.installed)

    def test_fresh_sequence_installs_missing_dependencies_in_order(self):
        self.backend.installed = {OWN_REPOSITORY.addonid: addon(OWN_REPOSITORY)}
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, [r.addonid for r in REQUIREMENTS])
        self.assertEqual(self.backend.refreshes, 4)

    def test_transitive_seren_dependencies_are_verified_not_reinstalled(self):
        for requirement in (SEREN, SEREN_CONTEXT):
            del self.backend.installed[requirement.addonid]
        def native_dependencies(backend, addonid):
            if addonid == SEREN.addonid:
                for requirement in (SEREN_CONTEXT,):
                    backend.installed[requirement.addonid] = addon(requirement)
        self.backend.on_install = native_dependencies
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, [SEREN.addonid])

    def test_seren_migration_does_not_require_or_change_legacy_addons(self):
        legacy = {
            "repository.thecrew": {"version": "0.3.0", "enabled": False},
            "plugin.video.thecrew": {"version": "3.1.0", "enabled": True},
            "script.module.thecrew": {"version": "3.1.0", "enabled": True},
            "script.module.resolveurl": {"version": "5.0.0", "enabled": False},
        }
        self.backend.installed.update(copy.deepcopy(legacy))
        del self.backend.installed[SEREN.addonid]
        self.assertTrue(self.controller.run().ok)
        self.assertEqual({ident: self.backend.installed[ident] for ident in legacy}, legacy)
        self.assertFalse(set(legacy).intersection(self.backend.lookups))
        self.assertEqual(self.backend.installs, [SEREN.addonid])
        self.assertEqual(self.backend.enables, [])
        self.assertEqual([requirement.addonid for requirement in REQUIREMENTS], [
            "repository.seren.maintained", "plugin.video.seren", "context.seren",
            "repository.bugatsinho", "plugin.video.sporthdme",
            "repository.dobbelina", "plugin.video.cumination",
            "script.trakt", "service.milehighnights", "skin.whitfieldcinema",
        ])

    def test_seren_catalog_is_refreshed_after_repository_installation(self):
        del self.backend.installed[SEREN_REPOSITORY.addonid]
        del self.backend.installed[SEREN.addonid]
        del self.backend.catalog[SEREN.addonid]

        def publish_seren_after_refresh(backend):
            if SEREN_REPOSITORY.addonid in backend.installed and backend.refreshes >= 2:
                backend.catalog[SEREN.addonid] = addon(SEREN)

        self.backend.on_catalog = publish_seren_after_refresh
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, [SEREN_REPOSITORY.addonid, SEREN.addonid])

    def test_old_required_seren_context_menu_stops_setup(self):
        self.backend.installed[SEREN_CONTEXT.addonid]["version"] = "2.1.0"
        report = self.controller.run()
        self.assertEqual(report.code, "needs_update")
        self.assertEqual(report.requirement, SEREN_CONTEXT)
        self.assertEqual(self.backend.installs, [])

    def test_sporthd_catalog_is_refreshed_after_bugatsinho_repository_install(self):
        del self.backend.installed[SPORTS_REPOSITORY.addonid]
        del self.backend.installed[SPORT_HD.addonid]
        del self.backend.catalog[SPORT_HD.addonid]

        def publish_sporthd_after_refresh(backend):
            if SPORTS_REPOSITORY.addonid in backend.installed and backend.refreshes >= 3:
                backend.catalog[SPORT_HD.addonid] = addon(SPORT_HD)

        self.backend.on_catalog = publish_sporthd_after_refresh
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, [SPORTS_REPOSITORY.addonid, SPORT_HD.addonid])

    def test_sporthd_old_id_does_not_satisfy_current_package_requirement(self):
        legacy_id = "plugin.video.sporthd"
        previous = {"version": "0.1.99", "enabled": True}
        self.backend.installed[legacy_id] = copy.deepcopy(previous)
        del self.backend.installed[SPORT_HD.addonid]
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.installs, ["plugin.video.sporthdme"])
        self.assertEqual(self.backend.installed[legacy_id], previous)

    def test_old_sporthd_release_requires_update(self):
        self.backend.installed[SPORT_HD.addonid]["version"] = "0.1.91"
        report = self.controller.run()
        self.assertEqual(report.code, "needs_update")
        self.assertEqual(report.requirement, SPORT_HD)
        self.assertEqual(self.backend.installs, [])

    def test_cancelled_native_install_stops_before_other_addons(self):
        for requirement in (SEREN, TRAKT):
            del self.backend.installed[requirement.addonid]
        self.backend.cancel_install = SEREN.addonid
        report = self.controller.run()
        self.assertEqual(report.code, "install_incomplete")
        self.assertIn("canceled or failed", report.message)
        self.assertEqual(self.backend.installs, [SEREN.addonid])
        self.assertFalse(self.progress.is_open)

    def test_native_install_exception_is_not_reported_as_success(self):
        del self.backend.installed[SEREN.addonid]
        self.backend.install_addon = Mock(side_effect=RuntimeError("native failure"))
        self.assertEqual(self.controller.run().code, "kodi_error")

    def test_progress_closed_before_native_install(self):
        del self.backend.installed[SEREN.addonid]
        self.backend.on_install = lambda backend, addonid: self.assertFalse(self.progress.is_open)
        self.assertTrue(self.controller.run().ok)

    def test_disabled_existing_addon_is_enabled_and_verified(self):
        self.backend.installed[SEREN.addonid]["enabled"] = False
        self.assertTrue(self.controller.run().ok)
        self.assertEqual(self.backend.enables, [SEREN.addonid])
        self.assertEqual(self.backend.installs, [])

    def test_enable_failure_stops_setup(self):
        self.backend.installed[SEREN.addonid]["enabled"] = False
        self.backend.fail_enable = SEREN.addonid
        self.assertEqual(self.controller.run().code, "enable_failed")
        self.assertEqual(self.backend.installs, [])

    def test_old_existing_addon_needs_update_without_installaddon(self):
        self.backend.installed[SEREN.addonid]["version"] = "3.0.80"
        report = self.controller.run()
        self.assertEqual(report.code, "needs_update")
        self.assertEqual(report.requirement, SEREN)
        self.assertEqual(self.backend.installs, [])
        self.assertEqual(self.backend.update_preference, 2)

    def test_previous_skin_and_companion_releases_require_update(self):
        for requirement, old_version in ((SKIN, "0.4.2"), (COMPANION, "1.1.0")):
            with self.subTest(addon=requirement.addonid):
                backend = Backend()
                backend.installed[requirement.addonid]["version"] = old_version
                report = SetupController(backend).run()
                self.assertEqual(report.code, "needs_update")
                self.assertEqual(report.requirement, requirement)
                self.assertEqual(backend.installs, [])
                self.assertEqual(backend.update_preference, 2)

    def test_catalog_wait_is_bounded_and_does_not_install_unknown_addon(self):
        del self.backend.installed[SEREN.addonid]
        del self.backend.catalog[SEREN.addonid]
        self.assertEqual(self.controller.run().code, "catalog_timeout")
        self.assertEqual(self.backend.clock, 60)
        self.assertEqual(self.backend.installs, [])

    def test_catalog_old_version_does_not_satisfy_minimum(self):
        del self.backend.installed[SEREN.addonid]
        self.backend.catalog[SEREN.addonid]["version"] = "3.0.80"
        self.assertEqual(self.controller.run().code, "catalog_timeout")
        self.assertEqual(self.backend.installs, [])

    def test_catalog_wait_can_be_canceled(self):
        del self.backend.installed[SEREN.addonid]
        del self.backend.catalog[SEREN.addonid]
        self.progress.cancel_at = 2
        self.assertEqual(self.controller.run().code, "cancelled")
        self.assertEqual(self.backend.clock, 2)

    def test_shutdown_during_catalog_wait_stops(self):
        del self.backend.installed[SEREN.addonid]
        del self.backend.catalog[SEREN.addonid]
        self.backend.abort_at = 1
        self.assertEqual(self.controller.run().code, "cancelled")
        self.assertEqual(self.backend.installs, [])

    def test_background_install_during_catalog_wait_is_not_reinstalled(self):
        del self.backend.installed[SEREN.addonid]
        def concurrent_install(backend):
            backend.installed[SEREN.addonid] = addon(SEREN)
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

    def test_native_install_window_that_closes_does_not_stop_setup(self):
        """Kodi's own window lingers after an install; setup must wait, not quit."""
        del self.backend.installed[TRAKT.addonid]
        del self.backend.installed[COMPANION.addonid]
        def window_opens(backend, addonid):
            backend.modal = True
            backend.modal_closes_at = backend.clock + 5
        self.backend.on_install = window_opens
        original_wait = self.backend.wait_for_abort
        def wait(seconds):
            result = original_wait(seconds)
            if self.backend.modal and self.backend.clock >= getattr(self.backend, "modal_closes_at", 1e9):
                self.backend.modal = False
            return result
        self.backend.wait_for_abort = wait
        report = self.controller.run()
        self.assertEqual(report.code, "ready")
        self.assertEqual(self.backend.installs, [TRAKT.addonid, COMPANION.addonid])

    def test_first_run_auth_dialog_pauses_setup(self):
        del self.backend.installed[TRAKT.addonid]
        del self.backend.installed[COMPANION.addonid]
        self.backend.on_install = lambda backend, addonid: setattr(backend, "modal", True)
        self.assertEqual(self.controller.run().code, "native_dialog_active")
        self.assertEqual(self.backend.installs, [TRAKT.addonid])

    def test_skin_activation_waits_then_reports_confirmed_state(self):
        report = self.controller.activate_skin()
        self.assertEqual(report.code, "skin_active")
        self.assertIn("reports Mile High Nights as the selected skin", report.message)
        self.assertNotIn("active skin", report.message)
        self.assertGreaterEqual(self.backend.clock, 12)
        after_change_reads = [clock - change for clock, change in self.backend.skin_reads if change is not None]
        self.assertTrue(after_change_reads)
        self.assertTrue(all(elapsed >= 12 for elapsed in after_change_reads))

    def test_skin_reverts_without_keep_and_is_not_success(self):
        self.backend.skin_rollback = True
        report = self.controller.activate_skin()
        self.assertEqual(report.code, "skin_reverted")
        self.assertFalse(report.ok)

    def test_skin_load_failure_does_not_claim_a_confirmation_was_missed(self):
        def failed_load(addonid):
            self.backend.skin_change_at = self.backend.clock
            self.backend.skin = "skin.estuary"
            return True
        self.backend.set_skin = failed_load
        report = self.controller.activate_skin()
        self.assertEqual(report.code, "skin_reverted")
        self.assertFalse(report.ok)
        self.assertIn("could not determine why", report.message)
        self.assertNotIn("countdown", report.message.lower())
        self.assertNotIn("choose yes", report.message.lower())
        self.assertFalse(self.backend.modal)

    def test_old_skin_is_not_activated_before_repair_update(self):
        self.backend.installed[SKIN.addonid]["version"] = "0.4.2"
        report = self.controller.activate_skin()
        self.assertEqual(report.code, "skin_not_ready")
        self.assertIsNone(self.backend.skin_change_at)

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
        self.assertIn("Configured skin: skin.estuary", result)
        self.assertIn("Live skin loading: not independently verified", result)
        self.assertIn("Seren source/provider setup and playback: not verified", result)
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

    def test_account_menu_uses_seren_routes_and_exits_for_native_prompts(self):
        commands = {
            3: "RunScript(script.trakt,action=auth_info)",
            4: "RunPlugin(plugin://plugin.video.seren/?action=authTrakt)",
            5: "RunScript(service.milehighnights,action=authorize_realdebrid)",
            6: "RunScript(service.milehighnights,action=configure_scrobbling)",
        }
        for choice, command in commands.items():
            with self.subTest(choice=choice):
                backend = Backend()
                controller = Mock()
                dialog = Mock()
                dialog.select.return_value = choice
                dialog.yesno.return_value = True
                self.xbmc.executebuiltin.reset_mock()
                with patch.object(self.module, "KodiBackend", return_value=backend), \
                        patch.object(self.module, "SetupController", return_value=controller), \
                        patch.object(self.module.xbmcgui, "Dialog", return_value=dialog, create=True):
                    self.module.main()
                dialog.select.assert_called_once()
                self.xbmc.executebuiltin.assert_called_once_with(command, True)
                controller.run.assert_not_called()
                labels = dialog.select.call_args.args[1]
                self.assertIn("Connect Trakt: Seren", labels)
                self.assertIn("Connect Real-Debrid: Seren", labels)
                self.assertFalse(any("Crew" in label or "ResolveURL" in label for label in labels))
                if choice == 5:
                    self.assertIn("Enable Real-Debrid in Seren", dialog.ok.call_args.args[1])
                if choice == 6:
                    self.assertIn("turn off Seren's duplicate scrobbling", dialog.yesno.call_args.args[1])

    def test_account_action_refuses_an_old_companion_without_launching_unknown_action(self):
        backend = Backend()
        backend.installed[COMPANION.addonid]["version"] = "1.1.0"
        command = "RunScript(service.milehighnights,action=authorize_realdebrid)"
        self.assertFalse(self.module.launch_account_action(
            backend, self.dialog, (COMPANION, SEREN), "Open authorization", command))
        self.assertIn("1.2.0 or newer", self.dialog.ok.call_args.args[1])
        self.dialog.yesno.assert_not_called()
        self.xbmc.executebuiltin.assert_not_called()

    def test_account_action_refuses_missing_or_disabled_seren(self):
        for installed in (False, True):
            with self.subTest(installed=installed):
                backend = Backend()
                if installed:
                    backend.installed[SEREN.addonid]["enabled"] = False
                else:
                    del backend.installed[SEREN.addonid]
                dialog = Mock()
                self.assertFalse(self.module.launch_account_action(
                    backend, dialog, (SEREN,), "Open authorization",
                    "RunPlugin(plugin://plugin.video.seren/?action=authTrakt)"))
                self.assertIn("Seren must be installed and enabled", dialog.ok.call_args.args[1])
                self.xbmc.executebuiltin.assert_not_called()

    def test_seren_settings_opens_native_settings_without_provider_installation(self):
        self.dialog.select.return_value = 2
        self.assertTrue(self.module.open_settings(Backend(), self.dialog))
        self.xbmc.executebuiltin.assert_called_once_with("Addon.OpenSettings(plugin.video.seren)", True)

    def test_sporthd_settings_uses_verified_current_addon_id(self):
        self.dialog.select.return_value = 3
        self.assertTrue(self.module.open_settings(Backend(), self.dialog))
        self.xbmc.executebuiltin.assert_called_once_with("Addon.OpenSettings(plugin.video.sporthdme)", True)

    def test_back_from_settings_does_not_open_an_addon(self):
        self.dialog.select.return_value = 5
        self.assertFalse(self.module.open_settings(Backend(), self.dialog))
        self.xbmc.executebuiltin.assert_not_called()

    def test_provider_tools_opens_native_directory_without_installing_a_package(self):
        backend = Backend()
        controller = Mock()
        self.dialog.select.return_value = 11
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module, "SetupController", return_value=controller), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        self.dialog.select.assert_called_once()
        self.assertIn("does not supply or install provider packages", self.dialog.ok.call_args.args[1])
        self.xbmc.executebuiltin.assert_called_once_with(
            "ActivateWindow(videos,plugin://plugin.video.seren/?action=providerTools,return)", True)
        self.assertEqual(backend.installs, [])
        controller.run.assert_not_called()

    def test_provider_tools_requires_seren_before_opening_its_directory(self):
        backend = Backend()
        del backend.installed[SEREN.addonid]
        self.dialog.select.side_effect = [11, 12]
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        self.assertIn("Seren must be installed and enabled", self.dialog.ok.call_args.args[1])
        self.xbmc.executebuiltin.assert_not_called()

    def test_delayed_keep_handoff_does_not_show_ok_dialog(self):
        controller = Mock()
        controller.activate_skin.return_value = Report("native_dialog_active", "Paused")
        self.assertTrue(self.module.activate(controller, self.dialog))
        self.dialog.ok.assert_not_called()

    def test_incomplete_activation_offers_native_skin_settings_and_exits(self):
        for code in ("skin_reverted", "skin_change_failed"):
            with self.subTest(code=code):
                self.xbmc.executebuiltin.reset_mock()
                self.dialog.reset_mock()
                self.dialog.yesno.return_value = True
                controller = Mock()
                controller.activate_skin.return_value = Report(code, "Activation did not complete.")
                self.assertTrue(self.module.activate(controller, self.dialog))
                self.assertEqual(self.dialog.yesno.call_count, 2)
                self.assertIn("Interface > Skin", self.dialog.yesno.call_args.args[1])
                self.xbmc.executebuiltin.assert_called_once_with("ActivateWindow(interfacesettings,skin)")
                self.dialog.ok.assert_not_called()

    def test_declining_native_skin_handoff_does_not_launch_a_window(self):
        controller = Mock()
        controller.activate_skin.return_value = Report("skin_reverted", "Activation did not complete.")
        self.dialog.yesno.side_effect = [True, False]
        self.assertFalse(self.module.activate(controller, self.dialog))
        self.xbmc.executebuiltin.assert_not_called()
        self.dialog.ok.assert_not_called()

    def test_successful_activation_returns_home_and_exits_wizard(self):
        controller = Mock()
        controller.activate_skin.return_value = Report("skin_active", "Mile High Nights is active.")
        self.assertTrue(self.module.activate(controller, self.dialog))
        self.dialog.ok.assert_called_once_with(self.module.TITLE, "Mile High Nights is active.")
        self.xbmc.executebuiltin.assert_called_once_with("ActivateWindow(home)")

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
        self.dialog.select.return_value = 7
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module, "SetupController", return_value=controller), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        self.dialog.select.assert_called_once()
        self.dialog.ok.assert_not_called()

    def test_main_does_not_reopen_wizard_menu_after_successful_activation(self):
        backend = Backend()
        controller = Mock()
        controller.activate_skin.return_value = Report("skin_active", "Mile High Nights is active.")
        self.dialog.select.return_value = 7
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module, "SetupController", return_value=controller), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        self.dialog.select.assert_called_once()
        self.xbmc.executebuiltin.assert_called_once_with("ActivateWindow(home)")

    def test_main_does_not_overlay_an_existing_native_modal(self):
        backend = Backend()
        backend.modal = True
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        self.dialog.select.assert_not_called()
        self.dialog.ok.assert_not_called()

    def test_skin_file_check_shows_report_without_repair_or_activation(self):
        backend = Backend()
        backend.skin_files_report = Mock(return_value="Read-only skin file report")
        controller = Mock()
        self.dialog.select.side_effect = [10, 12]
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module, "SetupController", return_value=controller), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        backend.skin_files_report.assert_called_once()
        self.dialog.textviewer.assert_called_once_with("Mile High Nights — Skin file check", "Read-only skin file report")
        controller.run.assert_not_called()
        controller.activate_skin.assert_not_called()
        self.xbmc.executebuiltin.assert_not_called()
        self.assertEqual(backend.installs, [])

    def test_new_exit_index_exits_without_running_diagnostics(self):
        backend = Backend()
        backend.skin_files_report = Mock()
        self.dialog.select.return_value = 12
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=self.dialog, create=True):
            self.module.main()
        backend.skin_files_report.assert_not_called()
        self.dialog.select.assert_called_once()



class MemoryStore:
    def __init__(self, data=None):
        self.data = data or {}

    def load(self):
        return copy.deepcopy(self.data)

    def save(self, data):
        self.data = copy.deepcopy(data)


class FirstTimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xbmc = types.SimpleNamespace(executebuiltin=Mock(), getCondVisibility=Mock(return_value=False))
        spec = importlib.util.spec_from_file_location("mhn_setup_first_time", Path(__file__).resolve().parents[1] / "default.py")
        cls.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"xbmc": cls.xbmc, "xbmcgui": types.SimpleNamespace()}):
            spec.loader.exec_module(cls.module)

    def setUp(self):
        self.xbmc.executebuiltin.reset_mock()
        self.dialog = Mock()
        self.dialog.yesno.return_value = True
        self.backend = Backend()
        self.backend.active_skin = lambda: "skin.estuary"
        self.controller = Mock()
        self.controller.run.return_value = Report("ready", "Ready")

    def run_flow(self, store):
        return self.module.first_time(self.backend, self.controller, self.dialog, store)

    def test_new_user_installs_then_stops_at_trakt_with_a_pending_marker(self):
        store = MemoryStore()
        self.dialog.select.side_effect = [0, 0]  # install, then start Trakt
        self.assertTrue(self.run_flow(store))
        self.controller.run.assert_called_once()
        self.xbmc.executebuiltin.assert_called_once_with("RunScript(script.trakt,action=auth_info)", True)
        self.assertEqual(store.data["done"], ["install"])
        self.assertEqual(store.data["pending"], "trakt")
        header = self.dialog.select.call_args_list[1].args[0]
        self.assertIn("Step 2 of 6", header)
        self.assertIn("trakt.tv", header)

    def test_returning_user_confirms_the_pending_step_and_moves_on(self):
        store = MemoryStore({"done": ["install"], "pending": "trakt"})
        self.dialog.select.side_effect = [0]
        self.assertTrue(self.run_flow(store))
        self.assertIn("Did Trakt say it is connected?", self.dialog.yesno.call_args.args[1])
        self.assertEqual(store.data["done"], ["install", "trakt"])
        self.xbmc.executebuiltin.assert_called_once_with("RunPlugin(plugin://plugin.video.seren/?action=authTrakt)", True)
        self.assertEqual(store.data["pending"], "trakt_seren")

    def test_declining_confirmation_offers_the_same_step_again(self):
        store = MemoryStore({"done": ["install"], "pending": "trakt"})
        self.dialog.yesno.return_value = False
        self.dialog.select.side_effect = [-1]
        self.assertFalse(self.run_flow(store))
        self.assertEqual(store.data["done"], ["install"])
        self.assertIsNone(store.data["pending"])
        self.assertIn("Step 2 of 6", self.dialog.select.call_args.args[0])

    def test_optional_account_steps_can_be_skipped_but_install_and_skin_cannot(self):
        store = MemoryStore({"done": ["install"]})
        labels = []
        def pick(header, choices):
            labels.append(choices)
            return choices.index("Skip this step") if "Skip this step" in choices else len(choices) - 1
        self.dialog.select.side_effect = pick
        self.assertFalse(self.run_flow(store))
        self.assertEqual(store.data["skipped"], ["trakt", "trakt_seren", "realdebrid", "scrobbling"])
        self.assertEqual(labels[-1], ["Start this step", "Exit"])  # skin step
        self.xbmc.executebuiltin.assert_not_called()

    def test_finished_setup_lists_skipped_steps(self):
        store = MemoryStore({"done": ["install", "trakt", "trakt_seren", "scrobbling", "skin"], "skipped": ["realdebrid"]})
        self.assertFalse(self.run_flow(store))
        message = self.dialog.ok.call_args.args[1]
        self.assertIn("finished", message)
        self.assertIn("Connect Real-Debrid", message)
        self.dialog.select.assert_not_called()

    def test_failed_install_does_not_mark_done_or_start_accounts(self):
        store = MemoryStore()
        self.controller.run.return_value = Report("install_incomplete", "Something did not install.")
        self.dialog.yesno.return_value = False
        self.dialog.select.side_effect = [0]
        self.assertFalse(self.run_flow(store))
        self.assertEqual(store.data.get("done", []), [])
        self.dialog.yesno.assert_called_once()
        self.xbmc.executebuiltin.assert_not_called()

    def test_missing_addon_clears_the_pending_marker(self):
        store = MemoryStore({"done": ["install"]})
        del self.backend.installed[TRAKT.addonid]
        self.dialog.select.side_effect = [0, -1]
        self.assertFalse(self.run_flow(store))
        self.assertIsNone(store.data["pending"])
        self.xbmc.executebuiltin.assert_not_called()

    def test_exit_keeps_progress_and_runs_nothing(self):
        store = MemoryStore()
        self.dialog.select.side_effect = [1]
        self.assertFalse(self.run_flow(store))
        self.controller.run.assert_not_called()

    def test_skin_step_completes_only_when_the_skin_is_really_active(self):
        store = MemoryStore({"done": ["install", "trakt", "trakt_seren", "realdebrid", "scrobbling"]})
        self.controller.activate_skin.return_value = Report("skin_active", "Active")
        self.backend.active_skin = lambda: "skin.whitfieldcinema"
        self.dialog.select.side_effect = [0]
        self.assertTrue(self.run_flow(store))
        self.assertIn("skin", store.data["done"])
        self.assertIsNone(store.data["pending"])

    def test_state_ignores_unknown_keys_and_unreadable_files(self):
        from resources.lib.first_time import FirstTimeState, JsonFileStore
        state = FirstTimeState(MemoryStore({"done": ["bogus", "install"], "pending": "nonsense"}))
        self.assertEqual(state.done, ["install"])
        self.assertIsNone(state.pending)
        self.assertEqual(JsonFileStore("/nonexistent/first_time.json").load(), {})

    def test_menu_lists_first_time_setup_first(self):
        backend = Backend()
        dialog = Mock()
        dialog.select.return_value = 12
        with patch.object(self.module, "KodiBackend", return_value=backend), \
                patch.object(self.module.xbmcgui, "Dialog", return_value=dialog, create=True):
            self.module.main()
        self.assertIn("First-time setup", dialog.select.call_args.args[1][0])
        self.assertEqual(dialog.select.call_args.args[1][12], "Exit")



class CuminationTests(unittest.TestCase):
    def test_cumination_follows_its_repository_and_is_required(self):
        ids = [r.addonid for r in REQUIREMENTS]
        self.assertEqual(ADULT_REPOSITORY.addonid, "repository.dobbelina")
        self.assertEqual(CUMINATION.addonid, "plugin.video.cumination")
        self.assertLess(ids.index(ADULT_REPOSITORY.addonid), ids.index(CUMINATION.addonid))

    def test_missing_cumination_installs_repository_then_addon(self):
        backend = Backend()
        for requirement in (ADULT_REPOSITORY, CUMINATION):
            del backend.installed[requirement.addonid]
        del backend.catalog[CUMINATION.addonid]

        def publish(b):
            if ADULT_REPOSITORY.addonid in b.installed and b.refreshes >= 4:
                b.catalog[CUMINATION.addonid] = addon(CUMINATION)

        backend.on_catalog = publish
        report = SetupController(backend, Progress(backend)).run()
        self.assertTrue(report.ok, report.message)
        self.assertEqual(backend.installs, [ADULT_REPOSITORY.addonid, CUMINATION.addonid])

    def test_old_cumination_requires_update(self):
        backend = Backend()
        backend.installed[CUMINATION.addonid]["version"] = "1.1.200"
        report = SetupController(backend, Progress(backend)).run()
        self.assertEqual(report.code, "needs_update")
        self.assertEqual(report.requirement, CUMINATION)


if __name__ == "__main__":
    unittest.main()
