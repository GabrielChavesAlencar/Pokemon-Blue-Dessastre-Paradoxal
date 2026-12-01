from __future__ import annotations

import unittest

from qa.unified_campaign.johto_mapping import RemapBlocked, RemapPlan
from qa.unified_campaign.johto_pbs_mapping import rewrite_encounters, rewrite_metadata


class JohtoPBSMappingTests(unittest.TestCase):
    def setUp(self):
        self.plan = RemapPlan([(604, 74), (609, 654)], allowed_external=[7])

    def blocked(self, reason, function, *args, **kwargs):
        with self.assertRaises(RemapBlocked) as caught:
            function(*args, **kwargs)
        self.assertEqual(caught.exception.reason, reason)
        self.assertTrue(caught.exception.where.startswith("PBS"))

    def test_metadata_map_ids_only_preserve_languages_bom_and_layout(self):
        source = ("﻿# comentário tem 604 e 609\r\n"
                  "[ 604 ] # Goldenrod\r\n"
                  '  Name = "Centro Pokémon 604 # bairro"\r\n'
                  "  HealingSpot =  609 , 604 , 0007  # só o primeiro número muda\r\n"
                  "DiveMap = 007 # externo explícito\r\n"
                  "MapPosition = 0,604,609\r\nMapSize = 2,609\r\nFlags = Label604\r\n"
                  "[609]\nName = Torre 609\nDiveMap = 604").encode("utf-8")
        expected = (source.replace(b"[ 604 ]", b"[ 074 ]").replace(b"[609]", b"[654]")
                    .replace(b"HealingSpot =  609", b"HealingSpot =  654")
                    .replace(b"DiveMap = 604", b"DiveMap = 74"))
        out = rewrite_metadata(source, self.plan, expected_ids=[604, 609])
        self.assertEqual(out, expected)

    def test_metadata_rejects_unknown_fields_and_duplicates(self):
        self.blocked("unknown_metadata_property", rewrite_metadata, b"[604]\nCustomWarp = 604,1,2",
                     self.plan, expected_ids=[604])
        self.blocked("unknown_metadata_property", rewrite_metadata, b"[604]\ndivemap = 604",
                     self.plan, expected_ids=[604])
        self.blocked("duplicate_metadata_property", rewrite_metadata, b"[604]\nDiveMap=609\nDiveMap=7",
                     self.plan, expected_ids=[604])
        self.blocked("duplicate_pbs_section", rewrite_metadata, b"[604]\nName=One\n[604]\nName=Two",
                     self.plan, expected_ids=[604])

    def test_metadata_rejects_bad_values_or_unresolved_refs(self):
        for field, reason in [
            (b"HealingSpot = 604,,-1", "malformed_metadata_map_reference"),
            (b"HealingSpot = 604,2147483648,3", "malformed_metadata_map_reference"),
            (b"HealingSpot = 604,3,4,5", "malformed_metadata_map_reference"),
            (b"HealingSpot = 605,3,4", "unknown_map_id"),
            (b"DiveMap = 605", "unknown_map_id"),
            (b"DiveMap = 0", "invalid_map_id"),
            (b"DiveMap = 1000", "malformed_metadata_map_reference"),
            (b"DiveMap = ", "malformed_metadata_map_reference"),
            (b"DiveMap = 604,7", "malformed_metadata_map_reference"),
        ]:
            with self.subTest(field=field):
                self.blocked(reason, rewrite_metadata, b"[604]\n" + field, self.plan, expected_ids=[604])

    def test_metadata_scopes_only_accept_explicit_donor_headers_and_no_mixed_input(self):
        for scope in ([7], [605], [604, 604], [True], [None], {"604": 74}, "604", None):
            self.blocked("invalid_pbs_scope", rewrite_metadata, b"[604]", self.plan, expected_ids=scope)
        self.blocked("empty_pbs_scope", rewrite_metadata, b"[604]", self.plan, expected_ids=[])
        self.blocked("section_outside_donor_scope", rewrite_metadata, b"[604]\nName=One\n[007]\nName=Base",
                     self.plan, expected_ids=[604])
        self.blocked("missing_expected_sections", rewrite_metadata, b"[604]\nName=One",
                     self.plan, expected_ids=[604, 609])
        self.blocked("invalid_metadata_section", rewrite_metadata, b"[604,1]\nName=One",
                     self.plan, expected_ids=[604])
        self.blocked("property_before_section", rewrite_metadata, b"Name=One\n[604]",
                     self.plan, expected_ids=[604])
        self.blocked("invalid_remap_plan", rewrite_metadata, b"[604]", {}, expected_ids=[604])

    def test_encounter_versions_chance_species_levels_and_line_endings_byte_exact(self):
        source = ("﻿# Os pesos e níveis não mudam.\r\n"
                  "[604] # Map 604, versão 0\r\nLand,021\r\n"
                  "    060,RATTATA,004,007  # 604 fica no comentário\r\n"
                  "[604 , 004] # versão com zeros\nWater,2\n"
                  "    100,MAGIKARP,15\n[609,0]\nLandNight\n    100,HOOTHOOT,5").encode("utf8")
        expected = source.replace(b"[604]", b"[074]").replace(b"[604 , 004]", b"[074 , 004]").replace(b"[609,0]", b"[654,0]")
        out = rewrite_encounters(source, self.plan, expected_sections=[(604, 0), (604, 4), (609, 0)])
        self.assertEqual(out, expected)

    def test_encounters_zero_and_implicit_version_collide_and_methods_cannot_repeat(self):
        base = b"[604]\nLand\n1,RATTATA,5\n"
        self.blocked("duplicate_pbs_section", rewrite_encounters, base + b"[604,00]\nLand",
                     self.plan, expected_sections=[(604, 0)])
        self.blocked("duplicate_encounter_method", rewrite_encounters, base + b"Land,21",
                     self.plan, expected_sections=[(604, 0)])
        self.blocked("invalid_pbs_scope", rewrite_encounters, base, self.plan, expected_sections=[(604, 0), (604, 0)])
        self.blocked("section_outside_donor_scope", rewrite_encounters, b"[604,002]\nLand",
                     self.plan, expected_sections=[(604, 0)])
        self.blocked("missing_expected_sections", rewrite_encounters, base, self.plan,
                     expected_sections=[(604, 0), (604, 2)])

    def test_encounters_fail_closed_on_unfamiliar_or_invalid_rows(self):
        for blob, reason in [
            (b"Land\n[604]", "encounter_before_section"),
            (b"[604]\n1,RATTATA,5", "malformed_encounter_slot"),
            (b"[604]\nUnknownMethod,604", "unknown_encounter_method"),
            (b"[604]\nLand,2147483648", "invalid_encounter_step_chance"),
            (b"[604]\nLand\n0,RATTATA,5", "invalid_encounter_slot_numbers"),
            (b"[604]\nLand\n1,RATTATA,0", "invalid_encounter_slot_numbers"),
            (b"[604]\nLand\n1,RATTATA,7,5", "invalid_encounter_slot_numbers"),
            (b"[604]\nLand\n1,RATTATA,7,2147483648", "invalid_encounter_slot_numbers"),
            (b"[604]\nLand\n1,RATTATA,7,8,9", "malformed_encounter_slot"),
            (b"[604,2147483648]\nLand", "invalid_encounter_version"),
            (b"[604,1,7]\nLand", "invalid_encounter_section"),
            (b"[604,]\nLand", "invalid_encounter_section"),
        ]:
            with self.subTest(blob=blob):
                self.blocked(reason, rewrite_encounters, blob, self.plan, expected_sections=[(604, 0)])

    def test_bad_input_is_never_rewritten_and_external_sections_never_allowed(self):
        for blob, reason in [(b"\x00", "invalid_pbs_bytes"), (b"\x80", "invalid_pbs_encoding"),
                             (b"[604]\rLand", "invalid_pbs_newline"), ("[604]", "invalid_pbs_bytes")]:
            self.blocked(reason, rewrite_encounters, blob, self.plan, expected_sections=[(604, 0)])
        self.blocked("section_outside_donor_scope", rewrite_encounters, b"[007]\nLand", self.plan,
                     expected_sections=[(604, 0)])

    def test_metadata_and_encounter_inverse_roundtrip(self):
        inverse = RemapPlan([(74, 604), (654, 609)], allowed_external=[7])
        metadata = b"[604]\nName = The 604 gate\nHealingSpot=609,4,3\n[609]\nDiveMap=604"
        encounters = b"[604,6]\nLand,22\n    100,HOPPIP,7\n[609]\nRockSmash\n100,GEODUDE,5"
        a = rewrite_metadata(metadata, self.plan, expected_ids=[604, 609])
        b = rewrite_encounters(encounters, self.plan, expected_sections=[(604, 6), (609, 0)])
        self.assertEqual(rewrite_metadata(a, inverse, expected_ids=[74, 654]), metadata)
        self.assertEqual(rewrite_encounters(b, inverse, expected_sections=[(74, 6), (654, 0)]), encounters)


if __name__ == "__main__":
    unittest.main()
