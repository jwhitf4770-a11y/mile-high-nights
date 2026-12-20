"""Display the selected item's genuine, named Trakt rating supplied by Kodi.

Seren publishes Trakt ratings with ListItem.setRating('trakt', ...) and
dedicated Trakt_Rating / Trakt_Votes properties. The
companion reads that metadata; it does not import Seren, make HTTP requests,
open provider databases, or read account settings.
SPDX-License-Identifier: GPL-3.0-only
"""

from mhn_ratings import Rating, RatingController, Selection


SKIN_ID = 'skin.whitfieldcinema'
CONTEXTS = (
    ('1159', 'MHN.Trakt.MovieRating', ((6100, 'movie'),)),
    ('1160', 'MHN.Trakt.TVRating', ((7100, 'tvshow'), (7200, 'episode'), (7300, 'tvshow'))),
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


def run():
    import xbmc
    import xbmcgui

    window = xbmcgui.Window(10000)
    monitor = xbmc.Monitor()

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
            if monitor.waitForAbort(0.2 if selection is not None else 0.5):
                break
    finally:
        controller.stop()


if __name__ == '__main__':
    run()
