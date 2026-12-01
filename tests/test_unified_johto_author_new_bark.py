from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_source as source


class AuthorOpeningTests(unittest.TestCase):
    def test_disposable_slots_are_disjoint_and_no_production_range(self):
        self.assertEqual(opening.room_slots({999,997,609},3),[998,996,995])
        with self.assertRaises(source.SourceError):
            opening.room_slots(set(range(900,1000)),3)

    def test_missing_assets_are_concrete_and_no_game_mutation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(opening.preview,"ensure_base"):
            game = Path(tmp)
            with self.assertRaisesRegex(source.SourceError,r"Graphics/Tilesets/Inside\.png"):
                opening.check_base(game)
            self.assertEqual(list(game.iterdir()),[])

    def test_does_not_overwrite_an_existing_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.joinpath("game").mkdir()
            work = root/".blue-work"
            (work/opening.preview.PREVIEW).mkdir(parents=True)
            out = work/opening.OUTPUT
            out.mkdir()
            marker = out/"proof"
            marker.write_bytes(b"existing build")
            with patch.object(opening,"check_base") as check:
                with self.assertRaises(source.SourceError):
                    opening.prepare(root)
                check.assert_not_called()
            self.assertEqual(marker.read_bytes(), b"existing build")

    def test_transfer_audit_refuses_missing_or_duplicate_planned_slots(self):
        rows = [{"source":"A","x":1,"y":2,"target":"B","arrival_x":3,"arrival_y":4}]*8
        with self.assertRaisesRegex(source.SourceError,"Inventário"):
            opening.audit_all_transfers(Path(), {"A":901,"B":902}, rows)
        with self.assertRaisesRegex(source.SourceError,"Inventário"):
            opening.audit_all_transfers(Path(), {"A":901,"B":901}, [])


if __name__ == "__main__":
    unittest.main()
