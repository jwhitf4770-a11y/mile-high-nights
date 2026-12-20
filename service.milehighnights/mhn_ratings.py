"""Validate and present named Trakt metadata. SPDX-License-Identifier: GPL-3.0-only."""

from dataclasses import dataclass
import math
import re


PROPERTIES = (
    'MHN.Trakt.MovieRating', 'MHN.Trakt.TVRating', 'MHN.Trakt.HomeRating',
    'MHN.Trakt.VideoRating',
)


def rating_value(value):
    if isinstance(value, bool):
        return None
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
    identity: str
    named: object = None

    @property
    def token(self):
        return (self.property_name, self.container, self.media_type, self.identity)

    @property
    def unavailable(self):
        return 'Trakt episode rating unavailable' if self.media_type == 'episode' else 'Trakt rating unavailable'

    def display(self):
        if self.named is None:
            return self.unavailable
        prefix = 'Trakt episode' if self.media_type == 'episode' else 'Trakt'
        result = '{} {:.1f} / 10'.format(prefix, self.named.value)
        if self.named.votes is not None:
            result += ' · {:,} {}'.format(self.named.votes, 'vote' if self.named.votes == 1 else 'votes')
        return result


class RatingController:
    """No account/network work; fresh metadata replaces an absent rating immediately."""

    def __init__(self, publish):
        self.publish = publish
        self.selection = None
        self.rendered = {}

    def _set(self, prop, value):
        if self.rendered.get(prop) != value:
            self.publish(prop, value)
            self.rendered[prop] = value

    def _clear(self):
        for prop in PROPERTIES:
            self._set(prop, '')

    def tick(self, selection):
        token = selection.token if selection else None
        previous = self.selection.token if self.selection else None
        if token != previous:
            self._clear()
        self.selection = selection
        if selection is None:
            self._clear()
        else:
            self._set(selection.property_name, selection.display())

    def stop(self):
        self.selection = None
        self._clear()
