"""Small source-only fixtures. No donor audio, user save or engine needed."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts.mapid_windows import sinnoh_opening_bgm as bgm
from server.ruby_marshal import RubyObject, loads

ROOT = Path.cwd() / "virtual-mapid-sinnoh-audio-fixture"
ARCHIVE = ROOT / "Sinnoh Maps.zip"


def fixture_zip(*, missing=False, corrupt=False, alias=False):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for i, member in enumerate(bgm.member_specs().values()):
            if i == 0 and missing:
                continue
            raw = b"OggS" + bytes([i]) * 24 + b"\x01vorbis"
            archive.writestr(member, raw if not (i == 0 and corrupt) else b"not an ogg" * 5)
            if i == 0 and alias:
                archive.writestr(member.upper(), raw)
        archive.writestr("Sinnoh Maps/Audio/BGM/not-an-allowed-song.ogg",
                         b"OggS" + bytes(40) + b"\x01vorbis")
    return stream.getvalue()


def fixture_files():
    index = {}
    paths = {}
    for mid, (label, _) in bgm.MAPS.items():
        index[mid] = RubyObject("RPG::MapInfo", {"@name": label.encode("ascii")})
        obj = RubyObject("RPG::Map", {
            "@autoplay_bgm": False,
            "@bgm": RubyObject("RPG::AudioFile", {"@name": b"", "@volume": 77, "@pitch": 88}),
            "@autoplay_bgs": True,
            "@bgs": RubyObject("RPG::AudioFile", {"@name": b"Rain", "@volume": 50, "@pitch": 100}),
            "@events": {5: RubyObject("RPG::Event", {"@name": b"Unchanged"})},
            "@width": 20,
            "@height": 30,
        })
        paths[ROOT / bgm.map_path(mid)] = bgm.serialize(obj, bgm.EVENT_CLASSES)
    paths[ROOT / bgm.INDEX] = bgm.serialize(index)
    paths[ROOT / "Data/Map3010.rxdata"] = paths[ROOT / bgm.map_path(3000)]
    paths[ARCHIVE] = fixture_zip()
    return paths


class OpeningBgm(unittest.TestCase):
    def setUp(self):
        self.files = fixture_files()
        self.listed = [ROOT / "Audio/BGM/Stock Theme.ogg"]
        patches = [
            patch.object(Path, "open", lambda p, *a, **k: BytesIO(self.files[p])),
            patch.object(Path, "is_file", lambda p: p in self.files),
            patch.object(Path, "is_dir", lambda p: p in (ROOT, ROOT / "Audio/BGM")),
            patch.object(Path, "iterdir", lambda p: iter(self.listed)),
            patch.object(bgm, "ZIP_SHA256", sha256(self.files[ARCHIVE]).hexdigest()),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def replace_archive(self, **changes):
        raw = self.files[ARCHIVE] = fixture_zip(**changes)
        cm = patch.object(bgm, "ZIP_SHA256", sha256(raw).hexdigest())
        cm.start()
        self.addCleanup(cm.stop)

    def test_exact_inventory_and_compiled_receipt(self):
        stale = dict(self.files)
        proposed, receipt = bgm.proposal(ROOT, ARCHIVE)
        self.assertEqual(stale, self.files)
        self.assertEqual((17, 10, 4, 3), (len(proposed), len(receipt["maps"]),
                                         receipt["day_tracks"], receipt["night_tracks"]))
        self.assertEqual(set(proposed), set(bgm.member_specs()) |
                         {bgm.map_path(mid) for mid in bgm.MAPS})
        self.assertFalse(receipt["native_playback_verified"])
        self.files.update({ROOT / path: raw for path, raw in proposed.items()})
        self.assertTrue(bgm.verify_compiled(ROOT, receipt))
        self.assertEqual(stale[ROOT / "Data/Map3010.rxdata"], self.files[ROOT / "Data/Map3010.rxdata"])
        self.files[ROOT / bgm.track_path("Twinleaf", "_n")] = b"changed"
        with self.assertRaisesRegex(ValueError, "compiler dropped or changed"):
            bgm.verify_compiled(ROOT, receipt)

    def test_day_music_and_events_use_effective_mount(self):
        path = bgm.map_path(3000)
        edited = loads(self.files[ROOT / path])
        edited.attrs["@events"][5].attrs["@name"] = b"Exact physical stairs overlay"
        raw = bgm.serialize(edited, bgm.EVENT_CLASSES)
        delta, _ = bgm.proposal(ROOT, ARCHIVE, overlays={path: raw})
        actual = loads(delta[path])
        self.assertTrue(actual.attrs["@autoplay_bgm"])
        self.assertEqual(b"BlueLab_Sinnoh_Twinleaf", actual.attrs["@bgm"].attrs["@name"])
        self.assertEqual(edited.attrs["@events"], actual.attrs["@events"])
        self.assertEqual(edited.attrs["@bgs"], actual.attrs["@bgs"])

    def test_reject_hash_and_wrong_members(self):
        self.files[ARCHIVE] += b"one byte more"
        with self.assertRaisesRegex(ValueError, "donor ZIP SHA-256 mismatch"):
            bgm.proposal(ROOT, ARCHIVE)
        self.replace_archive(missing=True)
        with self.assertRaisesRegex(ValueError, "missing or ambiguous"):
            bgm.proposal(ROOT, ARCHIVE)

    def test_reject_case_alias(self):
        self.replace_archive(alias=True)
        with self.assertRaisesRegex(ValueError, "missing or ambiguous"):
            bgm.proposal(ROOT, ARCHIVE)

    def test_reject_wrong_codec(self):
        self.replace_archive(corrupt=True)
        with self.assertRaisesRegex(ValueError, "expected Vorbis"):
            bgm.proposal(ROOT, ARCHIVE)

    def test_refuse_owned_audio_namespace_collision(self):
        self.listed.append(ROOT / "Audio/BGM/BLUELAB_SINNOH_TWINLEAF.MP3")
        with self.assertRaisesRegex(ValueError, "overwrite or shadow"):
            bgm.proposal(ROOT, ARCHIVE)

    def test_wrong_map_label_fails_without_donor_read(self):
        path = ROOT / bgm.INDEX
        index = loads(self.files[path])
        index[3000].attrs["@name"] = b"Another region"
        self.files[path] = bgm.serialize(index)
        with patch.object(bgm, "official_audio") as audio:
            with self.assertRaisesRegex(ValueError, "expected map label 3000"):
                bgm.proposal(ROOT, ARCHIVE)
            audio.assert_not_called()

    def test_existing_map_bgm_not_replaced(self):
        path = ROOT / bgm.map_path(3000)
        world = loads(self.files[path])
        world.attrs["@bgm"].attrs["@name"] = b"Stock BGM"
        self.files[path] = bgm.serialize(world, bgm.EVENT_CLASSES)
        with self.assertRaisesRegex(ValueError, "refusing to replace map music"):
            bgm.proposal(ROOT, ARCHIVE)


if __name__ == "__main__":
    unittest.main()
