"""Compile detached Kalos locale data in the same Marshal pair format as Kanto.

This module neither reads nor writes an installed game. Only an isolated
Kalos composition may pass its manifest and exact source fragments here.
"""

import hashlib
import json
import re
from pathlib import Path

from scripts.localization.catalog import validate
from server.ruby_marshal import dumps_simple


DATA = "data/regions/kalos/pt-br-r13-lumiose.json"
OUTPUT = "Data/blue-kalos-locale.dat"
SOURCES = frozenset({
    "KalosRoute13Fly.rb", "KalosPowerPlant.rb",
    "KalosPowerGenerator.rb", "KalosLumioseNorth.rb",
})
MESSAGE = re.compile(r'\bpbMessage\(_INTL\("([^"\\\r\n]+)"')


def _distinct(rows):
    out = {}
    for key, value in rows:
        if key in out:
            raise ValueError("Chave repetida no catálogo de Kalos: " + key)
        out[key] = value
    return out


def plan_isolated(project: Path, manifest: dict, fragments: dict[str, bytes]) -> dict[str, bytes]:
    """Return an overlay for staged scripts only; no default activation."""
    if (manifest.get("schema") != 1 or manifest.get("region") != "KALOS"
            or manifest.get("installable") is not False
            or manifest.get("runtime_auto_enabled") is not False):
        raise ValueError("O catálogo necessita de uma composição isolada de Kalos.")
    files = manifest.get("files")
    if not isinstance(files, dict):
        raise ValueError("Manifesto de scripts de Kalos inválido.")
    literals = set()
    for name in SOURCES & fragments.keys():
        content = fragments[name]
        if type(content) is not bytes or files.get(name) != hashlib.sha256(content).hexdigest():
            raise ValueError("Script de diálogo não corresponde ao manifesto isolado: " + name)
        literals.update(MESSAGE.findall(content.decode("utf-8")))
    if not literals:
        return {}
    catalog = json.loads((project / DATA).read_text("utf-8"), object_pairs_hook=_distinct)
    if (set(catalog) != {"version", "language", "translations"} or catalog["version"] != 1
            or catalog["language"] != "pt-BR" or not isinstance(catalog["translations"], dict)):
        raise ValueError("Formato de catálogo pt-BR inválido.")
    entries = catalog["translations"]
    for original, localized in entries.items():
        validate(original, localized)
    rows = [[old, entries[old]] for old in sorted(literals & entries.keys())]
    return {OUTPUT: dumps_simple(rows)} if rows else {}
