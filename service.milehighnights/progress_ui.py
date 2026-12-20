"""Kodi adapter for a user-requested native Seren sync.

SPDX-License-Identifier: GPL-3.0-only
"""

from seren_progress import request_sync


def run_sync_progress():
    import xbmc
    import xbmcaddon
    import xbmcgui

    window = xbmcgui.Window(10000)
    notify = lambda message: xbmcgui.Dialog().notification('Mile High Nights', message, time=7000)
    enabled = lambda ident: xbmc.getCondVisibility('System.AddonIsEnabled(' + ident + ')')
    return request_sync(window, xbmcaddon.Addon, enabled, xbmc.executebuiltin, notify)
