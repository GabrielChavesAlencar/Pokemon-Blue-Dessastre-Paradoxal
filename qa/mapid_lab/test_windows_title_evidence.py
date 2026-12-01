import unittest

from windows_title_evidence import ANCHORS, LAYERS, MIN_PER_LAYER, score


class NativeTitleEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.colors = [row[2:] for row in ANCHORS]

    def test_exact_modular_title_matches_both_logo_layers(self):
        self.assertTrue(score(self.colors)["match"])
        self.assertEqual(score(self.colors)["layer_matches"], [len(layer) for layer in LAYERS])

    def test_unavailable_blank_and_uniform_samples_fail(self):
        for frame in ([], [None] * len(ANCHORS), [(0, 0, 0)] * len(ANCHORS),
                      [(255, 159, 30)] * len(ANCHORS)):
            with self.subTest(frame=frame[:1]):
                self.assertFalse(score(frame)["match"])

    def test_filename_or_one_correct_layer_cannot_substitute_for_both(self):
        boundary = len(LAYERS[0])
        for frame in (self.colors[:boundary] + [None] * len(LAYERS[1]),
                      [None] * boundary + self.colors[boundary:]):
            result = score(frame)
            self.assertFalse(result["match"])
            self.assertIn(0, result["layer_matches"])
        corrupt = self.colors.copy()
        for i in range(len(LAYERS[0]) - MIN_PER_LAYER + 1):
            corrupt[i] = None
        self.assertFalse(score(corrupt)["match"])
