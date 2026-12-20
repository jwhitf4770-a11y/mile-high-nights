"""Read-only installed-skin checks; no settings, logs, uploads, or repairs.

SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import PurePosixPath
import xml.etree.ElementTree as ET

from .setup_core import COMPANION, SKIN, TRAKT, version_at_least

MAX_MANIFEST_BYTES = 262144
SKIN_FILES = ("Home.xml", "Font.xml", "Includes.xml")
DEPENDENCIES = (("xbmc.gui", "Kodi GUI", "5.17.0"),
                (TRAKT.addonid, "Trakt", TRAKT.minimum),
                (COMPANION.addonid, "Companion", COMPANION.minimum))


def display(value):
    """Keep status lines short; do not return arbitrary exception details."""
    return str(value or "Unknown").replace("\r", " ").replace("\n", " ")[:100]


def installed_line(addon, minimum=None):
    if addon is None:
        return "Not installed"
    version = str(addon.get("version") or "Unknown")
    enabled = addon.get("enabled")
    state = "enabled" if enabled is True else "disabled" if enabled is False else "enabled state unknown"
    text = "%s; %s" % (display(version), state)
    if minimum:
        text += "; minimum %s%s" % (minimum, "" if version_at_least(version, minimum) else " — update needed")
    return text


def skin_file_report(backend, addon_factory, vfs):
    """Inspect only declared skin files and three dependency package versions.

    Dependencies are injected so tests can verify every path read. Kodi 21.3's
    xbmc.getSkinDir() also reads lookandfeel.skin, so it cannot independently
    confirm the rendered skin. A complete file set does not prove that Kodi can
    render or retain the skin.
    """
    lines = ["MILE HIGH NIGHTS — SKIN FILE CHECK"]
    issues = []
    try:
        lines.append("Kodi major version: %s" % display(backend.kodi_major()))
    except Exception:
        lines.append("Kodi major version: unavailable")
    try:
        configured = backend.active_skin()
        lines.append("Configured skin: %s" % display(configured))
    except Exception:
        configured = None
        lines.append("Configured skin: unavailable")
    lines.append("Live skin loading: not independently verified by this check")
    try:
        addon = backend.addon(SKIN.addonid)
        lines.append("Installed Mile High Nights: %s" % installed_line(addon, SKIN.minimum))
    except Exception:
        addon = None
        lines.append("Installed Mile High Nights: status unavailable")
        issues.append("Installed add-on status could not be read.")

    requirements = {ident: minimum for ident, _, minimum in DEPENDENCIES}
    lines.append("")
    if addon is None:
        issues.append("The installed skin could not be located.")
        lines.append("Skin files: not checked because the installed skin is unavailable.")
    else:
        if addon.get("enabled") is False:
            issues.append("Mile High Nights is disabled.")
        if not version_at_least(addon.get("version"), SKIN.minimum):
            issues.append("Mile High Nights is below this setup's required version.")
        try:
            installed = addon_factory(SKIN.addonid)
            directory = vfs.translatePath(installed.getAddonInfo("path")).rstrip("/\\")
            if not directory:
                raise ValueError("Missing installation directory")
            manifest_path = directory + "/addon.xml"
            if not vfs.exists(manifest_path):
                lines.append("addon.xml: MISSING")
                issues.append("The installed addon.xml is missing.")
            else:
                handle = vfs.File(manifest_path, "r")
                try:
                    raw = handle.read(MAX_MANIFEST_BYTES + 1)
                finally:
                    handle.close()
                if len(raw) > MAX_MANIFEST_BYTES:
                    raise ValueError("Manifest exceeds diagnostic size limit")
                try:
                    manifest = ET.fromstring(raw)
                except (ET.ParseError, ValueError, TypeError):
                    lines.append("addon.xml: FOUND, but XML could not be read")
                    issues.append("The installed skin manifest is invalid.")
                    manifest = None
                if manifest is not None:
                    lines.append("addon.xml: FOUND")
                    lines.append("Manifest ID: %s" % display(manifest.get("id")))
                    lines.append("Manifest version: %s" % display(manifest.get("version")))
                    if manifest.tag != "addon" or manifest.get("id") != SKIN.addonid:
                        issues.append("The installed manifest has an unexpected add-on identity.")
                    if str(manifest.get("version")) != str(addon.get("version")):
                        issues.append("The installed manifest version differs from Kodi's add-on record.")
                    for requirement in manifest.findall("requires/import"):
                        ident = requirement.get("addon")
                        if ident in requirements and requirement.get("version"):
                            requirements[ident] = requirement.get("version")
                    extension = manifest.find("extension[@point='xbmc.gui.skin']")
                    resolutions = [] if extension is None else extension.findall("res")
                    if not resolutions:
                        issues.append("The installed manifest does not declare a skin resolution folder.")
                    for resolution in resolutions:
                        folder = (resolution.get("folder") or "").strip()
                        relative = PurePosixPath(folder)
                        if (not folder or relative.is_absolute() or ".." in relative.parts
                                or "\\" in folder or ":" in folder):
                            issues.append("A declared skin resolution folder could not be checked safely.")
                            continue
                        lines.append("Resolution folder: %s%s" % (display(folder),
                                     " (default)" if resolution.get("default") == "true" else ""))
                        for filename in SKIN_FILES:
                            name = relative.as_posix() + "/" + filename
                            present = vfs.exists(directory + "/" + name)
                            lines.append("%s: %s" % (name, "FOUND" if present else "MISSING"))
                            if not present:
                                issues.append("The installed %s is missing." % name)
        except Exception:
            issues.append("The installed skin directory or manifest could not be read.")
            lines.append("Skin directory / manifest access: could not complete")

    lines += ["", "DEPENDENCY VERSIONS"]
    for ident, label, fallback in DEPENDENCIES:
        minimum = requirements.get(ident, fallback)
        try:
            if ident == "xbmc.gui":
                # Kodi 21.3's GetAddonDetails excludes extension-point packages
                # with UNKNOWN type. The Python API can read their metadata;
                # its Addon constructor only returns enabled packages.
                version = addon_factory(ident).getAddonInfo("version")
                dependency = {"version": version, "enabled": True}
            else:
                dependency = backend.addon(ident)
            lines.append("%s: %s" % (label, installed_line(dependency, minimum)))
            if dependency is None or dependency.get("enabled") is False:
                issues.append("%s is missing or disabled." % label)
            elif not version_at_least(dependency.get("version"), minimum):
                issues.append("%s is below the skin's required version." % label)
        except Exception:
            lines.append("%s: status unavailable" % label)
            issues.append("%s package status could not be checked." % label)

    lines += ["", "RESULT"]
    if issues:
        lines.extend(dict.fromkeys(issues))
    else:
        lines.append("Declared skin files and dependency versions passed these checks.")
    if configured is not None and configured != SKIN.addonid:
        lines.append("Mile High Nights is not the configured skin.")
    lines += ["The cause of any skin-load failure remains unconfirmed.",
              "Read-only check. No account settings, Kodi logs or uploads were accessed."]
    return "\n".join(lines)
