"""J17.3 source foundation: no policy, receipts, routes or game installation."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

SOURCE_PAIRS = {
    "HEARTGOLD": ("RAINBOWWING", "CLEARBELL", "BELL_TOWER"),
    "SOULSILVER": ("SILVERWING", "TIDALBELL", "WHIRL_ISLANDS"),
}
ROUTES = {
    "BELL_TOWER": ("JOHTO_ECRUTEAK_CITY", "JOHTO_BELL_TOWER_ENTRANCE",
                   "JOHTO_BELL_TOWER_FLOORS", "JOHTO_BELL_TOWER_ROOF"),
    "WHIRL_ISLANDS": ("JOHTO_ROUTE_41", "JOHTO_WHIRL_ISLANDS",
                     "JOHTO_WHIRL_ISLANDS_B1F", "JOHTO_WHIRL_ISLANDS_B2F", "JOHTO_WHIRL_ISLANDS_B3F"),
}
ITEM_ID = re.compile(r"[A-Z][A-Z0-9_]{0,35}")
SHA256 = re.compile(r"[a-f0-9]{64}")


@dataclass(frozen=True)
class RouteProof:
    # Exact registry role and independently reviewed native map/art proof.
    # This does not allocate the ID; it is ignored without a policy.
    role: str
    map_id: int
    review_sha256: str
    outbound: tuple[int, int]
    return_to: tuple[int, int]
    facing: int


@dataclass(frozen=True)
class NativeKey:
    id: str
    kind: str
    pocket: str
    price: int
    sell_price: int
    field_use: int
    battle_use: int


def _point(point):
    return isinstance(point, tuple) and len(point) == 2 and all(type(n) is int and n >= 0 for n in point)


def _unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Chave duplicada no contrato")
        obj[key] = value
    return obj


def prepare(*, reviewed_policy: bytes | None, approved_sha256: str | None,
            native_items: dict[str, NativeKey], route_rows: dict[str, tuple[RouteProof, ...]],
            registry_roles: dict[str, int]) -> dict:
    """Only normalizes explicitly reviewed evidence; no event, award or installer.

    A future integrator must obtain owner approval first and supply the exact
    digest independently. No such digest, policy, route or item binding is
    supplied by this source file. Crystal is deliberately not HGSS.
    """
    if reviewed_policy is None or approved_sha256 is None:
        return {"ready": False, "status": "SEALED_PENDING_OWNER_VERSION_POLICY",
                "items": {}, "routes": {}, "install": False}
    if (not isinstance(reviewed_policy, bytes) or not isinstance(approved_sha256, str)
            or not SHA256.fullmatch(approved_sha256)
            or hashlib.sha256(reviewed_policy).hexdigest() != approved_sha256):
        raise ValueError("O documento revisado pelo responsável não corresponde ao digest autorizado")
    policy = json.loads(reviewed_policy.decode("utf-8"), object_pairs_hook=_unique_pairs)
    if (not isinstance(policy, dict) or set(policy) != {"contract", "region", "selection", "old_saves", "pairs"}
            or policy["contract"] != "johto-hgss-authored-policy-v1" or policy["region"] != "JOHTO"
            or policy["selection"] != "EXPLICIT_PER_SAVE_NO_DEFAULT" or policy["old_saves"] != "LEAVE_UNSET"
            or not isinstance(policy["pairs"], dict) or not policy["pairs"]
            or not set(policy["pairs"]) <= set(SOURCE_PAIRS)):
        raise ValueError("Contrato sem opção explícita por save, ou tentativa de importar Crystal/um padrão")
    if any(policy["pairs"][k] != list(SOURCE_PAIRS[k]) for k in policy["pairs"]):
        raise ValueError("Não misture Wings, Bells e destinos entre versões")
    route_names = {SOURCE_PAIRS[version][2] for version in policy["pairs"]}
    if set(route_rows) != route_names:
        raise ValueError("Somente os caminhos aprovados nessa política podem ser vinculados")
    chosen, ready_routes = {}, {}
    for version in sorted(policy["pairs"]):
        wing, bell, route = SOURCE_PAIRS[version]
        for symbol in (wing, bell):
            record = native_items.get(symbol)
            if (not isinstance(record, NativeKey) or record.id != symbol or ITEM_ID.fullmatch(record.id) is None
                    or record.kind != "KEY_ITEM" or record.pocket != "KeyItems"
                    or any(type(n) is not int or n != 0 for n in
                           (record.price, record.sell_price, record.field_use, record.battle_use))):
                raise ValueError("Item chave nativo, inerte e não comercial não comprovado: " + symbol)
        rows = route_rows[route]
        if not isinstance(rows, tuple) or not all(isinstance(row, RouteProof) for row in rows):
            raise ValueError("Sem evidência física das ligações autorizadas")
        if tuple(row.role for row in rows) != ROUTES[route] or len({row.map_id for row in rows}) != len(rows):
            raise ValueError("A cadeia não pode pular ou duplicar papéis físicos")
        for row in rows:
            if (type(row.map_id) is not int or not 1 <= row.map_id <= 999 or registry_roles.get(row.role) != row.map_id
                    or not isinstance(row.review_sha256, str) or not SHA256.fullmatch(row.review_sha256)
                    or not _point(row.outbound) or not _point(row.return_to) or row.outbound == row.return_to
                    or type(row.facing) is not int or row.facing not in {2, 4, 6, 8}):
                raise ValueError("MapID, entrada, retorno ou fonte autorizada não reconciliada")
        chosen[version] = (wing, bell, route)
        ready_routes[route] = rows
    return {"ready": False, "status": "REVIEWED_SOURCE_PLAN_ONLY_NOT_INSTALLED", "items": chosen,
            "routes": ready_routes, "policy_sha256": approved_sha256, "install": False}
