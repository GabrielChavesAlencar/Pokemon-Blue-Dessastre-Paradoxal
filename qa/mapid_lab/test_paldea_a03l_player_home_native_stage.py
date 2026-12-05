from copy import deepcopy
import unittest

import paldea_a03l_player_home_native_stage as qa


class HomeNativeDraft(unittest.TestCase):
    def test_overlay_pins_empty_pages_and_never_edits_collision_table(self):
        c=qa.cabo
        doc=c.json_read(c.HERE/"paldea_cabo_poco_layout.json")
        maps=[(8000,doc,1,c.layout(doc),{404}),
              (8027,{"width":qa.home.W,"height":qa.home.H},18,qa.home.geometry(),{401,402,403})]
        for mid,spec,slot,planes,eids in maps:
            with self.subTest(mid=mid):
                orig=c.pack(spec,slot,planes)
                old=c.loads(orig).attrs
                out=qa.overlay(orig,mid)
                after=c.loads(out).attrs
                self.assertEqual(set(after["@events"]),eids)
                clear=deepcopy(after)
                clear["@events"]={}
                self.assertEqual(clear,old)
                for eid,e in after["@events"].items():
                    row=qa.channels()[eid]
                    self.assertEqual((e.attrs["@x"],e.attrs["@y"]),tuple(row[4:6]))
                    p0,p1=(p.attrs for p in e.attrs["@pages"])
                    self.assertEqual(p0["@trigger"],0)
                    self.assertEqual([cmd.attrs["@code"] for cmd in p0["@list"]],[0])
                    self.assertFalse(p0["@condition"].attrs["@self_switch_valid"])
                    self.assertEqual(p1["@trigger"],1)
                    self.assertTrue(p1["@condition"].attrs["@self_switch_valid"])
                    self.assertEqual(p1["@condition"].attrs["@self_switch_ch"],b"D")
                    self.assertEqual(p1["@list"][1].attrs["@parameters"],[0,*row[6:10],0])
                with self.assertRaisesRegex(ValueError,"not the original empty"):
                    qa.overlay(out,mid)

    def test_exact_directions_and_length(self):
        rows=qa.walking_sequences()
        self.assertEqual({k:(len(v[1]),len(v[2])) for k,v in rows.items()},
                         {b"up":(20,20),b"down":(28,28),b"porch":(5,5)})
        for mid,x,y,d,cx,cy,to,tx,ty,face,block,upper in qa.channels().values():
            self.assertNotEqual((mid,cx,cy),(to,tx,ty))
        print("MAPID_PALDEA_A03L_NATIVE_DRAFT_GUARDS_LINUX_ONLY_OK")


if __name__=="__main__":
    unittest.main()
