"""Source-only registration proposal for Elm's post-Glacier handoff."""
from __future__ import annotations

import re

from johto_ecruteak_approach import _named_commands
from johto_jasmine_residence import _map_event
from johto_pryce_gym import PREFIX, SYMBOL
from server.ruby_marshal import text

ELM_LAB = "JOHTO_NEW_BARK_ELM_LAB"
NAMES = frozenset(("Elm", "Professor Elm", "Prof. Elm"))


def prepare(*, pryce: dict, elm_stage_row: dict | None = None, phone_contact_name: str | None = None,
            reviewed_physical_map_ids: frozenset[int] = frozenset()) -> dict:
    """Never change maps, radio or Pokégear data. Without Elm metadata use local."""
    if pryce.get("ready") is not False or SYMBOL not in pryce["logical_ids"]:
        raise ValueError("Use o Ginásio de Pryce em fonte, sem instalação")
    mid = pryce["logical_ids"][SYMBOL]
    if type(mid) is not int or pryce["pending_registration"].get("map") != mid:
        raise ValueError("Preserve o ginásio e a identidade de território de Pryce")
    room = pryce["maps"][mid]
    actor = _map_event(room, PREFIX + "PRYCE")
    ops = _named_commands(room, PREFIX + "PRYCE", 355)
    if (type(actor.attrs.get("@id")) is not int or len(ops) != 1 or len(ops[0]) != 1
            or not re.fullmatch(rf"BlueJohtoPryce\.battle\({mid},:TM[A-Z0-9_]{{1,35}}\)", text(ops[0][0]))):
        raise ValueError("O recado deve sair somente do evento real de Pryce")
    contact = None
    if elm_stage_row is not None and phone_contact_name is not None:
        lab = elm_stage_row.get("destination_id")
        if (elm_stage_row.get("symbol") != ELM_LAB or type(lab) is not int or not 1 <= lab <= 999
                or lab not in reviewed_physical_map_ids or lab == mid or phone_contact_name not in NAMES):
            raise ValueError("Para usar ligação, forneça a identidade original revisada do laboratório/contato de Elm")
        contact = [lab, phone_contact_name]
    elif elm_stage_row is not None or phone_contact_name is not None:
        raise ValueError("Forneça os dois elementos do telefone, ou nenhum para o recado local")
    return {"maps": {}, "files": {}, "ready": False, "runtime": ("JohtoPryce.rb", "JohtoElmRelay.rb"),
            "pending_registration": {"method": "BlueJohtoElmRelay.register", "gym": mid,
                                     "pryce_event": actor.attrs["@id"], "approved_elm_phone_contact": contact},
            "changes_goldenrod_maps_or_occupation": False}
