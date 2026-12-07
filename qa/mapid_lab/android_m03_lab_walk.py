"""Disposable first Lab walk; same guest, no save or battle, and no retries."""
from time import monotonic, sleep
import os

from qa.mapid_lab.android_m03_fixture_visual import FLOOR, RED, TREE, FixtureVisual
from qa.mapid_lab.android_m03_fixture_facing import FacingWitness
from qa.mapid_lab.android_m03_guarded_lab_start import (
    StageRefused, _Guest, _assets, _gate, _install_root, _need,
)
from qa.mapid_lab.android_m03_lab_route_state import Capture, Expected, LabRoute, _layout


class RouteInput(_Guest):
    def bounded_input(self, code, duration):
        _need((code,duration) in {(22,180),(22,360),(66,180),(19,180)}, "not a Lab walk key")
        _need(len(self.attempted_keys)<51, "outside bounded route")
        self.pristine()
        self.focus()
        self.attempted_keys.append((code,duration))
        self.sh("input","keyboard","keyevent","--duration",str(duration),str(code))


def walk(adb, root, termux_receipt, spawn):
    _gate(os.environ, adb)
    _need(os.getenv("M03_ALLOW_DISPOSABLE_LAB_WALK")=="yes" and
          (spawn.x,spawn.y)==(10,6), "requires completed same-session Lab entrance")
    nonce=_install_root(root,termux_receipt)
    assets=_assets("m03-lab-input-assets",[(p[0],p[3]) for p in (TREE,RED,FLOOR)])
    fixture=FixtureVisual(*assets)
    facing=FacingWitness(assets[1])
    guest=RouteInput(adb,root,nonce)
    guest.identify()
    view=spawn.calibrated_viewport
    serial=0
    deadline=monotonic()+360

    def pair(expected):
        nonlocal serial
        before=None
        for _ in range(12):
            _need(monotonic()<deadline,"Lab route time budget exhausted")
            sleep(.24)
            png=guest.frame()
            serial+=1
            observed=fixture.observe(png,view)
            if observed is None or not expected(observed):
                before=None
                continue
            cap=Capture(serial,observed)
            if before and cap.fixture==before[1].fixture:
                return before,(png,cap)
            before=(png,cap)
        raise StageRefused("no stable witnessed landing or step; inputs stopped")

    earlier,now=pair(lambda ob:_layout(ob,0,10))
    state=LabRoute.start(earlier[1],now[1])
    for _ in range(49):
        action=state.expected()
        if action is Expected.AT_TREE_TILE:
            break
        _need(monotonic()<deadline,"route time budget exhausted")
        index,x=state.crossed_doors,state.x
        if action is Expected.EAST_DOOR:
            _need(facing.proves_pair(earlier[0],now[0],view,earlier[1].fixture,now[1].fixture,expected=6),
                  "east-facing door interaction not corroborated")
            guest.bounded_input(66,180)
            earlier,now=pair(lambda ob:_layout(ob,index+1,3))
            state=state.observe_next(action,earlier[1],now[1],east_facing_verified=True)
            print(f"M03_LAB_DOOR_LANDING sequence={state.crossed_doors} x=3 y=6 numeric_map=false",flush=True)
        else:
            stride=2 if 1<=index<=5 and 3<=x<=9 else 1
            guest.bounded_input(22,360 if stride==2 else 180)
            allowed=tuple(range(x+1,x+stride+1))
            earlier,now=pair(lambda ob:ob.x in allowed and _layout(ob,index,ob.x))
            state=state.observe_next(action,earlier[1],now[1],max_step=stride)
    _need(state.expected() is Expected.AT_TREE_TILE and state.crossed_doors==6 and state.steps==43,
          "expected all six isolated doors and known final geometry")
    print(f"M03_LAB_SIX_DOORS_AND_TREE_TILE_OK doors=6 steps={state.steps} inputs={len(guest.attempted_keys)} x=5 y=6 numeric_map_not_asserted=true save=false",flush=True)
    # Optional separate future phase would turn facing north and press USE,
    # but geometry cannot prove persistence. Leave tree and save untouched.
    guest.pristine()
    return state
