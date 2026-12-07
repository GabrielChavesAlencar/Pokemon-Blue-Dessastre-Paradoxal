"""Retained source -> interrupted repair -> v2 candidate plan, all disposable."""
import json
from pathlib import Path
import tempfile
from unittest import TestCase,mock
import zlib

from qa.mapid_lab import android_integrated_compile_handoff as h
from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import android_integrated_no_json_session as recovery
from qa.mapid_lab import android_integrated_postcompile_plan as pp
from qa.mapid_lab import test_android_compiler_output_receipt as typed
from qa.mapid_lab import test_android_integrated_postcompile_v2 as fixture
from scripts.regions.stage import serialize
from qa.mapid_lab.android_integrated_script_bridge import entries


def put(root, rel, data):
    path=root/rel
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)


class EndToEnd(TestCase):
    def test_native_retry_rehydrates_missing_compiler_only_output(self):
        self._round(anchored=True,controller=True,native_merge=True,rehydrate=True)

    def test_native_dbk_merge_retry_preserves_other_properties_in_candidate(self):
        self._round(anchored=True,controller=True,native_merge=True)

    def test_sos_retry_after_real_shape_of_rewritten_pbs(self):
        self._round(anchored=True,controller=True,sos=True)

    def test_controller_retry_after_guarded_compiler_exit(self):
        self._round(anchored=True,controller=True)

    def test_anchored_review_after_consumed_native_trigger(self):
        self._round(anchored=True)

    def test_retained_workshop_and_native_free_candidate_plan(self):
        self._round(anchored=False)

    def _round(self, anchored, controller=False, sos=False, native_merge=False, rehydrate=False):
        native_free=fixture.OwnedCompilerV2()
        self.addCleanup(native_free.doCleanups)
        native_free.setUp()
        before=native_free.f
        b=before.base
        if sos:
            from qa.mapid_lab.android_integrated_compile_boundary import render
            from qa.mapid_lab.android_integrated_compile_receipt import validate_source
            from qa.mapid_lab.android_joiplay_sos_retry_plan import PARENT
            field=b"SHELLDER,Water,,SLOWBRO,Land,,SLOWKING,Land,"
            flat=b"SHELLDER,Water,SLOWBRO,Land,SLOWKING,Land"
            species_path="PBS/pokemon.txt"
            original_pbs=b"[SLOWPOKE]\r\nConditionalSOS = "+field+b"\r\nName = Slowpoke\r\n"
            corrupted_pbs=original_pbs.replace(field,flat)
            for rel in (species_path,PARENT+"pokemon.txt"):
                put(b.root,rel,original_pbs)
                before.transport[rel]=cr.record(original_pbs)
                b.source["files"][rel]=cr.record(original_pbs)
            source_bytes=cr.canonical_json(b.source)
            scope=cr.record(source_bytes)["sha256"]
            compiler,request,folder=render(before.ordinary,sorted(validate_source(b.source)),scope,b.owner["nonce"],
                                           before_outputs=b.owner["before_outputs"])
            self.assertEqual(folder,b.root.name)
            b.owner.update(compiler=cr.record(compiler),scope_digest=scope)
            b.output["scope_digest"]=scope
            for rel,raw in ((cr.SOURCE,source_bytes),(cr.OWNER,cr.canonical_json(b.owner)),
                            (cr.ARCHIVE,compiler),(cr.REQUEST,request)):
                put(b.root,rel,raw)
                before.transport[rel]=cr.record(raw)
            put(b.root,cr.OUTPUT,cr.canonical_json(b.output))
            put(b.root,cr.RECEIPT,request+b",42,2,2,1,20")
        if native_merge:
            from qa.mapid_lab.android_joiplay_sos_native_merge import OBSERVED
            from qa.mapid_lab.android_joiplay_sos_retry_plan import PARENT
            exact=b"[SLOWPOKE]\nConditionalSOS = SHELLDER,Water,,SLOWBRO,Land,,SLOWKING,Land,\n"
            flat=exact.splitlines()[1].replace(b",,",b",").rstrip(b",")+b"\n"
            source_pbs=b"[SLOWPOKE]\nName = Slowpoke\n"
            examples={}
            pairs={}
            for rel in sorted(OBSERVED):
                if rel.startswith("PBS/pokemon"):
                    merged=source_pbs+b"CallRateSOS = 9\n"+flat
                    reference=PARENT+rel.rsplit("/",1)[1]
                    put(b.root,reference,exact)
                    before.transport[reference]=cr.record(exact)
                else:
                    merged=source_pbs+b"Flags = ZPower_CriticalHit\n"
                put(b.root,rel,source_pbs)
                before.transport[rel]=cr.record(source_pbs)
                examples[rel]=merged
                pairs[rel]=(cr.record(source_pbs)["sha256"],cr.record(merged)["sha256"])
        with tempfile.TemporaryDirectory() as tmp:
            scope=Path(tmp).resolve()
            public=scope/"Download"
            public.mkdir()
            transfer=scope/"handoff-private"
            transfer.mkdir(mode=0o700)
            src=scope/"private"/b.root.name
            current=(b.root/cr.ARCHIVE).read_bytes()
            # Model the displaced dependency while retaining the real owner, v2
            # marker and guarded archive shape. No synthetic receipts are passed
            # to the user, and none of these assets is from an installed game.
            rows=[[identifier,title,zlib.compress(text+(b"\n# JSON.parse(raw) JSON.generate(receipt\n" if title==b"Main" else b""))]
                  for identifier,title,text in entries(current)]
            archived=serialize(rows)
            owner=dict(b.owner,compiler=cr.record(archived))
            for rel,rec in before.transport.items():
                if rel==cr.ARCHIVE:
                    raw=archived
                elif rel==cr.OWNER:
                    raw=cr.canonical_json(owner)
                elif rel in b.files and cr.record(b.files[rel])==rec:
                    raw=b.files[rel]
                elif rel==cr.ENGINE_REQUEST:
                    raw=b"compile"
                elif rel in owner["before_outputs"]:
                    raw=typed.sample(rel)
                else:
                    raw=(b.root/rel).read_bytes()
                if rel not in (cr.ARCHIVE,cr.OWNER):
                    self.assertEqual(cr.record(raw),rec,rel)
                put(src,rel,raw)
            inventory=h.build_transport_inventory(src,b.source,owner)
            h.publish_compiler_workshop(src,public,transfer,expected_source=b.source,
                                         expected_owner=owner,expected_transport=inventory)
            target=public/src.name
            (target/cr.ENGINE_REQUEST).unlink()  # JoiPlay consumed the stock trigger before its error.
            stable=public/pp.STABLE
            stable.mkdir()
            save=stable/"Game.rxdata"
            save.write_bytes(b"outside disposable save")
            map_path=target/"Data/Map1074.rxdata"
            inode=map_path.stat().st_ino
            def stop(location,path):
                if location=="public" and path==cr.ARCHIVE:
                    raise InterruptedError("simulated interruption before handoff")
            args=dict(source=b.source,owner=owner,original=before.original,ordinary=before.ordinary)
            pb=target/"PBS/trainers.txt"
            intact=pb.read_bytes()
            pb.write_bytes(b"unrelated changed source")
            with self.assertRaises(ValueError):
                recovery.migrate(src,public,transfer,**args)
            self.assertFalse((target/cr.ENGINE_REQUEST).exists())
            pb.write_bytes(intact)
            with self.assertRaises(InterruptedError):
                recovery.migrate(src,public,transfer,checkpoint=stop,**args)
            self.assertFalse((target/cr.REQUEST).exists())
            self.assertEqual((target/cr.ENGINE_REQUEST).read_bytes(),b"compile")
            args["owner"]=b.owner
            self.assertTrue(recovery.migrate(src,public,transfer,**args))
            self.assertTrue((target/cr.REQUEST).exists())
            self.assertEqual(map_path.stat().st_ino,inode)
            self.assertEqual(save.read_bytes(),b"outside disposable save")
            from qa.mapid_lab.android_joiplay_entry_probe import probe_payload
            payload=probe_payload(src,public,transfer,**args)
            self.assertEqual(set(payload),{"Game.exe","Game.ini",cr.ARCHIVE,cr.REQUEST,h.HANDOFF})
            self.assertEqual(payload["Game.exe"],(src/"Game.exe").read_bytes())
            self.assertEqual(payload[cr.REQUEST],(target/cr.REQUEST).read_bytes())
            self.assertEqual(payload[h.HANDOFF],(target/h.HANDOFF).read_bytes())
            self.assertIn(b"MapID diagnostico",entries(payload[cr.ARCHIVE])[-1][2])
            archive=target/cr.ARCHIVE
            intact=archive.read_bytes()
            archive.write_bytes(archived)
            with self.assertRaises(ValueError):
                probe_payload(src,public,transfer,**args)
            archive.write_bytes(intact)
            self.assertEqual(save.read_bytes(),b"outside disposable save")
            if anchored:
                from qa.mapid_lab import android_joiplay_anchored_session as second
                (target/cr.ENGINE_REQUEST).unlink()
                with self.assertRaises(InterruptedError):
                    second.migrate(src,public,transfer,checkpoint=stop,**args)
                self.assertFalse((target/cr.REQUEST).exists())
                self.assertFalse((target/cr.ENGINE_REQUEST).exists())
                args["owner"]=json.loads((src/cr.OWNER).read_bytes())
                self.assertTrue(second.migrate(src,public,transfer,**args))
                args["owner"]=json.loads((src/cr.OWNER).read_bytes())
                self.assertFalse(second.migrate(src,public,transfer,**args))
                self.assertEqual((target/cr.ENGINE_REQUEST).read_bytes(),b"compile")
                self.assertEqual(map_path.stat().st_ino,inode)
                self.assertEqual(save.read_bytes(),b"outside disposable save")
            runner=second if anchored else recovery
            candidate_ordinary=before.ordinary
            if controller:
                from qa.mapid_lab import android_joiplay_controller_retry_session as third
                from qa.mapid_lab.android_joiplay_controller_retry_plan import LOG
                from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD_PATH, PRELOAD
                from qa.mapid_lab.test_android_joiplay_controller_retry_plan import AXES
                (target/cr.ENGINE_REQUEST).unlink()
                put(target,cr.CACHE,b.artifacts[cr.CACHE])
                put(target,cr.STAGE,b"compiler")
                put(target,LOG,AXES)
                def stop_third(location,path):
                    if location=="public" and path==LOG:
                        raise InterruptedError("interrupted after retiring diagnostic")
                with self.assertRaises(InterruptedError):
                    third.migrate(src,public,transfer,checkpoint=stop_third,**args)
                self.assertFalse((target/cr.REQUEST).exists())
                self.assertFalse((target/cr.CACHE).exists())
                self.assertFalse((target/LOG).exists())
                args["owner"]=json.loads((src/cr.OWNER).read_bytes())
                self.assertTrue(third.migrate(src,public,transfer,**args))
                self.assertFalse(third.migrate(src,public,transfer,**args))
                self.assertEqual((target/cr.ENGINE_REQUEST).read_bytes(),b"compile")
                self.assertEqual(map_path.stat().st_ino,inode)
                self.assertEqual(save.read_bytes(),b"outside disposable save")
                self.assertEqual((target/PRELOAD_PATH).read_bytes(),PRELOAD)
                self.assertEqual((src/PRELOAD_PATH).read_bytes(),PRELOAD)
                runner=third
            if sos:
                from qa.mapid_lab import android_joiplay_sos_retry_session as fourth
                from qa.mapid_lab.test_android_joiplay_sos_retry_plan import LOG as SOS_LOG
                (target/cr.ENGINE_REQUEST).unlink()
                put(target,cr.CACHE,b.artifacts[cr.CACHE])
                put(target,cr.STAGE,b"compiler")
                put(target,LOG,SOS_LOG)
                put(target,species_path,corrupted_pbs)
                def stop_fourth(location,path):
                    if location=="public" and path==species_path:
                        raise InterruptedError("interrupted after restoring original PBS")
                with self.assertRaises(InterruptedError):
                    fourth.migrate(src,public,transfer,checkpoint=stop_fourth,**args)
                self.assertFalse((target/cr.REQUEST).exists())
                self.assertEqual((target/species_path).read_bytes(),original_pbs)
                args["owner"]=json.loads((src/cr.OWNER).read_bytes())
                self.assertTrue(fourth.migrate(src,public,transfer,**args))
                self.assertFalse(fourth.migrate(src,public,transfer,**args))
                self.assertEqual((target/cr.ENGINE_REQUEST).read_bytes(),b"compile")
                self.assertEqual((target/PRELOAD_PATH).read_bytes(),PRELOAD)
                self.assertEqual(map_path.stat().st_ino,inode)
                self.assertEqual(save.read_bytes(),b"outside disposable save")
                runner=fourth
            if native_merge:
                if rehydrate:
                    from qa.mapid_lab import android_joiplay_sos_rehydrate_session as merged_session
                    deleted="Data/types.dat"
                    expected={(deleted):cr.record((src/deleted).read_bytes())}
                    (target/deleted).unlink()
                else:
                    from qa.mapid_lab import android_joiplay_sos_native_merge_session as merged_session
                    expected={}
                from qa.mapid_lab.test_android_joiplay_sos_retry_plan import LOG as SOS_LOG
                from qa.mapid_lab.android_joiplay_sos_native_merge_plan import plan as real_plan
                (target/cr.ENGINE_REQUEST).unlink()
                put(target,cr.CACHE,b.artifacts[cr.CACHE])
                put(target,cr.STAGE,b"compiler")
                put(target,LOG,SOS_LOG)
                for path,raw in examples.items():
                    put(target,path,raw)
                def restart(*args,**kwargs):
                    with mock.patch.object(merged_session,"plan",lambda *v: real_plan(*v,pairs=pairs)):
                        return merged_session.migrate(*args,**kwargs,**({'expected_dats':expected} if rehydrate else {}))
                def stop_merge(location,path):
                    if (rehydrate and location=="public" and path==deleted) or \
                       (not rehydrate and location=="private" and path=="PBS/pokemon.txt"):
                        raise InterruptedError("interrupt after first private PBS")
                with self.assertRaises(InterruptedError):
                    restart(src,public,transfer,checkpoint=stop_merge,**args)
                self.assertFalse((target/cr.REQUEST).exists())
                args["owner"]=json.loads((src/cr.OWNER).read_bytes())
                self.assertTrue(restart(src,public,transfer,**args))
                self.assertFalse(restart(src,public,transfer,**args))
                self.assertIn(b"SHELLDER,Water,,SLOWBRO,Land,,SLOWKING,Land,", (target/"PBS/pokemon.txt").read_bytes())
                self.assertIn(b"CallRateSOS = 9", (target/"PBS/pokemon.txt").read_bytes())
                self.assertEqual((target/"PBS/moves.txt").read_bytes(),examples["PBS/moves.txt"])
                if rehydrate:
                    self.assertEqual(cr.record((target/deleted).read_bytes()),expected[deleted])
                self.assertEqual(map_path.stat().st_ino,inode)
                self.assertEqual(save.read_bytes(),b"outside disposable save")
            upgraded=h.build_transport_inventory(src,b.source,args["owner"])
            expected_changes={cr.ARCHIVE,cr.OWNER}|({PRELOAD_PATH} if controller else set())
            if native_merge:
                expected_changes|=set(examples)
            self.assertEqual({p for p in upgraded if upgraded[p]!=inventory.get(p)},expected_changes)
            for rel in (*b.artifacts,cr.STAGE,cr.OUTPUT,cr.RECEIPT):
                put(target,rel,(b.root/rel).read_bytes())
            for mid in cr.KALOS_OPENING:
                rel="Data/"+cr.map_file(mid)
                put(target,rel,(b.root/rel).read_bytes())
            (target/cr.ENGINE_REQUEST).unlink()
            self.assertFalse(restart(src,public,transfer,**args) if native_merge else runner.migrate(src,public,transfer,**args))
            plan=pp.plan_postcompile(target,stable,expected_source=b.source,
                  expected_owner=args["owner"],expected_transport=upgraded,expected_output=b.output,
                  hoenn_preimages={},original_archive=before.original,ordinary_archive=candidate_ordinary)
            self.assertEqual(plan["maps_indexed"],991)
            if controller:
                self.assertEqual(plan["files"][PRELOAD_PATH]["sha256"],cr.record(PRELOAD)["sha256"])
            if native_merge:
                self.assertEqual(plan["files"]["PBS/moves.txt"]["sha256"],cr.record(examples["PBS/moves.txt"])["sha256"])
            self.assertFalse(plan["native_gameplay_verified"] or plan["publishable"])
