"""Reproducible QA-only rebuild of the pinned Android regional verifier.

This assembles and inspects a Python bootstrap. It never connects to Android,
reads a save, builds the game, or runs the bootstrap's main entry point.
"""
import argparse
import ast
import base64
from hashlib import sha1, sha256
from pathlib import Path
import re
import textwrap


ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "downloads/android-mapid/VERIFICAR-PBS-REGIONAL-MAPID-ANDROID.py"
BASE_HASH = "c47ebf5b31d6298e6f6ac282b564c004cfe6c5bae5f13ee0361efb20ad32a073"
PINS = {
    "android_integrated_postcompile_plan.py": "c5ee29256e60f206e96c34a3dd1e998b6d2b5eb0",
    "android_integrated_compile_receipt.py": "be47886926ffe197098db78f23fd6cdcc015f021",
    "android_integrated_candidate_plan.py": "ad9ebd1e29a62c152b73294be1c811910428072c",
    "android_integrated_candidate_publish.py": "024f5c1b313606cc88eb42389b36c1371f8259bf",
    "android_joiplay_controller_retry_launcher.py": "58e619238f6051b67d7ef1766120bbf767d6efe7",
}
ADDITIONAL = ("android_integrated_candidate_plan", "android_integrated_candidate_publish")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git_blob(raw):
    return sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def patch_assignment(source):
    candidates = [n for n in ast.parse(source).body if isinstance(n, ast.Assign)
                  and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                  and n.targets[0].id == "PATCHES"]
    require(len(candidates) == 1, "expected one verifier overlay table")
    node, = candidates
    require(node.col_offset == 0 and node.end_lineno is not None, "bad overlay table boundary")
    values = ast.literal_eval(node.value)
    require(type(values) is dict, "bad verifier overlay table")
    for name, (digest, payload) in values.items():
        require(re.fullmatch(r"android_[a-z0-9_]+\.py", name) and
                git_blob(base64.b64decode(payload, validate=True)) == digest,
                "baseline overlay module digest differs")
    return node, values


def compose(baseline, modules):
    require(sha256(baseline).hexdigest() == BASE_HASH, "baseline verifier changed")
    require(type(modules) is dict and modules.keys() == PINS.keys(), "wrong verifier module set")
    require(all(git_blob(data) == PINS[name] for name, data in modules.items()),
            "patched module digest differs")
    source = baseline.decode("utf-8")
    assignment, table = patch_assignment(source)
    for name, raw in modules.items():
        table[name] = git_blob(raw), base64.b64encode(raw).decode("ascii")
    lines = ["PATCHES = {"]
    for name, (digest, payload) in table.items():
        lines.append(f'    "{name}": ("{digest}",')
        lines.extend(f'        "{chunk}"' for chunk in textwrap.wrap(payload, width=96))
        lines.append("    ),")
    lines.append("}")
    old = source.splitlines(keepends=True)
    source = ("".join(old[:assignment.lineno-1]) + "\n".join(lines) + "\n" +
              "".join(old[assignment.end_lineno:]))
    anchor = '    "android_integrated_postcompile_plan",\n'
    extensions = [f'    "{name}",\n' for name in ADDITIONAL]
    require(source.count(anchor) == 1 and not any(row in source for row in extensions),
            "native verifier loader anchor changed")
    source = source.replace(anchor, anchor + "".join(extensions), 1)
    compile(source, "qa-regional-verifier", "exec")
    return source.encode("utf-8")


def from_repo():
    return compose(BASELINE.read_bytes(), {name: (ROOT / "qa/mapid_lab" / name).read_bytes()
                                           for name in PINS})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    generated = from_repo()
    with args.output.open("xb") as stream:
        stream.write(generated)
    print("MAPID_ANDROID_QA_VERIFIER_BUNDLE sha256=" + sha256(generated).hexdigest())


if __name__ == "__main__":
    main()
