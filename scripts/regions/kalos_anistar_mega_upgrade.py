"""Opt-in Sycamore consultation at the isolated native Anistar sundial."""
from pathlib import Path

from build_johto_events import event_page, ruby

RUNTIME = "KalosAnistarMegaUpgrade.rb"
AREA = "ANISTAR_RELOGIO"
POSITION = (18, 13)
EVENT_ID = 6801


def bind(obj, area, walkable, ports, marker):
    if area != AREA:
        return []
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    x, y = POSITION
    adjacent = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
    if (EVENT_ID in events or POSITION in taken or POSITION not in walkable
            or not adjacent & (walkable - taken)):
        raise ValueError("Sycamore não está acessível no relógio isolado de Anistar.")
    name = b"KALOS_ANISTAR_MEGARING_CONSULT"
    events[EVENT_ID] = ruby("RPG::Event", id=EVENT_ID, x=x, y=y, name=name,
                            pages=[event_page(script="BlueKalosAnistarMegaUpgrade.consult(get_self)",
                                              sprite=marker)])
    return [{"event": EVENT_ID, "tile": POSITION, "name": name.decode("ascii")}]


def fragments():
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
