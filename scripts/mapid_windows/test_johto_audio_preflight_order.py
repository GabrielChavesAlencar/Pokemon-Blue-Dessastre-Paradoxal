"""Source-level guard coverage of the portable installer audio preflight."""
import ast
from pathlib import Path
import unittest


def calls(node, name):
    return [n for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]


class JohtoPreflightInstallerOrder(unittest.TestCase):
    def test_cold_revision_only_after_failed_recovery_before_heavy_download(self):
        src = Path(__file__).with_name("assemble_sources.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        groups = [n for n in main.body if isinstance(n, ast.If) and
                  ast.unparse(n.test) == "revision is not None and (not phase2)"]
        self.assertEqual(len(groups), 1)
        scope = groups[0]
        proof = calls(scope, "preflight_johto_audio")
        acquire = calls(main, "acquire_inputs")
        recover = [n for n in scope.body if isinstance(n, ast.If) and calls(n.test, "recover_built")]
        self.assertEqual(len(proof), 1)
        self.assertEqual(len(calls(main, "preflight_johto_audio")), 1)
        self.assertEqual(len(recover), 1)
        self.assertEqual(len(recover[0].body), 1)
        self.assertIsInstance(recover[0].body[0], ast.Return)
        self.assertEqual(len(acquire), 1)
        self.assertLess(recover[0].lineno, proof[0].lineno)
        self.assertLess(proof[0].lineno, acquire[0].lineno)


if __name__ == "__main__":
    unittest.main()
