"""Read existing source reception contracts without new names or rooms."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/regions"))
from johto_bug_contest_reception import build, reception_command

class JohtoContestSourceTests(unittest.TestCase):
    def test_preserves_exact_inert_authorized_name_in_ascii_callback(self):
        name = 'Recepção "Nº 01" #{x}'
        result = reception_command(990,8,name,(5,8),(5,9))
        self.assertEqual(result, f'BlueJohtoBugContestReception.ask(990,8,5,8,5,9,"{name.encode().hex()}")')
        self.assertTrue(result.isascii())

    def test_missing_native_review_does_not_create_a_room_or_release(self):
        result = build(stage_rows=[],reviewed_native_roles={},route35=None,gatehouse=None,
                       native_tilesets=[],approved_actor_sprites=frozenset(),review=None)
        self.assertEqual(result["status"],"SEALED_PENDING_CONTEST_RECEPTION_PROOF")
        self.assertFalse(result["ready"])
        self.assertEqual(result["maps"],{})
