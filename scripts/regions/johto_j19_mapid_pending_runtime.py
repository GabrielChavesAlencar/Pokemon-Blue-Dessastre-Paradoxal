"""Project already-authored Johto J16/J19 pending event wires, never register them."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from johto_blackthorn_approach import BOTTOM_EAST
from johto_ice_depths import CACHE, LAND, NEXT, PIT_X, RESET, START_X, TRACKS
from johto_blackthorn_stage_ownership import SCOPE
from johto_j19_mapid_bindings import SHA256, _unique_object
from johto_j19_mapid_static_references import (
    B1, B2, B3, CITY, EAST, ICE, LEGACY_RANGE, PUBLISHED_KANTO, R31, R44, R45, R46, WEST,
    LegacyMapReview, _object, _position, _return_page, _reviewed_maps,
)
from server.ruby_marshal import text


R44_METHOD = "BlueJohtoRoute44Ice.register"
ICE_METHOD = "BlueJohtoIceDepths.register"
BLACKTHORN_METHOD = "BlueJohtoBlackthornApproach.register"
CAVE_METHOD = "BlueJohtoDarkCave.register"
METHODS = (R44_METHOD, ICE_METHOD, BLACKTHORN_METHOD, CAVE_METHOD)
BLACKTHORN_EDGES = ((B3, ICE), (ICE, CITY), (CITY, R45), (R45, R46), (R45, EAST))


@dataclass(frozen=True)
class PendingGate:
    method: str
    original_index: int
    origin_role: str
    target_role: str
    origin_stable_id: int
    target_stable_id: int
    event_id: int
    event_name: str
    trigger: tuple[int, int]
    landing: tuple[int, int, int]
    origin_staged_sha256: str
    target_staged_sha256: str


@dataclass(frozen=True)
class PendingIceControls:
    rock_event_ids: tuple[int, ...]
    pit_event_ids: tuple[int, ...]
    reset_event_id: int
    waterfall_item_event_id: int
    waterfall_key: str


def _actor(room, eid, name, script, *, touch=True, hidden=False):
    events = room.get("@events")
    if (type(eid) is not int or eid <= 0 or type(events) is not dict
            or any(type(key) is not int or key <= 0 for key in events) or eid not in events):
        raise ValueError("Slot nativo do ator não confere: " + name)
    native = [_object(e, "RPG::Event") for e in events.values()]
    actor = _object(events[eid], "RPG::Event")
    x, y = actor.get("@x"), actor.get("@y")
    if (type(actor.get("@id")) is not int or actor["@id"] != eid or text(actor.get("@name")) != name
            or sum(text(ev.get("@name")) == name for ev in native) != 1 or not _position(room, x, y)):
        raise ValueError("Identidade nativa do ator não confere: " + name)
    pages = actor.get("@pages")
    if type(pages) is not list or len(pages) != (2 if hidden else 1):
        raise ValueError("Páginas nativas do ator não conferem: " + name)
    for i, page in enumerate(pages):
        data = _object(page, "RPG::Event::Page")
        expected_trigger = int(touch or i == 1)
        condition = _object(data.get("@condition"), "RPG::Event::Page::Condition")
        if (type(data.get("@trigger")) is not int or data["@trigger"] != expected_trigger
                or any(condition.get(k) is not False for k in ("@switch1_valid", "@switch2_valid", "@variable_valid"))
                or condition.get("@self_switch_valid") is not (i == 1)
                or (i and condition.get("@self_switch_ch") != b"A")):
            raise ValueError("Condição do ator dinâmico diverge: " + name)
        ops = data.get("@list")
        if type(ops) is not list or len(ops) != 2:
            raise ValueError("A página dinâmica não é o callback autoral exato")
        first, last = [_object(op, "RPG::EventCommand") for op in ops]
        if (any(type(op.get(k)) is not int for op in (first, last) for k in ("@code", "@indent"))
                or (first.get("@code"), first.get("@indent"), first.get("@parameters"),
                    last.get("@code"), last.get("@indent"), last.get("@parameters")) != (
                        355, 0, [b"nil" if i else script.encode("ascii")], 0, 0, [])):
            raise ValueError("O script nativo não é o callback autorizado: " + name)
    return (x, y)


def _row(value):
    if type(value) is not list or len(value) != 4:
        raise ValueError("Registro dinâmico não tipado")
    origin, eid, at, goal = value
    if (type(origin) is not int or type(eid) is not int or eid <= 0
            or type(at) is not list or len(at) != 2 or any(type(v) is not int or v < 0 for v in at)
            or type(goal) is not list or len(goal) != 4 or any(type(v) is not int for v in goal)
            or goal[1] < 0 or goal[2] < 0 or goal[3] not in (2, 4, 6, 8)):
        raise ValueError("Registro dinâmico não tipado")
    return origin, eid, tuple(at), tuple(goal)


def _verified_return(method, index, origin, target, entrance, legacy, rooms):
    name = {
        R44_METHOD: "JH_J16_R44_BACK_TO_R44",
        ICE_METHOD: f"JH_J16_ICE_DEPTHS_UP{index}",
        BLACKTHORN_METHOD: f"JH_J16_BLACKTHORN_BACK{index}",
        CAVE_METHOD: f"JH_J19_DARK_CAVE_BACK{index}",
    }[method]
    events = rooms[target].get("@events")
    if type(events) is not dict:
        raise ValueError("Falta o retorno nativo anterior: " + name)
    matches = [(eid, actor) for eid, raw in events.items()
               if text((actor := _object(raw, "RPG::Event")).get("@name")) == name]
    if len(matches) != 1:
        raise ValueError("Falta um retorno nativo único para a ida: " + name)
    eid, actor = matches[0]
    trigger = (actor.get("@x"), actor.get("@y"))
    pages = actor.get("@pages")
    if (type(eid) is not int or not eid > 0 or type(actor.get("@id")) is not int or actor["@id"] != eid
            or not _position(rooms[target], *trigger) or trigger == entrance
            or type(pages) is not list or len(pages) != 1):
        raise ValueError("Retorno nativo precisa de saída própria: " + name)
    back = _return_page(_object(pages[0], "RPG::Event::Page"))
    if back[1] != legacy[origin].map_id or not _position(rooms[origin], *back[2:4]):
        raise ValueError("Retorno nativo aponta para outro setor: " + name)


def _gate(method, index, value, role, target, name, script, stable, legacy, rooms):
    origin, eid, at, goal = _row(value)
    if (origin != legacy[role].map_id or goal[0] != legacy[target].map_id
            or not _position(rooms[target], *goal[1:3])
            or at != _actor(rooms[role], eid, name, script)):
        raise ValueError("Ida dinâmica fora do par de mapas, ponto ou ator revisado: " + name)
    _verified_return(method, index, role, target, goal[1:3], legacy, rooms)
    return PendingGate(method, index, role, target, stable[role].map_id, stable[target].map_id,
                       eid, name, at, goal[1:], legacy[role].staged_sha256, legacy[target].staged_sha256)


def _options(plan, keys):
    if set(plan) != set(keys) | {"method"}:
        raise ValueError("Campos não reconhecidos no registro Johto: " + plan["method"])


def _ice_controls(plan, rooms, thresholds):
    rocks, pits, reset, item, hm = (plan[k] for k in ("rocks", "pits", "reset", "item", "waterfall_key"))
    if (type(rocks) is not list or type(pits) is not list or len(rocks) != 4 or len(pits) != 4
            or any(type(eid) is not int or eid <= 0 for eid in [*rocks, *pits, reset, item])
            or len(set([*rocks, *pits, reset, thresholds[2].event_id])) != 10
            or hm not in ("HM07", "HMWATERFALL")):
        raise ValueError("Atores do quebra-cabeça de gelo ou HM inválidos")
    p = "JH_J16_ICE_DEPTHS_"
    for i, (r, h) in enumerate(zip(rocks, pits, strict=True)):
        rock_at = _actor(rooms[B2], r, f"{p}ROCK{i}", f"BlueJohtoIceDepths.push({i})", touch=False, hidden=True)
        pit_at = _actor(rooms[B2], h, f"{p}PIT{i}", f"BlueJohtoIceDepths.pit({i})", hidden=True)
        if rock_at != (START_X, TRACKS[i]) or pit_at != (PIT_X, TRACKS[i]):
            raise ValueError("Uma rocha ou poço saiu do trilho físico original")
    reset_at = _actor(rooms[B2], reset, p + "RESET", "BlueJohtoIceDepths.reset", touch=False)
    item_at = _actor(rooms[B3], item, p + "HM", "BlueJohtoIceDepths.claim", touch=False, hidden=True)
    if reset_at != RESET or item_at != CACHE:
        raise ValueError("Posição original do reinício ou HM de Ice Path diverge")
    return PendingIceControls(tuple(rocks), tuple(pits), reset, item, hm)


def _blackthorn_receipt(plan, side_roles, legacy):
    """Validate but do not project the source-only detached authorization."""
    protected = {r: legacy[r] for r in side_roles if 600 <= legacy[r].map_id <= 699}
    if not protected:
        _options(plan, ("links",))
        return
    _options(plan, ("links", "isolated_review", "needs_reviewed_isolated_root"))
    data = plan["isolated_review"]
    if (plan["needs_reviewed_isolated_root"] is not True or type(data) is not dict
            or set(data) != {"scope", "copies"} or data["scope"] != SCOPE or type(data["copies"]) is not list
            or any(type(row) is not list or len(row) != 3 or type(row[0]) is not str
                   or type(row[1]) is not int or type(row[2]) is not str for row in data["copies"])):
        raise ValueError("Recibo J16 isolado não confere")
    if sorted(data["copies"]) != sorted([[r, x.map_id, x.staged_sha256] for r, x in protected.items()]):
        raise ValueError("Recibo J16 não autentica os bytes dinâmicos revisados")


def project_pending_runtime(*, ledger: bytes, legacy_reviews: tuple[LegacyMapReview, ...],
                            legacy_maps: dict[int, bytes], reviewed_registrations: bytes,
                            registration_sha256: str) -> dict:
    if (type(reviewed_registrations) is not bytes or len(reviewed_registrations) > 64 * 1024
            or type(registration_sha256) is not str or not SHA256.fullmatch(registration_sha256)
            or hashlib.sha256(reviewed_registrations).hexdigest() != registration_sha256):
        raise ValueError("Bytes do registro dinâmico não conferem com a revisão")
    plans = json.loads(reviewed_registrations, object_pairs_hook=_unique_object)
    if (type(plans) is not list or not plans or len(plans) > len(METHODS)
            or any(type(p) is not dict or p.get("method") not in METHODS for p in plans)
            or len({p["method"] for p in plans}) != len(plans)):
        raise ValueError("Escopo de callbacks dinâmicos ambíguo ou não autorizado")
    stable, legacy, rooms = _reviewed_maps(ledger, legacy_reviews, legacy_maps)
    by_method = {p["method"]: p for p in plans}
    gates, deferred, controls = [], [], None
    for method in METHODS:
        plan = by_method.get(method)
        if plan is None:
            continue
        links = plan.get("stairs" if method == ICE_METHOD else "links")
        if type(links) is not list:
            raise ValueError("Ligações nativas pendentes ausentes")
        if method == R44_METHOD:
            _options(plan, ("links",))
            if len(links) != 2:
                raise ValueError("A fonte R44 precisa manter os índices da ida externa e da boca oeste")
            old, _, _, dst = _row(links[0])
            if (old not in LEGACY_RANGE or old in PUBLISHED_KANTO or old in {r.map_id for r in legacy.values()}
                    or dst[0] != legacy[R44].map_id or not _position(rooms[R44], *dst[1:3])):
                raise ValueError("A ligação de Mahogany externa não está separada no registro")
            deferred.append((R44_METHOD, 0, "mahogany_identity_out_of_scope"))
            gates.append(_gate(method, 1, links[1], R44, ICE, "JH_J16_R44_ICE_MOUTH",
                               "BlueJohtoRoute44Ice.enter(1)", stable, legacy, rooms))
        elif method == ICE_METHOD:
            _options(plan, ("stairs", "rocks", "pits", "reset", "item", "waterfall_key"))
            if len(links) != 3:
                raise ValueError("A escadaria original tem três transições")
            stairs = []
            for i, ((origin, target), row) in enumerate(zip(((ICE, B1), (B1, B2), (B2, B3)), links, strict=True)):
                gate = _gate(method, i, row, origin, target, f"JH_J16_ICE_DEPTHS_DOWN{i}",
                             f"BlueJohtoIceDepths.down({i})", stable, legacy, rooms)
                if gate.landing != LAND[i] or (i and gate.trigger != NEXT[i - 1]):
                    raise ValueError("A chegada numa escada diverge da planta autoral")
                stairs.append(gate)
            controls = _ice_controls(plan, rooms, stairs)
            gates.extend(stairs)
        elif method == BLACKTHORN_METHOD:
            if len(links) not in (2, 4, 5):
                raise ValueError("O corredor Blackthorn não pode ganhar uma boca nova")
            sides = {dst for _, dst in BLACKTHORN_EDGES[2:len(links)]}
            _blackthorn_receipt(plan, sides, legacy)
            for i, ((origin, target), row) in enumerate(zip(BLACKTHORN_EDGES[:len(links)], links, strict=True)):
                gate = _gate(method, i, row, origin, target, f"JH_J16_BLACKTHORN_GO{i}",
                             f"BlueJohtoBlackthornApproach.enter({i})", stable, legacy, rooms)
                if i == 0 and gate.trigger != BOTTOM_EAST.trigger:
                    raise ValueError("O gatilho original leste de B3F não pode ser movido")
                gates.append(gate)
        else:
            _options(plan, ("links",))
            if len(links) not in (1, 2):
                raise ValueError("Dark Cave aceita só as duas bocas locais já autoradas")
            if len(links) == 2 and sum(g.method == BLACKTHORN_METHOD for g in gates) != 5:
                raise ValueError("Uma boca de R46 exige a prova fonte anterior de Blackthorn e acesso leste")
            for i, (origin, row) in enumerate(zip((R31, R46)[:len(links)], links, strict=True)):
                gates.append(_gate(method, i, row, origin, WEST, f"JH_J19_DARK_CAVE_GO{i}",
                                   f"BlueJohtoDarkCave.enter({i})", stable, legacy, rooms))

    if len({(gate.origin_stable_id, gate.trigger) for gate in gates}) != len(gates):
        raise ValueError("Dois callbacks Johto usam a mesma posição de toque")
    return {"status": "JOHTO_J16_J19_PENDING_RUNTIME_PROJECTION_ONLY", "can_install": False,
            "runtime_enabled": False, "registration_sha256": registration_sha256,
            "gates": tuple(gates), "deferred": tuple(deferred), "ice_controls": controls}
