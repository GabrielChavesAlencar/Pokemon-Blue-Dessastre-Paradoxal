"""Synthetic joined-index fixtures; deliberately not an actual Windows witness."""
from copy import deepcopy
import json
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

from qa.mapid_lab import kalos_r16_ib02_readonly_attestation as a


def obj(kind, **kw):
    return a.RubyObject(kind, {"@"+k:v for k,v in kw.items()})


class ReadOnlyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(prefix="test-ib02-")
        self.addCleanup(self.tmp.cleanup)
        self.parent=Path(self.tmp.name).resolve()
        self.stage=self.parent/a.STAGE
        self.stage.mkdir()
        self.serialize=a.canonical_serializer()
        self.receipt={
            "marker":a.MARKER,"maps_indexed":990,"stock_unchanged":207,"kalos":165,
            "kalos_terrain_only":True,"inter_region_travel_enabled":False,
            "native_terrain_loads":0,"new_transfers":0,
            "kalos_palette_slots":{"28":95,"29":96,"30":97},
            "staged_sha256":{f"Data/Map{i}.rxdata":"0"*64 for i in range(5000,5165)},
        }
        self.reference={"measurements":{"maps":{}}}
        index={i:obj("RPG::MapInfo",name=b"other",order=i,parent_id=0)
               for i in [*range(1,826),*range(5000,5165)]}
        palettes=[None]*98
        artwork={}
        self.maps={}
        for j,(role,name) in enumerate(a.ART.items()):
            i=95+j
            native=obj("RPG::Tileset",id=i,tileset_name=name.encode(),
                       passages=a.RubyData("Table",bytes([j])),terrain_tags=a.RubyData("Table",bytes([j+1])))
            palettes[i]=native
            img=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"+struct.pack(">II",256,64)+bytes([j])
            self.put("Graphics/Tilesets/"+name+".png",img)
            artwork[role]=(i,native,img)
        for key,(symbol,role) in a.MAPS.items():
            mid=int(key)
            i,native,img=artwork[role]
            row=obj("RPG::MapInfo",name=symbol.encode(),order=mid+100,parent_id=0,
                    expanded=False,scroll_x=0,scroll_y=0)
            index[mid]=row
            m=obj("RPG::Map",width=2,height=2,tileset_id=i,events={},encounter_list=[],
                  data=a.RubyData("Table",struct.pack("<I",mid)))
            self.maps[key]=m
            self.put(f"Data/Map{key}.rxdata",self.serialize(m))
            distinct=deepcopy(m)
            distinct.attrs["@tileset_id"]=int(role)
            normalized=self.serialize(distinct)
            same_index=deepcopy(row)
            same_index.attrs["@order"]=mid
            p=deepcopy(native)
            p.attrs["@id"]=int(role)
            self.reference["measurements"]["maps"][key]={
                "symbol":symbol,"role":role,"map_normalized_role_size":len(normalized),
                "map_normalized_role_sha256":a.digest(normalized),
                "mapinfo_normalized_order_sha256":a.digest(self.serialize(same_index)),
                "palette_normalized_role_sha256":a.digest(self.serialize(p)),
                "collision_sha256":a.digest(p.attrs["@passages"].data),
                "terrain_tags_sha256":a.digest(p.attrs["@terrain_tags"].data),
                "art_sha256":a.digest(img),
            }
        self.put("Data/MapInfos.rxdata",self.serialize(index))
        self.put("Data/Tilesets.rxdata",self.serialize(palettes))
        self.seal()

    def put(self, rel, data):
        path=self.stage/rel
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(data)
        self.receipt["staged_sha256"][rel]=a.digest(data)

    def seal(self):
        raw=json.dumps(self.receipt).encode()
        (self.parent/a.RECEIPT).write_bytes(raw)
        self.sha=a.digest(raw)

    def run_check(self):
        return a.inspect(self.parent,self.sha,self.reference,self.serialize)

    def snapshot(self):
        return {p.relative_to(self.parent):p.read_bytes() for p in self.parent.rglob("*") if p.is_file()}

    def test_exact_seed_preserves_every_fixture_byte(self):
        before=self.snapshot()
        report=self.run_check()
        self.assertEqual(before,self.snapshot())
        self.assertEqual(report["protected_boundaries"],[5094,5124])
        self.assertEqual([report["maps"][k]["joined_palette_slot"] for k in a.MAPS],[96,96,95,95])
        self.assertTrue(report["maps"]["5124"]["protected_boundary"])
        self.assertFalse(report["admitted_for_replacement"])
        self.assertEqual(report["files_written"],0)

    def test_wrong_sha_fails_before_receipt_is_accepted(self):
        self.sha="0"*64
        with self.assertRaisesRegex(ValueError,"trusted SHA-256"):
            self.run_check()

    def test_validly_rehashed_receipt_with_duplicate_member_fails(self):
        f=self.parent/a.RECEIPT
        raw=f.read_bytes()[:-1]+b', "maps_indexed":990}'
        f.write_bytes(raw)
        self.sha=a.digest(raw)
        with self.assertRaisesRegex(ValueError,"duplicate JSON field"):
            self.run_check()

    def test_raw_but_unsealed_map_change_fails(self):
        f=self.stage/"Data/Map5125.rxdata"
        f.write_bytes(f.read_bytes()+b"x")
        with self.assertRaisesRegex(ValueError,"raw joined file SHA"):
            self.run_check()

    def test_resealed_r15_and_north_must_still_match_source(self):
        for key in ("5124","5094"):
            with self.subTest(key=key):
                m=deepcopy(self.maps[key])
                m.attrs["@data"]=a.RubyData("Table",b"other")
                rel=f"Data/Map{key}.rxdata"
                self.put(rel,self.serialize(m))
                self.seal()
                with self.assertRaisesRegex(ValueError,"role-normalized preimage"):
                    self.run_check()
                self.put(rel,self.serialize(self.maps[key]))
                self.seal()

    def test_resealed_foreign_index_owner_refuses(self):
        rel="Data/MapInfos.rxdata"
        idx=a.loads((self.stage/rel).read_bytes())
        idx[5095].attrs["@name"]=b"other"
        self.put(rel,self.serialize(idx))
        self.seal()
        with self.assertRaisesRegex(ValueError,"index owner"):
            self.run_check()

    def test_resealed_foreign_palette_collision_refuses(self):
        rel="Data/Tilesets.rxdata"
        p=a.loads((self.stage/rel).read_bytes())
        p[96].attrs["@passages"]=a.RubyData("Table",b"different")
        self.put(rel,self.serialize(p))
        self.seal()
        with self.assertRaisesRegex(ValueError,"palette, collision"):
            self.run_check()

    def test_retains_wrong_palette_bind_rejection_with_resealed_map(self):
        obj=deepcopy(self.maps["5095"])
        obj.attrs["@tileset_id"]=95
        self.put("Data/Map5095.rxdata",self.serialize(obj))
        self.seal()
        with self.assertRaisesRegex(ValueError,"palette, collision"):
            self.run_check()

    def test_resealed_shape_refuses_readiness_and_events(self):
        marker=self.stage/a.READY
        marker.write_text("ready",encoding="ascii")
        with self.assertRaisesRegex(ValueError,"readiness marker"):
            self.run_check()
        marker.unlink()
        m=deepcopy(self.maps["5125"])
        m.attrs["@events"]={1:b"inert test mutation"}
        self.put("Data/Map5125.rxdata",self.serialize(m))
        self.seal()
        with self.assertRaisesRegex(ValueError,"terrain-only"):
            self.run_check()

    def test_input_links_are_not_followed(self):
        path=self.stage/"Data/Map5095.rxdata"
        safe=self.parent/"link-target"
        path.rename(safe)
        os.link(safe,path)
        with self.assertRaisesRegex(ValueError,"linked file"):
            self.run_check()
        path.unlink()
        path.symlink_to(safe)
        with self.assertRaises(OSError):
            self.run_check()

    def test_owned_art_alias_hash_and_reference_are_enforced(self):
        rel="Graphics/Tilesets/"+a.ART["7"]+".png"
        path=self.stage/rel
        self.put(rel,path.read_bytes()+b"other payload")
        self.seal()
        with self.assertRaisesRegex(ValueError,"palette, collision"):
            self.run_check()

    def test_production_reference_is_separate_from_fixture(self):
        real=a.load_reference()
        self.assertFalse(real["decision"]["admit_now"])
        self.assertNotEqual(real["measurements"]["maps"]["5095"]["map_normalized_role_sha256"],
                            self.reference["measurements"]["maps"]["5095"]["map_normalized_role_sha256"])


if __name__=="__main__":
    unittest.main()
