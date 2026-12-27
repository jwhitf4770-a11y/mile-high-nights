"""Verify watched badges against packaged card layouts and provider play counts.

Kodi 21 exposes a positive ListItem.PlayCount for completed items. Seren
3.0.81 supplies play counts for watched movies, episodes and fully watched
shows. Resume percentage is a separate signal.
SPDX-License-Identifier: GPL-2.0-only
"""
from copy import deepcopy
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from test_progress_skin import ScreenState
from test_wallpaper_skin import REPOSITORY, SKIN_ID, current_files


ROWS = (('Home.xml', (5100, 5200)), ('Custom_1159_Movies.xml', (6200, 6300, 6100, 6400)),
        ('Custom_1160_TV.xml', (7100, 7200, 7400, 7300)))

# 0.5.5 builds the Movies rows from the original TV card layouts and the four TV rows
# from the same layouts scaled to 80% so they fit. 0.5.13 adds a fourth Movies row,
# so Movies uses the same 80% cards. Each new row and its original row:
ORIGINAL_ROW = {('Custom_1159_Movies.xml', 6200): ('Custom_1160_TV.xml', 7100),
                ('Custom_1159_Movies.xml', 6300): ('Custom_1160_TV.xml', 7200),
                ('Custom_1159_Movies.xml', 6100): ('Custom_1160_TV.xml', 7300),
                ('Custom_1159_Movies.xml', 6400): ('Custom_1160_TV.xml', 7300),
                ('Custom_1160_TV.xml', 7100): ('Custom_1160_TV.xml', 7100),
                ('Custom_1160_TV.xml', 7200): ('Custom_1160_TV.xml', 7200),
                ('Custom_1160_TV.xml', 7400): ('Custom_1160_TV.xml', 7100),
                ('Custom_1160_TV.xml', 7300): ('Custom_1160_TV.xml', 7300)}


def compact(layout):
    """The same 80% scaling used to build the compact rows."""
    layout = deepcopy(layout)
    layout.set('width', str(round(int(layout.get('width')) * 0.8)))
    layout.set('height', str(round(int(layout.get('height')) * 0.8)))
    for node in layout.iter():
        if node.tag in ('left', 'top', 'width', 'height') and (node.text or '').strip().lstrip('-').isdigit():
            node.text = str(round(int(node.text) * 0.8))
        if node.tag == 'font' and node.text == 'font27':
            node.text = 'font10'
        if node.tag == 'param' and node.get('name') == 'left':
            node.set('value', '190')
    return layout


class ItemState(ScreenState):
    def __init__(self, playcount=None, percent=0):
        super().__init__({})
        self.values = {'ListItem.PlayCount': '' if playcount is None else str(playcount),
                       'ListItem.PercentPlayed': str(percent)}

    def info(self, value):
        return self.values.get(value, super().info(value))


def contract(node):
    return (node.tag, tuple(sorted(node.attrib.items())), (node.text or '').strip(),
            tuple(contract(child) for child in node))


class WatchedSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = current_files()
        cls.documents = {name: ET.fromstring(data) for name, data in cls.files.items()
                         if name.endswith('.xml')}
        cls.include = cls.documents['xml/Includes_Whitfield.xml'].find(
            "include[@name='MHNWatchedBadge']")
        cls.badge = cls.include.find("definition/control[@type='group']")

    def test_badge_requires_completed_item_not_resume_or_missing_metadata(self):
        condition = self.badge.findtext('visible')
        self.assertNotIn('PercentPlayed', condition)
        self.assertNotIn('WatchedEpisodes', condition)
        self.assertNotIn('Container(', condition, 'The condition must refer to each card item')
        for playcount, percent, expected in (
            (None, 0, False), ('', 75, False), (0, 0, False), (0, 99, False),
            (0, 100, False), (-1, 0, False), (1, 0, True), (2, 0, True), (1, 40, True),
        ):
            with self.subTest(playcount=playcount, percent=percent):
                self.assertEqual(ItemState(playcount, percent).evaluate(condition), expected)

    def test_every_card_uses_badge_in_both_layouts_inside_image_above_labels_and_resume(self):
        width, height = int(self.badge.findtext('width')), int(self.badge.findtext('height'))
        defaults = {node.get('name'): node.text for node in self.include.findall('param')}
        for filename, row_ids in ROWS:
            root = self.documents['xml/' + filename]
            for ident in row_ids:
                for kind in ('itemlayout', 'focusedlayout'):
                    with self.subTest(screen=filename, row=ident, layout=kind):
                        layout = root.find(".//control[@id='%s']/%s" % (ident, kind))
                        uses = layout.findall(".//include[@content='MHNWatchedBadge']")
                        self.assertEqual(len(uses), 1)
                        use = uses[0]
                        parent = next(node for node in layout.iter() if use in list(node))
                        pictures = [node for node in parent.findall("control[@type='image']")
                                    if node.find('texture').get('background') == 'true']
                        self.assertEqual(len(pictures), 1)
                        picture = pictures[0]
                        self.assertLess(list(parent).index(picture), list(parent).index(use))
                        params = dict(defaults)
                        params.update({node.get('name'): node.get('value') for node in use.findall('param')})
                        left, top = int(params['left']), int(params['top'])
                        self.assertGreater(left, int(picture.findtext('left')))
                        self.assertGreater(top, int(picture.findtext('top')))
                        self.assertLess(left + width, int(picture.findtext('left')) + int(picture.findtext('width')))
                        self.assertLess(top + height, int(picture.findtext('top')) + int(picture.findtext('height')))
                        for control in parent.findall('control'):
                            if control.get('type') in ('label', 'progress'):
                                self.assertLess(top + height, int(control.findtext('top')))
                        if filename == 'Home.xml':
                            self.assertIn('AllPlaceholders]', parent.findtext('visible'))

    def test_badge_reuses_bundled_icon_with_opaque_contrasting_backing_and_no_actions(self):
        images = self.badge.findall("control[@type='image']")
        self.assertEqual(len(images), 2)
        backing, check = (node.find('texture') for node in images)
        self.assertEqual((backing.text, backing.get('colordiffuse')), ('colors/white.png', 'button_focus'))
        self.assertEqual((check.text, check.get('colordiffuse')), ('OverlayWatched.png', 'mhn_focus_text'))
        colors = {node.get('name'): node.text for node in self.documents['colors/defaults.xml'].findall('color')}
        self.assertEqual(colors['button_focus'], 'FFFB4F14')
        self.assertEqual(colors['mhn_focus_text'], 'FF061425')
        self.assertTrue(all(node.get('type') in ('image', 'group') for node in self.include.iter('control')))
        self.assertFalse(any(node.tag.startswith('on') for node in self.include.iter()))
        with ZipFile(REPOSITORY / SKIN_ID / (SKIN_ID + '-0.4.1.zip')) as archive:
            for path in ('media/OverlayWatched.png', 'media/colors/white.png'):
                self.assertEqual(self.files[path], archive.read(SKIN_ID + '/' + path))

    def test_existing_card_art_labels_details_and_progress_controls_are_unchanged(self):
        with ZipFile(REPOSITORY / SKIN_ID / (SKIN_ID + '-0.4.1.zip')) as archive:
            for filename, row_ids in ROWS:
                current = self.documents['xml/' + filename]
                for ident in row_ids:
                    for kind in ('itemlayout', 'focusedlayout'):
                        with self.subTest(screen=filename, row=ident, layout=kind):
                            path = ".//control[@id='%s']/%s" % (ident, kind)
                            if (filename, ident) in ORIGINAL_ROW:
                                source, source_id = ORIGINAL_ROW[(filename, ident)]
                                original = ET.fromstring(archive.read(SKIN_ID + '/xml/' + source))
                                expected = original.find(".//control[@id='%s']/%s" % (source_id, kind))
                                expected = deepcopy(expected)
                                for node in expected.iter():
                                    if node.text:
                                        node.text = node.text.replace('(%d)' % source_id, '(%d)' % ident)
                                # Both screens now carry four rows of compact cards.
                                if filename in ('Custom_1160_TV.xml', 'Custom_1159_Movies.xml'):
                                    expected = compact(expected)
                            else:
                                original = ET.fromstring(archive.read(SKIN_ID + '/xml/' + filename))
                                expected = original.find(path)
                            layout = deepcopy(current.find(path))
                            for parent in layout.iter():
                                for node in list(parent):
                                    if node.tag == 'include' and node.get('content') == 'MHNWatchedBadge':
                                        parent.remove(node)
                                    elif node.tag == 'control' and node.get('type') == 'progress' and node.findtext('info') == 'ListItem.Property(percentplayed)':
                                        # Seren's explicitly tested property
                                        # fallback does not replace this older
                                        # native resume bar or card details.
                                        parent.remove(node)
                            self.assertEqual(contract(layout), contract(expected))


if __name__ == '__main__':
    unittest.main()
