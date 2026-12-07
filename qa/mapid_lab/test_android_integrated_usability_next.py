import ast
from pathlib import Path
import unittest

from qa.unified_campaign import johto_author_persistent as p
from qa.unified_campaign import johto_author_source as source


class UsabilityNext(unittest.TestCase):
    def test_verified_before_any_expensive_workshop_source_and_reused_for_extract(self):
        raw=(Path(__file__).with_name("android_integrated_workshop.py")).read_text()
        mod=ast.parse(raw)
        fn=next(n for n in mod.body if isinstance(n,ast.FunctionDef) and n.name=="prepare")
        branch=next(n for n in fn.body if isinstance(n,ast.If) and ast.unparse(n.test)=="termux")
        owned=next(n for n in branch.body if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="revision")
        early=next(n for n in branch.body if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="early_johto")
        self.assertEqual(ast.unparse(early.value),"acquire_verified_termux_johto()")
        self.assertLess(owned.lineno,early.lineno)
        expensive=next(n for n in ast.walk(fn) if isinstance(n,ast.Call)
                       and 'scripts/regions/ensure_source.py' in ast.unparse(n))
        self.assertLess(early.lineno,expensive.lineno)
        archive=next(n for n in fn.body if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="archive")
        self.assertEqual(ast.unparse(archive.value.body),"early_johto")
        self.assertEqual(ast.unparse(archive.value.orelse),"johto.acquire(cache, fetch=fetch_johto)")

    def test_only_author_transient_no_redirect_retried(self):
        seen=[]
        def unavailable():
            seen.append(1)
            raise source.SourceError("A página do autor não devolveu um download direto.")
        with self.assertRaisesRegex(source.SourceError,"não entregou"):
            p.retry_verified_original(source=unavailable,wait=lambda *_:None)
        self.assertEqual(len(seen),3)
        seen.clear()
        def changed():
            seen.append(1)
            raise source.SourceError("O link de download do autor mudou; fonte não substituída.")
        with self.assertRaisesRegex(source.SourceError,"link de download"):
            p.retry_verified_original(source=changed,wait=lambda *_:None)
        self.assertEqual(len(seen),1)
