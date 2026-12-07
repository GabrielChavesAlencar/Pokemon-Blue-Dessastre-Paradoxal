"""Synthetic owned-workshop upgrade planning; never a native Android run."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from qa.mapid_lab import android_integrated_no_json_upgrade as up


class Plan(TestCase):
    def setUp(self):
        self.ordinary = b"approved normal"
        self.old = b"old compiler"
        self.new = b"new compiler"
        self.owner = dict(schema=2, nonce="a"*32, scope_digest="b"*64,
                          before_outputs={}, compiler=up.record(self.old))
        self.files = {up.ARCHIVE: self.owner["compiler"], up.OWNER: up.record(up.canonical_json(self.owner)),
                      up.REQUEST: up.record(b"bound request"), "Game.exe":up.record(b"unchanged"),
                      "Data/Map1074.rxdata":up.record(b"untouched")}
        self.mark = up.handoff(self.owner,self.files)
        self.journal = dict(schema=1, inventory=up.record(up.canonical_json(self.files))["sha256"],
                            download=[1,1], source=[1,2], workshop=[1,3],
                            next=len(up.order(self.files)), current=None)
        simulated = {
            "validate_source": lambda source: {1074},
            "validate_owner": lambda source, owner: None,
            "verify_inventory": lambda source, owner, files: None,
            "validate_compiler_archive": lambda archive, owner: None,
            "approved_normal": lambda original, ordinary: up.record(ordinary),
            "entries": self.rows,
            "render": lambda *a,**kw: (self.new,b"bound request",up.PREFIX+self.owner["nonce"]),
        }
        self.input_source = {}
        for key, value in simulated.items():
            ctx = patch.object(up,key,side_effect=value)
            ctx.start()
            self.addCleanup(ctx.stop)

    def rows(self, blob):
        if blob == self.old:
            return [(1,b"Input",b"unchanged"),(2,b"Main",b"JSON.parse(raw); JSON.generate(receipt)")]
        return [(1,b"Input",b"unchanged"),(2,b"Main",b"compatible compile main")]

    def run_plan(self, **overrides):
        args = dict(source=self.input_source, owner=self.owner, files=self.files, journal=self.journal,
                    original=b"approved original", ordinary=self.ordinary, old_archive=self.old,
                    public_marker=self.mark)
        args.update(overrides)
        return up.plan(**args)

    def test_exact_three_replacements_unchanged_inputs_and_request(self):
        prior = deepcopy(self.files)
        result = self.run_plan()
        self.assertEqual(self.files,prior)
        self.assertEqual(tuple(r.path for r in result.replacements),(up.ARCHIVE,up.OWNER,up.HANDOFF))
        self.assertEqual([p for p in prior if prior[p]!=result.files[p]], [up.ARCHIVE,up.OWNER])
        self.assertEqual(result.replacements[-1].after,up.handoff(result.owner,result.files))

    def test_refuses_incomplete_stale_or_changed_old_state(self):
        for options in (dict(public_marker=b"changed"),dict(old_archive=b"changed"),
                        dict(journal=dict(self.journal,next=0)),
                        dict(journal=dict(self.journal,current={"identity":[1,2]})),
                        dict(journal=dict(self.journal,inventory="a"*64))):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.run_plan(**options)

    def test_refuses_non_main_change(self):
        def input_change(blob):
            rows = self.rows(blob)
            return rows if blob==self.old else [(1,b"Input",b"surprise"),rows[1]]
        with patch.object(up,"entries",side_effect=input_change), self.assertRaisesRegex(ValueError,"only Main"):
            self.run_plan()
