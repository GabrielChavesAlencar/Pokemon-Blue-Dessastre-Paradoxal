import hashlib
import unittest
from copy import deepcopy

from qa.mapid_lab.android_integrated_update_identity import CHANNEL, STABLE_DIR, identity, plan


def files(contents):
    return {name:{"size":len(blob),"sha256":hashlib.sha256(blob).hexdigest()} for name,blob in contents.items()}


def build(n, content):
    return {"format":1,"channel":CHANNEL,"base":"f"*40,"release":n,"files":files(content)}


class BuildIdentity(unittest.TestCase):
    def setUp(self):
        self.a=build(1,{"Data/Map1000.rxdata":b"a","Audio/BGM/fixed.ogg":b"f","Data/Retired.dat":b"r"})
        self.b=build(2,{"Data/Map1000.rxdata":b"bb","Audio/BGM/fixed.ogg":b"f","Data/New.dat":b"!"})

    def test_install_path_and_revisions(self):
        one=plan(self.a,self.b,self.a["files"])
        self.assertEqual(one["install_dir"],STABLE_DIR)
        self.assertEqual(one["fetch"],["Data/Map1000.rxdata","Data/New.dat"])
        self.assertEqual(one["remove"],["Data/Retired.dat"])
        self.assertEqual(one["fetch_bytes"],3)
        self.assertNotEqual(one["old"],one["new"])
        two=plan(self.b,self.b,self.b["files"])
        self.assertEqual(two["install_dir"],one["install_dir"])
        self.assertTrue(two["no_op"])
        self.assertEqual((two["fetch_bytes"],two["fetch"],two["remove"]),(0,[],[]))

    def test_manifest_canonical_order(self):
        shuffled=deepcopy(self.a)
        shuffled["files"]=dict(reversed(tuple(shuffled["files"].items())))
        self.assertEqual(identity(self.a),identity(shuffled))

    def test_same_format_is_not_same_build(self):
        conflict=deepcopy(self.b)
        conflict["release"]=1
        with self.assertRaisesRegex(ValueError,"same-release"):
            plan(self.a,conflict,self.a["files"])

    def test_disposable_full_state_never_listed(self):
        for bad in ["MapID-Android-Saves/Game.rxdata","saves/slot1.dat","Game_2.rxdata","profiles/Game - Gabriel.rxdata","../Data/a","Data//a","Data/NUL.dat","Data/AUX","Data/evil:file"]:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError,"protected"):
                    identity(build(2,{bad:b"bad"}))

    def test_modified_preimage_and_wrong_channel_refused(self):
        with self.assertRaisesRegex(ValueError,"differ from receipt"):
            plan(self.a,self.b,self.b["files"])
        mixed=deepcopy(self.b)
        mixed["channel"]="android-mapid-preview"
        with self.assertRaisesRegex(ValueError,"manifest format"):
            plan(self.a,mixed,self.a["files"])

    def test_case_collisions(self):
        with self.assertRaisesRegex(ValueError,"file collision"):
            identity(build(2,{"Data/a":b"a","data/a":b"b"}))
        with self.assertRaisesRegex(ValueError,"file used as a directory"):
            identity(build(2,{"Data":b"a","data/a":b"b"}))

    def test_rollback_and_different_base_refused(self):
        with self.assertRaisesRegex(ValueError,"downgrade"):
            plan(self.b,self.a,self.b["files"])
        unlike=deepcopy(self.b)
        unlike["base"]="a"*40
        with self.assertRaisesRegex(ValueError,"different base"):
            plan(self.a,unlike,self.a["files"])
