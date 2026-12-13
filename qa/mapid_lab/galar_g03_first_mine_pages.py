"""Compose native-format Action pages over the authenticated post-ceremony maps.

This module does not bind the runtime adapter, make doors passable, write game
files, create a production connection, or invent a scene/encounter position.
"""
from hashlib import sha256

MAPS={"city":7002,"r03":7013,"mine":7026,"r04":7014,"turffield":7003}
PAIR={
    "motostoke_to_r03":("city",7350,(0,13),(1,13),4,"r03_to_motostoke"),
    "r03_to_motostoke":("r03",7351,(57,28),(56,28),6,"motostoke_to_r03"),
    "r03_to_mine":("r03",7352,(19,0),(19,1),8,"mine_to_r03"),
    "mine_to_r03":("mine",7353,(32,44),(32,43),2,"r03_to_mine"),
    "mine_to_r04":("mine",7354,(16,0),(16,1),8,"r04_to_mine"),
    "r04_to_mine":("r04",7355,(35,35),(35,34),2,"mine_to_r04"),
    "r04_to_turffield":("r04",7356,(25,0),(25,1),8,"turffield_to_r04"),
    "turffield_to_r04":("turffield",7357,(26,45),(26,44),2,"r04_to_turffield"),
}
FACING={2:8,8:2,4:6,6:4}
ACTORS={"route3_sonia":("r03",7358),"first_mine_bede":("mine",7359)}

def compose(pages,check,probe,actor_probe,raw,roles,archived_maps,actors,*,staged_actor_subset=False):
    check(set(raw)==set(roles)==set(archived_maps)==set(MAPS),"incomplete signed Galar corridor")
    # An audited structural run may stage Bede without inventing Sonia's
    # location. Native callers retain strict complete-cast mode by default.
    expected={"first_mine_bede"} if staged_actor_subset else set(ACTORS)
    check(set(actors)==expected,"explicit signed actor contacts required")
    for role,mid in MAPS.items():
        row=archived_maps[role]
        # Trusted input must be selected by SHA, not computed from the
        # candidate being authenticated. Caller must supply signed prior proof.
        check(row["id"]==mid and row["map_hash"]==sha256(raw[role]).hexdigest(),
              "map contract mismatch: "+role)
    out={role:{} for role in MAPS}
    occupied={role:set() for role in MAPS}
    for token,(role,event,cap,stand,face,back) in PAIR.items():
        target,_,_,arrival,look,reverse=PAIR[back]
        check(token==reverse and target!=role and cap not in occupied[role],"invalid reciprocal Action seam")
        probe(raw[role],roles[role],cap,stand,face)
        gate=("defined?(BlueGalarFirstMineNative) && BlueGalarFirstMineNative.authorize(:%s,self)"%token).encode()
        out[role][event]=pages.action(event,*cap,"GALAR_G03_"+token.upper(),[
            pages.cmd(111,0,12,gate),
            pages.cmd(201,1,0,MAPS[target],*arrival,FACING[look],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        occupied[role].update((cap,stand))
    for token in sorted(actors):
        role,event=ACTORS[token]
        at,stand,face,sprite=actors[token]
        check(at not in occupied[role] and stand not in occupied[role] and
              isinstance(sprite,str) and bool(sprite) and not any(c in sprite for c in ("/","\\","..")),
              "actor overlaps a signed door, peer stance or unsafe sprite name")
        if token=="first_mine_bede":
            check(stand==(16,4),"Bede stand differs from approved projection")
        check(actor_probe(raw[role],roles[role],at,stand,face),"actor is not on reachable dry geometry: "+token)
        body=("BlueGalarFirstMineNative.talk(:%s,self) if defined?(BlueGalarFirstMineNative)"%token).encode()
        out[role][event]=pages.action(event,*at,"GALAR_G03_"+token.upper(),
            [pages.cmd(355,0,body),pages.cmd(0,0)],sprite)
        occupied[role].update((at,stand))
    return out
