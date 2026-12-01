from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from migration import VERSION, digest, install, migrate_model, rollback
from projection import Projection, Source
from registry import RegistryError, empty, reserve, transition


class SyntheticMigration(unittest.TestCase):
    def setUp(self):
        self.rev, other = "b"*40, "c"*40
        r = empty()
        aliases = []
        for key, profile, rev, old in (("kanto:route_9","legacy_kanto",self.rev,604),
                                        ("johto:preview","legacy_johto",other,604),
                                        ("kanto:heal","legacy_kanto",self.rev,51)):
            reserve(r,key,"test:reservation")
            transition(r,key,"occupied","test:mount_proof")
            aliases.append((Source(profile,rev,old),key))
        self.projection = Projection(r,aliases)
        self.before = dict(schema=VERSION,profile="legacy_kanto",revision=self.rev,
                           positions={"current":[604,10,12],"healing":[51,5,7],"fly":[604,20,20]},
                           self_switches=[[604,4,"A",True],[51,1,"B",False]],
                           state={"money":275,"badges":["thunder"],"party":[]})
        approved = {(604,10,12),(51,5,7),(604,20,20)}
        self.run_model = lambda x: migrate_model(x,self.projection,"legacy_kanto",self.rev,approved)
        self.folder = TemporaryDirectory(prefix="mapid-w06-model-")
        self.addCleanup(self.folder.cleanup)
        self.dir = Path(self.folder.name)
        (self.dir/".mapid-lab-synthetic").write_text(VERSION)
        self.slot = self.dir/"synthetic.save"
        self.old, self.new = b"opaque fixture legacy\x00", b"opaque fixture migrated\x00"
        self.slot.write_bytes(self.old)

    def test_exact_source_preserves_state_and_translates_typed_positions(self):
        snapshot = deepcopy(self.before)
        after = self.run_model(self.before)
        self.assertEqual(after["positions"],{"current":[1,10,12],"healing":[2,5,7],"fly":[1,20,20]})
        self.assertEqual(after["self_switches"],[[1,4,"A",True],[2,1,"B",False]])
        self.assertEqual(after["state"],snapshot["state"])
        self.assertEqual(self.before,snapshot)

    def test_reject_unattested_provenance_coordinate_and_duplication(self):
        variations=[dict(self.before,profile="legacy_johto"),dict(self.before,revision="c"*40),
                    dict(self.before,positions={"current":[604,1,1]}),
                    dict(self.before,self_switches=self.before["self_switches"]+[[604,4,"A",False]])]
        for x in variations:
            with self.assertRaises(RegistryError):
                self.run_model(x)
        self.assertEqual(self.slot.read_bytes(),self.old)

    def test_after_publish_failure_and_byte_exact_rollback(self):
        def raise_after_publish(phase):
            if phase=="after_publish":
                raise InterruptedError("simulated exit")
        with self.assertRaises(InterruptedError):
            install(self.dir,digest(self.old),self.new,raise_after_publish)
        self.assertEqual(self.slot.read_bytes(),self.new)
        self.assertEqual(rollback(self.dir),"restored")
        self.assertEqual(self.slot.read_bytes(),self.old)
        self.assertEqual(rollback(self.dir),"already_original")

    def test_before_publish_failure_and_retained_backup(self):
        with self.assertRaises(InterruptedError):
            install(self.dir,digest(self.old),self.new,lambda p: (_ for _ in ()).throw(InterruptedError(p)))
        self.assertEqual(self.slot.read_bytes(),self.old)
        self.assertEqual(rollback(self.dir),"already_original")
        with self.assertRaises(RegistryError):
            install(self.dir,digest(self.old),self.new)

    def test_external_mutation_never_overwritten(self):
        install(self.dir,digest(self.old),self.new)
        self.slot.write_bytes(b"outside edit")
        with self.assertRaisesRegex(RegistryError,"unknown save bytes"):
            rollback(self.dir)
        self.assertEqual(self.slot.read_bytes(),b"outside edit")
