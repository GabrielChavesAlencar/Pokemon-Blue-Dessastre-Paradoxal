import json
import unittest

from alola_home_layout import PATH, compose


class HomeLayoutTest(unittest.TestCase):
    def setUp(self):
        self.layout = json.loads(PATH.read_text("utf-8"))

    def cell(self, x, y, value):
        r = self.layout["grid"][y]
        self.layout["grid"][y] = r[:x] + value + r[x + 1:]

    def test_connected_plan_does_not_open_any_port(self):
        report = compose(self.layout)
        self.assertGreater(report["walkable_cells"], 160)
        self.assertEqual(report["enabled_ports"], 0)
        self.assertFalse(report["tileset_validated"])

    def test_blocked_bedroom_cannot_pass(self):
        self.cell(6, 6, "#")
        with self.assertRaisesRegex(ValueError, "anchor is obstructed"):
            compose(self.layout)

    def test_undeclared_bedroom_exit_cannot_pass(self):
        self.cell(8, 6, ".")
        with self.assertRaisesRegex(ValueError, "unintended opening"):
            compose(self.layout)

    def test_unowned_port_stays_closed(self):
        self.layout["pending_port"]["enabled"] = True
        with self.assertRaisesRegex(ValueError, "must stay sealed"):
            compose(self.layout)
