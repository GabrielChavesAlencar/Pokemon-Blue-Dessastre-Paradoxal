from types import SimpleNamespace
import unittest

from qa.unified_campaign.windows_event_script_triage import Triage


def op(code, *args):
    return SimpleNamespace(attrs={"@code": code, "@parameters": list(args)})


class EventTriageTests(unittest.TestCase):
    def test_join_and_deduplicate_scripts_without_exposing_source(self):
        t = Triage()
        fragment = [op(355, b"pbWarpToMap("), op(655, b"622, 1, 1)")]
        t.page(fragment + [op(111, 12, b"$game_map.map_id == 698")], "Map600")
        t.page(fragment, "Map601")

        def tokenize(sources):
            self.assertCountEqual(sources, ["pbWarpToMap(\n622, 1, 1)", "$game_map.map_id == 698"])
            return [{"literal_candidates": [[2, "warp", 622]] if "622" in s else [],
                     "opacity": []} for s in sources]

        d = t.report(lexer=tokenize)
        self.assertEqual(d["event_scripts"], 3)
        self.assertEqual(d["unique_scripts"], 2)
        self.assertEqual(d["recognized_literal_targets"][622]["event_scripts"], 2)
        self.assertEqual(d["loose_decimal_leads_622_699"][698]["event_scripts"], 1)
        self.assertNotIn("pbWarpToMap", repr(d))
        self.assertIs(d["review_complete"], False)
        self.assertEqual(d["allocations"], [])

    def test_malformed_and_variable_commands_not_marked_clear(self):
        t = Triage()
        t.page([op(655, b"622"), op(355, 622), op(122, 1, 2, 3, 4)], "bad")
        d = t.report(lexer=lambda _: self.fail())
        self.assertEqual(d["unread"], {"orphan_continuation": 1, "invalid_script_args": 1})
        self.assertIs(d["can_install"], False)
