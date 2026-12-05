"""Unindexed QA draft: accept plate touches only from the marked tiles.

No MapID, serialized event, save, native handler or live transfer.
"""
from dataclasses import dataclass, replace
import json

from source_inventory import require
from un03_striaton_gym_floorplan import (
    COUNTER, ENTRY, GUIDE_TALK, LEADER_TALK, PLATE_TYPES, ROOMS, tile_open, walk
)

@dataclass(frozen=True)
class RoomRun:
    position: tuple=ENTRY
    solved: int=0
    guide_seen: bool=False
    ended: bool=False

def move(state, delta):
    require(delta in ((1,0),(-1,0),(0,1),(0,-1)), "must be a single cardinal step")
    if state.ended:
        return state
    goal=tuple(p+d for p,d in zip(state.position,delta))
    if not tile_open(goal,state.solved):
        return state
    solved=state.solved
    if solved<len(ROOMS):
        room=ROOMS[solved]
        selected=dict(zip(room.plates,PLATE_TYPES)).get(goal)
        solved+=int(selected==COUNTER[room.curtain])
    return replace(state,position=goal,solved=solved)

def action(state,name):
    if state.ended:
        return state
    if name=="guide" and state.position==GUIDE_TALK:
        return replace(state,guide_seen=True)
    if name=="leave" and state.position==ENTRY:
        return replace(state,ended=True)
    return state

def can_challenge(state):
    return not state.ended and state.solved==len(ROOMS) and state.position==LEADER_TALK

def route(state,target,forbid=()):
    pending=[(state, ())]
    seen={state}
    for candidate,steps in pending:
        if candidate.position==target:
            return candidate,steps
        for delta in ((1,0),(-1,0),(0,1),(0,-1)):
            nxt=move(candidate,delta)
            if nxt not in seen and nxt.position not in forbid:
                seen.add(nxt)
                pending.append((nxt,steps+(delta,)))
    return None

def prove():
    start=RoomRun()
    first=ROOMS[0].plates[1]
    second=ROOMS[1].plates[2]
    require(route(start,LEADER_TALK,(first,second)) is None and route(start,second,(first,)) is None,
            "failing to solve the current room allowed bypass")
    early=action(start,"leave")
    require(early.ended and move(early,(0,-1))==early and not can_challenge(early),
            "locked state must still allow leaving")
    guided,length1=route(start,GUIDE_TALK,(first,second))
    guided=action(guided,"guide")
    wrong,wrong_steps=route(guided,ROOMS[0].plates[0],(first,second))
    require(guided.guide_seen and wrong.solved==0 and not can_challenge(wrong),"wrong first plate gave progress")
    state,leg1=route(wrong,first,(second,))
    require(state.solved==1 and not can_challenge(state) and route(state,LEADER_TALK,(second,)) is None,
            "one curtain cannot admit a challenge")
    wrong2,wrong_steps2=route(state,ROOMS[1].plates[0],(second,))
    require(wrong2.solved==1 and not can_challenge(wrong2),"wrong second plate gave progress")
    state,leg2=route(wrong2,second)
    require(state.solved==2 and not can_challenge(state),"challenge offered at the plate")
    leader,approach=route(state,LEADER_TALK)
    require(can_challenge(leader),"both plates did not open the challenge square")
    returned,exit_steps=route(leader,ENTRY)
    require(len(exit_steps)==walk(LEADER_TALK,ENTRY,2)==24 and action(returned,"leave").ended,
            "return path must stay free after puzzle and challenge")
    return {"correct_order":["WATER","GRASS"],"guide_optional":True,
            "wrong_plates_rejected":2,"remote_leader_rejected":True,
            "return_steps":len(exit_steps),"path_lengths":[len(seq) for seq in
                (length1,wrong_steps,leg1,wrong_steps2,leg2,approach)],
            "native_events":0,"maps_mounted":0,"native_tested":False,"can_install":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN03_GYM_PLATE_TOUCH_DRAFT_ONLY",json.dumps(prove(),sort_keys=True))
