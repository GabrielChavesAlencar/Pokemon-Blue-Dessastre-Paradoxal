"""Exercise v2 through the shared Android owner, transport and plan, not the engine."""
import unittest

from qa.mapid_lab.android_integrated_compile_boundary import render
from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import android_compiler_output_receipt as v2
from qa.mapid_lab import android_integrated_compile_handoff as handoff
from qa.mapid_lab import android_integrated_postcompile_plan as pp
from qa.mapid_lab import test_android_compiler_output_receipt as typed
from qa.mapid_lab import test_android_integrated_postcompile_plan as old


class OwnedCompilerV2(unittest.TestCase):
    def setUp(self):
        self.f=old.PostcompilePlan()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        b=self.f.base
        previous={rel:None for rel in sorted(v2.STATIC_AUDITED)}
        for rel in sorted(v2.PAIR) + ["Data/types.dat"]:
            raw=typed.sample(rel)
            previous[rel]=cr.record(raw)
            self.f.transport[rel]=previous[rel]
            b.put(rel,raw)
        compiler,req,dirname=render(self.f.ordinary,old.fixture.ALL_IDS,b.owner["scope_digest"],
                                    b.owner["nonce"],before_outputs=previous)
        self.assertEqual(dirname,b.root.name)
        b.owner.update(schema=2,compiler=cr.record(compiler),before_outputs=previous)
        for rel,raw in ((cr.OWNER,cr.canonical_json(b.owner)), (cr.ARCHIVE,compiler), (cr.REQUEST,req)):
            self.f.transport[rel]=cr.record(raw)
            b.put(rel,raw)
        for rel in sorted(v2.MANDATORY):
            if rel not in b.artifacts:
                b.artifacts[rel]=typed.sample(rel,2)
            b.put(rel,b.artifacts[rel])
        b.output.update(schema=2,before_outputs_sha256=v2.validate_before(previous),
                        files={rel:cr.record(b.artifacts[rel]) for rel in v2.MANDATORY})
        b.put(cr.OUTPUT,cr.canonical_json(b.output))
        b.put(pp.HANDOFF,cr.canonical_json(dict(schema=1,scope_digest=b.owner["scope_digest"],
                     nonce=b.owner["nonce"],file_count=len(self.f.transport),
                     transport_sha256=cr.record(cr.canonical_json(self.f.transport))["sha256"])))
        for rel in cr.COMPILED_OUTPUTS:
            self.f.transport.pop(rel,None)
        # V2 owner models all former absent files as absent in the handoff.
        b.put(pp.HANDOFF,cr.canonical_json(dict(schema=1,scope_digest=b.owner["scope_digest"],
                     nonce=b.owner["nonce"],file_count=len(self.f.transport),
                     transport_sha256=cr.record(cr.canonical_json(self.f.transport))["sha256"])))

    def test_main_and_whole_file_plan_accept_v2_exact_contract(self):
        b=self.f.base
        self.assertEqual(cr.output_paths(b.owner),v2.STATIC_AUDITED)
        cr.validate_compiler_archive((b.root/cr.ARCHIVE).read_bytes(),b.owner)
        handoff.verify_inventory(b.source,b.owner,self.f.transport)
        result=self.f.plan()
        self.assertIn("Data/encounters.dat",result["files"])
        self.assertIn("Data/PkmnAnimations.rxdata",result["files"])
        self.assertFalse(result["native_gameplay_verified"] or result["publishable"])

    def test_same_digest_must_not_hide_compiler_protocol_downgrade(self):
        b=self.f.base
        legacy,_,_=render(self.f.ordinary,old.fixture.ALL_IDS,b.owner["scope_digest"],b.owner["nonce"])
        with self.assertRaisesRegex(ValueError,"exact owned v2 inventory"):
            cr.validate_compiler_archive(legacy,b.owner)
