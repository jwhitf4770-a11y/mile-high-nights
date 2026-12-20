"""Metadata and scrobbling checks: no Kodi, providers, accounts or network.

SPDX-License-Identifier: GPL-3.0-only
"""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from default import configure_scrobbling, main, SCROBBLER_SETTINGS, SEREN_SETTINGS
from mhn_ratings import PROPERTIES, Rating, RatingController, Selection
from service import current_selection


def kodi_item(fields, window='1159', control=6100, skin='skin.whitfieldcinema'):
    reads = []
    def info(value):
        name = value.split('.ListItem.', 1)[1]
        reads.append(name)
        if name in ('Rating', 'Votes', 'UserRating'):
            raise AssertionError('Generic ratings must never be labelled Trakt')
        return fields.get(name, '')
    return SimpleNamespace(
        getSkinDir=lambda: skin,
        getCondVisibility=lambda value: value in (
            'Window.IsActive({})'.format(window), 'Control.HasFocus({})'.format(control)),
        getInfoLabel=info, reads=reads)


def selected(title='First movie', rating=None, media='movie', prop='MHN.Trakt.MovieRating'):
    return Selection(prop, 6100, media, title, rating)


class RatingsTests(unittest.TestCase):
    def setUp(self):
        self.values, self.changes = {}, []
        def publish(prop, value):
            self.values[prop] = value
            self.changes.append((prop, value))
        self.controller = RatingController(publish)

    def test_movie_rating_is_genuine_named_source_even_without_any_ids(self):
        kodi = kodi_item({'Label': 'Movie', 'DBTYPE': 'movie',
                          'Rating(trakt)': '8.1', 'Votes(trakt)': '10,000',
                          'Rating': '9.9', 'Votes': '999'})
        item = current_selection(kodi)
        self.controller.tick(item)
        self.assertEqual(self.values[item.property_name], 'Trakt 8.1 / 10 · 10,000 votes')
        self.assertNotIn('UniqueID(imdb)', kodi.reads)

    def test_missing_named_rating_does_not_substitute_default_rating(self):
        kodi = kodi_item({'Label': 'Movie', 'DBTYPE': 'movie', 'Rating': '9.9',
                          'Property(rating.tmdb)': '9.7', 'UserRating': '10'})
        item = current_selection(kodi)
        self.controller.tick(item)
        self.assertIsNone(item.named)
        self.assertEqual(self.values[item.property_name], 'Trakt rating unavailable')

    def test_seren_dedicated_trakt_properties_are_a_genuine_fallback(self):
        fields = {'Label': 'Movie', 'DBTYPE': 'movie',
                  'FileNameAndPath': 'plugin://plugin.video.seren/?action=getSources',
                  'Property(Trakt_Rating)': '7.4', 'Property(Trakt_Votes)': '234',
                  'Rating': '9.9'}
        item = current_selection(kodi_item(fields, window='videos', control=51))
        self.assertEqual(item.display(), 'Trakt 7.4 / 10 · 234 votes')
        fields.update({'Rating(trakt)': '8.1', 'Votes(trakt)': '300'})
        item = current_selection(kodi_item(fields, window='videos', control=51))
        self.assertEqual(item.display(), 'Trakt 8.1 / 10 · 300 votes')

    def test_seren_property_fallback_preserves_episode_identity(self):
        fields = {'Label': 'Episode', 'DBTYPE': 'episode',
                  'FileNameAndPath': 'plugin://plugin.video.seren/?action=getSources',
                  'Property(Trakt_Rating)': '7.4', 'Property(Trakt_Votes)': '234',
                  'Property(tvshow.rating)': '8.8'}
        item = current_selection(kodi_item(fields, window='home', control=5100))
        self.assertEqual(item.display(), 'Trakt episode 7.4 / 10 · 234 votes')

    def test_dedicated_provider_fallback_is_not_applied_to_unverified_providers(self):
        for path in ('plugin://another.provider/?action=play', 'file:///movie.mkv',
                     'plugin://plugin.video.seren.other/?action=play'):
            with self.subTest(path=path):
                fields = {'Label': 'Movie', 'DBTYPE': 'movie', 'FileNameAndPath': path,
                          'Property(Trakt_Rating)': '8.1'}
                item = current_selection(kodi_item(fields, window='videos', control=50))
                self.assertEqual(item.display(), 'Trakt rating unavailable')

    def test_late_metadata_replaces_unavailable_without_negative_cache(self):
        fields = {'Label': 'Movie', 'DBTYPE': 'movie'}
        kodi = kodi_item(fields)
        first = current_selection(kodi)
        self.controller.tick(first)
        fields.update({'Rating(trakt)': '7.6', 'Votes(trakt)': '42'})
        second = current_selection(kodi)
        self.assertEqual(first.token, second.token)
        self.controller.tick(second)
        self.assertEqual(self.values[first.property_name], 'Trakt 7.6 / 10 · 42 votes')

    def test_selection_change_clears_prior_rating_before_missing_value(self):
        first = selected(rating=Rating(8.1, 10))
        self.controller.tick(first)
        self.changes.clear()
        second = selected('Second movie')
        self.controller.tick(second)
        changes = [value for prop, value in self.changes if prop == second.property_name]
        self.assertEqual(changes, ['', 'Trakt rating unavailable'])

    def test_tv_show_and_episode_labels_do_not_confuse_parent_rating(self):
        show = current_selection(kodi_item({'Label': 'Show', 'DBTYPE': 'tvshow',
                                            'Rating(trakt)': '8.4', 'Votes(trakt)': '100'},
                                           window='1160', control=7100))
        episode = current_selection(kodi_item({'Label': 'Episode', 'DBTYPE': 'episode',
                                               'Rating(trakt)': '7.2', 'Votes(trakt)': '1',
                                               'Property(tvshow.rating)': '8.4'},
                                              window='1160', control=7200))
        self.assertEqual(show.display(), 'Trakt 8.4 / 10 · 100 votes')
        self.assertEqual(episode.display(), 'Trakt episode 7.2 / 10 · 1 vote')
        missing = current_selection(kodi_item({'Label': 'Episode', 'DBTYPE': 'episode',
                                               'Property(tvshow.rating)': '8.4',
                                               'UniqueID(imdb)': 'tt1234567'},
                                              window='videos', control=50))
        self.assertEqual(missing.display(), 'Trakt episode rating unavailable')

    def test_all_native_video_views_follow_selected_movie_metadata(self):
        for control in (50, 51, 52, 53, 54, 55, 500, 501, 502):
            with self.subTest(control=control):
                item = current_selection(kodi_item({'Label': 'Movie', 'DBTYPE': 'movie',
                                                    'Rating(trakt)': '8.5'},
                                                   window='videos', control=control))
                self.assertEqual(item.property_name, 'MHN.Trakt.VideoRating')
                self.assertEqual(item.container, control)
                self.assertEqual(item.display(), 'Trakt 8.5 / 10')

    def test_search_history_and_navigation_folders_are_not_titles(self):
        for fields in ({'Label': 'New search'}, {'Label': 'Next page', 'DBTYPE': 'file'},
                       {'DBTYPE': 'movie', 'Rating(trakt)': '7.1'}):
            self.assertIsNone(current_selection(kodi_item(fields, window='videos', control=50)))

    def test_home_mixed_continue_watching_uses_actual_media_type(self):
        item = current_selection(kodi_item({'Label': 'Paused movie', 'DBTYPE': 'movie',
                                            'Rating(trakt)': '7.9'},
                                           window='home', control=5200))
        self.assertEqual(item.media_type, 'movie')
        self.assertEqual(item.property_name, 'MHN.Trakt.HomeRating')
        episode = current_selection(kodi_item({'Label': 'Next episode', 'DBTYPE': 'episode',
                                               'Rating(trakt)': '8.0'},
                                              window='home', control=5100))
        self.assertEqual(episode.display(), 'Trakt episode 8.0 / 10')

    def test_unrelated_skin_window_or_control_clears_display(self):
        self.controller.tick(selected(rating=Rating(8.0)))
        for kodi in (kodi_item({'Label': 'Movie'}, skin='skin.estuary'),
                     kodi_item({'Label': 'Movie'}, window='settings'),
                     kodi_item({'Label': 'Movie'}, control=9000)):
            self.assertIsNone(current_selection(kodi))
            self.controller.tick(current_selection(kodi))
            self.assertTrue(all(self.values[prop] == '' for prop in PROPERTIES))

    def test_switching_between_custom_and_native_views_keeps_properties_separate(self):
        custom = selected(rating=Rating(8.0))
        native = selected('Search result', Rating(7.0), prop='MHN.Trakt.VideoRating')
        self.controller.tick(custom)
        self.controller.tick(native)
        self.assertEqual(self.values[custom.property_name], '')
        self.assertEqual(self.values[native.property_name], 'Trakt 7.0 / 10')
        self.controller.stop()
        self.assertTrue(all(self.values[prop] == '' for prop in PROPERTIES))

    def test_invalid_values_are_not_presented_as_ratings(self):
        for value in ('', 'nan', 'inf', '-1', '0', '10.1', 'unavailable', True):
            with self.subTest(value=value):
                self.assertIsNone(Rating.parse(value))
        self.assertEqual(Rating.parse('8,1', '10,000'), Rating(8.1, 10000))
        self.assertEqual(Rating.parse('8.1', '1 234'), Rating(8.1, 1234))
        self.assertEqual(Rating.parse('8.1', 'not known'), Rating(8.1))


class SetupTests(unittest.TestCase):
    class Addon:
        def __init__(self, settings=None):
            self.settings = dict(settings or {})
            self.reads = []
        def setSetting(self, name, value):
            self.settings[name] = value
        def getSetting(self, name):
            self.reads.append(name)
            return self.settings.get(name, '')

    def test_explicit_scrobbling_changes_only_selected_flags_and_preserves_accounts(self):
        addons = {
            'script.trakt': self.Addon({'authorization': 'unchanged'}),
            'plugin.video.seren': self.Addon({'trakt.auth': 'unchanged', 'rd.auth': 'unchanged',
                                              'trakt.scrobbling': 'true'}),
            'plugin.video.thecrew': self.Addon({'trakt.scrobble': 'true'}),
        }
        notices = []
        self.assertTrue(configure_scrobbling(addons.__getitem__, lambda ident: ident in addons, notices.append))
        self.assertEqual({key: addons['script.trakt'].settings[key] for key in SCROBBLER_SETTINGS},
                         SCROBBLER_SETTINGS)
        self.assertEqual(addons['plugin.video.seren'].settings,
                         {'trakt.auth': 'unchanged', 'rd.auth': 'unchanged', **SEREN_SETTINGS})
        self.assertEqual(addons['plugin.video.seren'].reads, ['trakt.scrobbling', 'trakt.scrobbling'])
        self.assertEqual(addons['plugin.video.thecrew'].reads, [])
        self.assertEqual(addons['plugin.video.thecrew'].settings, {'trakt.scrobble': 'true'})
        self.assertIn('Authorize Trakt separately', notices[-1])

    def test_missing_official_scrobbler_leaves_other_addons_untouched(self):
        self.assertFalse(configure_scrobbling(lambda ident: self.fail('must not touch settings'),
                                             lambda ident: False, lambda message: None))

    def test_failed_setting_verification_rolls_back_prior_changes(self):
        class RefusesFalse(self.Addon):
            def setSetting(self, name, value):
                if value != 'false':
                    super().setSetting(name, value)
        official = self.Addon({key: 'false' for key in SCROBBLER_SETTINGS})
        seren = RefusesFalse({'trakt.scrobbling': 'true'})
        before = dict(official.settings)
        addons = {'script.trakt': official, 'plugin.video.seren': seren}
        notices = []
        self.assertFalse(configure_scrobbling(addons.__getitem__, lambda ident: True, notices.append))
        self.assertEqual(official.settings, before)
        self.assertEqual(seren.settings, {'trakt.scrobbling': 'true'})
        self.assertIn('incomplete', notices[-1])

    def test_absent_seren_requires_configuring_again_after_it_is_enabled(self):
        official = self.Addon()
        notices = []
        self.assertTrue(configure_scrobbling(lambda ident: official, lambda ident: ident == 'script.trakt',
                                            notices.append))
        self.assertIn('select this again after enabling', notices[-1])

    def test_default_script_never_configures_or_launches_provider_work(self):
        notices = []
        modules = {
            'xbmc': SimpleNamespace(),
            'xbmcaddon': SimpleNamespace(),
            'xbmcgui': SimpleNamespace(Dialog=lambda: SimpleNamespace(
                notification=lambda *args, **kwargs: notices.append(args))),
        }
        with patch.dict(sys.modules, modules), patch('default.configure_scrobbling') as configure:
            self.assertFalse(main([]))
            configure.assert_not_called()
        self.assertEqual(len(notices), 1)


if __name__ == '__main__':
    unittest.main()
