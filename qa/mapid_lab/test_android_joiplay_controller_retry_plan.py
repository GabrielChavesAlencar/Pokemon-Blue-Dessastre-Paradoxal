"""Do not treat arbitrary last errors or old Set Controls logs as retriable."""
from unittest import TestCase
from qa.mapid_lab.android_joiplay_controller_retry_plan import exact_axes_failure


AXES=b"""=================
[2026-12-07 19:57:38 -0300]
[Pokemon Essentials version 21.1]

Exception: NoMethodError
Message: undefined method `axes_left' for Input::Controller:Module

Backtrace:
[Set Controls] Script.rb:312:in `axis_state'
[Set Controls] Script.rb:297:in `block in refresh_axis_array'
[Delta Speed Up] _Main_Script.rb:33:in `update'
Compiler:1080:in `main'
"""


class RetrySignature(TestCase):
    def test_matches_hand_copied_diagnostic_with_crlf(self):
        exact_axes_failure(AXES.replace(b"\n",b"\r\r\n"))

    def test_does_not_adopt_new_unrelated_failure(self):
        for raw in (b"", AXES.replace(b"axes_left",b"axes_right"),
                    AXES.replace(b"Compiler:1080",b"Title:1080"),
                    AXES+b"\n[2026-12-07 20:00:00 -0300]\nException: RuntimeError\n",
                    b"A"*128_001):
            with self.assertRaises(ValueError):
                exact_axes_failure(raw)

    def test_exact_failed_cache_is_retired_and_launch_interlocked(self):
        from qa.mapid_lab import android_integrated_compile_receipt as cr
        from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF, order
        from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD_PATH, PRELOAD
        from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement, UpgradePlan, handoff
        from qa.mapid_lab.android_joiplay_anchored_session import anchored_plan
        from qa.mapid_lab.android_joiplay_controller_retry_plan import LOG, plan
        from qa.mapid_lab.test_android_integrated_postcompile_v2 import OwnedCompilerV2
        owned=OwnedCompilerV2()
        self.addCleanup(owned.doCleanups)
        owned.setUp()
        b=owned.f.base
        i=owned.f.transport
        pre=(b.root/cr.ARCHIVE).read_bytes()
        base=UpgradePlan(b.owner,i,cr.record(cr.canonical_json(i))["sha256"],(
            Replacement(cr.ARCHIVE,None,pre),
        ))
        anchored=anchored_plan(b.source,base)
        journal=dict(inventory=anchored.inventory_sha256,next=len(order(i)),current=None)
        request=(b.owner["nonce"]+","+b.owner["scope_digest"]).encode("ascii")
        current={cr.CACHE:b.artifacts[cr.CACHE],cr.ENGINE_REQUEST:None,cr.ERROR:None,LOG:AXES,
                 cr.OUTPUT:None,cr.RECEIPT:None,cr.REQUEST:request,cr.STAGE:b"compiler"}
        bindings={k:(b.root/v["source"]).read_bytes() for k,v in b.source["plugin_bindings"].items()}
        new,steps=plan(b.source,anchored,journal,None,b"compile",current,bindings)
        self.assertEqual(steps[0],("public",Replacement(cr.REQUEST,request,None)))
        self.assertEqual(steps[-1],("public",Replacement(cr.REQUEST,None,request)))
        self.assertIn(("public",Replacement(cr.CACHE,current[cr.CACHE],None)),steps)
        self.assertIn(("public",Replacement(HANDOFF,handoff(anchored.owner,anchored.files),handoff(new.owner,new.files))),steps)
        changed={key for key in new.files if new.files[key]!=anchored.files.get(key)}
        self.assertEqual(changed,{PRELOAD_PATH})
        self.assertEqual(new.files.keys()-anchored.files.keys(),{PRELOAD_PATH})
        self.assertIn(("public",Replacement(PRELOAD_PATH,None,PRELOAD)),steps)
        self.assertEqual(new.owner,anchored.owner)
        existing,steps2=plan(b.source,anchored,journal,None,b"compile",current,bindings,has_private_preload=True)
        self.assertEqual(existing,new)
        self.assertNotIn(("private",Replacement(PRELOAD_PATH,None,PRELOAD)),steps2)
        for path,value in ((cr.RECEIPT,b"existing receipt"),(cr.STAGE,b"geography"),
                           (cr.REQUEST,b"foreign"),(cr.CACHE,b"unvalidated cache")):
            with self.assertRaises(ValueError):
                plan(b.source,anchored,journal,None,b"compile",dict(current,**{path:value}),bindings)
