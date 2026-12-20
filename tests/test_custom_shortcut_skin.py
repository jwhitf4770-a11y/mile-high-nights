"""Generic shortcut uses Kodi's standard video-addon picker and launcher."""
import unittest

from test_progress_skin import skin_documents


PICK = 'Skin.SetAddon(mhn.customaddon,xbmc.addon.video)'
TITLE = 'System.AddonTitle(Skin.String(mhn.customaddon))'


class CustomShortcutSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = skin_documents()
        cls.home = cls.documents['xml/Home.xml']

    def control(self, root, ident):
        return root.find(".//control[@id='%s']" % ident)

    def test_custom_slot_launches_a_selected_addon_or_opens_native_picker(self):
        button = self.control(self.home, 108)
        self.assertEqual(button.findtext('label'), '$VAR[MHNCustomShortcutLabel]')
        self.assertEqual([(node.get('condition'), node.text) for node in button.findall('onclick')], [
            ('!String.IsEmpty(' + TITLE + ')', 'RunAddon($INFO[Skin.String(mhn.customaddon)])'),
            ('String.IsEmpty(' + TITLE + ')', PICK),
        ])
        variable = self.documents['xml/Includes_Whitfield.xml'].find("variable[@name='MHNCustomShortcutLabel']")
        values = variable.findall('value')
        self.assertEqual(values[0].text, '$INFO[' + TITLE + ']')
        self.assertEqual(values[0].get('condition'), '!String.IsEmpty(' + TITLE + ')')
        self.assertEqual(values[1].text, 'Custom')
        self.assertEqual(button.findtext('onup'), '107')
        self.assertEqual([(node.get('condition'), node.text) for node in button.findall('ondown')],
                         [(node.get('condition'), node.text) for node in self.control(self.home, 100).findall('ondown')])

    def test_home_nine_button_ring_keeps_existing_controls_reachable(self):
        order = (100, 101, 102, 103, 109, 104, 108, 105, 106)
        right = 0
        for index, ident in enumerate(order):
            node = self.control(self.home, ident)
            self.assertEqual(node.findtext('onleft'), str(order[index - 1]))
            self.assertEqual(node.findtext('onright'), str(order[(index + 1) % len(order)]))
            left, width = int(node.findtext('left')), int(node.findtext('width'))
            self.assertGreater(left, right)
            right = left + width
        self.assertLessEqual(right, 1860)
        self.assertEqual(self.home.findtext('defaultcontrol'), '100')

    def test_both_settings_screens_choose_and_clear_only_this_shortcut(self):
        order = (401, 402, 403, 404, 409, 410, 405, 406, 407, 408)
        for filename in ('Custom_1156_CinemaSettings.xml', 'SkinSettings.xml'):
            with self.subTest(screen=filename):
                root = self.documents['xml/' + filename]
                order = (401, 402, 403, 404, 409, 410, 405, 406, 407, 408)
                if filename == 'Custom_1156_CinemaSettings.xml':
                    order = (401, 402, 403, 404, 409, 410, 405, 406, 407, 411, 408)
                self.assertEqual(self.control(root, 409).findtext('onclick'), PICK)
                self.assertEqual(self.control(root, 410).findtext('onclick'), 'Skin.Reset(mhn.customaddon)')
                bottom = 180
                for index, ident in enumerate(order):
                    node = self.control(root, ident)
                    self.assertEqual(node.findtext('onup'), str(order[index - 1]))
                    self.assertEqual(node.findtext('ondown'), str(order[(index + 1) % len(order)]))
                    top, height = int(node.findtext('top')), int(node.findtext('height'))
                    self.assertGreater(top, bottom)
                    bottom = top + height
                self.assertLess(bottom, 957)
                self.assertEqual(self.control(root, 405).findtext('onclick'), 'ActivateWindow(settings)')
                self.assertEqual(self.control(root, 407).findtext('label'), 'Reload skin')
                for ident in (409, 410):
                    node = self.control(root, ident)
                    self.assertEqual(len(node.findall('onclick')), 1)
                    self.assertNotIn('://', node.findtext('onclick'))
                self.assertFalse(any('mhn.customaddon' in (node.text or '') for node in root.findall('onload')))


if __name__ == '__main__':
    unittest.main()
