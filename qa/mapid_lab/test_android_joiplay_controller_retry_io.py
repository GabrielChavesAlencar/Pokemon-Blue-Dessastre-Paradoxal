"""Exercise recovery from every stopped prefix without public source recopy."""
from pathlib import Path
import os
import tempfile
from unittest import TestCase

from qa.mapid_lab.android_joiplay_controller_retry_io import ORDER, apply_retry
from qa.mapid_lab.android_joiplay_controller_retry_plan import LOG
from qa.mapid_lab.android_integrated_no_json_upgrade import Replacement
from qa.mapid_lab.android_integrated_compile_receipt import CACHE, ENGINE_REQUEST, REQUEST, STAGE
from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD_PATH, PRELOAD


class RetryIO(TestCase):
    def test_all_prefixes_resume_and_preserve_unrelated_paths(self):
        for index in range(len(ORDER)+1):
            with self.subTest(index=index), tempfile.TemporaryDirectory() as tmp:
                base=Path(tmp)
                roots={k:base/k for k in ("private","public","journal")}
                for root in roots.values():
                    root.mkdir()
                protected=roots["public"]/"Game.rxdata"
                protected.write_bytes(b"outside routine")
                before={}
                steps=[]
                for i,(loc,p) in enumerate(ORDER):
                    old=(b"C"*45000 if p==CACHE else b"L"*50000 if p==LOG else b"x")
                    new=(None if i==0 or p in (CACHE,STAGE,LOG) else b"y")
                    if p==PRELOAD_PATH:
                        old,new=None,PRELOAD
                    elif p==ENGINE_REQUEST or i==len(ORDER)-1:
                        old=None
                    before.setdefault((loc,p),old)
                    steps.append((loc,Replacement(p,old,new)))
                for loc,op in steps[:index]:
                    before[(loc,op.path)]=op.after
                for (loc,p),raw in before.items():
                    dest=roots[loc]/p
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    if raw is not None:
                        dest.write_bytes(raw)
                fds={k:os.open(root,os.O_RDONLY|os.O_DIRECTORY) for k,root in roots.items()}
                verified=[]
                try:
                    applied=apply_retry(fds,steps,durable_check=lambda:None,
                                        before_resume=lambda:verified.append(True))
                    self.assertEqual(applied,index!=len(ORDER))
                    self.assertEqual(verified,[True])
                    self.assertEqual((roots["public"]/REQUEST).read_bytes(),b"y")
                    self.assertEqual(protected.read_bytes(),b"outside routine")
                    self.assertFalse((roots["public"]/CACHE).exists() or (roots["public"]/LOG).exists())
                finally:
                    for fd in fds.values():
                        os.close(fd)
