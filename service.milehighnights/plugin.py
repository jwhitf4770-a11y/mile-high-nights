"""Directory views for Mile High Nights screens (plugin://service.milehighnights/).

SPDX-License-Identifier: GPL-3.0-only
"""

import json
import sys
from urllib.parse import parse_qsl

import xbmc
import xbmcgui
import xbmcplugin

from mhn_views import (ADULT_ENTRIES, CUMINATION_ROOT, SPORTHD_ROOT, SPORTS, cumination_favourites,
                       filter_sport_events, find_live_events, find_root_entry, sport_title)

HANDLE = int(sys.argv[1])
BASE = 'plugin://service.milehighnights/'


def rpc(method, params):
    reply = json.loads(xbmc.executeJSONRPC(json.dumps(
        {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))
    if 'error' in reply:
        raise RuntimeError(reply['error'].get('message', 'Kodi request failed'))
    return reply.get('result', {})


def directory(path):
    result = rpc('Files.GetDirectory', {'directory': path, 'media': 'video',
                                        'properties': ['title', 'file', 'thumbnail']})
    return result.get('files', [])


def add(label, path, folder=True, thumb=''):
    item = xbmcgui.ListItem(label=label)
    if thumb:
        item.setArt({'thumb': thumb})
    xbmcplugin.addDirectoryItem(HANDLE, path, item, folder)


def finish():
    xbmcplugin.setContent(HANDLE, 'videos')
    xbmcplugin.endOfDirectory(HANDLE)


def note(message):
    add(message, BASE + '?view=none', folder=False)


def root_view():
    for key in SPORTS:
        add(sport_title(key) + ' events', BASE + '?view=sport&sport=' + key)
    add('Cumination favourites', BASE + '?view=adult_favourites')
    for key, title in ADULT_ENTRIES.items():
        add('Cumination ' + title.lower(), BASE + '?view=adult_entry&entry=' + key)
    finish()


def sport_view(sport):
    title = sport_title(sport)
    if not title:
        note('Unknown sport')
        return finish()
    try:
        if not xbmc.getCondVisibility('System.AddonIsEnabled(plugin.video.sporthdme)'):
            note('Sport HD is not enabled. Check Kodi Add-ons.')
            return finish()
        route = find_live_events(directory(SPORTHD_ROOT))
        if not route:
            note('Sport HD has no Live Events list right now.')
            return finish()
        events = filter_sport_events(directory(route), sport)
    except Exception as error:
        xbmc.log('Mile High Nights: sport view failed: %r' % (error,), xbmc.LOGWARNING)
        note('Could not load Sport HD events. Try again in a moment.')
        return finish()
    if not events:
        note('No %s events are listed right now.' % title)
    for event in events:
        add(event['label'], event['file'], folder=event.get('filetype') != 'file',
            thumb=event.get('thumbnail') or '')
    finish()


def adult_favourites_view():
    try:
        favourites = rpc('Favourites.GetFavourites',
                         {'properties': ['path', 'window', 'windowparameter', 'thumbnail']})
        found = cumination_favourites(favourites.get('favourites') or [])
    except Exception as error:
        xbmc.log('Mile High Nights: favourites view failed: %r' % (error,), xbmc.LOGWARNING)
        note('Could not read your favourites.')
        return finish()
    if not found:
        note('No Cumination favourites yet. Long-press a site, then choose Add to favourites.')
    for fav in found:
        add(fav['label'], fav['file'], folder=fav['folder'], thumb=fav['thumbnail'])
    finish()


def adult_entry_view(key):
    label = ADULT_ENTRIES.get(key)
    if not label:
        note('Unknown Cumination list')
        return finish()
    try:
        if not xbmc.getCondVisibility('System.AddonIsEnabled(plugin.video.cumination)'):
            note('Cumination is not enabled. Check Kodi Add-ons.')
            return finish()
        route = find_root_entry(directory(CUMINATION_ROOT), label)
        if not route:
            note('Cumination has no "%s" list right now.' % label)
            return finish()
        entries = directory(route)
    except Exception as error:
        xbmc.log('Mile High Nights: Cumination list failed: %r' % (error,), xbmc.LOGWARNING)
        note('Could not load that Cumination list. Try again in a moment.')
        return finish()
    if not entries:
        note('Nothing in "%s" yet.' % label)
    for entry in entries:
        if entry.get('file'):
            add(entry.get('label') or entry['file'], entry['file'],
                folder=entry.get('filetype') != 'file', thumb=entry.get('thumbnail') or '')
    finish()


def main():
    params = dict(parse_qsl(sys.argv[2][1:] if len(sys.argv) > 2 else ''))
    view = params.get('view')
    if view == 'sport':
        sport_view(params.get('sport', ''))
    elif view == 'adult_favourites':
        adult_favourites_view()
    elif view == 'adult_entry':
        adult_entry_view(params.get('entry', ''))
    elif view == 'none':
        finish()
    else:
        root_view()


main()
