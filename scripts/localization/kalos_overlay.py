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
# Catalogue identities are tokens, never filenames provided by a manifest.
CATALOGS = {
    "pt-br-r13-lumiose": (DATA, SOURCES),
    "pt-br-r14-anistar": (
        "data/regions/kalos/pt-br-r14-anistar.json",
        frozenset({
            "KalosLaverreTrail.rb", "KalosLaverreServices.rb", "KalosLaverreGym.rb",
            "KalosBallFactory.rb", "KalosAutumnRoutes.rb", "KalosLostHotel.rb",
            "KalosDendemille.rb", "KalosFrostCavern.rb", "KalosRoute17Trail.rb",
            "KalosAnistar.rb",
        }),
    ),
}
SELECTION = "locale_catalogs"

MESSAGE = re.compile(r'\bpbMessage\(_INTL\("([^"\\\r\n]+)"')
EXPLICIT_MESSAGE = re.compile(r'^[ \t]*pbMessage\(_INTL\("([^"\\\r\n]+)"', re.MULTILINE)


def _distinct(rows):
    out = {}
    for key, value in rows:
        if key in out:
            raise ValueError("Chave repetida no catálogo de Kalos: " + key)
        out[key] = value
    return out


def _verified_literals(files, fragments, sources, pattern=MESSAGE):
    literals = set()
    for name in sorted(sources):
        content = fragments[name]
        if type(content) is not bytes or files.get(name) != hashlib.sha256(content).hexdigest():
            raise ValueError("Script de diálogo não corresponde ao manifesto isolado: " + name)
        literals.update(pattern.findall(content.decode("utf-8")))
    return literals


def _read_catalog(path):
    catalog = json.loads(path.read_text("utf-8"), object_pairs_hook=_distinct)
    if (not isinstance(catalog, dict)
            or set(catalog) != {"version", "language", "translations"}
            or catalog["version"] != 1
            or catalog["language"] != "pt-BR" or not isinstance(catalog["translations"], dict)):
        raise ValueError("Formato de catálogo pt-BR inválido.")
    entries = catalog["translations"]
    for original, localized in entries.items():
        validate(original, localized)
    return entries


def _catalog_path(project: Path, relative: str) -> Path:
    # 'relative' comes exclusively from CATALOGS. Resolve the project root once
    # per read and reject symlinks below it, including a symlinked JSON.
    try:
        root = project.resolve(strict=True)
        path = root
        for part in Path(relative).parts:
            path = path / part
            if path.is_symlink():
                raise ValueError("Catálogo de Kalos não aceita links simbólicos.")
        if path.resolve(strict=True) != path or not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Catálogo de Kalos fora da raiz do projeto.")
    except (OSError, RuntimeError) as exc:
        raise ValueError("Arquivo do catálogo de Kalos indisponível.") from exc
    return path


def _selected_entries(project, selection, files, fragments):
    if (type(selection) is not list or not selection
            or any(type(name) is not str or name not in CATALOGS for name in selection)):
        raise ValueError("Seleção de catálogos de Kalos inválida.")
    if len(selection) != len(set(selection)):
        raise ValueError("Catálogo de Kalos selecionado mais de uma vez.")

    merged = {}
    for name in selection:
        relative, sources = CATALOGS[name]
        absent = sources - fragments.keys()
        if absent:
            raise ValueError("Faltam scripts do catálogo de Kalos " + name + ": "
                             + ", ".join(sorted(absent)))
        literals = _verified_literals(files, fragments, sources, EXPLICIT_MESSAGE)
        entries = _read_catalog(_catalog_path(project, relative))
        for original, localized in entries.items():
            if original in merged:
                raise ValueError("Chave de tradução presente em mais de um catálogo de Kalos: "
                                 + original[:100])
            if original not in literals:
                raise ValueError("Chave sem literal exato nos scripts do catálogo de Kalos "
                                 + name + ": " + original[:100])
            merged[original] = localized
    return merged


def plan_isolated(project: Path, manifest: dict, fragments: dict[str, bytes]) -> dict[str, bytes]:
    """Return detached bytes for staging; an explicit selection is fail-closed."""
    if (manifest.get("schema") != 1 or manifest.get("region") != "KALOS"
            or manifest.get("installable") is not False
            or manifest.get("runtime_auto_enabled") is not False):
        raise ValueError("O catálogo necessita de uma composição isolada de Kalos.")
    files = manifest.get("files")
    if not isinstance(files, dict):
        raise ValueError("Manifesto de scripts de Kalos inválido.")
    if SELECTION in manifest:
        entries = _selected_entries(project, manifest[SELECTION], files, fragments)
        rows = [[old, entries[old]] for old in sorted(entries)]
        return {OUTPUT: dumps_simple(rows)} if rows else {}

    # Legacy callers keep the R13-only intersection and may stage partial sources.
    literals = _verified_literals(files, fragments, SOURCES & fragments.keys())
    if not literals:
        return {}
    entries = _read_catalog(project / DATA)
    rows = [[old, entries[old]] for old in sorted(literals & entries.keys())]
    return {OUTPUT: dumps_simple(rows)} if rows else {}
