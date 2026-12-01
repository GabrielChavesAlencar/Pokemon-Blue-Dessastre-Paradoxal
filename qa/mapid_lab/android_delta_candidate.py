"""Read exact updater code as QA input; never import or edit the live updater.

Only two calls in the isolated local_delta function are replaced. Synthetic
transactions exercise the unchanged commit/recovery implementation.
"""
import ast
from contextlib import contextmanager
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile


PINS = {
    "scripts/android/source_update.py": "48e0a509835ab26857f8326144149a00d4f3dc83",
    "scripts/android/update_client.py": "e397ebd6550dd83958abc03064e9e5b803dcde19",
}
SOURCE_REV = "ea6efe145795abb618922f4b63fd04b9b2031f3b"
OLD_PATTERN = r"Data/Map(\d{3})\.rxdata"
CANON = re.compile(r"Data/Map([0-9]{3,5})\.rxdata")
MAP_INDEX = "Data/MapInfos.rxdata"


def lab_map_match(name):
    """Three digits minimum, exact ASCII/case and explicit Lab range."""
    if not isinstance(name, str):
        raise ValueError("Caminho do mapa não é texto.")
    comparable=name.replace(chr(92),"/").casefold()
    map_like=comparable.startswith("data/map") and comparable.endswith(".rxdata") and "/" not in comparable[5:]
    if not map_like or name==MAP_INDEX:
        return None
    m=CANON.fullmatch(name)
    if not m or not 1<=int(m[1])<=10_000 or name!=f"Data/Map{int(m[1]):03d}.rxdata":
        raise ValueError("Nome de mapa fora do esquema canônico do Lab: "+name)
    return m


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()


def pick(tree, names):
    found=[]
    for node in tree.body:
        candidates = ({node.name} if isinstance(node,ast.FunctionDef) else
                      {t.id for t in node.targets if isinstance(t,ast.Name)} if isinstance(node,ast.Assign) else set())
        if candidates & names:
            if not candidates <= names:
                raise ValueError("Unexpected shared assignment in pinned source.")
            found.append(node)
    if len(found)!=len(names):
        raise ValueError("Missing exact QA functions or constants.")
    return found


class ReplaceMapChecks(ast.NodeTransformer):
    count=0
    def visit_Call(self,node):
        if (isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name) and
                node.func.value.id=="re" and node.func.attr=="fullmatch" and len(node.args)==2 and
                isinstance(node.args[0],ast.Constant) and node.args[0].value==OLD_PATTERN and
                isinstance(node.args[1],ast.Name) and node.args[1].id=="name" and not node.keywords):
            self.count+=1
            return ast.copy_location(ast.Call(func=ast.Name(id="lab_map_match",ctx=ast.Load()),
                                              args=[node.args[1]],keywords=[]),node)
        return self.generic_visit(node)


def candidate(source_root):
    """Read only pinned source; caller can write only to its synthetic roots."""
    trees={}
    for name,sha in PINS.items():
        data=(source_root/name).read_bytes()
        if git_blob(data)!=sha:
            raise ValueError("Updater source differs from the exact tested Git blob: "+name)
        trees[name]=ast.parse(data,filename=name)
    client=pick(trees["scripts/android/update_client.py"],{"MARKER","ALLOWED_ROOTS","FORBIDDEN","safe_path"})
    functions=pick(trees["scripts/android/source_update.py"],{
        "digest","manifest_row","K05_RUNTIME","K05_COMPILED","local_delta","atomic_file",
        "RECOVERY_FILE","UPDATE_LOCK","TERMUX_HOME_RE","termux_private_home","termux_private_lock",
        "flock_update","lock_failed","update_lock","checked_row","recovery_plan","recover_under_lock","commit_local","recover_source_install",
    })
    selector=next(n for n in functions if isinstance(n,ast.FunctionDef) and n.name=="local_delta")
    patch=ReplaceMapChecks()
    patch.visit(selector)
    if patch.count!=2:
        raise ValueError("Expected exactly two three-digit ownership/preserve filters.")
    module=ast.fix_missing_locations(ast.Module(body=client+functions,type_ignores=[]))
    runtime={name:globals()[name] for name in ("contextmanager","errno","hashlib","json","os","Path",
                                              "PurePosixPath","re","tempfile","lab_map_match")}
    exec(compile(module,"<pinned isolated Android delta>", "exec"),runtime)
    return runtime
