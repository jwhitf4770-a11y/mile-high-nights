"""Check the wallpaper's actual packaged asset, layer order and UI contracts.

These are package/XML checks, not a claim of native Kodi rendering verification.
SPDX-License-Identifier: GPL-2.0-only
"""
import os
from copy import deepcopy
from pathlib import Path, PurePosixPath
import struct
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile


REPOSITORY = Path(__file__).resolve().parents[1]
SKIN_ID = 'skin.whitfieldcinema'
TEXTURE = 'backgrounds/mile-high-nights-stadium.png'
ASSET = 'media/' + TEXTURE
WINDOWS = ('Home.xml', 'Custom_1155_Sports.xml', 'Custom_1156_CinemaSettings.xml',
           'Custom_1157_Trakt.xml', 'Custom_1158_RealDebrid.xml',
           'Custom_1159_Movies.xml', 'Custom_1160_TV.xml')


def current_files():
    source = os.environ.get('MHN_SKIN_SOURCE')
    if source:
        root = Path(source)
        return {p.relative_to(root).as_posix(): p.read_bytes()
                for p in root.rglob('*') if p.is_file()}
    manifest = ET.parse(REPOSITORY / SKIN_ID / 'addon.xml').getroot()
    package = REPOSITORY / SKIN_ID / (SKIN_ID + '-' + manifest.get('version') + '.zip')
    with ZipFile(package) as archive:
        prefix = SKIN_ID + '/'
        return {name[len(prefix):]: archive.read(name)
                for name in archive.namelist() if name.startswith(prefix) and not name.endswith('/')}


def is_full_screen(control):
    return tuple(control.findtext(name) for name in ('left', 'top', 'width', 'height')) == (
        '0', '0', '1920', '1080')


def interaction_contract(root):
    relevant = {'defaultcontrol', 'previouswindow', 'onclick', 'onleft', 'onright',
                'onup', 'ondown', 'onback', 'content', 'info', 'enable', 'onload'}
    return [(node.tag, tuple(sorted(node.attrib.items())), node.text)
            for node in root.iter() if node.tag in relevant]


class WallpaperSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = current_files()
        cls.documents = {name: ET.fromstring(content) for name, content in cls.files.items()
                         if name.endswith('.xml')}
        cls.include = cls.documents['xml/Includes_Whitfield.xml'].find(
            "include[@name='MHNStadiumBackground']")

    def test_every_custom_screen_draws_wallpaper_before_its_contents(self):
        self.assertIsNotNone(self.include)
        for name in WINDOWS:
            with self.subTest(window=name):
                controls = self.documents['xml/' + name].find('controls')
                self.assertEqual((controls[0].tag, controls[0].text),
                                 ('include', 'MHNStadiumBackground'))
                self.assertEqual(sum(node.tag == 'include' and node.text == 'MHNStadiumBackground'
                                     for node in controls), 1)
                for later in list(controls)[1:]:
                    self.assertFalse(later.get('type') == 'image' and is_full_screen(later),
                                     'A later full-screen image would hide the wallpaper')
        includes = self.documents['xml/Includes.xml']
        self.assertIsNotNone(includes.find("include[@file='Includes_Whitfield.xml']"))

    def test_layer_order_keeps_photo_visible_with_a_translucent_navy_scrim(self):
        layers = self.include.findall('control')
        self.assertEqual(len(layers), 3)
        self.assertTrue(all(is_full_screen(layer) for layer in layers))
        self.assertEqual(layers[0].find('texture').get('colordiffuse'), 'background')
        self.assertEqual(layers[1].findtext('texture'), TEXTURE)
        self.assertEqual(layers[1].findtext('aspectratio'), 'scale')
        self.assertIsNone(layers[1].find('texture').get('colordiffuse'))
        scrim = layers[2].find('texture')
        self.assertEqual(scrim.text, 'colors/white.png')
        color = scrim.get('colordiffuse')
        self.assertEqual(color[2:], '061425')
        self.assertGreater(int(color[:2], 16), 0)
        self.assertLess(int(color[:2], 16), 128)
        self.assertFalse(any(node.tag in ('visible', 'animation') for node in self.include.iter()))

    def test_wallpaper_is_a_real_bundled_widescreen_png(self):
        self.assertFalse(PurePosixPath(TEXTURE).is_absolute())
        self.assertNotIn('..', PurePosixPath(TEXTURE).parts)
        self.assertNotIn('://', TEXTURE)
        self.assertIn(ASSET, self.files)
        data = self.files[ASSET]
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(data[12:16], b'IHDR')
        width, height = struct.unpack('>II', data[16:24])
        self.assertGreaterEqual(width, 1280)
        self.assertGreaterEqual(height, 720)
        self.assertLess(abs(width / height - 16 / 9), 0.02)

    def test_progress_actions_rows_and_load_behavior_are_preserved(self):
        # Search and Exit add header controls in 0.4.2. Their exact routes and
        # navigation are covered separately in test_search_exit_skin. All older
        # actions, row navigation, provider content and onload behavior must
        # still match the working progress-screen baseline.
        header_changes = {
            'Home.xml': (('107', '109'), (100, 101, 102, 103, 104, 105), ('onup', 'onleft', 'onright')),
            'Custom_1156_CinemaSettings.xml': (('409', '410', '411', '412', '413'), range(401, 409), ('onup', 'ondown')),
        }
        # The user's Seren replacement intentionally changes these provider
        # actions. Exact new routes and guards are checked in test_seren_skin;
        # this comparison still protects all older navigation, list bindings,
        # details and startup behavior outside that explicit migration.
        provider_actions = {
            'Home.xml': (),
            'Custom_1156_CinemaSettings.xml': (404,),
            'Custom_1157_Trakt.xml': (502, 504, 505),
            'Custom_1158_RealDebrid.xml': (601, 602, 603),
        }
        baseline = REPOSITORY / SKIN_ID / (SKIN_ID + '-0.4.1.zip')
        with ZipFile(baseline) as archive:
            for name in WINDOWS:
                if name in ('Home.xml', 'Custom_1159_Movies.xml', 'Custom_1160_TV.xml'):
                    # 0.5.5/0.5.6 rebuilt these screens (Home lost its bottom row and My progress button; Movies/TV use on-screen rows)
                    # instead of launcher buttons; test_search_exit_skin,
                    # test_seren_skin and test_watched_skin cover them.
                    continue
                with self.subTest(window=name):
                    old = ET.fromstring(archive.read(SKIN_ID + '/xml/' + name))
                    current = deepcopy(self.documents['xml/' + name])
                    # Seren publishes percentplayed as a property without a
                    # native resume total. Its mutually exclusive fallback
                    # bars are verified by test_seren_skin.
                    for parent in current.iter():
                        for node in list(parent):
                            if node.tag == 'control' and node.get('type') == 'progress' and node.findtext('info') == 'ListItem.Property(percentplayed)':
                                parent.remove(node)
                    if name == 'Custom_1155_Sports.xml':
                        # Sport HD exposes its native root, not the old
                        # provider's league routes. test_sports_skin verifies
                        # that intentional replacement and remote navigation.
                        for ident in (301, 302, 303):
                            old.find('controls').remove(old.find(".//control[@id='%s']" % ident))
                        # 0.5.3 adds one card per sport (311-314), tested in test_sports_skin.
                        for ident in (311, 312, 313, 314):
                            card = current.find("controls/control[@id='%s']" % ident)
                            current.find('controls').remove(card)
                        old.find('defaultcontrol').text = current.findtext('defaultcontrol')
                        for ident in (304, 305, 306):
                            path = ".//control[@id='%s']" % ident
                            before, after = old.find(path), current.find(path)
                            for tag in ('onclick', 'onup', 'ondown'):
                                before_nodes, after_nodes = before.findall(tag), after.findall(tag)
                                self.assertEqual(len(before_nodes), len(after_nodes))
                                for first, second in zip(before_nodes, after_nodes):
                                    first.text = second.text
                                    first.attrib = dict(second.attrib)
                    if name in provider_actions:
                        for node in old.iter():
                            if node.text:
                                node.text = node.text.replace('plugin.video.thecrew', 'plugin.video.seren').replace(
                                    'MHN.Progress.CrewEmptyLabel', 'MHN.Progress.EmptyLabel')
                            for key, value in list(node.attrib.items()):
                                node.set(key, value.replace('plugin.video.thecrew', 'plugin.video.seren'))
                        for ident in provider_actions[name]:
                            path = ".//control[@id='" + str(ident) + "']"
                            previous, updated = old.find(path), current.find(path)
                            old_actions, new_actions = previous.findall('onclick'), updated.findall('onclick')
                            self.assertEqual(len(old_actions), len(new_actions))
                            for old_action, new_action in zip(old_actions, new_actions):
                                old_action.text = new_action.text
                                old_action.attrib = dict(new_action.attrib)
                    if name == 'Home.xml':
                        # 0.5.4 moves Reload skin to Settings; its Home button is gone.
                        old.find('controls').remove(old.find(".//control[@id='106']"))
                        # 0.5.5 removes the bottom row (201-205); the tools live in Settings.
                        for ident in (100, 201, 202, 203, 204, 205):
                            old.find('controls').remove(old.find(".//control[@id='%d']" % ident))
                        # With the row gone, "down" with no rows stays on the same header
                        # button, and the last row falls back up to My progress.
                        for control in old.find('controls'):
                            for node in control.findall('ondown'):
                                if node.text == '201':
                                    node.text = '101' if control.get('id') in ('5100', '5200') else control.get('id')
                    if name in header_changes:
                        added, controls, directions = header_changes[name]
                        parent = current.find('controls')
                        for ident in added:
                            extra = parent.find("control[@id='" + ident + "']")
                            self.assertIsNotNone(extra)
                            parent.remove(extra)
                        for ident in controls:
                            path = ".//control[@id='" + str(ident) + "']"
                            for direction in directions:
                                current.find(path + '/' + direction).text = old.findtext(
                                    path + '/' + direction)
                    self.assertEqual(interaction_contract(current), interaction_contract(old))
        self.assertEqual(list(self.include.iter('onclick')), [])
        self.assertEqual(list(self.include.iter('onload')), [])

    def test_selected_details_stay_available_without_covering_the_photo_with_fanart(self):
        home = self.documents['xml/Home.xml']
        textures = [node.text for node in home.iter('texture')]
        self.assertIn('$VAR[WCHeroPoster]', textures)
        self.assertNotIn('$VAR[WCHeroArt]', textures)
        labels = [node.text for node in home.iter('label')]
        self.assertIn('$VAR[WCHeroDescription]', labels)
        self.assertIn('$VAR[MHNTraktHomeRating]', labels)
        for name in WINDOWS:
            with self.subTest(window=name):
                controls = self.documents['xml/' + name].find('controls')
                for control in controls.findall('control'):
                    if control.get('type') in ('label', 'textbox'):
                        self.assertEqual(control.findtext('shadowcolor'), 'FF000000')


if __name__ == '__main__':
    unittest.main()
