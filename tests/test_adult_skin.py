"""Adult category: Home entry plus a window that launches Cumination."""
import unittest

from test_progress_skin import skin_documents

ADDON = 'plugin.video.cumination'


class AdultSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = skin_documents()
        cls.home = cls.documents['xml/Home.xml']
        cls.adult = cls.documents['xml/Custom_1161_Adult.xml']

    def test_home_has_adult_button_to_window(self):
        node = self.home.find(".//control[@id='109']")
        self.assertEqual(node.findtext('label'), 'Adult')
        self.assertEqual(node.findtext('onclick'), 'ActivateWindow(1161)')

    def test_home_top_row_navigation_is_a_closed_loop(self):
        row = [101, 102, 103, 109, 104, 105]
        for i, ident in enumerate(row):
            node = self.home.find(".//control[@id='%d']" % ident)
            self.assertEqual(int(node.findtext('onleft')), row[i - 1], ident)
            self.assertEqual(int(node.findtext('onright')), row[(i + 1) % len(row)], ident)
            left, width = int(node.findtext('left')), int(node.findtext('width'))
            self.assertLessEqual(left + width, 1860, ident)

    def test_launch_and_settings_are_guarded_by_addon_presence(self):
        for ident, action in (
            (304, 'ActivateWindow(videos,"plugin://%s/",return)' % ADDON),
            (305, 'Addon.OpenSettings(%s)' % ADDON),
        ):
            node = self.adult.find(".//control[@id='%d']" % ident)
            actions = node.findall('onclick')
            self.assertEqual(actions[0].text, action)
            self.assertEqual(actions[0].get('condition'), 'System.HasAddon(%s)' % ADDON)
            self.assertEqual(actions[1].get('condition'), '![System.HasAddon(%s)]' % ADDON)

    def test_adult_exposes_cumination_sites_and_favourite_videos(self):
        for ident, label, entry in ((308, 'Cumination sites', 'sites'), (309, 'Cumination favourite videos', 'favourites')):
            node = self.adult.find(".//control[@id='%d']" % ident)
            self.assertEqual(node.findtext('label'), label)
            click = node.findall('onclick')[0]
            self.assertEqual(click.text, 'ActivateWindow(videos,"plugin://service.milehighnights/?view=adult_entry&entry=%s",return)' % entry)

    def test_adult_window_navigation(self):
        self.assertEqual(self.adult.findtext('defaultcontrol'), '304')
        self.assertEqual(self.adult.findtext('previouswindow'), 'home')
        buttons = self.adult.findall("controls/control[@type='button']")
        self.assertEqual([b.get('id') for b in buttons], ['304', '305', '306', '307', '308', '309'])


if __name__ == '__main__':
    unittest.main()


class AdultHomeMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adult = skin_documents()['xml/Custom_1161_Adult.xml']

    def test_cumination_home_menu_is_an_on_screen_row_that_opens_its_folders(self):
        row = self.adult.find(".//control[@id='7500']")
        self.assertEqual(row.findtext('content'), 'plugin://plugin.video.cumination/')
        self.assertEqual(row.findtext('visible'), 'System.HasAddon(plugin.video.cumination)')
        clicks = [(n.get('condition'), n.text) for n in row.findall('onclick')]
        self.assertEqual(clicks, [
            ('Container(7500).ListItem.IsFolder', 'ActivateWindow(videos,"$INFO[Container(7500).ListItem.FolderPath]",return)'),
            ('!Container(7500).ListItem.IsFolder', 'PlayMedia($INFO[Container(7500).ListItem.FileNameAndPath])'),
        ])
        self.assertEqual(row.findtext('ondown'), '304')

    def test_top_buttons_reach_the_row_only_when_it_has_items(self):
        for ident in (304, 305, 306):
            ups = {n.get('condition'): n.text for n in self.adult.find(".//control[@id='%d']" % ident).findall('onup')}
            self.assertEqual(ups['Integer.IsGreater(Container(7500).NumItems,0)'], '7500')
            self.assertEqual(ups['!Integer.IsGreater(Container(7500).NumItems,0)'], str(ident))
