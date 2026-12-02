"""Fast filesystem contract checks; native Windows proof is a separate entry point."""
from pathlib import Path
import tempfile
import unittest

from windows_install_rehearsal import actual, copy_one, digest, identity, name, publish


class FirstInstallTests(unittest.TestCase):
    def test_original_names_and_case_insensitive_invalid_aliases(self):
        self.assertEqual(name("runtime/Data/Map1000.rxdata").as_posix(),"runtime/Data/Map1000.rxdata")
        for bad in ("../outside","/absolute","runtime//file","runtime/../../outside",
                    "runtime/Data/Map1000.rxdata:stream","runtime\\file","runtime/AUX.txt","foo/alias."):
            with self.subTest(path=bad),self.assertRaises(ValueError):
                name(bad)

    def test_copy_verifies_hash_and_exclusive_destination(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root); source=p/"source"; source.write_bytes(b"fixture")
            row={"sha256":digest(source),"bytes":7}
            good=p/"good"
            copy_one(source,good,row)
            self.assertEqual(good.read_bytes(),source.read_bytes())
            with self.assertRaises(FileExistsError):
                copy_one(source,good,row)
            with self.assertRaisesRegex(ValueError,"source_changed_during_copy"):
                copy_one(source,p/"bad",{"sha256":"0"*64,"bytes":7})

    def test_publish_refuses_existing_and_unmanifested_names(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root); staged=p/"staged"; blocked=p/"blocked"; final=p/"final"
            staged.mkdir(); blocked.mkdir()
            fixture=staged/"Map1000.rxdata"; fixture.write_bytes(b"abc")
            neighbor=blocked/"outside"; neighbor.write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError,"already_exists"):
                publish(staged,blocked,{fixture.name:{}})
            with self.assertRaisesRegex(ValueError,"inventory_changes"):
                publish(staged,final,{})
            self.assertFalse(final.exists())
            publish(staged,final,{fixture.name:{}})
            self.assertEqual(set(actual(final)),{fixture.name})
            self.assertEqual(neighbor.read_bytes(),b"keep")

    def test_manifest_identity_includes_bytes_owners_and_exact_filenames(self):
        row={"sha256":"1"*64,"bytes":5,"owner":"donor"}
        self.assertNotEqual(identity({"f":row}),identity({"F":row}))
        self.assertNotEqual(identity({"f":row}),identity({"f":{**row,"owner":"lab"}}))
        self.assertNotEqual(identity({"f":row}),identity({"f":{**row,"bytes":4}}))


if __name__=="__main__":
    unittest.main()
