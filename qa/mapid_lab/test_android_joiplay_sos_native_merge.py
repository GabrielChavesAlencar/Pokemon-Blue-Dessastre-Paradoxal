from unittest import TestCase
from qa.mapid_lab.android_joiplay_sos_native_merge import OBSERVED,plan_merged,repair_fields
from qa.mapid_lab.android_integrated_compile_receipt import record


class NativeMerge(TestCase):
    def test_added_conditional_uses_reference_not_the_old_base(self):
        good=b"[SLOWPOKE]\nConditionalSOS = SHELLDER,Water,,SLOWBRO,Land,,SLOWKING,Land,\n"
        merged=b"[SLOWPOKE]\r\nCallRateSOS = 9\r\nConditionalSOS = SHELLDER,Water,SLOWBRO,Land,SLOWKING,Land\r\n"
        fixed,n=repair_fields(merged,good)
        self.assertEqual(n,1)
        self.assertIn(b"CallRateSOS = 9\r\n",fixed)
        self.assertIn(b"SHELLDER,Water,,SLOWBRO,Land,,SLOWKING,Land,\r\n",fixed)
        with self.assertRaises(ValueError):
            repair_fields(merged.replace(b"SLOWBRO",b"EEVEE"),good)

    def test_exact_native_pairs_keep_gen9_and_z_power_data(self):
        assets={}
        transport={}
        pairs={}
        for p in OBSERVED:
            original=b"[SLOWPOKE]\nName = Slowpoke\n"
            ref=b"[SLOWPOKE]\nConditionalSOS = SHELLDER,Water,,SLOWBRO,Land,,SLOWKING,Land,\n"
            if p.startswith("PBS/pokemon"):
                merged=original+b"CallRateSOS = 6\n"+ref.splitlines(keepends=True)[1].replace(b",,",b",").replace(b",\n",b"\n")
                transport["PBS/Plugins/[DBK] SOS Battles/"+p.rsplit("/",1)[1]]=record(ref)
            else:
                merged=original+b"Flags = ZPower_CriticalHit\n"
                ref=None
            transport[p]=record(original)
            assets[p]=(original,merged,ref)
            pairs[p]=(record(original)["sha256"],record(merged)["sha256"])
        fixed,n=plan_merged({"files":{}},transport,assets,pairs=pairs)
        self.assertEqual(n,4)
        self.assertIn(b"ZPower_CriticalHit",fixed["PBS/moves.txt"])
        self.assertIn(b"CallRateSOS = 6",fixed["PBS/pokemon_forms.txt"])
        with self.assertRaises(ValueError):
            plan_merged({"files":{"PBS/pokemon.txt":{}}},transport,assets,pairs=pairs)
