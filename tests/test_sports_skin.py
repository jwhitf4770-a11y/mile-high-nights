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

    def test_focus_sports_stay_visible_without_false_league_shortcuts(self):
        labels = [node.text for node in self.sports.iter('label')]
        for title in ('NFL', 'UFC', 'MLB'):
            self.assertIn(title, labels)
        self.assertIn('Open Sport HD, then choose Live Events and select an event inside the add-on.', labels)
        self.assertEqual(self.sports.findtext('defaultcontrol'), '304')
        buttons = self.sports.findall("controls/control[@type='button']")
        self.assertEqual([node.get('id') for node in buttons], ['304', '305', '306'])
        for index, node in enumerate(buttons):
            self.assertEqual(node.findtext('onleft'), buttons[index - 1].get('id'))
            self.assertEqual(node.findtext('onright'), buttons[(index + 1) % len(buttons)].get('id'))
            self.assertEqual(node.findtext('onup'), node.get('id'))
            self.assertEqual(node.findtext('ondown'), node.get('id'))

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
