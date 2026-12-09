"""Parser/reducer fixtures only; do not run Game.exe or any installer."""
import unittest

from kanto_route_load_metrics import LABELS, compare, load_receipt, stats


BASE = "a" * 40
CANDIDATE = "b" * 40
GEOMETRY = "c" * 64
NONCES = tuple(ch * 32 for ch in "def")


def wire(label, nonce, revision, *, audio="Kanto/Route test.ogg", middle="640,480,60,100",
         geometry=GEOMETRY, rare=34_000):
    lines = ["\t".join(("KANTO_ROUTE_EDGE_V1", label, revision, geometry, nonce, middle))]
    for i in range(16):
        forward = (i % 2 == 0)
        source, dest = ("348,8,89", "352,8,0") if forward else ("352,8,0", "348,8,89")
        start = "348,8,83" if i == 0 else source
        gaps = ",".join(map(str, [16_000] * 78 + [20_000, rare]))
        hooks = [1, 600, 0, 0, 1, 100, 1, 80, 2, 70, 1, 90]
        lines.append("\t".join(map(str, ("E", i, "approach" if not i else "warm", start, source,
                                         dest, 2 if forward else 8, 1 if i else 0, audio, 80, 100,
                                         gaps, *hooks))))
    return ("\n".join(lines) + "\n").encode()


def parse(data, index):
    revision = CANDIDATE if index == 1 else BASE
    return load_receipt(data, label=LABELS[index], revision=revision,
                        geometry=GEOMETRY, nonce=NONCES[index])


def receipt(index, **overrides):
    return parse(wire(LABELS[index], NONCES[index],
                      CANDIDATE if index == 1 else BASE, **overrides), index)


class NativeReceiptFixtures(unittest.TestCase):
    def test_paired_and_grouped_stats(self):
        report = compare(receipt(0, rare=34_000), receipt(1, rare=25_000), receipt(2, rare=36_000))
        self.assertEqual(len(report["pairs"]), 16)
        self.assertEqual(report["paired_round_trips"], 8)
        self.assertEqual(report["pairs"][0],
                         {"edge": 0, "group": "348->352:approach:resident0",
                          "baseline_bracket_max_ms": 35.0, "candidate_max_ms": 25.0,
                          "candidate_minus_bracket_ms": -10.0})
        self.assertEqual(report["groups"]["352->348:warm:resident1"]["candidate"]["frames"],
                         {"p50_ms": 16.0, "p95_ms": 16.0, "max_ms": 25.0, "samples": 640})
        self.assertEqual(report["groups"]["352->348:warm:resident1"]["candidate"]["hooks"]["auto_deposit"],
                         {"calls": 8, "inclusive_ms": 0.72})

    def test_no_cue_requires_matching_sealed_routes(self):
        witness={"348":["__NO_MAP_CUE__",0,100],"352":["__NO_MAP_CUE__",0,100]}
        rec=[]
        for i in range(3):
            revision=CANDIDATE if i==1 else BASE
            data=wire(LABELS[i],NONCES[i],revision,audio="__NO_MAP_CUE__").replace(
                b"__NO_MAP_CUE__\t80\t100",b"__NO_MAP_CUE__\t0\t100")
            with self.assertRaisesRegex(ValueError,"invalid BGM"):
                parse(data,i)
            rec.append(load_receipt(data,label=LABELS[i],revision=revision,geometry=GEOMETRY,
                                    nonce=NONCES[i],expected_music=witness))
        self.assertEqual(compare(*rec)["audio_mode"],"no_map_cue")
        with self.assertRaisesRegex(ValueError,"does not match sealed"):
            load_receipt(wire("candidate",NONCES[1],CANDIDATE),label="candidate",revision=CANDIDATE,
                         geometry=GEOMETRY,nonce=NONCES[1],expected_music=witness)

    def test_declines_different_geometry_nonce_or_same_candidate(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            receipt(1, geometry="e" * 64)
        with self.assertRaisesRegex(ValueError, "stale"):
            parse(wire("candidate", NONCES[0], CANDIDATE), 1)
        with self.assertRaisesRegex(ValueError, "stale"):
            parse(wire("candidate", NONCES[1], BASE), 1)

    def test_requires_geometry_bgm_display_and_preload_parity(self):
        with self.assertRaisesRegex(ValueError, "settings drift"):
            compare(receipt(0), receipt(1, middle="640,480,120,100"), receipt(2))
        with self.assertRaisesRegex(ValueError, "tile, prewarm or BGM mismatch"):
            compare(receipt(0), receipt(1, audio="Kanto/Wrong.ogg"), receipt(2))
        candidate = wire("candidate", NONCES[1], CANDIDATE)
        candidate = candidate.replace(b"\t352,8,0\t2\t0", b"\t352,8,0\t2\t1", 1)
        with self.assertRaisesRegex(ValueError, "tile, prewarm or BGM mismatch"):
            compare(receipt(0), parse(candidate, 1), receipt(2))

    def test_missing_frame_gap_or_wrong_position_is_not_quietly_counted(self):
        candidate = wire("candidate", NONCES[1], CANDIDATE)
        with self.assertRaisesRegex(ValueError, "non-monotonic"):
            parse(candidate.replace(b",34000", b",0", 1), 1)
        with self.assertRaisesRegex(ValueError, "warp/reposition"):
            parse(candidate.replace(b"\t352,8,0\t352,8,0\t", b"\t352,9,0\t352,9,0\t", 1), 1)
        with self.assertRaisesRegex(ValueError, "wrong native sample count"):
            parse(b"\n".join(candidate.splitlines()[:-1]) + b"\n", 1)

    def test_nearest_rank_and_median(self):
        self.assertEqual(stats([1000, 2000, 2000, 20_000]),
                         {"p50_ms": 2.0, "p95_ms": 20.0, "max_ms": 20.0, "samples": 4})


if __name__ == "__main__":
    unittest.main()
