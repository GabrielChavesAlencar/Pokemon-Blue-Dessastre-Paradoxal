"""Bind authenticated opening actors to an already verified disposable Windows overlay.

This is not the installer and never writes the compiler readiness flags. Output consists
only of source map bytes and the exact authorized source PBS and Ruby prerequistes.
"""
from copy import deepcopy
from hashlib import sha1, sha256
from pathlib import Path

from server.ruby_marshal import loads
from scripts.regions.stage import serialize
from scripts.mapid_windows.deployment import all_parents, need, plain
from qa.mapid_lab.kalos_windows_r04_r06_candidate_join import passable, portal

# Source check uses exact committed blob identity, not matching nearby code.
PINNED = {
    "scripts/regions/KalosOpeningStory.rb": "c068b45564836a16d4d8245a804c90b5de80c44f",
    "scripts/regions/KalosOpeningBattle.rb": "f77c7d0df392dd8f4fc04064eebb50ce28519ffc",
    "scripts/regions/KalosPostViola.rb": "fe7eb9c263ed0870ee0e06e5c4ab940483c1644b",
    "scripts/regions/kalos_opening_battle_data.py": "3e3a2120177099514575a19fc05cc8a25c0076d9",
    "scripts/regions/kalos_post_viola.py": "3358ed59b3b4f3acc905540b22e242b3b123b976",
}
GYM_APPROVED_VISUAL = "93cd613f34be523cf1267010cee2f73a9b9e04effc504ba71cb88ed74c5994cf"
APPROVED_GYM_MASK = [32,33,34,35,36,55,56,57,58,59,78,79,80,81,82,101,102,103,104,105,119,120,121,122,123,124,125,126,127,128,129,130,131,132,133,142,143,144,145,146,147,148,149,150,151,152,153,154,155,156,165,166,167,168,169,170,171,172,173,174,175,176,177,178,179,188,189,190,194,195,196,200,201,202,211,212,213,214,215,216,217,218,219,220,221,222,223,224,225,234,235,236,237,238,239,240,241,242,243,244,245,246,247,248,257,258,259,263,264,265,269,270,271,280,281,282,283,284,285,286,287,288,289,290,291,292,293,294,303,304,305,306,307,308,309,310,311,312,313,314,315,316,317,326,327,328,329,330,331,332,333,334,335,336,337,338,339,340,355,356,357,378,379,380,401,402,403,424,425,426,447,448,449]
LEGACY_IDS = tuple(range(5000, 5011))
TARGETS = {5001: "TERREO", 5004: "AQUACORDE", 5010: "GINASIO"}
EXPECTED = {5001: {101: "BlueKalosOpening.mother"},
            5004: {101: "BlueKalosOpening.aquacorde_plaza", 102: "BlueKalosOpening.aquacorde_heal",
                  103: "BlueKalosOpening.supply_shop(:POKEBALL)",
                  104: "BlueKalosOpening.supply_shop(:POTION)"},
            5010: {201: "BlueKalosOpeningBattle.trainer(:David)",
                  202: "BlueKalosOpeningBattle.trainer(:Zachary)",
                  203: "BlueKalosOpeningBattle.trainer(:Charlotte)",
                  211: "BlueKalosOpeningBattle.viola"}}


def blob_id(data):
    return sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()


def stage_prerequisites(scratch, game, pinned, legacy, palettes):
    import kalos_opening_bundle as bundle
    import kalos_opening_story_events as story
    import kalos_opening_battle_data as battles
    for mod in (bundle,story,battles):
        need(all_parents(Path(mod.__file__)).resolve().is_relative_to(pinned),
             "Opening callback provenance module escaped")
    for rel, exact in PINNED.items():
        raw=plain(pinned/rel).read_bytes()
        # Source recipe acquired via Windows Git may translate LF to CRLF; the
        # attested scripts and manifest are restored to their exact Git bytes.
        need(blob_id(raw.replace(b"\r\n",b"\n"))==exact,"Opening source blob differs: "+rel)
    source = {mid: loads(legacy[f"Data/Map{mid}.rxdata"]) for mid in LEGACY_IDS}
    gym=source[5010]
    need((gym.attrs["@width"],gym.attrs["@height"])==(23,20) and
         sorted(x+23*y for x,y in dry(gym,palettes))==APPROVED_GYM_MASK,
         "Exact Win991 Map5010 dry mask differs from approved Gym V1; refuse actor projection")
    e, door, _, landing=portal(gym,5008)
    e_rev, exterior, _, reverse=portal(source[5008],5010)
    need(e==1 and (door.attrs["@x"],door.attrs["@y"])==(11,19) and landing[2:4]==[25,6] and
         (exterior.attrs["@x"],exterior.attrs["@y"])==(25,5) and reverse[2:4]==[11,18],
         "The approved gym's reciprocal legacy entrance has another owner")
    # The already-approved R04 QA receipt used this exact installed
    # Decades event marker. It is a placeholder, not the released NPC sprite.
    marker=bundle.story_sprite(game,"Object ball")
    marker_bytes=plain(game/f"Graphics/Characters/{marker}.png").read_bytes()
    need(sha256(marker_bytes).hexdigest()=="749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d",
         "Pinned approved R04 QA marker not present in the same recipe")
    fragments=battles.trainer_pbs_fragments(game)
    need(set(fragments)=={"PBS/trainers_kalos_opening.txt","PBS/trainer_types_kalos_opening.txt",
                         "KalosOpeningBattle.rb"},"Unexpected authored opening PBS files")
    trainer=fragments["PBS/trainers_kalos_opening.txt"].decode()
    exact=("[BLUE_KALOS_VIOLA,Viola,0]\nLoseText = Fantástico!\n"
           "Pokemon = SURSKIT,10\n    Gender = female\n    AbilityIndex = 0\n"
           "    Moves = QUICKATTACK,BUBBLE,WATERSPORT\n"
           "Pokemon = VIVILLON,12\n    Gender = female\n    AbilityIndex = 0\n"
           "    Moves = HARDEN,INFESTATION,TACKLE\n")
    need(trainer.count("[BLUE_KALOS_VIOLA,Viola,0]")==1 and trainer.endswith(exact),
         "Authored Viola PBS changed")
    db={p.name:plain(p).read_bytes() for p in (game/"PBS").iterdir()
        if p.is_file() and p.suffix.lower()==".txt" and p.stem.lower().startswith(("trainers","trainer_types"))}
    need(not any(b"BLUE_KALOS_VIOLA" in raw or b"BLUE_KALOS_OPENING_TRAINER" in raw for raw in db.values()),
         "Cannot shadow an existing trainer record")
    for filename in ("KalosOpeningStory.rb","KalosOpeningBattle.rb","KalosPostViola.rb"):
        rel="scripts/regions/"+filename
        authored=plain(pinned/rel).read_bytes().replace(b"\r\n",b"\n")
        if filename in fragments:
            need(fragments[filename].replace(b"\r\n",b"\n")==authored,"Builder did not read pinned battle provider")
        fragments[filename]=authored
    friends = {k for k in ("CHESPIN","FENNEKIN","FROAKIE")
               if k in battles.catalogue(game,"pokemon")}
    need(len(friends)==3,"Native PBS lacks an Aquacorde starter definition")

    projected={}
    total = 0
    for mid, obj in source.items():
        ports=[]
        for eid,v in obj.attrs["@events"].items():
            destination=transfers(v)
            need(len(destination)==1,"Legacy opening has a non-owned or mixed door event")
            n=destination[0]
            need(n in source,"Opening door no longer belongs to the 11-map graph")
            _,_,_,reciprocal=portal(source[n],mid)
            trigger=[v.attrs["@x"],v.attrs["@y"]]
            standing=reciprocal[2:4]
            ports.append({"trigger":trigger,"standing":standing})
        total+=len(ports)
        if mid not in TARGETS:
            continue
        result=deepcopy(obj)
        fn=battles.bind_battles if mid==5010 else story.bind_story
        fn(result,TARGETS[mid],dry(obj,palettes),ports,marker)
        ev=result.attrs["@events"]
        removed={eid:ev.pop(eid) for eid in EXPECTED[mid]}
        need(result==obj,"An opening callback changed a legacy door or terrain")
        for eid,event in removed.items():
            expected=EXPECTED[mid][eid].encode()
            pages=event.attrs["@pages"]
            p=pages[0]
            cmds=p.attrs["@list"]
            need(event.attrs["@id"]==eid and len(pages)==1 and p.attrs["@trigger"]==0 and
                 [(c.attrs["@code"],c.attrs["@parameters"]) for c in cmds]==[(355,[expected]),(0,[])],
                 "Unexpected actor callback or added transfer")
            ev[eid]=event
        if mid==5010:
            v=ev[211]
            need(v.attrs["@name"]==b"KALOS_VIOLA" and [v.attrs["@x"],v.attrs["@y"]]==[11,2],
                 "Viola no longer owns e211")
        blob=serialize(result,bundle.EVENT_CLASSES)
        need(loads(blob)==result,"Opening actor map failed lossless round-trip")
        projected[f"Data/Map{mid}.rxdata"]=blob
    need(total==20 and len(projected)==3,"Opening source changed the exact twenty-door graph")
    need(not (game/"Data/blue-kalos-opening-battle-ready.txt").exists() and
         not (game/"Data/blue-kalos-post-viola-ready.txt").exists(),
         "Source-only assembly cannot advertise compiled battles")
    sidecar=all_parents(scratch/"kalos-r04-viola-source")
    sidecar.mkdir()
    for rel, data in fragments.items():
        to=all_parents(sidecar/rel)
        to.parent.mkdir(exist_ok=True)
        with to.open("xb") as out:
            out.write(data)
        need(to.read_bytes()==data,"Detached R04 prerequisite read-back failed")
    return projected, {"gym_approved_visual_sha256":GYM_APPROVED_VISUAL,
                       "pbs":{path:sha256(fr).hexdigest() for path,fr in fragments.items()},
                       "actor_slots":{str(mid):sorted(ev) for mid,ev in EXPECTED.items()},
                       "qa_marker":"Object ball", "player_facing_sprites_ready":False,
                       "opened_routes_after_mount":[], "battle_ready":False}


def transfers(event):
    return [cmd.attrs["@parameters"][1] for page in event.attrs["@pages"]
            for cmd in page.attrs["@list"] if cmd.attrs["@code"]==201]


def dry(obj, pal):
    return {(x,y) for y in range(obj.attrs["@height"]) for x in range(obj.attrs["@width"])
            if passable(obj,pal,(x,y))}
