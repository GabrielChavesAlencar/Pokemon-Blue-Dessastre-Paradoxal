"""Author the sealed opening-ceremony entrance pair and named actors, without mounting Game.exe."""
ROOMS={"motostoke_lobby":7101,"motostoke_arena":7103}
DOORS={
    "lobby_arena":("motostoke_lobby",7340,(12,2),(12,3),8,"arena_lobby"),
    "arena_lobby":("motostoke_arena",7341,(19,28),(19,27),2,"lobby_arena"),
}
ACTORS={
    "rose":(7342,(20,11),(20,12),8,"BlueGalarRoseQA"),
    "taxi_staff":(7343,(18,24),(18,25),8,"BlueGalarTaxiStewardQA"),
}
OPPOSITE={2:8,8:2}

def pages_for(pages,check,door_probe,actor_probe,raw,roles):
    check(set(raw)==set(roles)==set(ROOMS),"exact signed ceremony room roles required")
    pages_by_role={key:{} for key in ROOMS}
    for key,(role,event,cap,stance,face,back) in DOORS.items():
        peer,_,_,arrival,peer_face,pair=DOORS[back]
        check(peer!=role and pair==key,"ceremony door was not paired")
        door_probe(raw[role],roles[role],cap,stance,face)
        condition=("BlueGalarMotostokeArenaGate.authorize(:%s,self)"%key).encode()
        pages_by_role[role][event]=pages.action(event,*cap,"GALAR_CEREMONY_"+key.upper(),[
            pages.cmd(111,0,12,condition),
            pages.cmd(201,1,0,ROOMS[peer],*arrival,OPPOSITE[peer_face],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
    key="motostoke_arena"
    for token,(event,tile,stance,face,sprite) in ACTORS.items():
        check(actor_probe(raw[key],roles[key],tile,stance,face),
              "ceremony actor is not a reachable dry contact: "+token)
        body=("BlueGalarMotostokeArenaGate.talk(:%s,self)"%token).encode()
        pages_by_role[key][event]=pages.action(event,*tile,"GALAR_CEREMONY_"+token.upper(),
            [pages.cmd(355,0,body),pages.cmd(0,0)],sprite)
    return pages_by_role
