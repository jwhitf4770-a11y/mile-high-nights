"""Display the selected item's genuine, named Trakt rating supplied by Kodi.

Seren publishes Trakt ratings with ListItem.setRating('trakt', ...) and
dedicated Trakt_Rating / Trakt_Votes properties. The
companion reads that metadata; it does not import Seren, make HTTP requests,
open provider databases, or read account settings.
SPDX-License-Identifier: GPL-3.0-only
"""

import json
import threading
import time
from uuid import uuid4

from mhn_ratings import Rating, RatingController, Selection
from mhn_seren import apply_seren_playback
from mhn_updates import run_launch_update
from mhn_warmup import (DEFAULT_INTERVAL_MIN, WarmupScheduler, get_directory_request,
                        playback_refresh_properties)


SKIN_ID = 'skin.whitfieldcinema'
CONTEXTS = (
    ('1159', 'MHN.Trakt.MovieRating', ((6100, 'movie'), (6400, 'movie'), (6200, 'movie'), (6300, 'movie'))),
    ('1160', 'MHN.Trakt.TVRating', ((7100, 'tvshow'), (7200, 'episode'), (7300, 'tvshow'), (7400, 'tvshow'))),
    ('home', 'MHN.Trakt.HomeRating', ((5100, 'episode'), (5200, ''))),
)
# Search and full lists open in Kodi's native video browser. These are the
# view IDs declared in Mile High Nights' MyVideoNav.xml.
VIDEO_VIEWS = (50, 51, 52, 53, 54, 55, 500, 501, 502)


def read_selection(kodi, prop, ident, known_type=''):
    def label(name):
        return kodi.getInfoLabel('Container({}).ListItem.{}'.format(ident, name)).strip()

    title = label('Label')
    if not title:
        return None
    media = label('DBTYPE').lower() or known_type
    if media not in ('movie', 'tvshow', 'episode'):
        return None
    path = label('FileNameAndPath')
    named = Rating.parse(label('Rating(trakt)'), label('Votes(trakt)'))
    if named is None and path.startswith('plugin://plugin.video.seren/'):
        # Seren's globals.py maps these properties directly from rating.trakt.
        # They are a second genuine source representation, never Rating or
        # a generic IMDb/TMDB fallback. Episode properties remain episode data.
        named = Rating.parse(label('Property(Trakt_Rating)'), label('Property(Trakt_Votes)'))
    identity = '|'.join((title, path, label('Season'), label('Episode')))
    return Selection(prop, ident, media, identity, named)


def current_selection(kodi):
    if kodi.getSkinDir() != SKIN_ID:
        return None
    for window, prop, rows in CONTEXTS:
        if not kodi.getCondVisibility('Window.IsActive(' + window + ')'):
            continue
        for ident, known_type in rows:
            if kodi.getCondVisibility('Control.HasFocus({})'.format(ident)):
                return read_selection(kodi, prop, ident, known_type)
    if kodi.getCondVisibility('Window.IsActive(videos)'):
        for ident in VIDEO_VIEWS:
            if kodi.getCondVisibility('Control.HasFocus({})'.format(ident)):
                return read_selection(kodi, 'MHN.Trakt.VideoRating', ident)
    return None


BUMP_DELAY = 4.0  # seconds after playback ends, so Seren/Trakt can record it


def run_warmup(xbmc, xbmcaddon, monitor):
    """Background thread: keep Seren's list cache warm while Kodi is idle."""

    def setting_enabled():
        try:
            return xbmcaddon.Addon().getSetting('warmup.enabled').lower() != 'false'
        except Exception:
            return True

    def setting_interval():
        try:
            return xbmcaddon.Addon().getSetting('warmup.interval')
        except Exception:
            return DEFAULT_INTERVAL_MIN

    def usable():
        return (setting_enabled()
                and xbmc.getSkinDir() == SKIN_ID
                and xbmc.getCondVisibility('System.AddonIsEnabled(plugin.video.seren)'))

    def busy():
        return bool(xbmc.getCondVisibility(
            'Player.HasMedia | System.HasActiveModalDialog | Library.IsScanningVideo'))

    def fetch(route):
        reply = json.loads(xbmc.executeJSONRPC(get_directory_request(route)))
        return 'error' not in reply

    scheduler = WarmupScheduler(time.monotonic, busy, usable, fetch, setting_interval())
    while not monitor.waitForAbort(2.0):
        try:
            scheduler.set_interval(setting_interval())
            scheduler.tick()
        except RuntimeError:
            continue  # a skin switch can briefly invalidate Kodi's state


def run():
    import xbmc
    import xbmcaddon
    import xbmcgui

    window = xbmcgui.Window(10000)
    bump_at = []  # (due time, property names), filled by the notification hook

    class PlaybackMonitor(xbmc.Monitor):
        def onNotification(self, sender, method, data):
            if method != 'Player.OnStop':
                return
            try:
                names = playback_refresh_properties(json.loads(data))
            except ValueError:
                names = playback_refresh_properties(None)
            bump_at.append((time.monotonic() + BUMP_DELAY, names))

    monitor = PlaybackMonitor()

    def notify_update(message):
        xbmcgui.Dialog().notification('Mile High Nights', message, xbmcgui.NOTIFICATION_INFO, 4000, False)

    def updates_enabled():
        try:
            return xbmcaddon.Addon().getSetting('updates.onlaunch').lower() != 'false'
        except Exception:
            return True

    threading.Thread(target=run_launch_update, args=(xbmc, monitor, notify_update),
                     kwargs={'enabled': updates_enabled}, daemon=True).start()
    def seren_flag():
        import xbmcvfs
        folder = xbmcvfs.translatePath('special://profile/addon_data/service.milehighnights/')
        return folder, folder + 'seren_playback.done'

    def seren_done():
        import xbmcvfs
        return xbmcvfs.exists(seren_flag()[1])

    def seren_mark():
        import xbmcvfs
        folder, path = seren_flag()
        xbmcvfs.mkdirs(folder)
        handle = xbmcvfs.File(path, 'w')
        handle.write('1')
        handle.close()

    threading.Thread(target=apply_seren_playback, args=(xbmcaddon.Addon, monitor, seren_done, seren_mark),
                     daemon=True).start()
    threading.Thread(target=run_warmup, args=(xbmc, xbmcaddon, monitor), daemon=True).start()

    def publish(prop, value):
        if value:
            window.setProperty(prop, value)
        else:
            window.clearProperty(prop)

    controller = RatingController(publish)
    controller.stop()
    try:
        while not monitor.abortRequested():
            # A skin switch can temporarily invalidate a window or control.
            try:
                selection = current_selection(xbmc)
            except RuntimeError:
                selection = None
            controller.tick(selection)
            while bump_at and bump_at[0][0] <= time.monotonic():
                _, names = bump_at.pop(0)
                nonce = uuid4().hex
                for name in names:
                    window.setProperty(name, nonce)
            if monitor.waitForAbort(0.2 if selection is not None else 0.5):
                break
    finally:
        controller.stop()


if __name__ == '__main__':
    run()
