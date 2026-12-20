"""Filtered list views: sport events from Sport HD, favourites from Cumination.

Pure logic only. Nothing here contacts a website, reads credentials or invents
links: every item points at a path the other add-on or Kodi itself supplied.
SPDX-License-Identifier: GPL-3.0-only
"""

import re

SPORTHD_ROOT = 'plugin://plugin.video.sporthdme/'
CUMINATION_PREFIX = 'plugin://plugin.video.cumination/'
CUMINATION_ROOT = CUMINATION_PREFIX
# Cumination's own top-level folders that the Adult page exposes, by the label Cumination shows.
ADULT_ENTRIES = {'sites': 'Sites', 'favourites': 'Favourite videos'}

# Matched against the league name Sport HD appends to each event label
# ("21:00 Team vs Team - NFL"), never against team names.
SPORTS = {
    'nfl': ('NFL', ('nfl', 'national football league')),
    'ufc': ('UFC', ('ufc', 'mma', 'bellator', 'pfl')),
    'mlb': ('MLB', ('mlb', 'major league baseball')),
    'racing': ('Auto racing', ('formula 1', 'formula one', 'f1', 'formula 2', 'formula e',
                               'nascar', 'indycar', 'motogp', 'moto gp', 'superbike', 'imsa',
                               'wec', 'dtm', 'rally', 'supercars', 'motorsport', 'racing')),
}
NOT_AUTO_RACING = ('horse', 'greyhound', 'harness', 'pigeon', 'camel')

_TAGS = re.compile(r'\[/?(?:COLOR|B|I|UPPERCASE|LOWERCASE|CAPITALIZE)[^\]]*\]', re.I)


def clean_label(label):
    return _TAGS.sub('', label or '').strip()


def league_of(label):
    """The league/sport text after the last ' - ', or '' when there is none."""
    text = clean_label(label)
    if ' - ' not in text:
        return ''
    return text.rsplit(' - ', 1)[1].strip()


def _has_word(text, word):
    return re.search(r'(?<![a-z0-9])' + re.escape(word) + r'(?![a-z0-9])', text) is not None


def matches_sport(label, sport):
    entry = SPORTS.get(sport)
    league = league_of(label).lower()
    if not entry or not league:
        return False
    if sport == 'racing' and any(word in league for word in NOT_AUTO_RACING):
        return False
    return any(_has_word(league, keyword) for keyword in entry[1])


def sport_title(sport):
    entry = SPORTS.get(sport)
    return entry[0] if entry else ''


def find_live_events(root_items):
    """Find Sport HD's own Live Events entry in its root listing."""
    for item in root_items or []:
        if clean_label(item.get('label')).lower() == 'live events' and item.get('file'):
            return item['file']
    return None


def find_root_entry(root_items, label):
    """Find one of Cumination's own top-level folders by the label it shows."""
    wanted = clean_label(label).lower()
    for item in root_items or []:
        if item.get('file') and clean_label(item.get('label')).lower() == wanted:
            return item['file']
    return None


def filter_sport_events(items, sport):
    return [item for item in items or [] if item.get('file') and matches_sport(item.get('label'), sport)]


def cumination_favourites(favourites):
    """Keep only favourites that open inside Cumination."""
    result = []
    for fav in favourites or []:
        target = fav.get('path') or fav.get('windowparameter') or ''
        if target.startswith(CUMINATION_PREFIX):
            result.append({
                'label': fav.get('title') or target,
                'file': target,
                'thumbnail': fav.get('thumbnail') or '',
                'folder': fav.get('type') == 'window',
            })
    return result
