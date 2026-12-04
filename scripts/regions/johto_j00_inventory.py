"""J00 legacy Johto preview contract census. Read-only; never mounts a map."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from johto_visual import NEW_MAPS

TOPIC = re.compile(r"^\| Kanto × Johto \|[^\n]*?\b(\d{3})\s*[–-]\s*(\d{3})\b", re.M)


def _declared_range(tree, name):
    known = [node.value for node in tree.body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == name]
    if len(known) != 1:
        raise ValueError("A faixa da prévia não é declarada uma única vez: " + name)
    frozen = known[0]
    if (not isinstance(frozen, ast.Call) or not isinstance(frozen.func, ast.Name)
            or frozen.func.id != "frozenset" or frozen.keywords or len(frozen.args) != 1):
        raise ValueError("Leitura estática só aceita faixa literal da prévia")
    call = frozen.args[0]
    if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "range"
            or call.keywords or len(call.args) != 2
            or any(not isinstance(x, ast.Constant) or type(x.value) is not int for x in call.args)):
        raise ValueError("Leitura estática só aceita faixa literal da prévia")
    start, end = (x.value for x in call.args)
    if not 1 <= start < end <= 1000:
        raise ValueError("Rango declarado fora do legado")
    return tuple(range(start, end))


def audit(preview_src, offline, central_record, visual_names):
    parsed = ast.parse(preview_src, mode="exec")
    staged = _declared_range(parsed, "STAGED_IDS")
    preview = _declared_range(parsed, "PREVIEW_IDS")
    if (offline.get("region"), offline.get("milestone"), offline.get("status")) != (
            "JOHTO", "OFFLINE_12_OF_12", "PRIVATE_INTEGRATION_AUDIT_COMPLETE_NOT_INSTALLABLE"):
        raise ValueError("Contrato OFFLINE12 incorreto")
    expected = offline.get("maps")
    if (type(expected) is not dict or (expected.get("min_id"), expected.get("max_id"), expected.get("total"))
            != (staged[0], staged[-1], len(staged)) or not set(staged) < set(preview)
            or (len(staged), len(preview)) != (82, 100)):
        raise ValueError("A prévia não reconcilia as 82 posições offline com as 100 declaradas")
    if offline.get("safety", {}).get("can_install") is not False:
        raise ValueError("Contrato offline não deve autorizar instalação")
    delta = sorted(set(preview) - set(staged))
    if type(visual_names) is not dict or any(type(k) is not int or k <= 0 for k in visual_names):
        raise ValueError("Catálogo de nomes de prévia não reconhecido")
    additions = []
    for i in delta:
        material = visual_names.get(i)
        if (type(material) is not tuple or len(material) != 2 or type(material[0]) is not str
                or not material[0].strip() or type(material[1]) is not int or material[1] not in staged):
            raise ValueError(f"Acréscimo da prévia sem nome ou pai existente: {i}")
        title, parent = material
        additions.append({"legacy_map_id": i, "legacy_parent_id": parent, "label": title,
                          "status": "historical_preview_contract_only", "may_reserve_new_id": False})
    rows = TOPIC.findall(central_record)
    if len(rows) != 1:
        raise ValueError("Sobreposição de Kanto não comprovada no registro central")
    low, high = (int(x) for x in rows[0])
    collisions = sorted(set(range(low, high + 1)) & set(preview))
    if (low, high, collisions) != (609, 621, list(range(609, 622))):
        raise ValueError("Mudança no escopo de colisões 609–621; não se presume posse")
    excluded = sorted(k for k in visual_names if k >= 700)
    return {"status": "JOHTO_J00_LEGACY_CONTRACT_ONLY", "preview_slots_reconciled": len(preview),
            "offline_slots": len(staged), "legacy_preview_additions": additions,
            "kanto_collisions_never_to_overwrite": collisions, "hoenn_or_other_out_of_legacy_scope": excluded,
            "physical_bytes_examined": 0, "can_install": False,
            "remaining": "Aguarda censo físico autorizado e titularidade por hash; casas de NPC irrelevantes não geram reserva nova."}


def main():
    result = audit((ROOT / "scripts/regions/johto_main_preview.py").read_text("utf-8"),
                   json.loads((ROOT / "data/regions/johto-stage12-package-contract.json").read_text("utf-8")),
                   (ROOT / "docs/MAPIDS_REGISTRO_CENTRAL.md").read_text("utf-8"), NEW_MAPS)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
