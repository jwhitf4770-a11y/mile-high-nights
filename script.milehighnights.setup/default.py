"""Kodi-native setup UI. No downloads, credential access, or background service.

SPDX-License-Identifier: GPL-3.0-only
"""
import json
import time

import xbmc
import xbmcgui

from resources.lib.auto_confirm import YES_BUTTON, AutoConfirm
from resources.lib.first_time import AUTOMATIC, BY_KEY, SKIPPABLE, STEPS, FirstTimeState, JsonFileStore
from resources.lib.setup_core import (
    COMPANION, CUMINATION, SEREN, SKIN, SPORT_HD, TRAKT, SetupController, UPDATE_MODES, version_at_least,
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

    def install_addon(self, addonid):
        # Kodi asks "install this add-on / these dependencies?" for every package.
        # Answer Yes for the person while the wizard is the one installing.
        with AutoConfirm(self._yesno_open, self._yesno_text, self._press_yes, self.wait_for_abort):
            xbmc.executebuiltin("InstallAddon(%s)" % addonid, True)

    @staticmethod
    def _yesno_open():
        return xbmc.getCondVisibility("Window.IsActive(yesnodialog)")

    @staticmethod
    def _yesno_text():
        return " ".join(xbmc.getInfoLabel("Control.GetLabel(%d)" % control) for control in (1, 9))

    @staticmethod
    def _press_yes():
        if not xbmc.getCondVisibility("Control.HasFocus(%d)" % YES_BUTTON):
            xbmc.executebuiltin("SetFocus(%d)" % YES_BUTTON)
            xbmc.sleep(150)
        xbmc.executebuiltin("Action(Select)")

    @staticmethod
    def refresh_repositories():
        xbmc.executebuiltin("UpdateAddonRepos", True)

    def active_skin(self):
        return self.rpc("Settings.GetSettingValue", {"setting": "lookandfeel.skin"})["value"]

    def set_skin(self, addonid):
        return self.rpc("Settings.SetSettingValue", {"setting": "lookandfeel.skin", "value": addonid})

    def update_mode(self):
        return self.rpc("Settings.GetSettingValue", {"setting": "general.addonupdates"})["value"]

    def skin_files_report(self):
        import xbmcaddon
        import xbmcvfs
        from resources.lib.skin_diagnostics import skin_file_report
        return skin_file_report(self, xbmcaddon.Addon, xbmcvfs)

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
    if dialog.yesno(TITLE, "Select Mile High Nights? If Kodi loads the skin and asks whether to keep it, choose Yes."):
        report = controller.activate_skin()
        if report.code in ("cancelled", "native_dialog_active"):
            return True
        if report.code in ("skin_reverted", "skin_change_failed"):
            if dialog.yesno(TITLE, "%s\n\nOpen Kodi's Interface > Skin settings now?" % report.message):
                # Kodi 21.3 names this window interfacesettings and the section's
                # skin-selection category skin. Hand off without another modal.
                xbmc.executebuiltin("ActivateWindow(interfacesettings,skin)")
                return True
            return False
        dialog.ok(TITLE, report.message)
        if report.code == "skin_active":
            xbmc.executebuiltin("ActivateWindow(home)")
            return True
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


def launch_account_action(backend, dialog, requirements, message, command, confirm=False, quiet=False, fill_text=None):
    for requirement in requirements:
        addon = backend.addon(requirement.addonid)
        if not addon or not addon.get("enabled"):
            dialog.ok(TITLE, "%s must be installed and enabled. Run Start / Repair first." % requirement.name)
            return False
        if not version_at_least(addon.get("version"), requirement.minimum):
            dialog.ok(TITLE, "%s %s or newer is required for this action. Run Start / Repair first." %
                      (requirement.name, requirement.minimum))
            return False
    if confirm:
        if not dialog.yesno(TITLE, message):
            return False
    elif not quiet:
        dialog.ok(TITLE, message)
    if fill_text:
        # Seren asks for the package address in its own keyboard; type it in for the user.
        xbmc.executebuiltin(command)
        if not fill_keyboard(backend, fill_text):
            dialog.ok(TITLE, "Seren's address box did not open. In Seren open Tools, Provider Tools, Manage Provider Packages, "
                      "Install Package, Web Location, then enter: " + fill_text)
        return True
    # RunScript is asynchronous. Exit instead of covering the add-on's dialogs.
    xbmc.executebuiltin(command, True)
    return True


def open_settings(backend, dialog):
    choices = ["Kodi add-on settings", "Official Trakt add-on", "Seren", "Sport HD", "Cumination", "Back"]
    selected = dialog.select(TITLE, choices)
    if selected == 0:
        xbmc.executebuiltin("ActivateWindow(systemsettings,addons)")
        return True
    if selected in (1, 2, 3, 4):
        requirement = (TRAKT, SEREN, SPORT_HD, CUMINATION)[selected - 1]
        addon = backend.addon(requirement.addonid)
        if not addon or not addon.get("enabled"):
            dialog.ok(TITLE, "%s is not installed and enabled. Run Start / Repair first." % requirement.name)
            return False
        xbmc.executebuiltin("Addon.OpenSettings(%s)" % requirement.addonid, True)
        return True
    return False


PROVIDER_PACKAGE_URL = "https://api.github.com/repos/Goldenfreddy0703/a4kScrapers/zipball"
PROVIDER_INSTALL_COMMAND = "RunPlugin(plugin://plugin.video.seren/?action=installProviders&action_args=1)"


def fill_keyboard(backend, text, limit=20):
    """Type text into the on-screen keyboard that Seren opens, then confirm it."""
    start = backend.monotonic()
    while not backend.abort_requested() and backend.monotonic() - start < limit:
        if xbmc.getCondVisibility("Window.IsActive(virtualkeyboard)"):
            backend.wait_for_abort(1)
            backend.rpc("Input.SendText", {"text": text, "done": True})
            return True
        backend.wait_for_abort(0.5)
    return False


FIRST_TIME_ACCOUNT_ACTIONS = {
    "trakt": ((TRAKT,), "RunScript(script.trakt,action=auth_info)"),
    "trakt_seren": ((SEREN,), "RunPlugin(plugin://plugin.video.seren/?action=authTrakt)"),
    "realdebrid": ((COMPANION, SEREN), "RunScript(service.milehighnights,action=authorize_realdebrid)"),
    "providers": ((SEREN,), PROVIDER_INSTALL_COMMAND),
    "scrobbling": ((COMPANION, TRAKT, SEREN), "RunScript(service.milehighnights,action=configure_scrobbling)"),
}


def first_time_store():
    import xbmcvfs
    folder = xbmcvfs.translatePath("special://profile/addon_data/script.milehighnights.setup/")
    if not xbmcvfs.exists(folder):
        xbmcvfs.mkdirs(folder)
    return JsonFileStore(folder + "first_time.json")


ACCOUNT_WAIT = 900  # seconds a login screen may stay open


def wait_for_native_windows(backend, appear=4, limit=ACCOUNT_WAIT):
    """Wait for an add-on's own login or progress window to appear and then close."""
    start = backend.monotonic()
    seen = False
    while not backend.abort_requested():
        if backend.native_dialog_open():
            seen = True
        elif seen or backend.monotonic() - start >= appear:
            return True
        if backend.monotonic() - start >= limit:
            return False
        backend.wait_for_abort(1)
    return False


def first_time(backend, controller, dialog, store, auto=False):
    """Guided setup that moves a new user from step to step. True means the wizard must exit.

    Installing, choosing the single scrobbler and switching skin happen automatically.
    Trakt and Real-Debrid need the user's own login, so each opens the add-on's own
    screen, waits for it to close, then asks one question before moving on.
    """
    state = FirstTimeState(store)
    if auto and (state.declined or state.next_step() is None):
        return False
    if state.pending:
        step = BY_KEY[state.pending]
        if step.confirm and dialog.yesno(TITLE, step.confirm + "\n\nChoose No if it did not finish. You can try that step again."):
            state.complete(step.key)
        else:
            state.clear_pending()
    elif state.untouched():
        if not dialog.yesno(TITLE, "Welcome. This will set up Mile High Nights for you: install the add-ons, then connect "
                                   "Trakt and Real-Debrid, which need you to sign in on your phone or computer. "
                                   "Start now?"):
            if auto:
                state.decline()
            return False
    while not backend.abort_requested():
        step = state.next_step()
        if step is None:
            skipped = [BY_KEY[k].title for k in state.skipped]
            message = "Setup is finished. Enjoy Mile High Nights."
            if skipped:
                message += "\n\nSkipped: " + "; ".join(skipped) + ". Choose First-time setup again to finish them."
            dialog.ok(TITLE, message)
            return False
        header = "Step %d of %d: %s\n\n%s" % (state.number(step), len(STEPS), step.title, step.intro)
        if step.key == "install":
            report = controller.run()
            if report.code == "ready":
                state.complete("install")
                continue
            return show_setup_result(report, controller, backend, dialog)
        if step.key == "skin":
            if activate(controller, dialog):
                if backend.active_skin() == SKIN.addonid:
                    state.complete("skin")
                else:
                    state.start_pending("skin")
                return True
            return False
        requirements, command = FIRST_TIME_ACCOUNT_ACTIONS[step.key]
        automatic = step.key in AUTOMATIC
        if not automatic:
            dialog.ok(TITLE, header)
        state.start_pending(step.key)
        if not launch_account_action(backend, dialog, requirements, header, command, quiet=True,
                                     fill_text=PROVIDER_PACKAGE_URL if step.key == "providers" else None):
            state.clear_pending()
            return False
        if not wait_for_native_windows(backend):
            return True
        if automatic:
            state.complete(step.key)
            continue
        choices = ["Yes, it worked", "No, try this step again"]
        if step.key in SKIPPABLE:
            choices.append("Skip this step")
        choices.append("Exit for now")
        picked = dialog.select(step.confirm, choices)
        if picked == 0:
            state.complete(step.key)
        elif picked == 1:
            state.clear_pending()
        elif picked != -1 and choices[picked] == "Skip this step":
            state.skip(step.key)
        else:
            state.clear_pending()
            return False
    return False


def auto_first_time(backend, controller, dialog):
    """Offer guided setup on launch until the user finishes or declines it."""
    try:
        store = first_time_store()
    except Exception:
        return False
    return first_time(backend, controller, dialog, store, auto=True)


def main():
    backend = KodiBackend()
    dialog = xbmcgui.Dialog()
    controller = SetupController(backend, KodiProgress())
    options = ["First-time setup (guided, start here)", "Start / Repair setup", "Status: installed versions and configured skin",
               "Connect Trakt: official add-on", "Connect Trakt: Seren",
               "Connect Real-Debrid: Seren", "Configure official Trakt scrobbling",
               "Activate Mile High Nights skin", "Check for add-on updates",
               "Open add-on settings", "Check skin files", "Install Seren providers (a4kScrapers)", "Reset first-time setup", "Exit"]
    resume = "Finish the add-on's prompts, then reopen Mile High Nights Setup. Account authorization is not verified by this wizard."
    if not backend.native_dialog_open() and auto_first_time(backend, controller, dialog):
        return
    while not backend.abort_requested():
        if backend.native_dialog_open():
            return
        selected = dialog.select(TITLE, options)
        if selected in (-1, 13):
            return
        try:
            if selected == 0:
                if first_time(backend, controller, dialog, first_time_store()):
                    return
            elif selected == 1:
                dialog.ok(TITLE, "Kodi will ask before installing missing add-ons. Finish each native prompt. If an account dialog opens and the wizard closes, reopen this wizard and choose Start / Repair to continue.")
                if show_setup_result(controller.run(), controller, backend, dialog):
                    return
            elif selected == 2:
                dialog.textviewer(TITLE, controller.status_text())
            elif selected in (3, 4, 5, 6):
                actions = {
                    3: ((TRAKT,), "The official Trakt add-on will open its authorization. " + resume,
                        "RunScript(script.trakt,action=auth_info)", False),
                    4: ((SEREN,), "Seren will open its Trakt authorization. Connect the same Trakt account as the official add-on. " + resume,
                        "RunPlugin(plugin://plugin.video.seren/?action=authTrakt)", False),
                    5: ((COMPANION, SEREN), "Enable Real-Debrid in Seren and open Seren's authorization. " + resume,
                        "RunScript(service.milehighnights,action=authorize_realdebrid)", False),
                    6: ((COMPANION, TRAKT, SEREN), "Use the official Trakt add-on for movie and episode scrobbling, including plugin playback, and turn off Seren's duplicate scrobbling? The companion will apply these preferences. Reopen this wizard afterward.",
                        "RunScript(service.milehighnights,action=configure_scrobbling)", True),
                }
                if launch_account_action(backend, dialog, *actions[selected]):
                    return
            elif selected == 7:
                if activate(controller, dialog):
                    return
            elif selected == 8:
                open_updates(backend)
                return
            elif selected == 9:
                if open_settings(backend, dialog):
                    return
            elif selected == 10:
                dialog.textviewer("Mile High Nights — Skin file check", backend.skin_files_report())
            elif selected == 11:
                if launch_account_action(backend, dialog, (SEREN,),
                        "Install the maintained a4kScrapers provider package into Seren from its GitHub page? Seren will show an install prompt: choose Install, then OK.",
                        PROVIDER_INSTALL_COMMAND, confirm=True, fill_text=PROVIDER_PACKAGE_URL):
                    return
            elif selected == 12:
                if dialog.yesno(TITLE, "Start first-time setup over? This only clears the wizard's saved progress. Your add-ons and accounts are not changed."):
                    FirstTimeState(first_time_store()).reset()
                    dialog.ok(TITLE, "Reset. Choose First-time setup to run it again.")
        except Exception as error:
            dialog.ok(TITLE, "Kodi could not complete this action: %s. Check the Event log for details." % error)


if __name__ == "__main__":
    main()
