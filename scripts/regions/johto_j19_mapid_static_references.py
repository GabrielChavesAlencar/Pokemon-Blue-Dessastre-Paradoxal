"""Typed, source-only patch plan for existing J16/J19 native return doors.

Apply nothing here. Workspace/MapID runtime ownership has a separate gate.
Only a finite set of existing native door commands plus the authored Ice
Depths metadata fragment can be projected; unknown or dormant paths can't
become enabled as a side effect of a numeric substitution.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib

from johto_j19_mapid_bindings import SHA256, bindings_from_reviewed_ledger
from johto_ice_depths import LABELS, METADATA, ROLES as DEPTHS
from server.ruby_marshal import RubyObject, loads, text


ICE = "JOHTO_ICE_PATH"
R44 = "JOHTO_ROUTE_44"
R45 = "JOHTO_ROUTE_45"
R46 = "JOHTO_ROUTE_46"
R31 = "JOHTO_ROUTE_31"
CITY = "JOHTO_BLACKTHORN_CITY"
WEST = "JOHTO_DARK_CAVE_WEST"
EAST = "JOHTO_DARK_CAVE_EAST"
B1, B2, B3 = DEPTHS

# These exact names and directions are emitted by the reviewed J16/J19
# builders. Mahogany is not among the 11 identities and stays untouched.
STATIC_RETURN_EDGES = {
    "JH_J16_R44_BACK_TO_R44": (ICE, R44),
    "JH_J16_ICE_DEPTHS_UP0": (B1, ICE),
    "JH_J16_ICE_DEPTHS_UP1": (B2, B1),
    "JH_J16_ICE_DEPTHS_UP2": (B3, B2),
    "JH_J16_ICE_DEPTHS_RETREAT": (B1, ICE),
    "JH_J16_BLACKTHORN_BACK0": (ICE, B3),
    "JH_J16_BLACKTHORN_BACK1": (CITY, ICE),
    "JH_J16_BLACKTHORN_BACK2": (R45, CITY),
    "JH_J16_BLACKTHORN_BACK3": (R46, R45),
    "JH_J16_BLACKTHORN_BACK4": (EAST, R45),
    "JH_J19_DARK_CAVE_BACK0": (WEST, R31),
    "JH_J19_DARK_CAVE_BACK1": (WEST, R46),
}
TYPED_PREFIXES = ("JH_J16_R44_", "JH_J16_ICE_DEPTHS_", "JH_J16_BLACKTHORN_", "JH_J19_DARK_CAVE_")
LEGACY_RANGE = range(1, 1000)
PUBLISHED_KANTO = range(609, 622)


@dataclass(frozen=True)
class LegacyMapReview:
    role: str
    source_id: int
    map_id: int
    staged_sha256: str


@dataclass(frozen=True)
class DoorPatch:
    role: str
    original_host_map_id: int
    stable_host_map_id: int
    staged_sha256: str
    event_id: int
    event_name: str
    trigger: tuple[int, int]
    page_index: int
    command_index: int
    original_parameters: tuple[int, ...]
    stable_parameters: tuple[int, ...]


@dataclass(frozen=True)
class DeferredReference:
    role: str
    event_id: int
    event_name: str
    page_index: int
    command_index: int
    reason: str


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _object(node, expected):
    if not isinstance(node, RubyObject) or node.name != expected or type(node.attrs) is not dict:
        raise ValueError(f"Objeto nativo inválido; esperava {expected}")
    return node.attrs


def _position(data, x, y):
    w, h = data.get("@width"), data.get("@height")
    return (type(w) is int and 0 < w <= 250_000 and type(h) is int and 0 < h <= 250_000
            and w * h <= 250_000 and type(x) is int and type(y) is int and 0 <= x < w and 0 <= y < h)


def _authored_metadata(blob, old, new):
    if type(blob) is not bytes:
        raise ValueError("PBS de Ice Depths deve manter os bytes do fragmento autoral")
    def block(ids, eol):
        return b"".join(eol.join((f"[{ids[role]:03d}]".encode("ascii"), f"Name = {label}".encode(),
                                 b"SnapEdges = true", b"Bicycle = false", b"", b""))
                        for role, label in zip(DEPTHS, LABELS, strict=True))
    for eol in (b"\n", b"\r\n"):
        if blob == block(old, eol):
            return block(new, eol)
    raise ValueError("PBS de Ice Depths diverge dos cabeçalhos e campos autorais revisados")


def _return_page(page):
    if type(page.get("@trigger")) is not int or page["@trigger"] != 1:
        raise ValueError("A saída revisada deve ser uma única página de toque")
    required = _object(page.get("@condition"), "RPG::Event::Page::Condition")
    if any(required.get(key) is not False for key in (
            "@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid")):
        raise ValueError("Não reescrever saída com condições não revisadas")
    ops = page.get("@list")
    if type(ops) is not list or len(ops) != 2:
        raise ValueError("A saída revisada requer uma transferência e um fim de página")
    first, last = [_object(item, "RPG::EventCommand") for item in ops]
    if (any(type(item.get(key)) is not int for item in (first, last) for key in ("@code", "@indent"))
            or (first.get("@code"), first.get("@indent"), last.get("@code"), last.get("@indent"),
         last.get("@parameters")) != (201, 0, 0, 0, [])):
        raise ValueError("A página nativa diverge do comando direto 201 esperado")
    args = first.get("@parameters")
    if (type(args) is not list or len(args) != 6 or any(type(value) is not int for value in args)
            or args[0] != 0 or args[4] not in (2, 4, 6, 8) or args[5] != 0):
        raise ValueError("Transferência dinâmica ou parâmetros da saída não comprovados")
    return tuple(args)


def _reviewed_maps(ledger, legacy_reviews, legacy_maps):
    stable = {row.role: row for row in bindings_from_reviewed_ledger(ledger)}
    if (type(legacy_reviews) is not tuple or len(legacy_reviews) != len(stable)
            or any(type(row) is not LegacyMapReview for row in legacy_reviews)
            or type(legacy_maps) is not dict):
        raise ValueError("Exige somente a cópia revisada dos mapas J16/J19")
    by_role, occupied = {}, set()
    for row in legacy_reviews:
        if (type(row.role) is not str or row.role not in stable or row.role in by_role
                or type(row.source_id) is not int or row.source_id != stable[row.role].source_id
                or type(row.map_id) is not int or row.map_id not in LEGACY_RANGE or row.map_id in PUBLISHED_KANTO
                or row.map_id in occupied or type(row.staged_sha256) is not str or not SHA256.fullmatch(row.staged_sha256)):
            raise ValueError("Identidade legada inválida, duplicada ou pertencente a Kanto")
        by_role[row.role] = row
        occupied.add(row.map_id)
    if set(legacy_maps) != occupied or any(type(k) is not int for k in legacy_maps):
        raise ValueError("Conjunto físico legado difere da revisão")
    rooms = {}
    for role, row in by_role.items():
        blob = legacy_maps[row.map_id]
        if type(blob) is not bytes or len(blob) > 16 * 1024 * 1024 or _sha(blob) != row.staged_sha256:
            raise ValueError("Bytes da planta J16/J19 diferem da cópia revisada: " + role)
        rooms[role] = _object(loads(blob), "RPG::Map")
    return stable, by_role, rooms


def project_static_references(*, ledger: bytes, legacy_reviews: tuple[LegacyMapReview, ...],
                              legacy_maps: dict[int, bytes], pbs: dict[str, bytes]) -> dict:
    stable, by_role, rooms = _reviewed_maps(ledger, legacy_reviews, legacy_maps)
    if type(pbs) is not dict or set(pbs) != {METADATA}:
        raise ValueError("Exige somente o PBS autoral de Ice Depths")
    projected_pbs = _authored_metadata(pbs[METADATA], {r: x.map_id for r, x in by_role.items()},
                                       {r: x.map_id for r, x in stable.items()})

    doors, deferred, seen = [], [], set()
    for role in sorted(rooms):
        room, review = rooms[role], by_role[role]
        events = room.get("@events")
        if type(events) is not dict or any(type(eid) is not int or eid <= 0 for eid in events):
            raise ValueError("Eventos de mapa inválidos ou ambíguos: " + role)
        for eid in sorted(events):
            event = _object(events[eid], "RPG::Event")
            if type(event.get("@id")) is not int or event["@id"] != eid:
                raise ValueError("ID do evento difere do slot nativo")
            name = text(event.get("@name"))
            pages = event.get("@pages")
            if type(pages) is not list:
                raise ValueError("Páginas de evento nativo inválidas")
            if name not in STATIC_RETURN_EDGES:
                for p, row in enumerate(pages):
                    ops = _object(row, "RPG::Event::Page").get("@list")
                    if type(ops) is not list:
                        raise ValueError("Lista de comandos nativos inválida")
                    for i, cmd in enumerate(ops):
                        code = _object(cmd, "RPG::EventCommand").get("@code")
                        if code == 201:
                            deferred.append(DeferredReference(role, eid, name, p, i, "transfer_not_whitelisted"))
                        elif code in (355, 655) and name.startswith(TYPED_PREFIXES):
                            deferred.append(DeferredReference(role, eid, name, p, i, "runtime_registration_not_projected"))
                continue
            origin, target = STATIC_RETURN_EDGES[name]
            at = (event.get("@x"), event.get("@y"))
            if role != origin or name in seen or len(pages) != 1 or not _position(room, *at):
                raise ValueError("Identidade ou ponto de saída nativa não corresponde ao original: " + name)
            seen.add(name)
            parameters = _return_page(_object(pages[0], "RPG::Event::Page"))
            if parameters[1] != by_role[target].map_id or not _position(rooms[target], *parameters[2:4]):
                raise ValueError("A saída aponta para outro mapa ou cruza os limites da planta: " + name)
            doors.append(DoorPatch(role, review.map_id, stable[role].map_id, review.staged_sha256, eid, name, at, 0, 0,
                                   parameters, (*parameters[:1], stable[target].map_id, *parameters[2:])))
    return {"status": "JOHTO_J16_J19_STATIC_REFERENCES_ONLY", "can_install": False,
            "doors": tuple(doors), "pbs": {METADATA: projected_pbs},
            "deferred": tuple(deferred), "absent_static_doors": frozenset(STATIC_RETURN_EDGES) - seen}
