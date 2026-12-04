from pathlib import Path
import tempfile
import unittest

import sinnoh_prepare_payload as qa


class Handoff(unittest.TestCase):
    def test_durable_metadata(self):
        doc=qa.checked_scene_receipt()
        self.assertEqual(doc["maps_touched"],[3000,3001,3002,3003,3005,3009])
        self.assertEqual(doc["start_candidate"],[3000,9,8,2])
        self.assertIs(doc["install_approval"],False)
        self.assertEqual(doc["client_files_written"],0)
        self.assertEqual(qa.hash_(qa.canonical(doc)),qa.SCENE_RECEIPT_SHA256)

    def test_forged_optional_archive_refused(self):
        with tempfile.TemporaryDirectory() as scratch:
            path=Path(scratch)/"fake.zip"
            path.write_bytes(b"not the source artifact")
            with self.assertRaisesRegex(ValueError,"artifact failed provenance"):
                qa.checked_scene_receipt(path)

    def test_reads_refuse_pointer(self):
        with tempfile.TemporaryDirectory() as scratch:
            root=Path(scratch)
            data=root/"valid.json"
            data.write_bytes(b"{}")
            link=root/"redirect.json"
            link.symlink_to(data)
            with self.assertRaises(ValueError):
                qa.read(link)

    def test_wrong_workspace_refused_before_looking_at_data(self):
        with tempfile.TemporaryDirectory() as f:
            root=Path(f)
            game=root/"game"
            game.mkdir()
            stage=root/"mapid-sinnoh-sr02/terrain"
            stage.mkdir(parents=True)
            with self.assertRaises(ValueError):
                qa.prepare_sinnoh_payload(game,game,root)

    def test_owned_input_structure_has_no_write_fallback(self):
        with tempfile.TemporaryDirectory() as f:
            root=Path(f)
            game=root/"game"
            game.mkdir()
            stage=root/"mapid-sinnoh-sr02/terrain"
            stage.mkdir(parents=True)
            paths=set(root.rglob("*"))
            with self.assertRaises(FileNotFoundError):
                qa.prepare_sinnoh_payload(game,stage,root)
            self.assertEqual(set(root.rglob("*")),paths)


if __name__=="__main__":
    unittest.main(verbosity=2)
