"""Explicit public Seren actions. No provider imports or credential access.

SPDX-License-Identifier: GPL-3.0-only
"""

import re


SEREN_ID = 'plugin.video.seren'
MIN_SEREN_VERSION = (3, 0, 81)
SYNC_COMMAND = 'RunPlugin(plugin://plugin.video.seren/?action=forceTraktSync)'
RD_AUTH_COMMAND = 'RunPlugin(plugin://plugin.video.seren/?action=authRealDebrid)'


def require_seren(addon_factory, enabled):
    if not enabled(SEREN_ID):
        raise RuntimeError('Enable Seren, then try again.')
    addon = addon_factory(SEREN_ID)
    version = addon.getAddonInfo('version')
    match = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)(?:[.+~-].*)?', version or '')
    if not match or tuple(map(int, match.groups())) < MIN_SEREN_VERSION:
        raise RuntimeError('Update Seren to 3.0.81 or newer, then try again.')
    return addon


def authorize_realdebrid(addon_factory, enabled, execute, notify):
    """Enable only the chosen service and let Seren own its device-code flow."""
    previous = None
    addon = None
    try:
        addon = require_seren(addon_factory, enabled)
        previous = addon.getSetting('realdebrid.enabled')
        addon.setSetting('realdebrid.enabled', 'true')
        if addon.getSetting('realdebrid.enabled').lower() != 'true':
            raise RuntimeError('Could not enable Real-Debrid in Seren settings.')
        execute(RD_AUTH_COMMAND)
        return True
    except Exception as error:
        if addon is not None and previous is not None:
            try:
                addon.setSetting('realdebrid.enabled', previous)
            except Exception:
                pass
        allowed = {
            'Enable Seren, then try again.',
            'Update Seren to 3.0.81 or newer, then try again.',
            'Could not enable Real-Debrid in Seren settings.',
        }
        # Never publish raw provider exceptions or settings values.
        message = str(error)
        notify(message if message in allowed else 'Seren authorization could not open.')
        return False
