"""Use Sport HD's verified native root; never invent league/event URLs."""
import unittest

from test_progress_skin import skin_documents


class SportsSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = skin_documents()
        cls.sports = cls.documents['xml/Custom_1155_Sports.xml']

    def test_sport_hd_native_root_and_settings_use_current_catalog_addon_id(self):
        for ident, label, action in (
            (304, 'Open Sport HD', 'ActivateWindow(videos,"plugin://plugin.video.sporthdme/",return)'),
            (305, 'Sport HD settings', 'Addon.OpenSettings(plugin.video.sporthdme)'),
        ):
            with self.subTest(control=ident):
                node = self.sports.find(".//control[@id='%s']" % ident)
                self.assertEqual(node.findtext('label'), label)
                actions = node.findall('onclick')
                self.assertEqual(len(actions), 2)
                self.assertEqual(actions[0].text, action)
                self.assertEqual(actions[0].get('condition'), 'System.HasAddon(plugin.video.sporthdme)')
                self.assertEqual(actions[1].get('condition'), '![System.HasAddon(plugin.video.sporthdme)]')
        for node in self.sports.iter():
            self.assertNotIn('mode=events', node.text or '')
            self.assertNotIn('://plugin.video.sporthd/', node.text or '')

    def test_each_sport_card_opens_the_companion_list_for_that_sport(self):
        expected = {'311': ('NFL', 'nfl'), '312': ('UFC', 'ufc'),
                    '313': ('MLB', 'mlb'), '314': ('Auto racing', 'racing')}
        for ident, (label, key) in expected.items():
            with self.subTest(sport=key):
                node = self.sports.find(".//control[@id='%s']" % ident)
                self.assertEqual(node.findtext('label'), label)
                actions = node.findall('onclick')
                self.assertEqual(len(actions), 2)
                self.assertEqual(
                    actions[0].text,
                    'ActivateWindow(videos,"plugin://service.milehighnights/?view=sport&sport=%s",return)' % key)
                self.assertEqual(actions[0].get('condition'), 'System.AddonIsEnabled(plugin.video.sporthdme)')
                self.assertEqual(actions[1].get('condition'), '![System.AddonIsEnabled(plugin.video.sporthdme)]')

    def test_sport_cards_and_action_row_navigate_like_a_grid(self):
        self.assertEqual(self.sports.findtext('defaultcontrol'), '311')
        buttons = self.sports.findall("controls/control[@type='button']")
        self.assertEqual([node.get('id') for node in buttons],
                         ['311', '312', '313', '314', '304', '305', '306'])
        cards, row = buttons[:4], buttons[4:]
        for index, node in enumerate(cards):
            self.assertEqual(node.findtext('onleft'), cards[index - 1].get('id'))
            self.assertEqual(node.findtext('onright'), cards[(index + 1) % 4].get('id'))
            self.assertEqual(node.findtext('onup'), node.get('id'))
            self.assertIn(node.findtext('ondown'), ('304', '305', '306'))
        for index, node in enumerate(row):
            self.assertEqual(node.findtext('onleft'), row[index - 1].get('id'))
            self.assertEqual(node.findtext('onright'), row[(index + 1) % 3].get('id'))
            self.assertIn(node.findtext('onup'), ('311', '312', '313', '314'))
            self.assertEqual(node.findtext('ondown'), node.get('id'))

    def test_adult_favourites_button_opens_companion_list(self):
        adult = self.documents['xml/Custom_1161_Adult.xml']
        node = adult.find(".//control[@id='307']")
        self.assertEqual(node.findtext('label'), 'My favourites')
        self.assertEqual(node.findall('onclick')[0].text,
                         'ActivateWindow(videos,"plugin://service.milehighnights/?view=adult_favourites",return)')
        for ident, below in (('304', '307'), ('305', '308'), ('306', '309')):
            self.assertEqual(adult.find(".//control[@id='%s']/ondown" % ident).text, below)
        self.assertEqual(node.findtext('onup'), '304')

    def test_settings_update_addons_button(self):
        settings = self.documents['xml/Custom_1156_CinemaSettings.xml']
        node = settings.find(".//control[@id='411']")
        self.assertEqual(node.findtext('label'), 'Update add-ons')
        self.assertEqual([a.text for a in node.findall('onclick')],
                         ['UpdateAddonRepos', 'ActivateWindow(addonbrowser,addons://outdated/,return)'])
        self.assertEqual(settings.find(".//control[@id='407']/ondown").text, '411')
        self.assertEqual(settings.find(".//control[@id='408']/onup").text, '413')

    def test_runtime_skin_has_no_remaining_crew_routes_or_labels(self):
        for filename, root in self.documents.items():
            if not filename.startswith('xml/'):
                continue
            for node in root.iter():
                for value in [node.text or ''] + list(node.attrib.values()):
                    self.assertNotIn('plugin.video.thecrew', value.lower(), filename)
                    self.assertNotIn('the crew', value.lower(), filename)


if __name__ == '__main__':
    unittest.main()
