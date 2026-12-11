"""Continue the authentic R05 walk into central R06. Not wired to any launcher here."""
from qa.mapid_lab.kalos_windows_r04_r06_candidate_join import portal
from scripts.mapid_windows.deployment import need, plain
from server.ruby_marshal import loads

def after_camphrier(opening, game, wait_map):
    """Called at Map5022 after the proven R05 path, a real battle and partner receipt."""
    def arrive(src,dst,eid,xy):
        obj=loads(plain(game/f"Data/Map{src}.rxdata").read_bytes())
        event,_,_,args=portal(obj,dst)
        need(event==eid and list(args[2:4])==xy,"R06 departure/arrival changed")
        opening.walk_to(src,eid,"touch")
        wait_map(dst,xy)
        print("MAPID_WINDOWS_KALOS_R06_NATIVE_LANDING",src,eid,dst,*xy,flush=True)

    arrive(5022,5112,2,[35,20])
    opening.walk_to(5112,2,"touch")
    need(opening.checkpoint("r06_gate_refused",seconds=20)=="5112","expected native guard refusal")
    opening.checkpoint("r06_gate_dialog_finished",seconds=30,advance=True)
    need(opening.request(5112,0,"touch")["position"][0]==5112,"guard moved the player")
    arrive(5112,5022,1,[1,58])
    arrive(5022,5139,3,[9,11])
    opening.walk_to(5139,401,"use")
    need(opening.checkpoint("r06_keeper_dialog_started",seconds=20,advance=True)=="5139,401",
         "castle Keeper was not activated physically")
    need(opening.checkpoint("r06_keeper_briefed",seconds=45,advance=True)=="5139,401","no authenticated briefing")
    arrive(5139,5022,1,[38,37])
    arrive(5022,5112,2,[35,20])
    arrive(5112,5111,2,[38,66])
    arrive(5111,5106,1,[40,106])
    arrive(5106,5111,1,[38,1])
    arrive(5111,5112,2,[14,1])
    print("MAPID_WINDOWS_KALOS_R06_NATIVE_CENTRAL_WALK_OK closed_before=1 keeper=1 out=1 back=1 "
          "encounters_tested=0 save_continue_tested=0 installed=0",flush=True)
