from pathlib import Path
import json
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from qa.unified_campaign import johto_windows_mixed_trial as trial
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import RubyObject


def r(class_name, **fields):
    return RubyObject(class_name,{"@"+k:v for k,v in fields.items()})


def write(game, rel, data):
    target=game/rel
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
    return target


class MixedWindowsTests(unittest.TestCase):
    def test_only_runner_can_run_application(self):
        with patch.dict(os.environ,{"GITHUB_ACTIONS":"false"}):
            for func in (trial.this_windows_ci,
                    lambda:trial.capture_clean(Path.cwd(),Path.cwd()),
                    lambda:trial.trial(Path.cwd(),Path.cwd(),Path("bad.json"))):
                with self.assertRaisesRegex(source.SourceError,"runner Windows"):
                    func()

    def test_candidate_policy_uses_observations_as_veto_not_approval(self):
        old=range(1,78)
        expanded=trial.ephemeral_map_plan(list(old),{604,619,700,904},{622})
        targets=set(expanded.old_to_target.values())
        self.assertEqual(len(targets),77)
        self.assertTrue(targets<=trial.CANDIDATES and 622 not in targets)
        self.assertFalse(targets&trial.KANTO_OVERLAP)
        self.assertFalse(targets&trial.HOENN_PROTECTED)
        with self.assertRaisesRegex(source.SourceError,"Faltam 77"):
            trial.ephemeral_map_plan(list(old),{}, {622,623})

    def test_tiles_append_using_actual_shared_length_and_strict_source_identity(self):
        a=r("RPG::Tileset",id=1,name=b"Decades")
        b=r("RPG::Tileset",id=2,name=b"Hoenn")
        c=r("RPG::Tileset",id=2,name=b"Johto")
        donor=[None,a,c]; native=[None,a,b]
        result,mapping=trial.rebase_tiles(donor,native,2)
        self.assertEqual(result[:3],native)
        self.assertEqual(mapping,{2:3})
        self.assertEqual(result[3].attrs["@id"],3)
        self.assertEqual(c.attrs["@id"],2)
        with self.assertRaises(source.SourceError):
            trial.rebase_tiles([None,a,a],native,2)

    def test_native_pbs_prefix_crlf_bom_preserved_and_no_invalid_text(self):
        original=b"\xef\xbb\xbf# Existing\r\n700,East,0,701,West,0\r\n"
        result=trial.append_connections(original,b"622,West,0,623,East,2\n")
        self.assertTrue(result.startswith(original))
        self.assertTrue(result.endswith(b"622,West,0,623,East,2\r\n"))
        self.assertEqual(result.count(b"\xef\xbb\xbf"),1)
        with self.assertRaises(source.SourceError):
            trial.append_connections(b"abc\0 ",b"b")

    def test_census_digest_required_before_reading_claims(self):
        with TemporaryDirectory() as tmp:
            p=write(Path(tmp),"census.json",b'{"can_install":false}')
            with self.assertRaisesRegex(source.SourceError,"censo"):
                trial.read_census(p)

    def test_hoenn_ownership_is_verified_not_just_protected_range(self):
        with TemporaryDirectory() as tmp, patch.object(trial,"HOENN_COUNT",2):
            game=Path(tmp)
            maps={700:game/"Data/Map700.rxdata",701:game/"Data/Map701.rxdata"}
            hashes={i:trial.sha(str(i).encode()) for i in maps}
            proof={"schema":2,"region":"HOENN","status":"INTEGRATED_FILES_READY_FOR_NATIVE_QA",
                   "maps":{"1":700,"2":701},
                   "installed_sha256":{trial.preflight.map_path(i):d for i,d in hashes.items()}}
            write(game,trial.HOENN_PROOF,json.dumps(proof).encode())
            for marker in trial.HOENN_MARKERS:write(game,marker,b"marker")
            self.assertEqual(trial.hoenn_claims(game,maps,hashes),{700,701})
            with self.assertRaisesRegex(source.SourceError,"Hoenn tem mapa divergente"):
                trial.hoenn_claims(game,maps,hashes|{701:"bad"})
            with self.assertRaisesRegex(source.SourceError,"faixa de Hoenn"):
                trial.hoenn_claims(game,maps|{702:game/"future"},hashes)

    def test_write_application_checks_before_after_and_never_copies_saves(self):
        with TemporaryDirectory(prefix=trial.SCRATCH_PREFIX) as tmp:
            here=Path(tmp); game=here/"game"; out=here/"structural-world"
            _,_,_,_,ser,_=trial.opening.gate.tools(trial.ROOT)
            infos={604:r("RPG::MapInfo",parent_id=0,order=1),
                   700:r("RPG::MapInfo",parent_id=0,order=2)}
            merged={**infos,622:r("RPG::MapInfo",parent_id=0,order=3)}
            old_tiles=[None,r("RPG::Tileset",id=1)]
            origin={trial.INFOS:ser(infos),trial.TILES:ser(old_tiles),trial.CONNECTIONS:b"# Native\r\n",
                    trial.preflight.KANTO_RECEIPT:b"Kanto",trial.preflight.KANTO_MARKER:b"Kanto",
                    trial.HOENN_PROOF:b"Hoenn",
                    "PBS/map_metadata_hoenn_pilot.txt":b"[700]\nName = Native\n",
                    "Graphics/Tilesets/native.png":b"\x89PNG\r\n\x1a\nsample",
                    "Graphics/Autotiles/native.png":b"\x89PNG\r\n\x1a\nsample",
                    **{key:b"Hoenn" for key in trial.HOENN_MARKERS}}
            for path,raw in origin.items():write(game,path,raw)
            maps={i:ser(r("RPG::Map",events={},width=5,height=5)) for i in infos}
            p={i:write(game,trial.preflight.map_path(i),raw) for i,raw in maps.items()}
            h={i:trial.sha(raw) for i,raw in maps.items()}
            save=write(game,"Saved Games/Slot3.rxdata",b"Must be ignored")
            prove=trial.base_layers(game,trial.protected_paths(game))
            payload={trial.INFOS:ser(merged),trial.TILES:ser([*old_tiles,r("RPG::Tileset",id=2)]),
                     trial.CONNECTIONS:origin[trial.CONNECTIONS]+b"622,East,0,623,West,0\r\n",
                     trial.JOHTO_METADATA:b"[622]\nName = New Bark\n",
                     trial.preflight.map_path(622):ser(r("RPG::Map",events={},width=5,height=5))}
            with self.assertRaisesRegex(source.SourceError,"Sobreposição"):
                trial.write_tree(game,out,infos,p,h,{**payload,trial.preflight.map_path(604):b"x"},prove,{622})
            _,added=trial.write_tree(game,out,infos,p,h,payload,prove,{622})
            self.assertEqual(set(added),{622})
            self.assertFalse((out/"Saved Games").exists())
            self.assertFalse((out/"Game.exe").exists())
            self.assertFalse((out/trial.HOENN_PROOF).exists())
            self.assertEqual(save.read_bytes(),b"Must be ignored")
            self.assertEqual((out/"PBS/map_metadata_hoenn_pilot.txt").read_bytes(),
                             origin["PBS/map_metadata_hoenn_pilot.txt"])


if __name__=="__main__":
    unittest.main()
