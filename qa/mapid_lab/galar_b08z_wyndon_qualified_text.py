"""Evidence-only cross-check of two original text banks; not event reconstruction."""

from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys
import unittest

STORY_SHA256 = "1d146babc36198ea8c27059b11f5e21a9d32225cd55de8877ce0f8bf9544c322"
STORY_BLOB = "58dcef505402637ef721aa7ce12449786df9cded"
STORY_SIZE = 986725
DRAFT_BLOB = "94d2fdcd77baedbf222d3124cf534104f655cc03"
DRAFT = Path(__file__).with_name("galar_b08y_wyndon_clerk_action.json")
HEADING = re.compile(r"^Text File : ([a-z0-9_]+)$")
PLACEHOLDER = re.compile(r"^\[~ [0-9]+\]$")
DELIM = "~~~~~~~~~~~~~~~"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def blob(raw):
    return sha1(f"blob {len(raw)}".encode("ascii") + b"\0" + raw).hexdigest()


def group(lines, name, next_name):
    match = f"Text File : {name}"
    require(lines.count(match) == 1, "missing or repeated text-bank name")
    start = lines.index(match)
    require(start >= 1 and lines[start - 1] == DELIM and lines[start + 1:start + 2] == [DELIM],
            "missing text-bank envelope")
    end = next((i for i in range(start + 2, len(lines)) if HEADING.fullmatch(lines[i])), -1)
    require(end > start + 3 and lines[end - 1] == DELIM and lines[end] == f"Text File : {next_name}",
            "wrong next bank or delimiter")
    return start + 1, lines[start + 2:end - 1]


def classify(lines):
    early_line, early = group(lines, "main_event_1490", "main_event_1495")
    finals_line, finals = group(lines, "main_event_1675", "main_event_1680")
    require((early_line, finals_line) == (11433, 11747), "text-bank offsets differ")
    require(len(early) == 13 and
            [i for i, line in enumerate(early) if PLACEHOLDER.fullmatch(line)] == [3, 4, 5, 6, 8],
            "early placeholders or row count differ")
    require("Gym Badges" in early[2] and "locker room" in early[10],
            "first counter group does not match the observed ordering")
    require(len(finals) == 5 and not any(PLACEHOLDER.fullmatch(line) for line in finals)
            and "Semifinals" in finals[0] and "locker room" in finals[0]
            and finals[1].startswith("Yes,") and finals[2] == "Not yet"
            and finals[3] != finals[4] and re.search(r"ready[.!]$", finals[4]),
            "later finals choice evidence absent")
    require(not any(line in early for line in finals[1:5]), "later finals choice rows leaked to opening")
    return dict(marker="MAPID_GALAR_B08Z_DISTINCT_WYNDON_TEXT_BANKS",
                initial_placeholder_rows=5, initial_visible_rows=8,
                initial_shares_finals_choice_rows=False, finals_explicit_choice_rows=2,
                initial_decline_runtime="unproven", initial_repeat_runtime="unproven",
                runtime_bindings=0, persisted_game_files=0)


def verify(raw, draft_raw):
    require(len(raw) == STORY_SIZE and sha256(raw).hexdigest() == STORY_SHA256 and blob(raw) == STORY_BLOB,
            "unrecognized source text archive")
    require(blob(draft_raw) == DRAFT_BLOB, "existing inert draft changed")
    draft = json.loads(draft_raw)
    require(draft["status"] == "inert_source_only" and draft["enabled"] is False
            and all(draft[k] is None for k in ("map_id", "event_id", "authorization"))
            and draft["event"]["codes"] == [0]
            and draft["decline"]["original_menu_or_behavior"] == "unproven"
            and draft["repeat"]["original_repeat_behavior"] == "unproven",
            "original inert draft cannot be activated by text evidence")
    return classify(raw.decode("utf-8-sig", errors="strict").splitlines())


class Check(unittest.TestCase):
    def test_pinned_source_cannot_be_changed(self):
        changed = bytes([self.raw[0] ^ 1]) + self.raw[1:]
        with self.assertRaisesRegex(ValueError, "unrecognized"):
            verify(changed, self.draft)
        with self.assertRaisesRegex(ValueError, "draft changed"):
            verify(self.raw, self.draft + b" ")

    def test_duplicate_or_cross_installed_choice_rejected(self):
        lines = self.raw.decode("utf-8-sig").splitlines()
        with self.assertRaisesRegex(ValueError, "missing or repeated"):
            classify(lines + ["Text File : main_event_1490"])
        changed = list(lines)
        changed[11435] = lines[11750]
        with self.assertRaisesRegex(ValueError, "leaked"):
            classify(changed)

    def test_original_rows_distinct_but_runtime_open_questions_remain(self):
        result = verify(self.raw, self.draft)
        self.assertEqual((result["initial_placeholder_rows"], result["finals_explicit_choice_rows"]), (5, 2))
        self.assertEqual((result["initial_decline_runtime"],result["initial_repeat_runtime"]),
                         ("unproven","unproven"))
        self.assertEqual(result["runtime_bindings"], 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: galar_b08z_wyndon_qualified_text.py PATH_TO_PINNED_TEXT")
    with Path(sys.argv[1]).open("rb") as source:
        Check.raw = source.read(STORY_SIZE + 1)
    Check.draft = DRAFT.read_bytes()
    result = verify(Check.raw, Check.draft)
    tests = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Check))
    if not tests.wasSuccessful():
        raise SystemExit(1)
    print(json.dumps(result, sort_keys=True))
