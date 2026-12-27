"""Enforce verified Seren 3.0.81 media, account and widget route contracts."""
import unittest
from urllib.parse import parse_qs, urlsplit

from test_progress_skin import ScreenState, skin_documents


MAIN_FILES = ('Home.xml', 'Includes_Whitfield.xml', 'Includes_Discovery.xml',
              'Custom_1156_CinemaSettings.xml', 'Custom_1157_Trakt.xml',
              'Custom_1158_RealDebrid.xml', 'Custom_1159_Movies.xml',
              'Custom_1160_TV.xml', 'SkinSettings.xml')
PROVIDER = 'System.HasAddon(plugin.video.seren)'


class ResumeState(ScreenState):
    def __init__(self, native=0, percent=None):
        super().__init__({})
        self.values = {'ListItem.PercentPlayed': str(native),
                       'ListItem.Property(percentplayed)': '' if percent is None else str(percent),
                       'ListItem.TVShowTitle': ''}

    def info(self, value):
        return self.values.get(value, super().info(value))


class SerenSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = skin_documents()

    def control(self, filename, ident):
        return self.documents['xml/' + filename].find(".//control[@id='%s']" % ident)

    def test_widgets_use_actual_seren_lists_and_shared_refresh_properties(self):
        expected = {
            'WCNextEpisodes': ('showsNextUp', {}, 'episodes'),
            'WCContinueEpisodes': ('onDeckShows', {}, 'episodes'),
            'WCContinueMovies': ('onDeckMovies', {}, 'movies'),
            'WCDiscoveryMovieTrending': ('movieTrendingRecent', {}, 'movies'),
            'WCDiscoveryMovieRecommended': ('moviesRecommended', {}, 'movies'),
            'WCDiscoveryMovieContinue': ('onDeckMovies', {}, 'movies'),
            'WCDiscoveryMyShows': ('showsRecentlyWatched', {}, 'episodes'),
            'WCDiscoveryNextEpisodes': ('showsNextUp', {}, 'episodes'),
            'WCDiscoveryTVTrending': ('genericEndpoint', {'mediatype': 'shows', 'endpoint': 'trending'}, 'episodes'),
        }
        variables = {node.get('name'): node for filename in ('Includes_Whitfield.xml', 'Includes_Discovery.xml')
                     for node in self.documents['xml/' + filename].findall('variable')}
        for name, (action, extra, refresh) in expected.items():
            with self.subTest(variable=name):
                value = variables[name].find('value')
                self.assertEqual(value.get('condition'), PROVIDER)
                url = urlsplit(value.text)
                self.assertEqual((url.scheme, url.netloc, url.path), ('plugin', 'plugin.video.seren', '/'))
                query = parse_qs(url.query)
                wanted = {'action': [action], 'reload': ['$INFO[Window(Home).Property(widgetreload-' + refresh + ')]']}
                wanted.update({key: [val] for key, val in extra.items()})
                self.assertEqual(query, wanted)
                self.assertNotIn('myShows', value.text, 'Menu folders must not populate a series row')
                self.assertNotIn('showsMyProgress', value.text, 'Collected-only progress is not all watched shows')

    def test_media_buttons_use_verified_seren_routes_with_missing_addon_guards(self):
        routes = (
            
            ('Custom_1159_Movies.xml', 105, 'moviesSearch'),
            ('Custom_1160_TV.xml', 105, 'showsSearch'),
            ('Custom_1158_RealDebrid.xml', 603, 'realdebridTransfers'),
        )
        for filename, ident, route in routes:
            with self.subTest(screen=filename, control=ident):
                actions = self.control(filename, ident).findall('onclick')
                self.assertEqual(len(actions), 2)
                self.assertEqual(actions[0].get('condition'), PROVIDER)
                self.assertEqual(actions[0].text,
                                 'ActivateWindow(videos,"plugin://plugin.video.seren/?action=' + route + '",return)')
                self.assertEqual(actions[1].get('condition'), '![' + PROVIDER + ']')
                self.assertTrue(actions[1].text.startswith('Notification('))

    def test_end_of_every_discovery_row_opens_its_full_seren_list(self):
        routes = {
            ('Custom_1159_Movies.xml', 6100): 'movieTrendingRecent',
            ('Custom_1159_Movies.xml', 6400): 'moviesRecommended',
            ('Custom_1159_Movies.xml', 6200): 'onDeckMovies',
            ('Custom_1159_Movies.xml', 6300): 'moviesMyWatchlist',
            ('Custom_1160_TV.xml', 7100): 'myShows',
            ('Custom_1160_TV.xml', 7200): 'showsNextUp',
            ('Custom_1160_TV.xml', 7400): 'showsMyWatchlist',
            ('Custom_1160_TV.xml', 7300): 'genericEndpoint&mediatype=shows&endpoint=trending',
        }
        for (filename, ident), route in routes.items():
            with self.subTest(screen=filename, row=ident):
                rights = self.control(filename, ident).findall('onright')
                self.assertEqual([(n.get('condition'), n.text) for n in rights], [
                    (PROVIDER, 'ActivateWindow(videos,"plugin://plugin.video.seren/?action=' + route + '",return)'),
                    ('!' + PROVIDER, str(ident)),
                ])

    def test_account_controls_use_seren_and_explicit_companion_helpers(self):
        for filename, ident in (('SkinSettings.xml', 404),
                                ('Custom_1156_CinemaSettings.xml', 404),
                                ('Custom_1157_Trakt.xml', 505), ('Custom_1158_RealDebrid.xml', 602)):
            with self.subTest(screen=filename, control=ident):
                action = self.control(filename, ident).find('onclick')
                self.assertEqual(action.text, 'Addon.OpenSettings(plugin.video.seren)')
                self.assertEqual(action.get('condition'), PROVIDER)
        trakt = self.control('Custom_1157_Trakt.xml', 504).find('onclick')
        self.assertEqual(trakt.text, 'RunPlugin(plugin://plugin.video.seren/?action=authTrakt)')
        self.assertEqual(trakt.get('condition'), PROVIDER)
        rd = self.control('Custom_1158_RealDebrid.xml', 601).find('onclick')
        self.assertEqual(rd.text, 'RunScript(service.milehighnights,action=authorize_realdebrid)')
        self.assertEqual(rd.get('condition'), 'System.HasAddon(service.milehighnights) + ' + PROVIDER)
        scrobble = self.control('Custom_1157_Trakt.xml', 502).find('onclick')
        self.assertEqual(scrobble.text, 'RunScript(service.milehighnights,action=configure_scrobbling)')
        self.assertIn(PROVIDER, scrobble.get('condition'))
        sync = self.control('Custom_1157_Trakt.xml', 508).findtext('onclick')
        self.assertEqual(sync, 'RunScript(service.milehighnights,action=sync_progress)')

    def test_main_skin_has_no_crew_or_resolveurl_dependency_or_automatic_auth(self):
        for filename in MAIN_FILES:
            with self.subTest(screen=filename):
                root = self.documents['xml/' + filename]
                for node in root.iter():
                    for value in [node.text or ''] + list(node.attrib.values()):
                        self.assertNotIn('crew', value.casefold())
                        self.assertNotIn('resolveurl', value.casefold())
                    if node.tag == 'onload':
                        self.assertEqual(node.text,
                                         'SetProperty(MHN.Progress.EmptyLabel,[COLOR gray]No results found[/COLOR],home)')

    def test_paused_progress_fallback_uses_property_only_when_native_resume_is_missing(self):
        for filename, rows in (('Home.xml', (5100, 5200)), ('Custom_1160_TV.xml', (7100, 7200, 7400, 7300))):
            for ident in rows:
                for kind in ('itemlayout', 'focusedlayout'):
                    with self.subTest(screen=filename, row=ident, layout=kind):
                        layout = self.control(filename, ident).find(kind)
                        bars = [node for node in layout.iter('control') if node.get('type') == 'progress']
                        self.assertEqual([node.findtext('info') for node in bars],
                                         ['ListItem.PercentPlayed', 'ListItem.Property(percentplayed)'])
                        for field in ('left', 'top', 'width', 'height'):
                            self.assertEqual(bars[0].findtext(field), bars[1].findtext(field))
                        for native, percent, expected in ((0, None, []), (0, 0, []),
                                                          (0, 73, [1]), (45, 73, [0]),
                                                          (45, None, [0])):
                            state = ResumeState(native, percent)
                            visible = [index for index, bar in enumerate(bars)
                                       if state.evaluate(bar.findtext('visible'))]
                            self.assertEqual(visible, expected, (native, percent))
                            self.assertNotIn('WatchedProgress', bars[1].findtext('info'))

    def test_card_percentage_detail_prefers_native_then_seren_property(self):
        variable = self.documents['xml/Includes_Whitfield.xml'].find("variable[@name='WCCardDetail']")
        for native, percent, expected in ((45, 73, '$INFO[ListItem.PercentPlayed,,% watched]'),
                                          (0, 73, '$INFO[ListItem.Property(percentplayed),,% watched]'),
                                          (0, None, '$INFO[ListItem.Year]')):
            state = ResumeState(native, percent)
            value = next(node.text for node in variable.findall('value')
                         if not node.get('condition') or state.evaluate(node.get('condition')))
            self.assertEqual(value, expected)


if __name__ == '__main__':
    unittest.main()
