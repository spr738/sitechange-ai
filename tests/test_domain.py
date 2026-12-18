import unittest
from fixtures import surface, difference, changed_pixels


class ComparisonTests(unittest.TestCase):
    def test_unchanged(self):
        self.assertEqual(changed_pixels(difference(surface(), surface())), [])

    def test_changed(self):
        self.assertEqual(len(changed_pixels(difference(surface(), surface(True)))), 24)

