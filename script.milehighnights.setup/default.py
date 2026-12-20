"""Kodi-native setup UI. No downloads, credential access, or background service.

SPDX-License-Identifier: GPL-3.0-only
"""
import json
import time

import xbmc
import xbmcgui

from resources.lib.setup_core import (
    COMPANION, CREW, RESOLVEURL, TRAKT, SetupController, UPDATE_MODES,
)

TITLE = "Mile High Nights Setup"


class KodiRpcError(RuntimeError):
    def __init__(self, method, error):
        self.code = error.get("code")
        super().__init__("%s: %s" % (method, error.get("message", "JSON-RPC error")))


class KodiBackend:
    def __init__(self):
        self.monitor = xbmc.Monitor()

    @staticmethod
    def rpc(method, params):
        request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        response = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
        if "error" in response:
            raise KodiRpcError(method, response["error"])
        if "result" not in response:
            raise RuntimeError("%s returned no result" % method)
        return response["result"]

    def kodi_major(self):
        return self.rpc("Application.GetProperties", {"properties": ["version"]})["version"]["major"]

    def addon(self, addonid):
        try:
            return self.rpc("Addons.GetAddonDetails", {"addonid": addonid, "properties": ["name", "version", "enabled"]})["addon"]
        except KodiRpcError as error:
            if error.code != -32602:
                raise
            installed = self.rpc("Addons.GetAddons", {"installed": True, "enabled": "all"}).get("addons", [])
            if any(addon.get("addonid") == addonid for addon in installed):
                raise
            return None

    def available_addons(self):
        return self.rpc("Addons.GetAddons", {"installed": False, "enabled": "all", "properties": ["name", "version", "enabled"]}).get("addons", [])

    def enable_addon(self, addonid):
        self.rpc("Addons.SetAddonEnabled", {"addonid": addonid, "enabled": True})

    @staticmethod
    def install_addon(addonid):
        xbmc.executebuiltin("InstallAddon(%s)" % addonid, True)

    @staticmethod
    def refresh_repositories():
        xbmc.executebuiltin("UpdateAddonRepos", True)

    def active_skin(self):
        return self.rpc("Settings.GetSettingValue", {"setting": "lookandfeel.skin"})["value"]

    def set_skin(self, addonid):
        return self.rpc("Settings.SetSettingValue", {"setting": "lookandfeel.skin", "value": addonid})

    def update_mode(self):
        return self.rpc("Settings.GetSettingValue", {"setting": "general.addonupdates"})["value"]

    def abort_requested(self):
        return self.monitor.abortRequested()

    def wait_for_abort(self, seconds):
        return self.monitor.waitForAbort(seconds)

    @staticmethod
    def native_dialog_open():
        return xbmc.getCondVisibility("System.HasActiveModalDialog")

    @staticmethod
    def monotonic():
        return time.monotonic()


class KodiProgress:
    def __init__(self):
        self.dialog = None

    def open(self, message):
        if self.dialog is None:
            self.dialog = xbmcgui.DialogProgress()
            self.dialog.create(TITLE, message)
        else:
            self.dialog.update(0, message)

    def update(self, percent, message):
        if self.dialog:
            self.dialog.update(percent, message)

    def cancelled(self):
        return bool(self.dialog and self.dialog.iscanceled())

    def close(self):
        if self.dialog:
            self.dialog.close()
            self.dialog = None


def open_updates(backend):
    backend.refresh_repositories()
    xbmc.executebuiltin("ActivateWindow(addonbrowser,addons://outdated/,return)")


def activate(controller, dialog):
    if dialog.yesno(TITLE, "Select Mile High Nights? Kodi will show its own Keep this skin prompt. Choose Yes before the countdown ends."):
        report = controller.activate_skin()
        if report.code in ("cancelled", "native_dialog_active"):
            return True
        dialog.ok(TITLE, report.message)
    return False


def show_setup_result(report, controller, backend, dialog):
    """Return True when a native window was launched and this wizard must exit."""
    if report.code == "native_dialog_active":
        # In particular, Trakt can open first-run authorization on installation.
        return True
    if report.code == "ready":
        dialog.ok(TITLE, report.message)
        return activate(controller, dialog)
    elif report.code == "needs_update":
        mode = UPDATE_MODES.get(backend.update_mode(), "Unknown")
        message = "%s\n\nKodi's update setting: %s. Your update preferences were preserved. Open Available updates?" % (report.message, mode)
        if dialog.yesno(TITLE, message):
            open_updates(backend)
            return True
    elif report.code in ("install_incomplete", "enable_failed", "kodi_error", "catalog_timeout"):
        if dialog.yesno(TITLE, "%s\n\nOpen Kodi's Event log?" % report.message):
            xbmc.executebuiltin("ActivateWindow(eventlog)")
            return True
    else:
        dialog.ok(TITLE, report.message)
    return False


def launch_account_action(backend, dialog, requirements, message, command, confirm=False):
    for requirement in requirements:
        addon = backend.addon(requirement.addonid)
        if not addon or not addon.get("enabled"):
            dialog.ok(TITLE, "%s must be installed and enabled. Run Start / Repair first." % requirement.name)
            return False
    if confirm:
        if not dialog.yesno(TITLE, message):
            return False
    else:
        dialog.ok(TITLE, message)
    # RunScript is asynchronous. Exit instead of covering the add-on's dialogs.
    xbmc.executebuiltin(command, True)
    return True


def open_settings(backend, dialog):
    choices = ["Kodi add-on settings", "Trakt add-on", "The Crew", "ResolveURL", "Back"]
    selected = dialog.select(TITLE, choices)
    if selected == 0:
        xbmc.executebuiltin("ActivateWindow(systemsettings,addons)")
        return True
    if selected in (1, 2, 3):
        requirement = (TRAKT, CREW, RESOLVEURL)[selected - 1]
        addon = backend.addon(requirement.addonid)
        if not addon or not addon.get("enabled"):
            dialog.ok(TITLE, "%s is not installed and enabled. Run Start / Repair first." % requirement.name)
            return False
        xbmc.executebuiltin("Addon.OpenSettings(%s)" % requirement.addonid, True)
        return True
    return False


def main():
    backend = KodiBackend()
    dialog = xbmcgui.Dialog()
    controller = SetupController(backend, KodiProgress())
    options = ["Start / Repair setup", "Status: installed versions and active skin",
               "Connect Trakt: official add-on", "Connect Trakt: The Crew",
               "Connect Real-Debrid", "Configure official Trakt scrobbling",
               "Activate Mile High Nights skin", "Check for add-on updates",
               "Open add-on settings", "Exit"]
    resume = "Finish the add-on's prompts, then reopen Mile High Nights Setup. Account authorization is not verified by this wizard."
    while not backend.abort_requested():
        if backend.native_dialog_open():
            return
        selected = dialog.select(TITLE, options)
        if selected in (-1, 9):
            return
        try:
            if selected == 0:
                dialog.ok(TITLE, "Kodi will ask before installing missing add-ons. Finish each native prompt. If an account dialog opens and the wizard closes, reopen this wizard and choose Start / Repair to continue.")
                if show_setup_result(controller.run(), controller, backend, dialog):
                    return
            elif selected == 1:
                dialog.textviewer(TITLE, controller.status_text())
            elif selected in (2, 3, 4, 5):
                actions = {
                    2: ((TRAKT,), "The official Trakt add-on will open its authorization. " + resume,
                        "RunScript(script.trakt,action=auth_info)", False),
                    3: ((CREW,), "The Crew will open its Trakt authorization. Connect the same Trakt account as the official add-on. " + resume,
                        "RunPlugin(plugin://plugin.video.thecrew/?action=authTrakt)", False),
                    4: ((RESOLVEURL,), "ResolveURL will open Real-Debrid authorization. " + resume,
                        "RunPlugin(plugin://script.module.resolveurl/?mode=auth_rd)", False),
                    5: ((COMPANION, TRAKT, CREW), "Use the official Trakt add-on for movie and episode scrobbling, including plugin playback, and turn off The Crew's duplicate scrobbling? The companion will apply these preferences. Reopen this wizard afterward.",
                        "RunScript(service.milehighnights,action=configure_scrobbling)", True),
                }
                if launch_account_action(backend, dialog, *actions[selected]):
                    return
            elif selected == 6:
                if activate(controller, dialog):
                    return
            elif selected == 7:
                open_updates(backend)
                return
            elif selected == 8:
                if open_settings(backend, dialog):
                    return
        except Exception as error:
            dialog.ok(TITLE, "Kodi could not complete this action: %s. Check the Event log for details." % error)


if __name__ == "__main__":
    main()
