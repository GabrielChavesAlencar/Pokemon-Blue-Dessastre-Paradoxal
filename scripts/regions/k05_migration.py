"""Additive K05 migration preparation, contained in a disposable staged pilot."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from audit import json_file, load
from k03e_contract import WARPS
from k04_corridor import published_destinations as rock_slots
from k04_migration import install_verified_aide
from k04_flash import SOURCE_ID as FLASH_MAP, EVENT_ID as FLASH_EVENT
from k05_contract import published_destinations, predecessor_sets
from vermilion_interiors import DOORS
from pilot import EVENT_CLASSES, PILOT_META, write_map


def predecessor_edits(old,new):
    fixed={**rock_slots(),**published_destinations()}
    if (predecessor_sets(new).get(len(old))!=set(old) or
        any(new.get(sid)!=dest for sid,dest in old.items()) or
        any(new.get(sid)!=dest for sid,dest in fixed.items())):
        raise ValueError("K05 predecessor map IDs or scope differ from the exact published append")
    return {152:{18,39,64,72,75,FLASH_MAP},156:{18,FLASH_MAP},160:{FLASH_MAP},165:set()}[len(old)]


def merge_route2(previous,staged,mapping):
    old,new = previous.attrs["@events"],staged.attrs["@events"]
    st = new.get(1)
    if 1 in old or st is None or new.keys() != old.keys() | {1}:
        raise ValueError("K05 cannot change anything except the source-anchored Diglett door")
    dest,x,y,face=WARPS[(18,1)]
    page,=st.attrs["@pages"]
    if (st.attrs["@id"]!=1 or
            page.attrs["@trigger"]!=1 or
            [op.attrs["@parameters"][:5] for op in page.attrs["@list"]
             if op.attrs["@code"]==201] != [[0,mapping[str(dest)],x,y,face]]):
        raise ValueError("K05 reserved Route 2 Diglett door is not the staged source door")
    old[1]=st


def audited_touch_transfer(event, event_id, xy, target, landing):
    # The staged source adapter emits exactly one unconditional native
    # transfer followed by command 0. No arbitrary code, local variable
    # coordinate, direction override, or extra page is accepted as a door.
    if event is None or event.attrs.get("@id") != event_id or [
            event.attrs.get("@x"), event.attrs.get("@y")] != xy:
        raise ValueError("K05 Vermilion source door coordinate or identity differs")
    page, = event.attrs["@pages"]
    ops = [op.attrs for op in page.attrs["@list"]]
    if (page.attrs.get("@trigger") != 1 or [op.get("@code") for op in ops] != [201, 0] or
            ops[0].get("@indent") != 0 or len(ops[0].get("@parameters", ())) != 6 or
            ops[0]["@parameters"][:4] != [0, target, *landing]):
        raise ValueError("K05 Vermilion native transfer differs from the sourced door")


def merge_vermilion(previous, staged, mapping, pilot):
    old, new = previous.attrs["@events"], staged.attrs["@events"]
    door_ids = {door[0] for door in DOORS.values()}
    if len(door_ids) != 4 or old.keys() & door_ids or new.keys() != old.keys() | door_ids:
        raise ValueError("K05 Vermilion changes events other than four unoccupied source doors")
    verified = {}
    for source, (eid, xy, landing, return_id, return_xy, return_landing) in DOORS.items():
        dest = mapping[str(source)]
        event = new[eid]
        audited_touch_transfer(event, eid, xy, dest, landing)
        dest_map = load(pilot / "Data" / f"Map{dest:03}.rxdata")
        audited_touch_transfer(dest_map.attrs["@events"].get(return_id), return_id,
                               return_xy, mapping["64"], return_landing)
        verified[eid] = event
    old.update(verified)


def merge_pre_vermilion_events(sid, previous, staged):
    # These additional source adapters postdate the 152-map release. Only
    # replace their exact slots; all unrelated events stay on the old map.
    allowed = {39:{13,25}, 72:{2}, 75:{15,22,23,26,27}}[sid]
    may_add = {22,23,26,27} if sid==75 else set()
    old, new = previous.attrs["@events"], staged.attrs["@events"]
    if (not allowed <= new.keys() or new.keys() - allowed != old.keys() - allowed or
            not (allowed - may_add) <= old.keys()):
        raise ValueError(f"K05 source-scoped predecessor event IDs differ: {sid}")
    confirmed={}
    for eid in allowed:
        event=new[eid]
        xy=[event.attrs.get(k) for k in ("@x","@y")]
        if event.attrs.get("@id")!=eid or (eid in old and any(
                event.attrs.get(k)!=old[eid].attrs.get(k) for k in ("@x","@y","@name"))):
            raise ValueError(f"K05 predecessor source event moved: {sid}/{eid}")
        pages=event.attrs["@pages"]
        ops=[op.attrs for op in pages[0].attrs["@list"]]
        if sid==39:
            messages={13:"A Equipe Rocket roubou esta casa. Estamos investigando.",
                      25:"Pode passar. A investigação continua."}
            # The side officer only appears after self-switch A. Its native
            # dialogue is on page 2, unlike the front officer on page 1.
            valid=False
            if len(pages)==2:
                visible, hidden = (pages if eid==13 else reversed(pages))
                text = [o.attrs for o in visible.attrs["@list"]]
                silent = [o.attrs for o in hidden.attrs["@list"]]
                first, second = [p.attrs["@condition"].attrs for p in pages]
                valid=([o["@code"] for o in text]==[101,0] and
                       text[0]["@parameters"]==[messages[eid].encode("utf8")] and
                       [o["@code"] for o in silent]==[0] and
                       visible.attrs["@trigger"]==hidden.attrs["@trigger"]==0 and
                       bool(visible.attrs["@graphic"].attrs["@character_name"]) and
                       hidden.attrs["@graphic"].attrs["@character_name"]==b"" and
                       hidden.attrs["@through"] is True and
                       first.get("@self_switch_valid") is False and
                       second.get("@self_switch_valid") is True and
                       second.get("@self_switch_ch")==b"A")
        elif sid==72 or eid==15:
            key=(b"BlueKantoPilot.ss_anne_boarding_allowed?" if sid==72
                 else b"BlueKantoPilot.ss_anne_captain_entry?")
            prior_warps={tuple(o.attrs["@parameters"][:4]) for pp in old[eid].attrs["@pages"]
                         for o in pp.attrs["@list"] if o.attrs["@code"]==201}
            valid=(len(pages)==1 and pages[0].attrs.get("@trigger")==1 and
                   [o["@code"] for o in ops]==[111,201,0,412,0] and
                   ops[0]["@parameters"]==[12,key] and ops[1]["@indent"]==1 and
                   len(ops[1]["@parameters"])==6 and ops[1]["@parameters"][0]==0 and
                   prior_warps=={tuple(ops[1]["@parameters"][:4])})
        else:
            x={22:31,26:32,27:33}.get(eid)
            valid=(len(pages)==2 and (x is None or xy==[x,20]) and
                   pages[0].attrs.get("@trigger")==int(eid!=23) and
                   [o["@code"] for o in ops]==[355,0] and
                   ops[0]["@parameters"]==[b"BlueKantoPilot.ss_anne_rival"] and
                   pages[1].attrs["@condition"].attrs.get("@self_switch_valid") is True and
                   pages[1].attrs["@condition"].attrs.get("@self_switch_ch")==b"A" and
                   [c.attrs["@code"] for c in pages[1].attrs["@list"]]==[0])
        if not valid:
            raise ValueError(f"K05 predecessor source event contract differs: {sid}/{eid}")
        confirmed[eid]=event
    old.update(confirmed)


def prepare(game,pilot,proof):
    """Stage only audited native event edits and byte-copy the other old maps.

    The existing single installer transaction still owns all writes to the
    user's install, including exact rollback of marker, PBS, and compiled data.
    """
    from install_kanto import atomic, digest, legacy_map_identity, recorded_digest, recorded_hashes
    old=proof["maps"]
    new=json_file(pilot/PILOT_META)["maps"]
    allowed=predecessor_edits(old,new)
    hashes=recorded_hashes(proof)
    changes,keep={},{}
    for sid,mid in old.items():
        rel=Path("Data")/f"Map{mid:03}.rxdata"
        prior,rebuilt=game/rel,pilot/rel
        if (not recorded_digest(hashes.get(rel.as_posix())) or any(p.is_symlink() or
                not p.is_file() or not p.resolve().is_relative_to(base.resolve())
                for p,base in ((prior,game),(rebuilt,pilot)))):
            raise ValueError(f"K05 predecessor map ownership missing: {sid}/{mid}")
        legacy_map_identity(game,pilot,rel)
        prior_sha=digest(prior)
        previous,staged=load(prior),load(rebuilt)
        if any(previous.attrs[k]!=staged.attrs[k] for k in ("@width","@height","@data")):
            raise ValueError(f"K05 predecessor geometry differs: {sid}")
        if int(sid) not in allowed:
            if previous.attrs["@events"].keys()!=staged.attrs["@events"].keys():
                raise ValueError(f"K05 predecessor changed existing event IDs: {sid}")
            keep[rel]=prior_sha
        else:
            if int(sid)==18:
                merge_route2(previous,staged,new)
            elif int(sid)==64:
                merge_vermilion(previous,staged,new,pilot)
            elif int(sid) in (39,72,75):
                merge_pre_vermilion_events(int(sid),previous,staged)
            elif int(sid)==FLASH_MAP:
                a,b=previous.attrs["@events"],staged.attrs["@events"]
                if FLASH_EVENT not in b or a.keys()-{FLASH_EVENT}!=b.keys()-{FLASH_EVENT}:
                    raise ValueError("K05 Route 2 gatehouse changes an event other than the Flash aide")
                install_verified_aide(previous,b[FLASH_EVENT])
            changes[rel]=(previous,prior_sha)
    if len(changes)!=len(allowed) or len(keep)+len(changes)!=len(old):
        raise ValueError("K05 did not account for every prior map")
    for rel,h in keep.items():
        raw=(game/rel).read_bytes()
        if sha256(raw).hexdigest()!=h:
            raise ValueError(f"K05 predecessor changed during staging: {rel}")
        atomic(pilot/rel,raw)
    for rel,(prepared,prior_sha) in changes.items():
        if digest(game/rel)!=prior_sha:
            raise ValueError(f"K05 predecessor changed during staging: {rel}")
        write_map(pilot/rel,prepared,EVENT_CLASSES)
        if load(pilot/rel)!=prepared:
            raise ValueError(f"K05 predecessor staged map failed Marshal roundtrip: {rel}")
    if any(digest(pilot/p)!=h for p,h in keep.items()):
        raise ValueError("K05 did not preserve every unchanged predecessor map byte-for-byte")
    return keep,set(changes)
