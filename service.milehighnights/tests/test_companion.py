"""Isolated behavior checks: no real Kodi, Crew, accounts or network.

SPDX-License-Identifier: GPL-3.0-only
"""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from crew_ratings import CrewRatings
from default import configure_scrobbling, main, SCROBBLER_SETTINGS, CREW_SETTINGS
from mhn_ratings import CACHE_SECONDS, NEGATIVE_SECONDS, Rating, RatingController, Selection, imdb_id
from service import current_selection


def selected(identity='tt1234567', label='First movie', kind='movie', named=None):
    return Selection('MHN.Trakt.MovieRating', 6100, kind, identity, label, named)


class RatingsTests(unittest.TestCase):
    def setUp(self):
        self.values = {}
        self.jobs = []
        self.controller = RatingController(self.values.__setitem__, lambda job: self.jobs.append(job))

    def test_debounce_and_cache(self):
        title = selected()
        self.controller.tick(title, 0)
        self.controller.tick(title, .59)
        self.assertEqual(self.jobs, [])
        self.controller.tick(title, .61)
        self.assertEqual(len(self.jobs), 1)
        for value in (1, 2, 3):
            self.controller.tick(title, value)
        self.assertEqual(len(self.jobs), 1)
        self.controller.accept(self.jobs[0], Rating(8.1, 10000), 4)
        self.assertEqual(self.values[title.property_name], 'Trakt 8.1 / 10 · 10,000 votes')
        self.controller.tick(title, CACHE_SECONDS)
        self.assertEqual(len(self.jobs), 1)
        self.controller.tick(title, CACHE_SECONDS + 5)
        self.assertEqual(len(self.jobs), 2)

    def test_change_clears_score_and_rejects_late_result(self):
        first, second = selected(), selected('tt7654321', 'Second movie')
        self.controller.tick(first, 0)
        self.controller.tick(first, 1)
        first_job = self.jobs[0]
        self.controller.tick(second, 1.1)
        self.assertEqual(self.values[second.property_name], second.loading)
        self.controller.accept(first_job, Rating(9.2, 50), 1.2)
        self.assertEqual(self.values[second.property_name], second.loading)
        self.controller.tick(None, 2)
        self.assertTrue(all(value == '' for value in self.values.values()))

    def test_negative_cache_and_invalid_identity(self):
        title = selected()
        self.controller.tick(title, 0)
        self.controller.tick(title, 1)
        self.controller.accept(self.jobs[0], None, 2)
        self.controller.tick(title, 3)
        self.assertEqual(self.values[title.property_name], title.unavailable)
        self.assertEqual(len(self.jobs), 1)
        self.controller.tick(title, NEGATIVE_SECONDS + 3)
        self.assertEqual(len(self.jobs), 2)
        invalid = selected('12345')
        self.controller.tick(invalid, 400)
        self.controller.tick(invalid, 500)
        self.assertEqual(len(self.jobs), 2)
        self.assertEqual(self.values[invalid.property_name], invalid.unavailable)

    def test_named_rating_never_needs_api_and_episode_labels_are_accurate(self):
        title = selected('', kind='episode', named=Rating(8.3, 60))
        self.controller.tick(title, 0)
        self.controller.tick(title, 10)
        self.assertEqual(self.jobs, [])
        self.assertEqual(self.values[title.property_name], 'Trakt episode 8.3 / 10 · 60 votes')
        self.assertEqual(title.display(Rating(8.4, 1)), 'Trakt show 8.4 / 10 · 1 vote')

    def test_validation_does_not_accept_fake_rating_or_numeric_id(self):
        for value in ('', '0', '1', 'tt123', '../tt1234567', 'tt1234567?key=x'):
            self.assertEqual(imdb_id(value), '')
        self.assertEqual(imdb_id('tt1234567'), 'tt1234567')
        for value in ('nan', 'inf', '-1', '0', '10.1', 'unavailable'):
            self.assertIsNone(Rating.parse(value))
        self.assertEqual(Rating.parse('8,1', '10,000'), Rating(8.1, 10000))

    def test_missing_crew_and_invalid_payload_are_graceful(self):
        provider = CrewRatings()
        with patch.object(provider, '_load', return_value=None):
            self.assertIsNone(provider.fetch('movie', 'tt1234567'))
        with patch.object(provider, '_load', side_effect=RuntimeError('unavailable')):
            self.assertIsNone(provider.fetch('show', 'tt1234567'))
        provider.module = SimpleNamespace(get_community_rating_movie=lambda ident: ('8.1', '10000'))
        with patch.object(provider, '_load', return_value=provider.module):
            self.assertEqual(provider.fetch('movie', 'tt1234567'), Rating(8.1, 10000))
            self.assertIsNone(provider.fetch('movie', '550'))

    def test_disabled_crew_does_not_import(self):
        modules = {
            'xbmc': SimpleNamespace(getCondVisibility=lambda condition: False),
            'xbmcaddon': SimpleNamespace(),
            'xbmcvfs': SimpleNamespace(),
        }
        with patch.dict(sys.modules, modules), patch('crew_ratings.importlib.import_module') as importer:
            self.assertIsNone(CrewRatings().fetch('movie', 'tt1234567'))
            importer.assert_not_called()

    def test_context_reader_uses_named_rating_and_show_id(self):
        fields = {'Label': 'Episode', 'UniqueID(imdb)': 'tt1234567', 'TVShowTitle': 'Show',
                  'Rating(trakt)': '8.5', 'Votes(trakt)': '1,000', 'Season': '2', 'Episode': '3'}
        kodi = SimpleNamespace(
            getSkinDir=lambda: 'skin.whitfieldcinema',
            getCondVisibility=lambda value: value in ('Window.IsActive(1160)', 'Control.HasFocus(7200)'),
            getInfoLabel=lambda value: fields.get(value.split('.ListItem.', 1)[1], ''),
        )
        item = current_selection(kodi)
        self.assertEqual((item.imdb, item.media_type, item.property_name),
                         ('tt1234567', 'episode', 'MHN.Trakt.TVRating'))
        self.assertEqual(item.named, Rating(8.5, 1000))
        kodi.getSkinDir = lambda: 'skin.estuary'
        self.assertIsNone(current_selection(kodi))


class SetupTests(unittest.TestCase):
    class Addon:
        def __init__(self):
            self.settings = {}
        def setSetting(self, name, value):
            self.settings[name] = value
        def getSetting(self, name):
            return self.settings.get(name, '')

    def test_explicit_configuration_changes_only_requested_flags(self):
        addons = {'script.trakt': self.Addon(), 'plugin.video.thecrew': self.Addon()}
        notices = []
        self.assertTrue(configure_scrobbling(addons.__getitem__, lambda ident: ident in addons, notices.append))
        self.assertEqual(addons['script.trakt'].settings, SCROBBLER_SETTINGS)
        self.assertEqual(addons['plugin.video.thecrew'].settings, CREW_SETTINGS)
        self.assertIn('Authorize Trakt separately', notices[-1])

    def test_missing_scrobbler_does_not_change_other_addons(self):
        with patch('default.configure_scrobbling'):
            self.assertFalse(configure_scrobbling(lambda ident: self.fail('must not touch settings'),
                                                 lambda ident: False, lambda message: None))

    def test_default_script_without_explicit_action_never_configures(self):
        notices = []
        modules = {
            'xbmc': SimpleNamespace(),
            'xbmcaddon': SimpleNamespace(),
            'xbmcgui': SimpleNamespace(Dialog=lambda: SimpleNamespace(notification=lambda *a, **kw: notices.append(a))),
        }
        with patch.dict(sys.modules, modules), patch('default.configure_scrobbling') as configure:
            self.assertFalse(main([]))
            configure.assert_not_called()
        self.assertEqual(len(notices), 1)


if __name__ == '__main__':
    unittest.main()
