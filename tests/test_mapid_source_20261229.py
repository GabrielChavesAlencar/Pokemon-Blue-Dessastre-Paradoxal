"""Published MapID source integrity; never accesses a game installation."""
from pathlib import Path
import subprocess
import shutil
import sys
import unittest


class MapIDSourceRelease20261229Test(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ruby"), "Ruby CLI unavailable; native source syntax will run in CI")
    def test_ruby_source_syntax_without_execution(self):
        root = Path(__file__).resolve().parents[1]
        sources = sorted((root / "qa/mapid_lab/source_20261229/src").rglob("*.rb"))
        self.assertGreater(len(sources), 200)
        compile_only = 'STDIN.each_line { |f| RubyVM::InstructionSequence.compile_file(f.strip) }; puts "RUBY_SOURCE_SYNTAX_PASS"'
        result = subprocess.run(["ruby", "-e", compile_only], input="\n".join(str(p) for p in sources) + "\n", cwd=root, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("RUBY_SOURCE_SYNTAX_PASS", result.stdout)
    def test_source_only_manifest(self):
        root = Path(__file__).resolve().parents[1]
        verifier = root / "qa/mapid_lab/source_20261229/verify.py"
        result = subprocess.run([sys.executable, str(verifier)], cwd=root, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("2202 unique Paldea rows; 58 unique new Galar table IDs", result.stdout)


if __name__ == "__main__":
    unittest.main()

