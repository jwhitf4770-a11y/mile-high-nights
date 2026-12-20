"""Setup decisions, independent of Kodi imports and account credentials.

SPDX-License-Identifier: GPL-3.0-only
"""
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Requirement:
    addonid: str
    name: str
    minimum: str


OWN_REPOSITORY = Requirement("repository.milehighnights", "Mile High Nights Repository", "1.0.0")
CREW_REPOSITORY = Requirement("repository.thecrew", "The Crew Repository", "0.3.8")
CREW = Requirement("plugin.video.thecrew", "The Crew", "3.2.2")
CREW_MODULE = Requirement("script.module.thecrew", "The Crew Module", "3.2.29")
RESOLVEURL = Requirement("script.module.resolveurl", "ResolveURL", "5.1.215")
TRAKT = Requirement("script.trakt", "Trakt", "3.9.0")
COMPANION = Requirement("service.milehighnights", "Mile High Nights Companion", "1.0.0")
SKIN = Requirement("skin.whitfieldcinema", "Mile High Nights skin", "0.4.0")
REQUIREMENTS = (CREW_REPOSITORY, CREW, CREW_MODULE, RESOLVEURL, TRAKT, COMPANION, SKIN)
STATUS_REQUIREMENTS = (OWN_REPOSITORY,) + REQUIREMENTS
UPDATE_MODES = {0: "Install updates automatically", 1: "Notify, but do not install", 2: "Never check for updates"}


def version_at_least(version, minimum):
    """Compare dotted release versions, accepting build suffixes, not prereleases.

    These requirements use numeric Kodi release versions. Unknown formats are
    rejected rather than incorrectly declaring a requirement satisfied.
    """
    match = re.fullmatch(r"(\d+(?:\.\d+)*)(.*)", str(version or ""))
    required = re.fullmatch(r"\d+(?:\.\d+)*", minimum)
    if not match or not required:
        return False
    found = tuple(int(part) for part in match.group(1).split("."))
    wanted = tuple(int(part) for part in minimum.split("."))
    suffix = match.group(2).lower()
    if suffix and not re.fullmatch(r"[+~.-][a-z0-9+~._-]+", suffix):
        return False
    length = max(len(found), len(wanted))
    found += (0,) * (length - len(found))
    wanted += (0,) * (length - len(wanted))
    if found != wanted:
        return found > wanted
    return not (suffix.startswith("~") or re.search(r"(?:^|[-._])(?:alpha|beta|rc|pre|dev)\d*", suffix))


@dataclass
class Report:
    code: str
    message: str
    requirement: object = None
    installed_version: str = ""
    checked: list = field(default_factory=list)

    @property
    def ok(self):
        return self.code in ("ready", "skin_active")


class SetupStopped(Exception):
    def __init__(self, code, message, requirement=None, installed_version=""):
        super().__init__(message)
        self.report = Report(code, message, requirement, installed_version)


class NullProgress:
    def open(self, message):
        pass

    def update(self, percent, message):
        pass

    def cancelled(self):
        return False

    def close(self):
        pass


class SetupController:
    """Backend is injected; tests never import or execute Kodi/upstream add-ons."""

    def __init__(self, backend, progress=None, catalog_timeout=60):
        self.backend = backend
        self.progress = progress or NullProgress()
        self.catalog_timeout = catalog_timeout

    def _check_kodi(self):
        major = self.backend.kodi_major()
        if major != 21:
            raise SetupStopped("unsupported_kodi", "This setup supports Kodi 21 only. Kodi %s is running. No setup changes were made." % major)

    def _check_cancelled(self):
        if self.backend.abort_requested() or self.progress.cancelled():
            raise SetupStopped("cancelled", "Setup was canceled. Completed installations remain installed; run Start / Repair to continue.")

    def _pause_for_native_dialog(self):
        self.progress.close()
        if self.backend.native_dialog_open():
            raise SetupStopped("native_dialog_active", "Setup paused for an add-on's native dialog. Finish or close that dialog, then reopen the wizard and run Start / Repair to continue.")

    def _check_installed(self, requirement, addon):
        version = str(addon.get("version", ""))
        if not version_at_least(version, requirement.minimum):
            raise SetupStopped(
                "needs_update",
                "%s is installed at %s; this setup requires %s or newer. Update it in Kodi, then run Start / Repair again." %
                (requirement.name, version or "an unknown version", requirement.minimum), requirement, version)
        if addon.get("enabled") is not True:
            self._check_cancelled()
            self.backend.enable_addon(requirement.addonid)
            addon = self.backend.addon(requirement.addonid)
            if not addon or addon.get("enabled") is not True:
                raise SetupStopped("enable_failed", "%s could not be enabled. Check its dependencies in Kodi." % requirement.name, requirement, version)
            if not version_at_least(addon.get("version"), requirement.minimum):
                raise SetupStopped("needs_update", "%s still needs an update after enabling it." % requirement.name, requirement, str(addon.get("version", "")))
        return addon

    def _wait_for_catalog(self, requirement):
        self.progress.open("Waiting for Kodi's repository catalog: %s" % requirement.name)
        start = self.backend.monotonic()
        while True:
            self._check_cancelled()
            if self.backend.addon(requirement.addonid):
                return
            for addon in self.backend.available_addons():
                if addon.get("addonid") == requirement.addonid and version_at_least(addon.get("version"), requirement.minimum):
                    return
            elapsed = self.backend.monotonic() - start
            if elapsed >= self.catalog_timeout:
                raise SetupStopped(
                    "catalog_timeout",
                    "Kodi did not offer %s %s or newer within %s seconds. Its repository may still be refreshing, unavailable, or incompatible. Check the repository in Kodi and run Start / Repair again." %
                    (requirement.name, requirement.minimum, self.catalog_timeout), requirement)
            self.progress.update(int(100 * elapsed / self.catalog_timeout), "Waiting for %s (%s seconds remaining)" % (requirement.name, int(self.catalog_timeout - elapsed)))
            if self.backend.wait_for_abort(min(1, self.catalog_timeout - elapsed)):
                raise SetupStopped("cancelled", "Kodi is closing. Setup stopped; reopen the wizard to continue.")

    def _ensure(self, requirement):
        self._check_cancelled()
        addon = self.backend.addon(requirement.addonid)
        if addon:
            return self._check_installed(requirement, addon)
        self._wait_for_catalog(requirement)
        self._check_cancelled()
        # A Kodi background job may have installed it while the catalog refreshed.
        addon = self.backend.addon(requirement.addonid)
        if addon:
            return self._check_installed(requirement, addon)
        self.progress.close()
        self._pause_for_native_dialog()
        self.backend.install_addon(requirement.addonid)
        # InstallAddon returns None even after cancellation/failure. Verify state.
        addon = self.backend.addon(requirement.addonid)
        self._pause_for_native_dialog()
        if not addon:
            raise SetupStopped("install_incomplete", "%s was not installed. The native installation was canceled or failed. Check Kodi's Event log, then run Start / Repair again." % requirement.name, requirement)
        return self._check_installed(requirement, addon)

    def run(self):
        checked = []
        try:
            self._check_kodi()
            own_repo = self.backend.addon(OWN_REPOSITORY.addonid)
            if not own_repo:
                raise SetupStopped("missing_repository", "Install the Mile High Nights Repository first, then reopen this wizard from Program add-ons. A standalone wizard ZIP does not provide its repository catalog.", OWN_REPOSITORY)
            self._check_installed(OWN_REPOSITORY, own_repo)
            self._check_cancelled()
            self.backend.refresh_repositories()
            for requirement in REQUIREMENTS:
                self._pause_for_native_dialog()
                addon = self._ensure(requirement)
                checked.append((requirement.name, str(addon.get("version", ""))))
                if requirement == CREW_REPOSITORY:
                    # Repository updates are asynchronous, even with builtin wait.
                    self.backend.refresh_repositories()
            self._pause_for_native_dialog()
            return Report("ready", "The required add-ons are installed, enabled, and meet this setup's minimum versions. Account connections have not been verified. Use the connection options for both Trakt add-ons and Real-Debrid.", checked=checked)
        except SetupStopped as error:
            error.report.checked = checked
            return error.report
        except Exception as error:
            return Report("kodi_error", "Kodi could not complete this step: %s. Check Kodi's Event log and rerun the wizard." % error, checked=checked)
        finally:
            self.progress.close()

    def activate_skin(self):
        """Do not cover, confirm, or race Kodi's native ten-second Keep dialog."""
        try:
            self._check_kodi()
            addon = self.backend.addon(SKIN.addonid)
            if not addon or not addon.get("enabled") or not version_at_least(addon.get("version"), SKIN.minimum):
                return Report("skin_not_ready", "Run Start / Repair first. Mile High Nights must be installed, enabled, and at version %s or newer." % SKIN.minimum, SKIN)
            self._pause_for_native_dialog()
            if self.backend.active_skin() == SKIN.addonid:
                return Report("skin_active", "Kodi's active skin is Mile High Nights.")
            if self.backend.set_skin(SKIN.addonid) is not True:
                return Report("skin_change_failed", "Kodi did not accept the skin change. Open Settings > Interface > Skin to select it.")
            start = self.backend.monotonic()
            while self.backend.monotonic() - start < 12:
                remaining = 12 - (self.backend.monotonic() - start)
                if self.backend.wait_for_abort(min(1, remaining)):
                    return Report("cancelled", "Kodi is closing. Reopen the wizard to check which skin is active.")
            self._pause_for_native_dialog()
            if self.backend.active_skin() == SKIN.addonid:
                return Report("skin_active", "Kodi's active skin is Mile High Nights.")
            return Report("skin_reverted", "Kodi did not keep Mile High Nights. Try Activate skin again and choose Yes on Kodi's Keep this skin prompt before it times out.")
        except SetupStopped as error:
            return error.report
        except Exception as error:
            return Report("kodi_error", "The skin change could not be verified: %s. Reopen the wizard to check the active skin." % error)

    def status_text(self):
        lines = ["Kodi major version: %s (this wizard supports 21)" % self.backend.kodi_major(),
                 "Active skin: %s" % self.backend.active_skin(),
                 "Kodi updates: %s" % UPDATE_MODES.get(self.backend.update_mode(), "Unknown"), ""]
        for requirement in STATUS_REQUIREMENTS:
            addon = self.backend.addon(requirement.addonid)
            if not addon:
                state = "Not installed"
            else:
                version = str(addon.get("version", "Unknown"))
                enabled = "enabled" if addon.get("enabled") else "disabled"
                satisfies = "meets minimum" if version_at_least(version, requirement.minimum) else "update needed"
                state = "%s; %s; %s" % (version, enabled, satisfies)
            lines.append("%s: %s (minimum %s)" % (requirement.name, state, requirement.minimum))
        lines += ["", "These are installed versions, not a claim that they are the latest.",
                  "Account authorization: not verified. Open each add-on to check its connection.",
                  "The wizard does not read, copy, or log account credentials."]
        return "\n".join(lines)
