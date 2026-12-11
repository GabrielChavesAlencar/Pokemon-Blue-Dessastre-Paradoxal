"""Play the authenticated next Kalos segment with the existing keyboard driver."""
from pathlib import Path
import json
import os
import time

from qa.mapid_lab.kalos_windows_r04_r06_candidate_join import portal
from qa.mapid_lab.kanto_reindexed_continue import physical_key
from qa.mapid_lab.kanto_native_opening import Opening
from qa.mapid_lab.kalos_windows_fight_cursor import next_step
from scripts.mapid_windows.deployment import need,plain
from server.ruby_marshal import loads


class SycamoreCommands:
    """Map only battle proof names to an independent phase; reuse physical keys."""
    def __init__(self,opening,phase="sycamore"):
        self.opening=opening
        self.phase=phase

    def __getattr__(self,key):
        return getattr(self.opening,key)

    def checkpoint(self,key,**kw):
        return self.opening.checkpoint(("sycamore_" if self.phase=="sycamore" else "")+key,**kw)

    def cue(self,key):
        if self.phase=="sycamore" and self.opening.cue("sycamore_froakie_stop_seed"):
            state=self.opening.checkpoint("sycamore_froakie_stop_seed")
            for tap in sorted(self.opening.proof.glob("froakie_sycamore_tactic_*.txt")):
                receipt=self.opening.cue(tap.stem)
                if receipt:
                    print("MAPID_WINDOWS_KALOS_FROAKIE_SYCAMORE_TACTIC",tap.stem,receipt,flush=True)
            print("MAPID_WINDOWS_KALOS_FROAKIE_NATIVE_SEED_STOP",state,"r05=closed r06=closed",flush=True)
            raise RuntimeError("Observed Leech Seed puts trial outside its authorized viable plan")
        return self.opening.cue(("sycamore_" if self.phase=="sycamore" else "")+key)

    def use_tackle(self,turn):
        target=int(self.checkpoint(f"battle_attack_{turn}"))
        marked=(self.checkpoint(f"fight_occupied_{turn}") if self.phase=="sycamore" else
                self.opening.checkpoint(f"viola_fight_occupied_{turn}"))
        slots=tuple(map(int,marked.split("|")))
        root=self.opening.proof
        prefix=f"{self.phase}_fight_cursor_{turn:02d}_"

        def observe_after(last):
            deadline=time.monotonic()+9
            while time.monotonic()<deadline:
                self.opening.check_process()
                witnessed=[]
                for file in root.glob(prefix+"*.txt"):
                    ordinal=file.stem[len(prefix):]
                    if not ordinal.isdecimal() or int(ordinal)<=last:
                        continue
                    seen=self.opening.cue(file.stem)
                    if seen is not None and seen.isdecimal():
                        witnessed.append((int(ordinal),int(seen)))
                if witnessed:
                    return max(witnessed)
                time.sleep(.055)
            raise RuntimeError(f"No new authenticated Fight cursor at turn {turn}; target={target}, slots={slots}")

        seq=-1
        for _ in range(7):
            seq,cursor=observe_after(seq)
            key=next_step(cursor,target,slots)
            print("MAPID_WINDOWS_KALOS_R05_NATIVE_MOVE_CURSOR",turn,seq,cursor,target,slots,flush=True)
            if key is None:
                # A fresh actual widget observation, not a previously seen index.
                self.opening.press()
                return
            self.opening.press(key,duration=.13)
        raise RuntimeError(f"Physical Fight cursor did not reach its occupied slot: turn {turn}, target={target}, slots={slots}")

    def play(self):
        if self.phase!="sycamore" or os.getenv("BLUE_KALOS_FROAKIE_SECOND_POTION")!="1":
            return Opening.play_rival(self)
        self.opening.checkpoint("froakie_passive_bound",seconds=30,advance=True)
        deadline=time.monotonic()+185
        turn=1
        variation=None
        while time.monotonic()<deadline:
            bad=self.opening.cue("froakie_passive_unavailable")
            if bad:
                print("MAPID_WINDOWS_KALOS_FROAKIE_PASSIVE_UNATTRIBUTED",bad,flush=True)
                raise RuntimeError("Native damage observer refused attribution")
            verdict=self.cue("rival_return")
            if verdict is not None:
                need(variation is None or self.opening.cue("froakie_second_native_heal"),
                     "The owned second Potion did not apply")
                return self.checkpoint("rival_return")
            self.check_process()
            value=self.cue(f"battle_turn_{turn}")
            if value is None:
                self.press()
            else:
                hp,total,potions,menu=map(int,value.split(","))
                need(variation is None or self.opening.cue("froakie_second_native_heal"),
                     "Second-Potion application not attested before next visible turn")
                state=self.opening.cue(f"froakie_second_window_{turn}")
                if state:
                    reported,maximum,foe,foe_max,seed,owned=map(int,state.split(","))
                    proven=(total==24 and 14<=hp<=16 and 9<=foe<=11)
                    robust=(os.getenv("BLUE_MAPID_R06_WALK")=="1" and total in (23,24) and 14<=hp<=16 and 9<=foe<=12)
                    need((reported,maximum,owned)==(hp,total,potions) and (proven or robust) and
                         foe_max==17 and seed==-1 and owned==2 and variation is None,
                         "The one Potion exception did not match the live junction")
                    variation=turn
                    print("MAPID_WINDOWS_KALOS_FROAKIE_SECOND_POTION_WINDOW",turn,state,flush=True)
                use_potion=(hp*2<=total and potions>0) or bool(state)
                print(f"MAPID_QA_KANTO_RIVAL_TURN {turn} hp={hp}/{total} potions={potions} use_potion={int(use_potion)}",flush=True)
                target=int(use_potion)
                self.checkpoint(f"battle_cursor_{turn}_{menu}",seconds=10)
                if menu!=target:
                    for _ in range(3):
                        self.press(6 if use_potion else 4,duration=.23)
                        if self.cue(f"battle_cursor_{turn}_{target}") is not None:
                            break
                    self.checkpoint(f"battle_cursor_{turn}_{target}",seconds=6)
                self.press()
                need(self.checkpoint(f"battle_selected_{turn}")==str(target),"Wrong visible native command")
                if use_potion:
                    need(self.checkpoint(f"battle_item_{turn}",seconds=12)=="POTION","Wrong visible native item")
                    time.sleep(.5)
                    self.press()
                else:
                    self.use_tackle(turn)
                turn+=1
            time.sleep(.36)
        raise RuntimeError("Native rival battle exceeded its input budget")


def buy_one_potion(opening,job,pid,game,visit):
    tag=lambda name: f"{name}_v{visit}"
    opening.walk_to(5004,104,"use")
    cursor=tag("r05_potion_top_buy")
    need(opening.checkpoint(tag("r05_potion_shop"),seconds=18)=="5004,104","Wrong seller or wrong location")
    start=time.monotonic()+27
    nudged=False
    while time.monotonic()<start and opening.cue(cursor) is None and opening.cue(tag("r05_potion_stock_visible")) is None:
        opening.check_process()
        if opening.cue(tag("r05_potion_top_waiting")) and not nudged:
            physical_key(job,pid,game,opening.slot,vk=0x20,scancode=0x39,duration=.18,
                         accepted=lambda:opening.cue(cursor) is not None)
            nudged=True
        time.sleep(.08)
    if opening.cue(tag("r05_potion_stock_visible")) is None:
        need(opening.checkpoint(cursor,seconds=8)=="0","Exact native Buy selection did not appear")
        opening.press()
    need(opening.checkpoint(tag("r05_potion_stock_visible"),seconds=25)=="POTION","The native store did not show Potion")
    opening.press()
    need(opening.checkpoint(tag("r05_potion_stock_chosen"),seconds=15)=="POTION","The native store did not choose Potion")
    opening.checkpoint(tag("r05_potion_confirm"),seconds=24,advance=True)
    paid=opening.checkpoint(tag("r05_potion_paid"),seconds=25,advance=True).split(",")
    need(len(paid)==2 and paid[0]=="1" and int(paid[1])==300,"No actual Potion purchase")
    opening.checkpoint(tag("r05_potion_confirmed"),seconds=10)
    need(opening.checkpoint(tag("r05_potion_stock_exit"),seconds=24,advance=True)=="POTION","Cannot verify exit from item list")
    physical_key(job,pid,game,opening.slot,vk=0x1B,scancode=0x01,duration=.15,
                 accepted=lambda:opening.cue(tag("r05_potion_top_exit")) is not None)
    opening.checkpoint(tag("r05_potion_top_exit"),seconds=15)
    physical_key(job,pid,game,opening.slot,vk=0x1B,scancode=0x01,duration=.15,
                 accepted=lambda:opening.cue(tag("r05_potion_shop_closed")) is not None)
    opening.checkpoint(tag("r05_potion_shop_closed"),seconds=15,advance=True)
    print("MAPID_WINDOWS_KALOS_R05_NATIVE_POTION_PURCHASED visit="+str(visit)+" count=1 spent="+paid[1],flush=True)
    return int(paid[1])


def after_viola(opening,job,pid,game,proof,nonce,cross,wait_map):
    # Existing field healer, not a synthetic heal or injected inventory.
    for left,right in [(5008,5007),(5007,5006),(5006,5005),(5005,5004)]:
        cross(left,right)
    opening.walk_to(5004,102,"use")
    need(opening.checkpoint("after_viola_field_heal",seconds=35,advance=True)=="5004,102",
         "Fennekin was not healed by the original Aquacorde event")
    if os.environ.get("BLUE_KALOS_FROAKIE_DUEL")=="1":
        level=opening.checkpoint("froakie_post_viola_level",seconds=10)
        fields=level.split(",")
        need(len(fields)==4 and int(fields[0]) in (6,7) and int(fields[3])>=900,
             "No admissible native Froakie level or budget after Viola")
        print("MAPID_WINDOWS_KALOS_FROAKIE_POST_VIOLA",level,flush=True)
    spent=sum(buy_one_potion(opening,job,pid,game,visit) for visit in (1,2,3))
    need(spent==900,"Three separate normal purchase receipts required")
    print("MAPID_WINDOWS_KALOS_R05_THREE_POTIONS_PAID count=3 spent=900",flush=True)
    for left,right in [(5004,5005),(5005,5006),(5006,5007),(5007,5008)]:
        cross(left,right)

    def arrive(src,dst,event,xy):
        obj=loads(plain(game/f"Data/Map{src}.rxdata").read_bytes())
        exact,_,_,parameters=portal(obj,dst)
        need(exact==event and list(parameters[2:4])==xy,"Physical route landing changed")
        opening.walk_to(src,event,"touch")
        wait_map(dst,xy)
        print("MAPID_WINDOWS_KALOS_R05_WALK_LANDING",src,event,dst,*xy,flush=True)

    arrive(5008,5109,4,[15,54])
    arrive(5109,5099,1,[21,29])
    opening.walk_to(5099,3,"touch")
    need(opening.checkpoint("r05_before_partner_closed",seconds=15)=="5099",
         "R05 early lock is not the original event")
    opening.checkpoint("r05_closed_dialog_complete",seconds=25,advance=True)
    need(opening.request(5099,0,"touch")["position"][0]==5099,"R05 opened before collecting a partner")
    arrive(5099,5071,1,[10,15])
    opening.walk_to(5071,301,"use")
    need(opening.checkpoint("sycamore_reception",seconds=35,advance=True)=="5071,301",
         "Original Lab reception unavailable")
    opening.walk_to(5071,302,"use")
    need(opening.checkpoint("sycamore_npc",seconds=35)=="5071,302","Wrong Lab actor")
    try:
        result=SycamoreCommands(opening).play()
    finally:
        if os.getenv("BLUE_KALOS_FROAKIE_SECOND_POTION")=="1":
            for tap in sorted(proof.glob("froakie_passive_hit_*.txt")):
                row=opening.cue(tap.stem)
                if row:
                    print("MAPID_WINDOWS_KALOS_FROAKIE_PASSIVE_HIT",tap.stem,row,flush=True)
            heal=opening.cue("froakie_second_native_heal")
            if heal:
                print("MAPID_WINDOWS_KALOS_FROAKIE_SECOND_NATIVE_HEAL",heal,flush=True)
    need(result in ("victory","defeat"),"Native Sycamore battle did not finish")
    if os.getenv("BLUE_KALOS_FROAKIE_SECOND_POTION")=="1":
        terminal=opening.checkpoint("froakie_passive_terminal")
        need(terminal!="unattributed","Native terminal damage could not be attributed")
        print("MAPID_WINDOWS_KALOS_FROAKIE_PASSIVE_TERMINAL",terminal,flush=True)
    for tap in sorted(proof.glob("sycamore_squirtle_*.txt")):
        raw=plain(tap).read_text(encoding="utf-8").strip().split(",",1)
        need(raw[0]==nonce and len(raw)==2,"Unexpected Squirtle comparison nonce")
        print("MAPID_WINDOWS_KALOS_R05_SQUIRTLE_TACTICS",tap.stem,raw[1],flush=True)
    for tap in sorted(proof.glob("froakie_sycamore_tactic_*.txt")):
        row=plain(tap).read_text(encoding="utf-8").strip().split(",",1)
        need(len(row)==2 and row[0]==nonce,"Unexpected Froakie tactic nonce")
        print("MAPID_WINDOWS_KALOS_FROAKIE_SYCAMORE_TACTIC",tap.stem,row[1],flush=True)
    for tap in sorted(proof.glob("sycamore_legal_move_*.txt")):
        row=plain(tap).read_text(encoding="utf-8").strip().split(",")
        need(row[0]==nonce and len(row)==3,"Unexpected native move-sequence cue")
        print("MAPID_WINDOWS_KALOS_SYCAMORE_LEGAL_MOVE",row[1],row[2],flush=True)
    for pattern in ("r05_potion_battle_chosen_*.txt","r05_potion_native_heal_*.txt","sycamore_foe_hp_*.txt"):
        for tap in sorted(proof.glob(pattern)):
            row=plain(tap).read_text(encoding="utf-8").strip().split(",")
            need(row and row[0]==nonce,"Unexpected native item/foe state nonce")
            print("MAPID_WINDOWS_KALOS_R05_POTION_OR_FOE",tap.stem,*row[1:],flush=True)
    if result=="defeat":
        need(opening.checkpoint("sycamore_route5_still_closed",seconds=50,advance=True)=="true",
             "No trustworthy observation of lost battle and closed R05 gate")
        print("MAPID_WINDOWS_KALOS_R05_NATIVE_LOSS_OK partner=0 r05=closed r06=closed",flush=True)
        raise ValueError("Sycamore was reached and contested normally; victory not yet observed")
    need(opening.checkpoint("sycamore_real_win")=="native","No actual battle win")
    opening.checkpoint("sycamore_partner_menu_pending",seconds=30)
    deadline=time.monotonic()+32
    nudged=False
    while opening.cue("sycamore_partner_cursor0") is None and time.monotonic()<deadline:
        opening.check_process()
        if opening.cue("sycamore_partner_prompt_pausing") and not nudged:
            physical_key(job,pid,game,opening.slot,vk=0x20,scancode=0x39,duration=.18,
                         accepted=lambda:opening.cue("sycamore_partner_cursor0") is not None)
            nudged=True
        time.sleep(.08)
    need(opening.checkpoint("sycamore_partner_cursor0",seconds=8)=="0","Partner cursor is absent")
    opening.press()
    need(opening.checkpoint("sycamore_partner_choice",seconds=10)=="0","No real Bulbasaur selection")
    opening.checkpoint("sycamore_partner_confirm",seconds=10)
    need(opening.checkpoint("sycamore_new_party_member",seconds=30,advance=True)=="BULBASAUR,10,5071",
         "No real new party member receipt")
    need(opening.checkpoint("sycamore_route5_open",seconds=20)=="5071","Genuine pick did not unlock R05")
    arrive(5071,5099,1,[28,17])
    if os.getenv("BLUE_MAPID_KALOS_CHECKPOINT")=="save":
        from hashlib import sha256
        need(os.getenv("BLUE_MAPID_R06_WALK")=="1" and not opening.slot.exists(),
             "checkpoint only in the isolated R06 walk")
        opening.save_birch("5099,28,17")
        need(opening.slot.name=="File A.rxdata" and opening.slot.is_file() and
             not opening.slot.is_symlink() and list(opening.slot.parent.iterdir())==[opening.slot],
             "unexpected disposable save path or extra save files")
        frozen=opening.slot.read_bytes()
        need(len(frozen)>1024,"native save is incomplete")
        print("MAPID_WINDOWS_KALOS_NORMAL_QA_CHECKPOINT_OK "+
              json.dumps({"map":5099,"xy":[28,17],"slot":"File A","sha256":sha256(frozen).hexdigest(),
                          "from_real_victory":True,"continue_tested":False,"exported":False},sort_keys=True),flush=True)
    arrive(5099,5110,3,[63,13])
    r06=os.environ.get("BLUE_MAPID_R06_WALK")=="1"
    arrive(5110,5022,1,[76,58] if r06 else [31,14])
    need(opening.checkpoint("r06_not_unlocked_in_camphrier",seconds=8)=="5022","No real closed R06 witness")
    if r06:
        from qa.mapid_lab.kalos_windows_r06_native_walk import after_camphrier
        after_camphrier(opening,game,wait_map)
        return
    arrive(5022,5110,1,[1,37])
    arrive(5110,5099,2,[1,18])
    print("MAPID_WINDOWS_KALOS_R05_NATIVE_PLAY_OK victory=1 partner=BULBASAUR lab_reciprocal=1 "
          "route_reciprocal=1 gate_before=closed r06=closed installed=0 published=0",flush=True)
