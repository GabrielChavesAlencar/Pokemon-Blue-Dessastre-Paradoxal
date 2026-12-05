from hashlib import sha256
import unittest
from unittest.mock import patch

import paldea_a03p_first_mom_native_stage as m
import paldea_a03l_player_home_native_boot as boot


class FirstMomSource(unittest.TestCase):
    def setUp(self):
        c=m.intro.cabo
        spec=c.json_read(c.HERE/"paldea_cabo_poco_layout.json")
        raw=c.pack(spec,1,c.layout(spec))
        self.bundle={m.house.INDEX:b"sentinel-index",m.house.ROUTE:b"sentinel-route",
                     "Data/Map8000.rxdata":m.house.overlay(raw,8000),
                     m.MAP:m.house.overlay(c.pack({"width":m.house.home.W,"height":m.house.home.H},
                                                 18,m.house.home.geometry()),8027)}

    def test_no_other_event_is_staged_or_first_mom_without_asset(self):
        c=m.intro.cabo
        raw=b"synthetic readonly asset only for serializer test"
        with self.assertRaisesRegex(ValueError,"verified installed FRLG Mom placeholder"):
            m.with_mom(lambda p:raw,self.bundle)
        source_asset=lambda p:raw if p==m.MOM_GRAPHIC else self.fail("unexpected asset access")
        with patch.object(m.intro,"MOM_ART_SHA",sha256(raw).hexdigest()):
            output=m.with_mom(source_asset,self.bundle)
            with self.assertRaisesRegex(ValueError,"occupied A03l actor space"):
                m.with_mom(source_asset,output)
        changed=[k for k in self.bundle if self.bundle[k]!=output[k]]
        self.assertEqual(changed,[m.MAP])
        original,staged=[c.loads(d[m.MAP]).attrs for d in (self.bundle,output)]
        self.assertEqual({k:v for k,v in staged.items() if k!="@events"},
                         {k:v for k,v in original.items() if k!="@events"})
        self.assertEqual(set(staged["@events"]),{401,402,403,451})
        self.assertTrue(all(staged["@events"][k]==v for k,v in original["@events"].items()))
        pages=staged["@events"][451].attrs["@pages"]
        cold,hot=[page.attrs for page in pages]
        self.assertEqual(cold["@graphic"].attrs["@character_name"],b"")
        self.assertEqual(hot["@graphic"].attrs["@character_name"],b"FRLG_Pilot_NPC 28")
        self.assertEqual([x.attrs["@code"] for x in cold["@list"]],[0])
        self.assertEqual([x.attrs["@code"] for x in hot["@list"]],[355,0])

    def test_front_action_hotfix_refuses_changed_or_mixed_lines(self):
        source=b"action\nline\n"
        with patch.object(m,"FRONT_ACTION_SHA",sha256(source).hexdigest()):
            m.verify_front_hotfix(source)
            m.verify_front_hotfix(source.replace(b"\n",b"\r\n"))
            with self.assertRaisesRegex(ValueError,"unrecognized Decades Action hotfix source"):
                m.verify_front_hotfix(b"action\r\nline\n")
            with self.assertRaisesRegex(ValueError,"unrecognized Decades Action hotfix source"):
                m.verify_front_hotfix(b"other\nline\n")

    def test_no_wrapper_replacement_and_strict_native_marker(self):
        self.assertIn('load "Data/paldea_a03p_first_mom_native_boot.rb"',m.DISPATCH)
        self.assertNotIn("Battle",m.DISPATCH)
        nonce="a"*24
        ok=(f"{nonce}\n{m.MARKER}\n29\n1\n2\n1 Mom Action\n1 Use in exact message\nno save or state mutation\n"
            "[v21.1 Hotfixes] Misc bug fixes.rb:636\nSection088:641\n").encode()
        self.assertEqual(m.verify_witness(ok,nonce)["dialogs"],1)
        with self.assertRaisesRegex(ValueError,"nonce-bound"):
            m.verify_witness(ok.replace(b"1 Mom Action",b"2 Mom Action"),nonce)
        with self.assertRaisesRegex(ValueError,"nonce-bound"):
            m.verify_witness(ok,"b"*24)
        with self.assertRaisesRegex(ValueError,"nonce-bound"):
            m.verify_witness(ok.replace(b"rb:636",b"rb:267"),nonce)
        print("MAPID_PALDEA_A03P_FIRST_MOM_PARKED_STAGE_PREFLIGHT_OK")


if __name__=="__main__":
    unittest.main()
