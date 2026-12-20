"""Check packaged Search routes and explicit Kodi-only Exit navigation.

Seren maps moviesSearch and showsSearch to its direct movie/show search methods.
Kodi 21.3-Omega SystemBuiltins.cpp maps Quit to TMSG_QUIT, separately from
Powerdown. These checks enforce that wiring in the real skin XML; they do not
claim to run Seren or a native Kodi application.
SPDX-License-Identifier: GPL-2.0-only
"""
import re
import unittest

from test_progress_skin import ScreenState, skin_documents


SCREENS = (
    ('Custom_1159_Movies.xml', 'moviesSearch', ('100', '105', '101', '102', '103', '104'),
     (6100,)),
    ('Custom_1160_TV.xml', 'showsSearch', ('100', '105', '101', '102', '103'),
     (7100, 7200, 7300)),
)


class DiscoveryState(ScreenState):
    def __init__(self, rows, installed=True):
        super().__init__({})
        self.rows = {ident: [{}] * count for ident, count in rows.items()}
        self.installed = installed

    def evaluate(self, text):
        if text.strip() == 'System.HasAddon(plugin.video.seren)':
            return self.installed
        return super().evaluate(text)


class SearchExitSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = skin_documents()
        cls.home = cls.documents['xml/Home.xml']

    def control(self, root, ident):
        return root.find(".//control[@id='" + str(ident) + "']")

    def test_search_uses_verified_routes_in_a_complete_header_navigation_ring(self):
        for filename, route, order, _ in SCREENS:
            with self.subTest(screen=filename):
                root = self.documents['xml/' + filename]
                buttons = sorted((node for node in root.findall("controls/control[@type='button']")
                                  if node.findtext('top') == '127'),
                                 key=lambda node: int(node.findtext('left')))
                self.assertEqual(tuple(node.get('id') for node in buttons), order)
                self.assertEqual(buttons[0].findtext('label'), 'Home')
                self.assertEqual(buttons[1].findtext('label'), 'Search')
                right_edge = 0
                for index, button in enumerate(buttons):
                    self.assertEqual(button.findtext('onleft'), order[index - 1])
                    self.assertEqual(button.findtext('onright'), order[(index + 1) % len(order)])
                    left, width = int(button.findtext('left')), int(button.findtext('width'))
                    self.assertGreater(left, right_edge)
                    self.assertGreaterEqual(width, 290)
                    right_edge = left + width
                self.assertLessEqual(right_edge, 1860)
                search = self.control(root, 105)
                actions = [(node.get('condition'), node.text) for node in search.findall('onclick')]
                self.assertEqual(actions, [
                    ('System.HasAddon(plugin.video.seren)',
                     'ActivateWindow(videos,"plugin://plugin.video.seren/?action=' + route + '",return)'),
                    ('![System.HasAddon(plugin.video.seren)]',
                     'Notification(Mile High Nights,Check the required add-ons in Kodi,5000)'),
                ])
                self.assertEqual(search.findtext('onup'), '105')
                self.assertEqual(root.findtext('defaultcontrol'), '100')

    def test_search_down_selects_first_available_row_and_handles_empty_or_missing_provider(self):
        for filename, _, _, row_ids in SCREENS:
            root = self.documents['xml/' + filename]
            search = self.control(root, 105)
            scenarios = [({ident: 0 for ident in row_ids}, True, 105)]
            for first in row_ids:
                counts = {ident: int(ident >= first) for ident in row_ids}
                scenarios.append((counts, True, first))
            scenarios.append(({ident: 1 for ident in row_ids}, False, 105))
            for counts, installed, expected in scenarios:
                with self.subTest(screen=filename, counts=counts, installed=installed):
                    state = DiscoveryState(counts, installed)
                    active = [int(node.text) for node in search.findall('ondown')
                              if not node.get('condition') or state.evaluate(node.get('condition'))]
                    self.assertEqual(active, [expected])

    def test_all_numeric_navigation_targets_exist_without_duplicate_ids(self):
        for filename in ('Home.xml',) + tuple(screen[0] for screen in SCREENS):
            with self.subTest(screen=filename):
                root = self.documents['xml/' + filename]
                ids = [node.get('id') for node in root.iter('control') if node.get('id')]
                self.assertEqual(len(ids), len(set(ids)))
                for node in root.iter():
                    if node.tag in ('onleft', 'onright', 'onup', 'ondown') and (node.text or '').isdigit():
                        self.assertIn(node.text, ids)

    def test_exit_only_quits_kodi_when_clicked(self):
        button = self.control(self.home, 107)
        self.assertEqual(button.findtext('label'), 'Exit Kodi')
        self.assertEqual([node.text for node in button.findall('onclick')], ['Quit()'])
        self.assertEqual(self.home.findtext('defaultcontrol'), '100')
        self.assertIsNone(button.find('visible'))
        self.assertIsNone(button.find('enable'))
        quit_nodes = [node for node in self.home.iter()
                      if re.search(r'\bQuit\s*\(', node.text or '', re.IGNORECASE)]
        self.assertEqual(quit_nodes, button.findall('onclick'))
        for node in self.home.iter():
            self.assertIsNone(re.search(r'\b(?:Powerdown|Shutdown|Suspend|Hibernate|Reboot|RestartApp)\s*\(',
                                        node.text or '', re.IGNORECASE))

    def test_exit_is_remote_reachable_and_fits_beside_the_clock(self):
        button = self.control(self.home, 107)
        for ident in range(100, 107):
            self.assertEqual(self.control(self.home, ident).findtext('onup'), '107')
        self.assertEqual(button.findtext('ondown'), '106')
        for direction in ('onleft', 'onright', 'onup'):
            self.assertEqual(button.findtext(direction), '107')
        self.assertEqual(self.control(self.home, 106).findtext('onclick'), 'ReloadSkin()')
        self.assertEqual(self.control(self.home, 105).findtext('onclick'), 'ActivateWindow(1156)')
        labels = {node.findtext('label'): node for node in self.home.findall('controls/control')}
        title = labels['$VAR[WCHomeTitle]']
        clock = labels['$INFO[System.Time]']
        right = lambda node: int(node.findtext('left')) + int(node.findtext('width'))
        self.assertLess(right(title), int(clock.findtext('left')))
        self.assertLess(right(clock), int(button.findtext('left')))
        self.assertLessEqual(right(button), 1860)
        self.assertLess(int(button.findtext('top')) + int(button.findtext('height')), 127)


if __name__ == '__main__':
    unittest.main()
