"""Native selected-item metadata consumes the companion's verified Trakt label."""
import unittest

from test_progress_skin import skin_documents


PROPERTY = 'Window(Home).Property(MHN.Trakt.VideoRating)'


class NativeRatingSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = skin_documents()

    def rating_and_parent(self, root):
        labels = [node for node in root.iter('control')
                  if node.findtext('label') == '$INFO[' + PROPERTY + ']']
        self.assertEqual(len(labels), 1)
        label = labels[0]
        return label, next(node for node in root.iter() if label in list(node))

    def test_native_labels_use_only_verified_property_for_focused_media(self):
        for path in ('xml/MyVideoNav.xml', 'xml/View_51_Poster.xml'):
            with self.subTest(file=path):
                label, _ = self.rating_and_parent(self.documents[path])
                self.assertEqual(label.get('type'), 'label')
                self.assertNotIn('ListItem.Rating', label.findtext('label'))
                self.assertNotIn('ListItem.UserRating', label.findtext('label'))
                condition = label.findtext('visible')
                self.assertIn('!String.IsEmpty(' + PROPERTY + ')', condition)
                for media in ('movie', 'tvshow', 'episode'):
                    self.assertIn('String.IsEqual(ListItem.DBTYPE,' + media + ')', condition)
                self.assertFalse(any(node.tag.startswith('on') for node in label.iter()))

    def test_list_and_poster_rating_labels_fit_between_title_and_plot(self):
        for path, title_text, plot_text in (
            ('xml/MyVideoNav.xml', '$INFO[ListItem.Title]',
             '$INFO[ListItem.Tagline,[I],[/I][CR][CR]]$INFO[ListItem.Plot][CR][CR]'),
            ('xml/View_51_Poster.xml', '$INFO[ListItem.Label]$VAR[ListSubLabelVar]',
             '$VAR[PlotTextBoxVar]'),
        ):
            with self.subTest(file=path):
                rating, parent = self.rating_and_parent(self.documents[path])
                siblings = list(parent.findall('control'))
                title = next(node for node in siblings if node.findtext('label') == title_text)
                plot = next(node for node in siblings if node.findtext('label') == plot_text)
                self.assertLess(int(title.findtext('top')) + int(title.findtext('height')),
                                int(rating.findtext('top')))
                self.assertLess(int(rating.findtext('top')) + int(rating.findtext('height')),
                                int(plot.findtext('top')))
                self.assertEqual(rating.findtext('left'), plot.findtext('left'))


if __name__ == '__main__':
    unittest.main()
