"""No user data, native game, or save decoding: exact synthetic model only."""
from copy import deepcopy
from pathlib import Path
import struct
import unittest
import zlib

from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject, loads
from qa.mapid_lab import android_v2_route9_migration_plan_qa as m

ROOT = Path(__file__).resolve().parents[2]
REMAP = ROOT / "qa/mapid_lab/kanto_remap_candidate.json"
SIG = b"\x89PNG\r\n\x1a\n"
WATER = "Graphics/Autotiles/Route 9 water QA.png"
ROUTE_ART = "Graphics/Tilesets/Route 9 forest QA.png"
HEAL_ART = "Graphics/Tilesets/Rock Tunnel Center QA.png"


def png(pixel):
    def pack(name, payload):
        return struct.pack(">I", len(payload)) + name + payload + struct.pack(">I", zlib.crc32(name + payload))
    return (SIG + pack(b"IHDR", struct.pack(">IIBBBBB",1,1,8,2,0,0,0)) +
            pack(b"IDAT", zlib.compress(b"\x00"+pixel)) + pack(b"IEND", b""))


def index(ids, route, center):
    rows = {i: RubyObject("RPG::MapInfo", {"@name":b"synthetic map"}) for i in sorted(ids)}
    rows[route].attrs["@name"]=b"Route 9"
    rows[center].attrs["@name"]=b"Rock Tunnel Pokemon Center"
    return serialize(rows)


def raw_route(tileset=2049, event=(20,23)):
    ruby_event = RubyObject("RPG::Event", {"@id":2, "@x":event[0], "@y":event[1]})
    return serialize(RubyObject("RPG::Map", {"@width":72, "@height":75,
                         "@tileset_id":tileset, "@events":{2:ruby_event}}), {"RPG::Event"})


def raw_center(tileset=2050, width=18):
    return serialize(RubyObject("RPG::Map", {"@width":width, "@height":16,
                         "@tileset_id":tileset, "@events":{}}))


def fixture():
    catalog = {str(i+1000):i for i in range(1,164)}
    catalog.update({"86":604,"88":606})
    legacy = {
        m.LEGACY_CATALOG: m.canonical_json({"maps":catalog}),
        m.INDEX: index(set(range(1,371))|{604,606},604,606),
        m.LEGACY_ROUTE: raw_route(34308), m.LEGACY_CENTER: raw_center(601),
    }
    kanto=set(range(1,180))|{309,347,349}
    ids = kanto | set(range(1000,1074)) | {1074} | set(range(2000,2211)) | set(range(3000,3144)) | \
          set(range(4000,4007)) | set(range(5000,5165)) | set(range(9001,9208))
    candidate_owners = {str(i+1000):mid for i,mid in enumerate(sorted(kanto-{309,347,349}))}
    candidate_owners.update({"39":309,"86":347,"88":349})
    nonce, scope, output = "1"*32, "2"*64, "3"*64
    palette = {i: RubyObject("RPG::Tileset", {"@id":i, "@tileset_name":name,
                   "@autotile_names":[water,b"",b"",b"",b"",b"",b""]})
               for i,name,water in ((2049,b"Route 9 forest QA",b"Route 9 water QA"),
                                    (2050,b"Rock Tunnel Center QA",b""))}
    target = {
        m.INDEX: index(ids,347,349),
        m.TARGET_CATALOG: m.canonical_json(dict(maps=candidate_owners,lab_only=True,source="Essentials FRLG 21.1",
                mapid_runtime="BlueMapIDLabWindows-v1",content_stage="K06_CELADON_SERVICES_CI")),
        m.TARGET_ROUTE: raw_route(),m.TARGET_CENTER: raw_center(),m.TILESETS: serialize(palette),
        m.CONNECTIONS: serialize([[9001+i,b"E",0,9002+i,b"W",0] for i in range(110)]),
        m.CFG: m.canonical_json({"dataPathOrg":"Blue MapID","dataPathApp":"Android Verificacao "+nonce}),
        m.h.READY: m.canonical_json({"schema":1,"nonce":nonce,"scope_digest":scope}),
        ROUTE_ART: png(b"\xff\x00\x00"), HEAL_ART:png(b"\x00\xff\x00"), WATER:png(b"\x00\x00\xff"),
    }
    target[m.h.STAMP]=m.h.trusted_stamp(nonce,scope,output,{
        rel: m.sha(target[rel]) if rel in target else m.sha(("synthetic independent gate:"+rel).encode())
        for rel in m.h.FIXED})
    trust = {"legacy":dict(kind=m.PROFILE,revision=m.LEGACY_REV,
                            files={k:m.record(v) for k,v in legacy.items()}),
              "target":dict(kind="android-v2-disposable-verify",core=m.CORE,nonce=nonce,
                            scope_digest=scope,output_digest=output,
                            files={k:m.record(v) for k,v in target.items()}),
              "model_sha256":m.sha(m.canonical_json(m.generated_model()))}
    return trust,legacy,target


class Route9Plan(unittest.TestCase):
    def setUp(self):
        self.trust,self.legacy,self.target=fixture()
        self.model=m.generated_model()
        self.authored=REMAP.read_bytes()

    def run_plan(self, *, opaque=m.PAYLOAD):
        return m.migration_plan(self.model,opaque,self.trust,self.authored,self.legacy,self.target)

    def repin(self, kind, path, payload):
        getattr(self,kind)[path]=payload
        self.trust[kind]["files"][path]=m.record(payload)

    def reseal_target(self):
        stamp=m.parse_json(self.target[m.h.STAMP])
        for path in (m.INDEX,m.CFG,m.CONNECTIONS):
            stamp["files"][path]=m.sha(self.target[path])
        self.repin("target",m.h.STAMP,m.h.trusted_stamp(
            stamp["nonce"],stamp["scope_digest"],stamp["output_digest"],stamp["files"]))

    def test_exact_model_translates_typed_refs_preserves_state_and_proposes_rebuild(self):
        original=deepcopy((self.model,self.legacy,self.target,self.trust))
        plan=self.run_plan()
        self.assertEqual(plan["coordinates"],{"current":[347,12,20,2],"healing":[349,7,8,2],"escape":[347,12,20,2]})
        self.assertEqual((plan["trail"],plan["visited"],plan["self_switches"]),
                         ([347,349],[347,349],[[347,2,"A",True]]))
        self.assertEqual(plan["factory"]["current_map"],347)
        self.assertTrue(plan["factory"]["discard_all_serialized_maps"])
        self.assertTrue(plan["factory"]["native_factory_must_be_verified"])
        self.assertEqual(plan["factory"]["assets"][347]["atlas"],ROUTE_ART)
        self.assertEqual(plan["factory"]["assets"][349]["atlas"],HEAL_ART)
        self.assertEqual(plan["protected_payload"],m.PAYLOAD)
        self.assertEqual(m.parse_json(plan["protected_payload"])["bag"]["BLUE_KANTO_HM_FLASH"],1)
        self.assertEqual(plan["protected_payload_sha256"],m.sha(m.PAYLOAD))
        self.assertFalse(any(plan[k] for k in ("native_gameplay_verified","native_passability_verified",
                                               "pixels_verified","write_input","save_exported")))
        self.assertEqual((self.model,self.legacy,self.target,self.trust),original)
        self.assertEqual(self.run_plan(),plan)

    def test_same_map_at_another_coordinate_and_fragile_bool_are_never_guessed(self):
        for point in ([604,12,21,2],[604,12,20,4],[604,True,20,2],[276,12,20,2]):
            self.model["current"]=point
            self.trust["model_sha256"]=m.sha(m.canonical_json(self.model))
            with self.subTest(point=point), self.assertRaisesRegex(ValueError,"unreviewed fixture"):
                self.run_plan()

    def test_unknown_map_event_and_interpreter_state_refused(self):
        for key,value in {"self_switches":[[604,17,"A",True]], "serialized_cache_ids":[604,321],
                          "trail":[604,88],"visited":[604,606,88],"moved_events":[[604,2]],
                          "erased_events":[[604,2]],"active_interpreter":True,
                          "nonempty_eventvars":True,"healing_spot_override":True,
                          "profile":"legacy-user","revision":m.CORE}.items():
            self.model=m.generated_model()
            self.model[key]=value
            with self.subTest(field=key), self.assertRaisesRegex(ValueError,"unreviewed fixture"):
                self.run_plan()

    def test_protected_opaque_payload_cannot_be_replaced_even_with_new_model_digest(self):
        replaced=m.PAYLOAD.replace(b"BULBASAUR",b"CHARMANDER")
        self.model["private_object_state_sha256"]=m.sha(replaced)
        self.trust["model_sha256"]=m.sha(m.canonical_json(self.model))
        with self.assertRaisesRegex(ValueError,"unreviewed fixture"):
            self.run_plan(opaque=replaced)

    def test_drifted_remap_refused_even_if_parseable(self):
        self.authored=self.authored.replace(b'"candidate_id": 347', b'"candidate_id": 348', 1)
        with self.assertRaisesRegex(ValueError,"unrecognized authored remap"):
            self.run_plan()

    def test_independent_legacy_binding_and_registry_refuse_relabel(self):
        modified=m.parse_json(self.legacy[m.LEGACY_CATALOG])
        modified["maps"]["86"],modified["maps"]["88"]=606,604
        self.repin("legacy",m.LEGACY_CATALOG,m.canonical_json(modified))
        with self.assertRaisesRegex(ValueError,"legacy fixture ownership"):
            self.run_plan()

    def test_stale_ready_even_if_re_pinned(self):
        ready=m.parse_json(self.target[m.h.READY])
        ready["nonce"]="f"*32
        self.repin("target",m.h.READY,m.canonical_json(ready))
        with self.assertRaisesRegex(ValueError,"cross-nonce Verify READY"):
            self.run_plan()

    def test_known_files_but_wrong_output_seal_does_not_authorize(self):
        self.trust["target"]["output_digest"]="f"*64
        with self.assertRaisesRegex(ValueError,"wrong V2 candidate scope"):
            self.run_plan()

    def test_mkxp_profile_cannot_point_to_stable_even_with_new_seal(self):
        cfg=m.parse_json(self.target[m.CFG]); cfg["dataPathApp"]="Android Integrado"
        self.repin("target",m.CFG,m.canonical_json(cfg)); self.reseal_target()
        with self.assertRaisesRegex(ValueError,"not the separate profile"):
            self.run_plan()

    def test_compiler_files_never_accepted_as_verify(self):
        self.repin("target",m.ENGINE_REQUEST,b"compile")
        with self.assertRaisesRegex(ValueError,"old compiler/map files"):
            self.run_plan()

    def test_legacy_map_cannot_exist_in_target_index_even_if_re_pinned(self):
        ids=set(loads(self.target[m.INDEX]))
        ids.remove(10); ids.add(604)
        self.repin("target",m.INDEX,index(ids,347,349)); self.reseal_target()
        with self.assertRaisesRegex(ValueError,"legacy IDs still present"):
            self.run_plan()

    def test_wrong_route_and_center_ownership_in_target_ledger_refused(self):
        modified=m.parse_json(self.target[m.TARGET_CATALOG])
        modified["maps"]["86"],modified["maps"]["88"]=349,347
        self.repin("target",m.TARGET_CATALOG,m.canonical_json(modified))
        with self.assertRaisesRegex(ValueError,"wrong authored integrated Kanto ledger"):
            self.run_plan()

    def test_same_sized_atlas_bytes_rejected(self):
        before=self.target[ROUTE_ART]
        changed=png(b"\x00\x00\xff")
        self.assertEqual(before[:33],changed[:33])
        self.assertEqual(len(before),len(changed))
        self.target[ROUTE_ART]=changed
        with self.assertRaisesRegex(ValueError,"independently pinned asset"):
            self.run_plan()

    def test_center_assets_also_independently_pinned(self):
        self.trust["target"]["files"].pop(HEAL_ART)
        with self.assertRaisesRegex(ValueError,"independently pinned asset"):
            self.run_plan()

    def test_different_event_positions_rejected_even_if_asset_matches_pin(self):
        self.repin("target",m.TARGET_ROUTE,raw_route(event=(21,23)))
        with self.assertRaisesRegex(ValueError,"event position differ"):
            self.run_plan()

    def test_relocation_outside_bound_center_refused_even_with_new_pin(self):
        self.repin("target",m.TARGET_CENTER,raw_center(width=7))
        with self.assertRaisesRegex(ValueError,"outside bound map"):
            self.run_plan()
