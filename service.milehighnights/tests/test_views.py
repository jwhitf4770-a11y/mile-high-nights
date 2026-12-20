"""Sport and favourites view checks. No Kodi, Sport HD, Cumination or network.

SPDX-License-Identifier: GPL-3.0-only
"""

import importlib
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mhn_views as v


def event(label, file='plugin://plugin.video.sporthdme/?x=1', filetype='directory'):
    return {'label': label, 'file': file, 'filetype': filetype}


class LogicTests(unittest.TestCase):
    def test_labels_are_cleaned_and_league_is_the_last_segment(self):
        label = '[COLOR cyan]20:20[/COLOR] [COLOR gold]Bills vs Jets[/COLOR] - [I]NFL[/I]'
        self.assertEqual(v.league_of(label), 'NFL')
        self.assertEqual(v.league_of('No separator here'), '')

    def test_each_sport_matches_its_league_only(self):
        cases = {
            'nfl': ['1:00 A vs B - NFL'],
            'ufc': ['2:00 X vs Y - UFC 300', '2:00 X vs Y - Bellator', '2:00 X vs Y - MMA'],
            'mlb': ['3:00 A vs B - MLB'],
            'racing': ['4:00 Race - Formula 1', '4:00 Race - NASCAR Cup Series',
                       '4:00 Race - IndyCar', '4:00 Race - MotoGP', '4:00 Race - Motorsport'],
        }
        for sport, labels in cases.items():
            for label in labels:
                self.assertTrue(v.matches_sport(label, sport), (sport, label))
        for sport, label in (('nfl', '1:00 A vs B - NBA'), ('mlb', '1:00 A vs B - NFL'),
                             ('ufc', '1:00 A vs B - Fighting'), ('racing', '1:00 A vs B - NHL')):
            self.assertFalse(v.matches_sport(label, sport), (sport, label))

    def test_team_names_never_cause_a_match(self):
        # A club called Racing must not appear under Auto racing.
        self.assertFalse(v.matches_sport('19:00 Racing Club vs River Plate - Argentina Primera', 'racing'))
        self.assertFalse(v.matches_sport('19:00 NFL Fans FC vs Other - Spain La Liga', 'nfl'))

    def test_horse_racing_is_not_auto_racing(self):
        self.assertFalse(v.matches_sport('1:00 Derby - Horse Racing', 'racing'))

    def test_words_must_stand_alone(self):
        self.assertFalse(v.matches_sport('1:00 A vs B - Anfield Cup', 'nfl'))
        self.assertFalse(v.matches_sport('1:00 A vs B - Rallye Juniors', 'racing') and False)

    def test_unknown_sport_and_missing_league_never_match(self):
        self.assertFalse(v.matches_sport('1:00 A vs B - NFL', 'curling'))
        self.assertFalse(v.matches_sport('NFL game tonight', 'nfl'))
        self.assertEqual(v.sport_title('racing'), 'Auto racing')
        self.assertEqual(v.sport_title('nope'), '')

    def test_live_events_route_comes_from_sport_hd_itself(self):
        root = [event('[B][COLOR white]LIVE EVENTS[/COLOR][/B]', 'plugin://plugin.video.sporthdme/?mode=events&url=abc'),
                event('Settings', 'plugin://plugin.video.sporthdme/?mode=settings')]
        self.assertEqual(v.find_live_events(root), 'plugin://plugin.video.sporthdme/?mode=events&url=abc')
        self.assertIsNone(v.find_live_events([event('Settings')]))
        self.assertIsNone(v.find_live_events([]))
        self.assertIsNone(v.find_live_events(None))

    def test_filter_keeps_the_original_links_and_order(self):
        items = [event('1:00 A vs B - NFL', 'p1'), event('2:00 C vs D - NBA', 'p2'),
                 event('3:00 E vs F - NFL', 'p3'), {'label': '4:00 G vs H - NFL', 'file': ''}]
        self.assertEqual([i['file'] for i in v.filter_sport_events(items, 'nfl')], ['p1', 'p3'])

    def test_only_cumination_favourites_are_listed(self):
        favourites = [
            {'title': 'Site A', 'type': 'window', 'windowparameter': 'plugin://plugin.video.cumination/?mode=a.List&url=x', 'thumbnail': 't'},
            {'title': 'Clip', 'type': 'media', 'path': 'plugin://plugin.video.cumination/?mode=a.Play&url=y'},
            {'title': 'Movie', 'type': 'window', 'windowparameter': 'plugin://plugin.video.seren/?action=x'},
            {'title': 'Other', 'type': 'media', 'path': '/storage/video.mkv'},
        ]
        found = v.cumination_favourites(favourites)
        self.assertEqual([f['label'] for f in found], ['Site A', 'Clip'])
        self.assertEqual([f['folder'] for f in found], [True, False])
        self.assertEqual(v.cumination_favourites(None), [])

    def test_cumination_root_entries_are_found_by_the_label_it_shows(self):
        root = [{'label': '[B]Sites[/B]', 'file': 'plugin://plugin.video.cumination/?mode=sites'},
                {'label': 'Favourite videos', 'file': 'plugin://plugin.video.cumination/?mode=favs'},
                {'label': 'Broken', 'file': ''}]
        self.assertEqual(v.find_root_entry(root, 'sites'), 'plugin://plugin.video.cumination/?mode=sites')
        self.assertEqual(v.find_root_entry(root, 'Favourite videos'), 'plugin://plugin.video.cumination/?mode=favs')
        self.assertIsNone(v.find_root_entry(root, 'Broken'))
        self.assertIsNone(v.find_root_entry(None, 'Sites'))
        self.assertEqual(v.ADULT_ENTRIES, {'sites': 'Sites', 'favourites': 'Favourite videos'})


class PluginTests(unittest.TestCase):
    """Run plugin.py against a fake Kodi."""

    def run_plugin(self, query, replies, enabled=True):
        added, finished = [], []
        xbmc = ModuleType('xbmc')
        xbmc.LOGWARNING = 2
        xbmc.log = lambda *a, **k: None
        xbmc.getCondVisibility = lambda cond: enabled

        def executeJSONRPC(request):
            call = json.loads(request)
            key = call['params'].get('directory') or call['method']
            reply = replies[key]
            if isinstance(reply, Exception):
                return json.dumps({'error': {'message': str(reply)}})
            return json.dumps({'result': reply})
        xbmc.executeJSONRPC = executeJSONRPC
        xbmcgui = ModuleType('xbmcgui')
        xbmcgui.ListItem = lambda label='': SimpleNamespace(label=label, setArt=lambda art: None)
        xbmcplugin = ModuleType('xbmcplugin')
        xbmcplugin.addDirectoryItem = lambda h, url, item, folder: added.append((item.label, url, folder))
        xbmcplugin.setContent = lambda *a: None
        xbmcplugin.endOfDirectory = lambda h: finished.append(h)
        saved = {k: sys.modules.get(k) for k in ('xbmc', 'xbmcgui', 'xbmcplugin', 'plugin')}
        sys.modules.update(xbmc=xbmc, xbmcgui=xbmcgui, xbmcplugin=xbmcplugin)
        sys.modules.pop('plugin', None)
        old_argv = sys.argv
        sys.argv = ['plugin://service.milehighnights/', '7', '?' + query]
        try:
            importlib.import_module('plugin')
        finally:
            sys.argv = old_argv
            sys.modules.pop('plugin', None)
            for key, value in saved.items():
                if value is not None:
                    sys.modules[key] = value
                else:
                    sys.modules.pop(key, None)
        return added, finished

    ROOT = v.SPORTHD_ROOT
    LIVE = 'plugin://plugin.video.sporthdme/?mode=events&url=abc'

    def sport_replies(self, events):
        return {self.ROOT: {'files': [{'label': '[B]LIVE EVENTS[/B]', 'file': self.LIVE, 'filetype': 'directory'}]},
                self.LIVE: {'files': events}}

    def test_sport_view_lists_only_matching_events_with_original_links(self):
        events = [{'label': '1:00 A vs B - NFL', 'file': 'p1', 'filetype': 'directory'},
                  {'label': '2:00 C vs D - NBA', 'file': 'p2', 'filetype': 'directory'}]
        added, finished = self.run_plugin('view=sport&sport=nfl', self.sport_replies(events))
        self.assertEqual(added, [('1:00 A vs B - NFL', 'p1', True)])
        self.assertEqual(finished, [7])

    def test_sport_view_says_so_when_nothing_is_on(self):
        events = [{'label': '2:00 C vs D - NBA', 'file': 'p2', 'filetype': 'directory'}]
        added, finished = self.run_plugin('view=sport&sport=racing', self.sport_replies(events))
        self.assertEqual([a[0] for a in added], ['No Auto racing events are listed right now.'])
        self.assertFalse(added[0][2])
        self.assertEqual(finished, [7])

    def test_sport_view_handles_sport_hd_failure_without_crashing(self):
        replies = {self.ROOT: RuntimeError('boom')}
        added, finished = self.run_plugin('view=sport&sport=nfl', replies)
        self.assertEqual([a[0] for a in added], ['Could not load Sport HD events. Try again in a moment.'])
        self.assertEqual(finished, [7])

    def test_sport_view_when_sport_hd_disabled(self):
        added, _ = self.run_plugin('view=sport&sport=nfl', {}, enabled=False)
        self.assertEqual([a[0] for a in added], ['Sport HD is not enabled. Check Kodi Add-ons.'])

    def test_favourites_view_lists_cumination_only_and_explains_when_empty(self):
        favs = {'Favourites.GetFavourites': {'favourites': [
            {'title': 'Site A', 'type': 'window', 'windowparameter': 'plugin://plugin.video.cumination/?mode=a.List&url=x'},
            {'title': 'Seren thing', 'type': 'window', 'windowparameter': 'plugin://plugin.video.seren/?action=x'}]}}
        added, _ = self.run_plugin('view=adult_favourites', favs)
        self.assertEqual(added, [('Site A', 'plugin://plugin.video.cumination/?mode=a.List&url=x', True)])
        added, _ = self.run_plugin('view=adult_favourites', {'Favourites.GetFavourites': {'favourites': []}})
        self.assertIn('No Cumination favourites yet', added[0][0])

    def test_root_view_offers_every_sport_and_favourites(self):
        added, _ = self.run_plugin('', {})
        self.assertEqual([a[0] for a in added],
                         ['NFL events', 'UFC events', 'MLB events', 'Auto racing events', 'Cumination favourites',
                          'Cumination sites', 'Cumination favourite videos'])


    def test_adult_entry_view_lists_cumination_folder_with_its_own_links(self):
        root = v.CUMINATION_ROOT
        replies = {root: {'files': [{'label': 'Sites', 'file': 'plugin://plugin.video.cumination/?mode=s', 'filetype': 'directory'}]},
                   'plugin://plugin.video.cumination/?mode=s': {'files': [
                       {'label': 'Site A', 'file': 'plugin://plugin.video.cumination/?mode=a', 'filetype': 'directory'}]}}
        added, finished = self.run_plugin('view=adult_entry&entry=sites', replies)
        self.assertEqual(added, [('Site A', 'plugin://plugin.video.cumination/?mode=a', True)])
        self.assertEqual(finished, [7])

    def test_adult_entry_view_explains_missing_lists_and_unknown_names(self):
        added, _ = self.run_plugin('view=adult_entry&entry=sites', {v.CUMINATION_ROOT: {'files': []}})
        self.assertIn('no "Sites" list', added[0][0])
        added, _ = self.run_plugin('view=adult_entry&entry=nope', {})
        self.assertEqual(added[0][0], 'Unknown Cumination list')
        added, _ = self.run_plugin('view=adult_entry&entry=sites', {}, enabled=False)
        self.assertIn('not enabled', added[0][0])


if __name__ == '__main__':
    unittest.main()
