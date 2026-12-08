"""Detached witness of the two first Wyndon semifinal opponents in Shield.

Source is MrSOAP999's original Switch capture, identified as Pokémon Shield
by the creator in the Part 6 title and description, not an inference from
the Sword branch. Edition is attributed to the uploader, not proved by title
screen text in these particular frames. Review used actual game storyboard
samples, not automatic chapter labels or uninterrupted video. No player
inputs, engine state, teams/levels, assets, or release permission are inferred.

Marnie challenge: https://www.youtube.com/watch?v=scp1UUEKc8w&t=490s
Marnie post-bout: https://www.youtube.com/watch?v=scp1UUEKc8w&t=860s
Locker interlude: https://www.youtube.com/watch?v=scp1UUEKc8w&t=900s
Hop challenge: https://www.youtube.com/watch?v=scp1UUEKc8w&t=960s
The Hop auto-chapter at 13:43 does NOT identify his challenge frame.

CI validates these reviewed observation boundaries and refusal behavior.
It does not replay the video or stage any game files.
"""
from dataclasses import dataclass, replace
import json
import unittest

EDITION = "shield"
PHASE = "wyndon_initial_semifinals"
VIDEO = "scp1UUEKc8w"
PLAYER_AUTHOR = "MrSOAP999"
SHEET_SHA = {
    1: "2ebd4d3b7b54779a5fbfb7227974396df156e1b3ee79c4486d1eb5ebd880879c",
    3: "d4c5a548b195e268d7b12910c4a8e42ef7b77d654636e3438a31983317a77f7f",
}


@dataclass(frozen=True)
class Anchor:
    label: str
    second: int
    sheet: int
    sha256: str


ANCHORS = (
    Anchor("marnie_challenge", 490, 1, SHEET_SHA[1]),
    Anchor("marnie_post_bout", 860, 3, SHEET_SHA[3]),
    Anchor("separate_locker_interlude", 900, 3, SHEET_SHA[3]),
    Anchor("hop_challenge", 960, 3, SHEET_SHA[3]),
)
ORDER = ("Marnie", "Hop")


def region_of_sample(second):
    if type(second) is not int or second < 0 or second % 10 != 0:
        raise ValueError("not a reviewed storyboard slot")
    sheet, local = divmod(second, 250)
    return sheet, ((local // 10) % 5) * 160, ((local // 10) // 5) * 90


def compare(*, edition, phase, video, anchors, order, party):
    if (edition, phase, video) != (EDITION, PHASE, VIDEO):
        raise ValueError("unreviewed version, phase or footage")
    if type(anchors) is not tuple or not all(type(a) is Anchor for a in anchors) or anchors != ANCHORS:
        raise ValueError("not the exact reviewed footage anchors")
    if any(region_of_sample(a.second)[0] != a.sheet or SHEET_SHA[a.sheet] != a.sha256 for a in anchors):
        raise ValueError("source slot/page digest differs")
    if type(order) is not tuple or order != ORDER:
        raise ValueError("not the reviewed first semifinal pair")
    if party is not None:
        raise ValueError("roster and level data unreviewed")
    return dict(marker="MAPID_GALAR_B08AC_SHIELD_SEMIFINAL_ORDER_ONLY",
                edition=edition, edition_source="uploader_title_and_description",
                uploader=PLAYER_AUTHOR, visual_evidence="sampled_game_frames_only",
                phase=phase, opponents=order, times=[a.second for a in anchors],
                party_rows=0, exact_levels_verified=False, native=False, bindings=0)


class ShieldEvidence(unittest.TestCase):
    opts = dict(edition=EDITION, phase=PHASE, video=VIDEO, anchors=ANCHORS, order=ORDER, party=None)

    def test_exact_sample_rows(self):
        result = compare(**self.opts)
        self.assertEqual(result["opponents"], ("Marnie", "Hop"))
        self.assertEqual(result["times"], [490, 860, 900, 960])
        self.assertEqual(region_of_sample(490), (1, 640, 360))
        self.assertEqual(region_of_sample(960), (3, 160, 360))
        self.assertEqual((result["party_rows"], result["bindings"]), (0, 0))
        self.assertFalse(result["native"] or result["exact_levels_verified"])

    def test_wrong_edition_final_or_reversed_round_unsupported(self):
        for k, v in (("edition","sword"), ("phase","wyndon_finals"),
                     ("video","VNYqoeUvZpI"), ("order",("Bede","Nessa")),
                     ("order",("Hop","Marnie")), ("order",("Marnie","Hop","Bede"))):
            with self.subTest(k=k,v=v), self.assertRaises(ValueError):
                compare(**{**self.opts,k:v})

    def test_automatic_chapter_and_changed_digest_not_visual_anchors(self):
        for altered in (replace(ANCHORS[-1], second=823),
                        replace(ANCHORS[-1], sha256="0"*64), ANCHORS[-2]):
            with self.subTest(altered=altered), self.assertRaisesRegex(ValueError,"footage anchors"):
                compare(**{**self.opts,"anchors":ANCHORS[:-1]+(altered,)})

    def test_no_speculative_team_or_levels(self):
        for party in ([], {}, {"example":47}):
            with self.subTest(party=party), self.assertRaisesRegex(ValueError,"roster"):
                compare(**{**self.opts,"party":party})


if __name__ == "__main__":
    verdict = compare(**ShieldEvidence.opts)
    tests = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ShieldEvidence))
    if not tests.wasSuccessful():
        raise SystemExit(1)
    print(json.dumps(verdict,sort_keys=True))
