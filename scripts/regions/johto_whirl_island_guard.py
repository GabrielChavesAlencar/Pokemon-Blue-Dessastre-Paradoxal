"""Pure J13.5 mount plan for four event-backed Whirlpool guards."""
from __future__ import annotations

from copy import deepcopy

from build_johto_events import EVENT_CLASSES
from stage import serialize
from johto_national_park import _attrs, _floor
from johto_whirl_island_paths import FIRST, IDS, PREFIX, ROUTE41, SIDES
from server.ruby_marshal import text

PROOF = "JH_J14_WHIRLPOOL_EFFECT_"
HM = frozenset(("HM06", "HMWHIRLPOOL"))


def _event(room, name, event_id=None):
    rows = [evt for evt in _attrs(room)["@events"].values() if text(evt.attrs["@name"]) == name]
    if len(rows) != 1 or (event_id is not None and rows[0].attrs["@id"] != event_id):
        raise ValueError("Evento necessário não coincide com o mapa autorizado: " + name)
    if type(rows[0].attrs.get("@id")) is not int or rows[0].attrs["@id"] <= 0:
        raise ValueError("Evento sem ID próprio de mapa")
    return rows[0]


def _exact_transfer(room, name, expected):
    event = _event(room, name)
    pages = event.attrs["@pages"]
    if len(pages) != 1:
        raise ValueError("A saída não pode depender de uma condição: " + name)
    props = pages[0].attrs
    cond = props["@condition"].attrs
    if (any(cond.get(key) for key in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or props.get("@trigger") != 1):
        raise ValueError("A saída precisa continuar sem badge ou HM")
    ops = props["@list"]
    if (len(ops) != 2 or ops[0].attrs["@code"] != 201 or ops[1].attrs["@code"] != 0
            or ops[0].attrs["@parameters"][:5] != [0, *expected]):
        raise ValueError("O retorno mudou desde a revisão de caminhos: " + name)
    return (event.attrs["@x"], event.attrs["@y"])


def _effect_event(route, side):
    """A future native Whirlpool effect supplies the actual mapped obstacle.

    Its local A page is its real cleared/passable effect. The shore gate
    never sets that switch, plays a fake move, or creates this effect.
    """
    event = _event(route, PROOF + side)
    pages = event.attrs["@pages"]
    if len(pages) != 2:
        raise ValueError("O obstáculo Whirlpool exige páginas efetivas, fechada/aberta")
    closed, opened = (page.attrs for page in pages)
    clear = opened["@condition"].attrs
    before = closed["@condition"].attrs
    globals_ = ("@switch1_valid", "@switch2_valid", "@variable_valid")
    if (closed.get("@through") is not False or not text(closed["@graphic"].attrs["@character_name"])
            or opened.get("@through") is not True or clear.get("@self_switch_valid") is not True
            or text(clear["@self_switch_ch"]) != "A" or any(clear.get(key) for key in globals_)
            or any(before.get(key) for key in (*globals_, "@self_switch_valid"))):
        raise ValueError("O Whirlpool preciso da costa não comprova um bloqueio físico local")
    return event


def build(*, sealed: dict, native_tilesets: list, reviewed_hm: str | None = None,
          registered_hm_moves: dict[str, str] | None = None,
          j14_field_overlay: dict | None = None) -> dict:
    """Keep the four original seals unless real J14 field source is supplied.

    j14_field_overlay must give a reviewed R41 copy with its already mounted
    authored effects, covered assets, and no old-route alias. Nothing in
    this function writes game scripts or sets a live local event switch.
    """
    if sealed.get("ready") is not False or sealed.get("requires_future_whirlpool_binding") is not True:
        raise ValueError("Use apenas o mapa de Whirl em fonte, ainda selado")
    if sealed.get("legendary_enabled") is not False or set(sealed["sealed_routes"]) != SIDES:
        raise ValueError("As quatro entradas devem continuar independentes de Lugia")
    if j14_field_overlay is None or reviewed_hm is None or registered_hm_moves is None:
        return {"maps": {}, "files": {}, "ready": False, "keeps_prior_seals": True,
                "blocked_on": "J14_NATIVE_WHIRLPOOL_AND_VERIFIED_HM_BINDING"}
    if reviewed_hm not in HM or registered_hm_moves.get(reviewed_hm) != "WHIRLPOOL":
        raise ValueError("O HM precisa ensinar Whirlpool de verdade, sem confundir HM06 com Rock Smash")
    route_id, cave_id = IDS[ROUTE41][1], IDS[FIRST][1]
    if (j14_field_overlay.get("ready") is not False
            or j14_field_overlay.get("native_whirlpool_field_source") != "JOHTO_J14_WHIRLPOOL_ROUTE41_V1"
            or j14_field_overlay.get("logical_ids", {}).get(ROUTE41) != route_id):
        raise ValueError("Falta overlay original do campo Whirlpool de J14, comprovado por rota")
    cave = sealed["maps"][cave_id]
    coast = deepcopy(j14_field_overlay["maps"][route_id])
    old_events = _attrs(sealed["maps"][route_id])["@events"]
    new_events = _attrs(coast)["@events"]
    if any(eid not in new_events or serialize(old, EVENT_CLASSES) != serialize(new_events[eid], EVENT_CLASSES)
           for eid, old in old_events.items()):
        raise ValueError("Não substitua nenhum evento da Rota 41 ao acrescentar Whirlpool")
    bindings = {}
    seen_events = set()
    seen_inner = set()
    for side in sorted(SIDES):
        data = sealed["sealed_routes"][side]
        inn = tuple(data["future_inbound"])
        back = tuple(data["native_escape"])
        if (len(inn) != 4 or inn[0] != cave_id or len(back) != 4 or back[0] != route_id
                or inn[-1] not in (2, 4, 6, 8) or back[-1] not in (2, 4, 6, 8)
                or inn[1:3] in seen_inner):
            raise ValueError("Cada boca exige chegada e retorno próprios")
        _floor(cave, native_tilesets, inn[1:3])
        _floor(coast, native_tilesets, back[1:3])
        if any((event.attrs["@x"], event.attrs["@y"]) == back[1:3] for event in new_events.values()):
            raise ValueError("Mantenha as quatro chegadas da saída livres de qualquer evento")
        exit_from = _exact_transfer(cave, PREFIX + side + "_EXIT", back)
        _floor(cave, native_tilesets, exit_from)
        seen_inner.add(inn[1:3])
        gate = _event(coast, PREFIX + side + "_SEALED", data["sealed_event_id"])
        proof = _effect_event(coast, side)
        sid, pid = gate.attrs["@id"], proof.attrs["@id"]
        if sid == pid or {sid, pid} & seen_events:
            raise ValueError("Cada boca precisa de uma identidade de bloqueio inequívoca")
        seen_events.update((sid, pid))
        pages = gate.attrs["@pages"]
        if len(pages) != 1 or pages[0].attrs.get("@trigger") != 0:
            raise ValueError("A guarda externa não pode ganhar um gatilho automático")
        ops = pages[0].attrs["@list"]
        expected = f"BlueJohtoWhirlSeals.closed({route_id},:{side})".encode("ascii")
        if (len(ops) != 2 or ops[0].attrs.get("@code") != 355
                or ops[0].attrs.get("@parameters") != [expected] or ops[1].attrs.get("@code") != 0):
            raise ValueError("Preserve a boca física já selada: " + side)
        ops[0].attrs["@parameters"] = [
            f"BlueJohtoWhirlIslandGuard.enter({route_id},:{side},{sid})".encode("ascii")]
        bindings[side] = [sid, pid, list(inn), list(back), list(exit_from)]
    if set(new_events) - set(old_events) != {row[1] for row in bindings.values()}:
        raise ValueError("O overlay de campo deve acrescentar apenas os quatro efeitos oficiais")
    return {"maps": {route_id: coast}, "files": {}, "ready": False,
            "requires_authoritative_coastal_history": True,
            "runtime": ("JohtoCoastalReturn.rb", "JohtoWhirlIslandGuard.rb"),
            "pending_inert_registration": {"method": "BlueJohtoWhirlIslandGuard.register",
                                           "hm": reviewed_hm, "mouths": bindings},
            "inward_only": True, "legendary_enabled": False}
