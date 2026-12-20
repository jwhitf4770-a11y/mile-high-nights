"""Check for add-on updates shortly after Kodi starts.

Kodi only installs add-on updates by itself when "Install updates automatically" is on,
and then only on its own schedule. This asks Kodi to refresh its repositories once per
launch and turns that setting on, so skin, companion and Seren updates arrive without a visit
to the add-on browser.

SPDX-License-Identifier: GPL-3.0-only
"""
import json

START_DELAY = 45.0  # seconds; lets Kodi finish starting and the network come up
AUTO_INSTALL = 0    # Kodi's general.addonupdates: 0 install, 1 notify only, 2 never


def run_launch_update(xbmc, monitor, notify, delay=START_DELAY, enabled=lambda: True):
    """Returns True when a repository refresh was requested."""
    if monitor.waitForAbort(delay) or not enabled():
        return False
    try:
        reply = json.loads(xbmc.executeJSONRPC(json.dumps({
            'jsonrpc': '2.0', 'id': 1, 'method': 'Settings.GetSettingValue',
            'params': {'setting': 'general.addonupdates'}})))
        if reply.get('result', {}).get('value') != AUTO_INSTALL:
            xbmc.executeJSONRPC(json.dumps({
                'jsonrpc': '2.0', 'id': 1, 'method': 'Settings.SetSettingValue',
                'params': {'setting': 'general.addonupdates', 'value': AUTO_INSTALL}}))
    except (ValueError, RuntimeError):
        pass  # the refresh below is still useful
    notify('Checking for add-on updates')
    xbmc.executebuiltin('UpdateAddonRepos')
    return True
