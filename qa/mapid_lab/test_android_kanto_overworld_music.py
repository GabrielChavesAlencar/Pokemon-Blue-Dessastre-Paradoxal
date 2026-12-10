"""Synthetic tests only; never consume or distribute a donor audio file."""
from hashlib import sha1, sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from qa.mapid_lab.android_integrated_workshop import stage_kanto_audio_scope
from qa.mapid_lab.android_kanto_overworld_music import (
    K06_NO_RULE, MANIFEST, PROBES, active_relative_paths, verify_existing_tracks,
)


class AndroidKantoOverworldMusicTest(unittest.TestCase):
    def fixture(self):
        ids = sorted(dict.fromkeys(
            [*PROBES, *K06_NO_RULE, *(str(i) for i in range(129, 299))]
        ), key=int)
        self.assertEqual(len(ids), 182)
        mounted = {sid: mid for mid, sid in enumerate(ids, 276)}
        score = ["BLUE_KANTO_MUSIC_V1\tKANTO\t" + "f" * 64]
        for sid, mid in mounted.items():
            if sid not in K06_NO_RULE:
                score.append("SCOPE\t%d\t%s\t0" % (mid, PROBES.get(sid, ("OTHER_" + sid,))[0]))
        for sid, (_, filename) in PROBES.items():
            score.append("MAP\t%d\tKanto/%s\t80\t100" % (mounted[sid], filename))
        return mounted, ("\n".join(score) + "\n").encode()

    def test_exact_remapped_maps_select_existing_audio_paths(self):
        mounted, raw = self.fixture()
        self.assertEqual(active_relative_paths(raw, mounted),
                         {"Audio/BGM/Kanto/" + name for _, name in PROBES.values()})

    def test_original_id_and_preview_id_cannot_enter(self):
        mounted, raw = self.fixture()
        first_mid = mounted["5"]
        with self.assertRaisesRegex(ValueError, "foreign"):
            active_relative_paths(raw.replace(f"SCOPE\t{first_mid}\t".encode(), b"SCOPE\t5\t"), mounted)
        with self.assertRaisesRegex(ValueError, "preview"):
            active_relative_paths(raw.replace(b"PALLET_TOWN\t0", b"PALLET_TOWN\t1"), mounted)

    def test_addition_uses_no_unreviewed_celadon_or_other_region_cue(self):
        mounted, raw = self.fixture()
        for mid in (mounted["125"], 9001):
            append = f"MAP\t{mid}\tKanto/synthetic.mp3\t80\t100\n".encode()
            with self.assertRaisesRegex(ValueError, "invalid map cue|preview terrain"):
                active_relative_paths(raw + append, mounted)

    def test_cue_case_occupancy_and_binding_are_exact(self):
        mounted, raw = self.fixture()
        for damaged, reason in (
            (raw.replace(b"1-06. Pallet Town.mp3", b"1-06. pallet town.mp3"), "named cue"),
            (raw.replace(b"Kanto/1-06.", b"Kanto/../1-06."), "invalid map cue"),
            (raw.replace(b"Pallet Town.mp3\t80\t100", b"Pallet Town.mp3\t0\t100"), "invalid map cue"),
            (raw.rsplit(b"\n", 2)[0] + b"\n", "named cue"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                active_relative_paths(damaged, mounted)

    def test_exact_existing_audio_is_read_but_not_copied(self):
        path, raw, catalog = self.blob()
        witness = []
        def read(rel, *, exact_size):
            witness.append((rel, exact_size))
            return raw
        self.assertEqual(verify_existing_tracks({path}, catalog, read),
                         {path: {"size": len(raw), "sha256": sha256(raw).hexdigest()}})
        self.assertEqual(witness, [(path, len(raw))])

    def test_catalog_integrity_case_and_missing_bytes_fail_closed(self):
        path, raw, catalog = self.blob()
        for requested, changed, reason in (
            ({path + "x"}, raw, "outside"),
            ({path}, b"x" * len(raw), "incorrect"),
            ({path}, b"", "wrong-size"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                verify_existing_tracks(requested, catalog, lambda *_args, **_kw: changed)
        def missing(rel, *, exact_size):
            raise FileNotFoundError(rel)
        with self.assertRaises(FileNotFoundError):
            verify_existing_tracks({path}, catalog, missing)

    def test_workshop_attests_music_into_frozen_scope_before_regional_scope_union(self):
        mounted, raw = self.fixture()
        tracks = {}
        rows = []
        for _, filename in PROBES.values():
            rel = "Audio/BGM/Kanto/" + filename
            if rel in tracks:
                continue
            data = ("synthetic:" + filename).encode()
            tracks[rel] = data
            blob = sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()
            rows.append({"filename": filename, "game_path": rel, "kind": "BGM",
                         "bytes": len(data), "git_blob_sha": blob})
        install = json.dumps({"maps": mounted}).encode()
        reads = {"Data/blue-kanto-install.json": install, MANIFEST: raw, **tracks}
        def checked_read(rel, *, exact_size=None):
            data = reads[rel]
            if exact_size is not None:
                self.assertEqual(len(data), exact_size)
            return data

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            game = root / "game"
            (root / "data").mkdir()
            (root / "data/kanto-music.json").write_text(
                json.dumps({"schema": 1, "region": "KANTO", "license": "fixture", "files": rows}),
                encoding="utf-8")
            base = {"Data/Map276.rxdata", "mkxp.json"}
            expected_music = {rel: {"size": len(data), "sha256": sha256(data).hexdigest()}
                              for rel, data in tracks.items()}
            for shape in (frozenset, set):
                with self.subTest(scope=shape), patch(
                        "scripts.music.compile_kanto_music.compile_bytes",
                        return_value=(raw, {"missing_audio": []})) as compile_music:
                    original = shape(base)
                    extended, music = stage_kanto_audio_scope(root, game, original, checked_read)
                    self.assertIs(type(extended), shape)
                    self.assertEqual(original, base)
                    self.assertEqual(extended, base | {MANIFEST})
                    self.assertEqual(music, expected_music)
                    compile_music.assert_called_once_with(
                        root, game, {sid: mid for sid, mid in mounted.items() if sid not in K06_NO_RULE})
                    extended |= frozenset({"PBS/pokemon.txt"})
                    self.assertEqual(extended, base | {MANIFEST, "PBS/pokemon.txt"})

            original = frozenset(base)
            reads[MANIFEST] = b"X" + raw[1:]
            with patch("scripts.music.compile_kanto_music.compile_bytes",
                       return_value=(raw, {"missing_audio": []})), self.assertRaisesRegex(
                           ValueError, "generated Kanto music differs"):
                stage_kanto_audio_scope(root, game, original, checked_read)
            self.assertEqual(original, base)

    @staticmethod
    def blob():
        path = "Audio/BGM/Kanto/synthetic.mp3"
        raw = b"fake audio bytes; test identity only"
        hashed = sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
        return path, raw, {"schema": 1, "region": "KANTO",
                           "license": "fixture only; no external permissions",
                           "files": [{"filename": "synthetic.mp3", "game_path": path,
                                      "kind": "BGM", "bytes": len(raw), "git_blob_sha": hashed}]}


if __name__ == "__main__":
    unittest.main()
