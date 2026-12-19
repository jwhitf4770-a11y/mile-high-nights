"""Focused-title Trakt ratings for the Mile High Nights skin.

SPDX-License-Identifier: GPL-3.0-only
"""

from queue import Empty, Full, Queue
from threading import Event, Thread
import time
from urllib.parse import parse_qs, urlparse

from crew_ratings import CrewRatings
from mhn_ratings import Rating, RatingController, Selection, imdb_id


SKIN_ID = 'skin.whitfieldcinema'
CONTEXTS = (
    ('1159', 'MHN.Trakt.MovieRating', ((6100, 'movie'),)),
    ('1160', 'MHN.Trakt.TVRating', ((7100, 'tvshow'), (7200, 'episode'), (7300, 'tvshow'))),
    ('home', 'MHN.Trakt.HomeRating', ((5100, 'episode'), (5200, ''))),
)


def current_selection(kodi):
    if kodi.getSkinDir() != SKIN_ID:
        return None
    for window, prop, rows in CONTEXTS:
        if not kodi.getCondVisibility('Window.IsActive(' + window + ')'):
            continue
        for ident, known_type in rows:
            if not kodi.getCondVisibility('Control.HasFocus({})'.format(ident)):
                continue
            def label(name):
                return kodi.getInfoLabel('Container({}).ListItem.{}'.format(ident, name)).strip()
            title = label('Label')
            if not title:
                return None
            media = known_type or label('DBTYPE').lower()
            if media not in ('movie', 'tvshow', 'episode'):
                media = 'episode' if label('TVShowTitle') else ''
            path = label('FileNameAndPath')
            candidates = []
            if media == 'episode':
                candidates.extend((label('Property(tvshow.imdb_id)'), label('Property(tvshow.imdb)')))
            # The selected rows are Crew feeds. In Crew's progress.py episode
            # UniqueIDs and the plugin URL's imdb parameter identify the show.
            candidates.extend((label('UniqueID(imdb)'), label('Property(imdb_id)'), label('IMDBNumber')))
            if path.startswith('plugin://plugin.video.thecrew/'):
                candidates.extend(parse_qs(urlparse(path).query).get('imdb', []))
            identity = next((imdb_id(value) for value in candidates if imdb_id(value)), '')
            named = Rating.parse(label('Rating(trakt)'), label('Votes(trakt)'))
            return Selection(prop, ident, media, identity,
                             '|'.join((title, path, label('Season'), label('Episode'))), named)
    return None


class Worker:
    """One request at a time, at most one waiting selection; never GUI-thread HTTP."""
    def __init__(self):
        self.requests = Queue(maxsize=1)
        self.results = Queue()
        self.stopping = Event()
        self.desired_token = None
        self.thread = Thread(target=self._run, name='MileHighNightsRatings', daemon=True)
        self.thread.start()

    def submit(self, job):
        dropped = None
        try:
            self.requests.put_nowait(job)
        except Full:
            try:
                dropped = self.requests.get_nowait()
            except Empty:
                pass
            self.requests.put_nowait(job)
        return dropped

    def _run(self):
        provider = CrewRatings()
        while not self.stopping.is_set():
            try:
                job = self.requests.get(timeout=0.25)
            except Empty:
                continue
            if job.token != self.desired_token:
                self.results.put((job, None, True))
                continue
            result = provider.fetch(*job.key)
            self.results.put((job, result, False))


def run():
    import xbmc
    import xbmcgui
    window = xbmcgui.Window(10000)
    monitor = xbmc.Monitor()
    worker = Worker()

    def publish(prop, value):
        if value:
            window.setProperty(prop, value)
        else:
            window.clearProperty(prop)

    controller = RatingController(publish, worker.submit)
    controller.stop()
    try:
        while not monitor.abortRequested():
            now = time.monotonic()
            # Read the selection before applying completed work, so a prior
            # title's late response cannot briefly appear on the new title.
            selection = current_selection(xbmc)
            worker.desired_token = selection.token if selection else None
            controller.tick(selection, now)
            while True:
                try:
                    job, result, skipped = worker.results.get_nowait()
                except Empty:
                    break
                if skipped:
                    controller.pending.discard(job.key)
                else:
                    controller.accept(job, result, now)
            if monitor.waitForAbort(0.2 if xbmc.getSkinDir() == SKIN_ID else 1.0):
                break
    finally:
        worker.stopping.set()
        controller.stop()


if __name__ == '__main__':
    run()
