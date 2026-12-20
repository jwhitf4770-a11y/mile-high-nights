"""Explicit settings/progress actions; never authorize or scrobble by itself.

SPDX-License-Identifier: GPL-3.0-only
"""

import sys
from urllib.parse import parse_qs


SCROBBLER_SETTINGS = {
    'scrobble_movie': 'true',
    'scrobble_episode': 'true',
    'ExcludeHTTP': 'false',
    'ExcludePlugin': 'false',
    'ExcludeScript': 'false',
}
CREW_SETTINGS = {'tracker.service': '0', 'trakt.scrobble': 'false'}


def configure_scrobbling(addon_factory, enabled, notify):
    """Called only by action=configure_scrobbling, never by the service."""
    if not enabled('script.trakt'):
        notify('Enable the official Trakt add-on, then try again.')
        return False
    saved = []
    try:
        targets = [(addon_factory('script.trakt'), SCROBBLER_SETTINGS)]
        has_crew = enabled('plugin.video.thecrew')
        if has_crew:
            targets.append((addon_factory('plugin.video.thecrew'), CREW_SETTINGS))
        for addon, settings in targets:
            for name, value in settings.items():
                saved.append((addon, name, addon.getSetting(name)))
                addon.setSetting(name, value)
                if addon.getSetting(name).lower() != value:
                    raise RuntimeError('A requested setting was not saved')
    except Exception:
        for addon, name, previous in reversed(saved):
            try:
                addon.setSetting(name, previous)
            except Exception:
                pass
        notify('Setup was incomplete. Check Trakt and The Crew settings.')
        return False
    message = 'Trakt scrobbling selected. Authorize Trakt separately.'
    if not has_crew:
        message += ' The Crew is not enabled.'
    notify(message)
    return True


def main(arguments=None):
    import xbmc
    import xbmcaddon
    import xbmcgui
    arguments = sys.argv[1:] if arguments is None else arguments
    options = parse_qs('&'.join(str(value).lstrip('?') for value in arguments))
    notify = lambda message: xbmcgui.Dialog().notification('Mile High Nights', message, time=7000)
    action = options.get('action', [''])[0]
    if action == 'refresh_progress':
        from crew_progress import refresh_progress
        refresh_progress(xbmcgui.Window(10000))
        return True
    if action == 'sync_progress':
        from progress_ui import run_sync_progress
        return run_sync_progress()
    if action != 'configure_scrobbling':
        notify('Use the progress or Trakt buttons in Mile High Nights settings.')
        return False
    enabled = lambda ident: xbmc.getCondVisibility('System.HasAddon(' + ident + ')')
    return configure_scrobbling(xbmcaddon.Addon, enabled, notify)


if __name__ == '__main__':
    main()
