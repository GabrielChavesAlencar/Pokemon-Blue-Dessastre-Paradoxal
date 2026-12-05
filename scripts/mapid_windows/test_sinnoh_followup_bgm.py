"""Donor-free fixtures for the pure follow-up staging transaction."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts.mapid_windows import sinnoh_followup_bgm as lot
from server.ruby_marshal import RubyObject, loads

ROOT = Path.cwd() / "virtual-mapid-sinnoh-followup"
ARCHIVE = ROOT / "Sinnoh Maps.zip"
CUE_1 = "DPPT 008 Route 201"
CUE_2 = "Example City"
FIRSTLOT_EVENT = b"First lot untouched"
STAGED_EVENT = b"Staged event untouched"
MEDIA_1 = b"OggS"+b"A"*40+b"\x01vorbis"
MEDIA_2 = b"OggS"+b"B"*40+b"\x01vorbis"
MEDIA_NIGHT = b"OggS"+b"N"*40+b"\x01vorbis"


def world(cue="", *, volume=100, pitch=100, event=STAGED_EVENT):
    return RubyObject("RPG::Map", {
        "@autoplay_bgm": bool(cue),
        "@bgm": RubyObject("RPG::AudioFile", {"@name": cue.encode("ascii"),
                                            "@volume": volume, "@pitch": pitch}),
        "@autoplay_bgs": True,
        "@bgs": RubyObject("RPG::AudioFile", {"@name": b"Rain", "@volume": 20, "@pitch": 100}),
        "@events": {5: RubyObject("RPG::Event", {"@name": event})},
        "@width": 20, "@height": 30, "@tileset_id": 100,
    })


def marshal_map(*args, **opts):
    return lot.serialize(world(*args, **opts), lot.EVENT_CLASSES)


def mapindex(index):
    return lot.serialize({mid: RubyObject("RPG::MapInfo", {"@name": label.encode("ascii")})
                          for mid, label in index.items()})


def zip_with(entries):
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        for name, raw in entries.items():
            z.writestr(lot.DONOR + name, raw)
    return stream.getvalue()


class Followup(unittest.TestCase):
    def setUp(self):
        map1 = marshal_map(CUE_1, event=b"Donor event never imported", volume=65, pitch=95)
        map2 = marshal_map(CUE_2, event=b"Donor event never imported", volume=80, pitch=110)
        self.entries = {
            lot.INDEX: mapindex({21: "Existing Theme Source", 22: "Example City  "}),
            "Data/Map021.rxdata": map1,
            "Data/Map022.rxdata": map2,
            "Audio/BGM/" + CUE_1 + ".ogg": MEDIA_1,
            "Audio/BGM/" + CUE_2 + ".ogg": MEDIA_2,
            "Audio/BGM/" + CUE_2 + "_n.ogg": MEDIA_NIGHT,
        }
        self.doc = {
            "eligible": [
                {"mapid": 3010, "source_mapid": 21, "label": "Existing Theme Source",
                 "source_map_sha256": lot.digest(map1), "cue": CUE_1, "day": CUE_1 + ".ogg",
                 "night": None, "volume": 65, "pitch": 95},
                {"mapid": 3011, "source_mapid": 22, "label": "Example City",
                 "source_map_sha256": lot.digest(map2), "cue": CUE_2, "day": CUE_2 + ".ogg",
                 "night": CUE_2 + "_n.ogg", "volume": 80, "pitch": 110},
            ],
            "tracks": {
                key: {"sha256": lot.digest(raw), "bytes": len(raw)}
                for key, raw in zip((CUE_1 + ".ogg", CUE_2 + ".ogg", CUE_2 + "_n.ogg"),
                                    (MEDIA_1, MEDIA_2, MEDIA_NIGHT))
            },
        }
        self.files = {
            ROOT / lot.INDEX: mapindex({**{mid: "Reserved" for mid in range(3000, 3144)},
                                       3010: "Existing Theme Source", 3011: "Example City"}),
            ROOT / lot.map_path(3000): marshal_map("Opening", event=FIRSTLOT_EVENT),
            ROOT / lot.map_path(3010): marshal_map(),
            ROOT / lot.map_path(3011): marshal_map(),
            ROOT / lot.audio_dest(CUE_1 + ".ogg"): MEDIA_1,
        }
        self.bgm_paths = [ROOT / lot.audio_dest(CUE_1 + ".ogg"), ROOT / "Audio/BGM/Other.ogg"]
        self.reload_archive()
        patches = [
            patch.object(Path, "open", lambda p, *a, **k: BytesIO(self.files[p])),
            patch.object(Path, "is_file", lambda p: p in self.files),
            patch.object(Path, "is_dir", lambda p: p in (ROOT, ROOT / "Audio/BGM")),
            patch.object(Path, "iterdir", lambda p: iter(self.bgm_paths)),
            patch.object(lot, "safe_file", self.files.__getitem__),
            patch.object(lot, "policy", lambda: self.doc),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def reload_archive(self):
        raw = self.files[ARCHIVE] = zip_with(self.entries)
        p = patch.object(lot, "ZIP_SHA256", sha256(raw).hexdigest())
        p.start()
        self.addCleanup(p.stop)

    def test_precise_delta_and_compiler_verification(self):
        immutable = dict(self.files)
        output, proof = lot.proposal(ROOT, ARCHIVE)
        first = lot.map_path(3000)
        map1, map2 = lot.map_path(3010), lot.map_path(3011)
        self.assertEqual(self.files, immutable)
        self.assertEqual(set(output), {map1, map2, lot.audio_dest(CUE_2 + ".ogg"),
                                      lot.audio_dest(CUE_2 + "_n.ogg")})
        self.assertNotIn(first, output)
        self.assertNotIn(lot.audio_dest(CUE_1 + ".ogg"), output)
        map1_attrs = loads(output[map1]).attrs
        self.assertEqual(map1_attrs["@events"][5].attrs["@name"], STAGED_EVENT)
        self.assertEqual(map1_attrs["@bgs"].attrs["@name"], b"Rain")
        self.assertEqual(map1_attrs["@bgm"].attrs["@name"], b"BlueLab_Sinnoh_Route201")
        self.assertEqual((map1_attrs["@bgm"].attrs["@volume"], map1_attrs["@bgm"].attrs["@pitch"]), (65, 95))
        self.files.update({ROOT / rel: raw for rel, raw in output.items()})
        self.assertTrue(lot.verify_compiled(ROOT, proof))
        self.files[ROOT / lot.audio_dest(CUE_2 + "_n.ogg")] = b"bad"
        with self.assertRaisesRegex(ValueError, "compiled runtime media mismatch"):
            lot.verify_compiled(ROOT, proof)

    def test_mount_respects_pending_overlay_events(self):
        path = lot.map_path(3011)
        output, _ = lot.proposal(ROOT, ARCHIVE, overlays={path: marshal_map(event=b"Pending staged event")})
        self.assertEqual(loads(output[path]).attrs["@events"][5].attrs["@name"], b"Pending staged event")

    def test_refuse_exact_donor_data_drift(self):
        self.entries["Data/Map021.rxdata"] += b"one"
        self.reload_archive()
        with self.assertRaisesRegex(ValueError, "exact donor map bytes differ 3010"):
            lot.proposal(ROOT, ARCHIVE)

    def test_refuse_audio_media_change(self):
        self.entries["Audio/BGM/" + CUE_2 + "_n.ogg"] = MEDIA_1
        self.reload_archive()
        with self.assertRaisesRegex(ValueError, "exact Vorbis bytes differ"):
            lot.proposal(ROOT, ARCHIVE)

    def test_refuse_prefix_conflict(self):
        self.bgm_paths.append(ROOT / "Audio/BGM/BLUELAB_SINNOH2_EXAMPLE CITY.MP3")
        with self.assertRaisesRegex(ValueError, "replace/shadow runtime music"):
            lot.proposal(ROOT, ARCHIVE)

    def test_refuse_modified_first_lot(self):
        self.files[ROOT / lot.audio_dest(CUE_1 + ".ogg")] += b"changed"
        with self.assertRaisesRegex(ValueError, "first-lot media differs"):
            lot.proposal(ROOT, ARCHIVE)

    def test_refuse_current_map_audio(self):
        self.files[ROOT / lot.map_path(3010)] = marshal_map("Player Custom Track")
        with self.assertRaisesRegex(ValueError, "replace existing map music"):
            lot.proposal(ROOT, ARCHIVE)

    def test_refuse_wrong_mounted_label(self):
        index = loads(self.files[ROOT / lot.INDEX])
        index[3010].attrs["@name"] = b"Wrong Map"
        self.files[ROOT / lot.INDEX] = lot.serialize(index)
        with self.assertRaisesRegex(ValueError, "map owner/title drifted 3010"):
            lot.proposal(ROOT, ARCHIVE)

    def test_refuse_ambiguous_member(self):
        self.entries["Audio/BGM/" + CUE_2.upper() + ".OGG"] = MEDIA_2
        self.reload_archive()
        with self.assertRaisesRegex(ValueError, "missing or ambiguous"):
            lot.proposal(ROOT, ARCHIVE)


class ActualPolicy(unittest.TestCase):
    def test_real_scope_and_protected_rows(self):
        p = lot.policy()
        self.assertEqual(len(p["eligible"]), 106)
        self.assertEqual(len(p["tracks"]), 53)
        self.assertEqual(len(p["protected_or_unresolved"]), 28)
        omitted = {r["mapid"]: r["reason"] for r in p["protected_or_unresolved"]}
        self.assertEqual(omitted[3115], "blank_inherit")
        self.assertEqual(omitted[3063], "explicit_empty_autoplay")
        self.assertEqual(omitted[3091], "disabled_named")
        self.assertTrue(set(range(3000, 3010)).isdisjoint(r["mapid"] for r in p["eligible"]))


if __name__ == "__main__":
    unittest.main()
