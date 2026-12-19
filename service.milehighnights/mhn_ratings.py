"""Small, testable rating state machine. SPDX-License-Identifier: GPL-3.0-only."""

from collections import OrderedDict
from dataclasses import dataclass
import math
import re


PROPERTIES = (
    'MHN.Trakt.MovieRating', 'MHN.Trakt.TVRating', 'MHN.Trakt.HomeRating',
)
CACHE_SECONDS = 6 * 60 * 60
NEGATIVE_SECONDS = 5 * 60
DEBOUNCE_SECONDS = 0.6


def imdb_id(value):
    """Never interpret a numeric TMDB/TVDB ID as a Trakt ID."""
    text = str(value or '').strip()
    return text if re.fullmatch(r'tt[0-9]{5,12}', text) else ''


def rating_value(value):
    try:
        text = str(value).strip()
        if ',' in text and '.' not in text:
            text = text.replace(',', '.')
        number = float(text)
        return number if math.isfinite(number) and 0 < number <= 10 else None
    except (TypeError, ValueError):
        return None


def vote_value(value):
    text = str(value or '').strip()
    if not text or re.search(r'[^0-9,\.\s]', text):
        return None
    digits = re.sub(r'[,\.\s]', '', text)
    return int(digits) if digits else None


@dataclass(frozen=True)
class Rating:
    value: float
    votes: object = None

    @classmethod
    def parse(cls, value, votes=None):
        number = rating_value(value)
        return cls(number, vote_value(votes)) if number is not None else None


@dataclass(frozen=True)
class Selection:
    property_name: str
    container: int
    media_type: str
    imdb: str
    identity: str
    named: object = None

    @property
    def key(self):
        kind = 'movie' if self.media_type == 'movie' else 'show'
        identity = imdb_id(self.imdb)
        return (kind, identity) if identity and self.media_type in ('movie', 'tvshow', 'episode') else None

    @property
    def token(self):
        return (self.property_name, self.container, self.media_type, self.imdb, self.identity)

    @property
    def loading(self):
        return 'Loading Trakt show rating…' if self.media_type == 'episode' else 'Loading Trakt rating…'

    @property
    def unavailable(self):
        return 'Trakt show rating unavailable' if self.media_type == 'episode' else 'Trakt rating unavailable'

    def display(self, rating, named=False):
        if self.media_type == 'episode':
            prefix = 'Trakt episode' if named else 'Trakt show'
        else:
            prefix = 'Trakt'
        result = '{} {:.1f} / 10'.format(prefix, rating.value)
        if rating.votes is not None:
            result += ' · {:,} {}'.format(rating.votes, 'vote' if rating.votes == 1 else 'votes')
        return result


@dataclass(frozen=True)
class Job:
    key: tuple
    token: tuple
    generation: int


class RatingController:
    """No Kodi or network calls: adapters supply selections and finished work."""

    def __init__(self, publish, submit):
        self.publish = publish
        self.submit = submit
        self.selection = None
        self.generation = 0
        self.changed_at = 0.0
        self.pending = set()
        self.cache = OrderedDict()
        self.rendered = {}

    def _set(self, prop, value):
        if self.rendered.get(prop) != value:
            self.publish(prop, value)
            self.rendered[prop] = value

    def _clear(self):
        for prop in PROPERTIES:
            self._set(prop, '')

    def tick(self, selection, now):
        token = selection.token if selection else None
        previous = self.selection.token if self.selection else None
        if token != previous:
            self.generation += 1
            self.changed_at = now
            self.selection = selection
            self._clear()  # Remove another title's score before starting new work.
        else:
            self.selection = selection
        if selection is None:
            self._clear()
            return
        if selection.named is not None:
            self._set(selection.property_name, selection.display(selection.named, named=True))
            return
        key = selection.key
        if key is None:
            self._set(selection.property_name, selection.unavailable)
            return
        cached = self.cache.get(key)
        if cached is not None:
            expires, result = cached
            if now < expires:
                self.cache.move_to_end(key)
                self._set(selection.property_name,
                          selection.display(result) if result else selection.unavailable)
                return
            del self.cache[key]
        self._set(selection.property_name, selection.loading)
        if now - self.changed_at >= DEBOUNCE_SECONDS and key not in self.pending:
            job = Job(key, selection.token, self.generation)
            dropped = self.submit(job)
            if dropped is not None:
                self.pending.discard(dropped.key)
            self.pending.add(key)

    def accept(self, job, result, now):
        self.pending.discard(job.key)
        lifetime = CACHE_SECONDS if result else NEGATIVE_SECONDS
        self.cache[job.key] = (now + lifetime, result)
        self.cache.move_to_end(job.key)
        while len(self.cache) > 512:
            self.cache.popitem(last=False)
        current = self.selection
        if (current is not None and current.named is None
                and job.generation == self.generation and job.token == current.token):
            self._set(current.property_name, current.display(result) if result else current.unavailable)

    def stop(self):
        self.selection = None
        self.generation += 1
        self._clear()
