"""Bind the J13 cure only to the already authored Olivine lantern room."""
from __future__ import annotations

from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME
from johto_national_park import _attrs
from johto_olivine_lighthouse import FOYER, LANTERN, PREFIX
from johto_olivine_lighthouse_climb import FLOORS
from server.ruby_marshal import text


def _single_event(room, name, expected):
    hits = [event for event in _attrs(room)["@events"].values()
            if text(event.attrs.get("@name")) == name]
    if len(hits) != 1:
        raise ValueError("Farol com evento ambíguo ou ausente: " + name)
    event = hits[0]
    pages = event.attrs.get("@pages")
    if not isinstance(pages, list) or len(pages) != 1:
        raise ValueError("Não substitua as páginas já existentes de " + name)
    page = pages[0]
    ops = page.attrs.get("@list")
    if (not isinstance(ops, list) or len(ops) != 2 or ops[0].attrs.get("@code") != 355
            or ops[1].attrs.get("@code") != 0 or page.attrs.get("@trigger") != 0
            or ops[0].attrs.get("@parameters") != [expected.encode("ascii")]):
        raise ValueError("O comportamento original do evento não corresponde: " + name)
    return event, ops[0]


def _clarify_cure_page(room, mid, recovered_sprite):
    amphy, a = _single_event(room, PREFIX + "AMPHAROS", f"BlueJohtoOlivineLighthouse.ampharos({mid})")
    _, j = _single_event(room, PREFIX + "JASMINE", f"BlueJohtoOlivineLighthouse.jasmine({mid})")
    _, b = _single_event(room, PREFIX + "LOG", f"BlueJohtoOlivineLighthouse.log({mid})")
    if type(amphy.attrs.get("@id")) is not int or amphy.attrs["@id"] <= 0:
        raise ValueError("O evento de Amphy já criado deve ter identidade nativa")
    eid = amphy.attrs["@id"]
    for command, entry in ((a, "amphy"), (j, "jasmine"), (b, "log")):
        command.attrs["@parameters"] = [f"BlueJohtoAmphyCure.{entry}({mid},{eid})".encode("ascii")]
    awake = event_page(script=f"BlueJohtoAmphyCure.amphy({mid},{eid})", sprite=recovered_sprite)
    awake.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    amphy.attrs["@pages"].append(awake)
    return eid


def build(*, lighthouse: dict, recovered_sprite: str, approved_character_names: frozenset[str]) -> dict:
    """Preserve all city/stair/event IDs and change only the three interactions.

    The additional conditional page is presentation only. The runtime save
    ledger, not sprite/door self-switches, is the authoritative cure state.
    """
    if (not isinstance(recovered_sprite, str) or not ART_NAME.fullmatch(recovered_sprite)
            or recovered_sprite not in approved_character_names):
        raise ValueError("A aparência de Amphy recuperada exige arte nativa aprovada")
    if lighthouse.get("ready") is not False:
        raise ValueError("Use somente a composição fonte do Farol ainda não instalada")
    maps, ids = lighthouse["maps"], lighthouse["logical_ids"]
    roles = {FOYER, LANTERN, *FLOORS.values()}
    known = {ids.get(key) for key in roles}
    if (len(known) != len(roles) or any(type(mid) is not int for mid in known)
            or not known <= set(maps)):
        raise ValueError("A cura precisa preservar os seis andares montados em fonte")
    mid = ids[LANTERN]
    room = deepcopy(maps[mid])
    _clarify_cure_page(room, mid, recovered_sprite)
    return {"maps": {mid: room}, "files": {}, "logical_ids": {LANTERN: mid},
            "runtime": ("JohtoOlivineLighthouse.rb", "JohtoCianwoodPharmacy.rb",
                        "JohtoCoastalReturn.rb", "JohtoAmphyCure.rb"),
            "preserves_jasmine_location": True, "ready": False}
