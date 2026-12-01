from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Thread
import json
import unittest

import registry as r


class RegistryTests(unittest.TestCase):
    def test_regional_floor_and_reserved_boundaries(self):
        d = r.empty()
        for i, owner in enumerate(r.OWNERS):
            self.assertEqual(r.reserve(d, owner + ":home", "fixture:123"), max(1, i * 1000))
        self.assertEqual(len(r.validate(d)), 10)
        bad = deepcopy(d)
        bad["maps"]["kanto:home"]["id"] = 0
        with self.assertRaises(r.RegistryError):
            r.validate(bad)
        bad = deepcopy(d)
        bad["maps"]["base:home"]["id"] = 10000
        with self.assertRaises(r.RegistryError):
            r.validate(bad)

    def test_quarantine_stability_and_retirement(self):
        d = r.empty()
        d["quarantine"]["1000"] = "fixture:quarantine"
        self.assertEqual(r.reserve(d, "johto:one", "fixture:first"), 1001)
        self.assertEqual(r.reserve(d, "johto:one", "fixture:repeat"), 1001)
        r.transition(d, "johto:one", "occupied", "fixture:mapblob")
        r.transition(d, "johto:one", "retired", "fixture:retire")
        with self.assertRaises(r.RegistryError):
            r.reserve(d, "johto:one", "fixture:retire")
        self.assertEqual(r.reserve(d, "johto:two", "fixture:second"), 1002)

    def test_parallel_merge_and_monotonic_history(self):
        a, b = r.empty(), r.empty()
        r.reserve(a, "kalos:west", "pr:one")
        r.reserve(b, "kalos:east", "pr:two")
        with self.assertRaisesRegex(r.RegistryError, "duplicate MapID 5000"):
            r.validate(dict(a, maps=a["maps"] | b["maps"]))
        draft = deepcopy(a)
        self.assertEqual(r.reserve(draft, "kalos:east", "pr:two"), 5001)
        r.audit_transition(a, draft)
        with self.assertRaises(r.RegistryError):
            r.audit_transition(draft, a)
        corrupt = deepcopy(draft)
        corrupt["maps"]["kalos:west"]["history"][0][1] = "pr:fake"
        corrupt["maps"]["kalos:west"]["evidence"] = "pr:fake"
        with self.assertRaisesRegex(r.RegistryError, "history rewritten"):
            r.audit_transition(draft, corrupt)

    def test_atomic_stale_two_writers_and_rebase(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "registry.json"
            p.write_text(json.dumps(r.empty()))
            snapshot = r.etag(p.read_bytes())
            start = Barrier(2)
            outcomes = []
            def worker(name):
                start.wait()
                try:
                    outcomes.append(r.edit(p, snapshot, lambda d: r.reserve(d, name, "test:thread")))
                except r.RegistryError:
                    outcomes.append("blocked")
            x = Thread(target=worker, args=("johto:x",))
            y = Thread(target=worker, args=("johto:y",))
            x.start(); y.start(); x.join(); y.join()
            self.assertCountEqual(outcomes, [1000, "blocked"])
            self.assertEqual(r.edit(p, r.etag(p.read_bytes()),
                lambda d: r.reserve(d, "johto:other", "test:rebase")), 1001)
            self.assertEqual(len(r.parse(p.read_bytes())["maps"]), 2)

    def test_full_rejects_change_and_json_duplicate(self):
        d = r.empty()
        d["quarantine"] = {str(n): "fixture:blocked" for n in range(1000, 2000)}
        before = deepcopy(d)
        with self.assertRaises(r.RegistryError):
            r.reserve(d, "johto:new", "fixture:full")
        self.assertEqual(before, d)
        with self.assertRaisesRegex(r.RegistryError, "duplicate JSON key"):
            r.parse(b'{"schema":1,"schema":2}')
