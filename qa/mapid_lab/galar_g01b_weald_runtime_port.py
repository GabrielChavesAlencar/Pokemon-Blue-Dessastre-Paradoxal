"""Port the already approved native Weald behavior to the new inactive candidate.
Inputs are pinned historical files; write only runner scratch. No Game.exe."""
from hashlib import sha1,sha256
import json,os,sys,subprocess
from pathlib import Path

def check(ok,why):
    if not ok:
        raise ValueError(why)

def patch(text,edits):
    for a,b in edits.items():
        check(text.count(a)==1,"reviewed native runtime anchor changed")
        text=text.replace(a,b,1)
    return text

def read(path,blob):
    check(path.is_file() and not path.is_symlink() and path.stat().st_size<200000,"unsafe pin source")
    data=path.read_bytes()
    check(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==blob,"wrong exact blob "+path.name)
    return data

def chapter_for_native_frames(source):
    # This one guarded port is derived from both pinned source files:
    # Galar Weald Chapter and Decades Scripts.rxdata Overworld. The engine's
    # `waitComplete` argument is ignored; force_move_route is asynchronous.
    text=source.decode("utf8")
    old="    pbMoveRoute(wooloo,[PBMoveRoute::LEFT,PBMoveRoute::LEFT,PBMoveRoute::LEFT],true)"
    new='''    track=[PBMoveRoute::LEFT,PBMoveRoute::LEFT,PBMoveRoute::LEFT]
    route=pbMoveRoute(wooloo,track,false)
    return false unless route.is_a?(RPG::MoveRoute) && wooloo.move_route_forcing &&
      route.list.map(&:code)==[PBMoveRoute::THROUGH_ON,*track,PBMoveRoute::THROUGH_OFF,0]
    until_complete=System.uptime+5
    last=wooloo.x
    while wooloo.move_route_forcing || wooloo.moving?
      return false unless System.uptime<until_complete && current_context?(c) &&
        event_contact(interpreter,:chase).equal?(actor) &&
        cast(7210,false).equal?(wooloo) && wooloo.y==29 && wooloo.x.between?(0,last)
      last=wooloo.x
      pbWait(0.02)
    end'''
    check(text.count(old)==1 and "def play_chase(interpreter,actor,ix)" in text,
          "pinned authored chase source changed")
    text=text.replace(old,new)
    # Exact stock PokemonMapFactory#setup allocates its target object, emits
    # on_leave_map, then calls Game_Map#setup(id) and only then on_enter_map.
    edits={
       "d[1]==id && map && map.map_id==id && $game_map.equal?(p[:src])":
          "d[1]==id && map.is_a?(Game_Map) && [0,id].include?(map.map_id) && " +
          "$map_factory.maps.include?(map) && !map.equal?(p[:src]) && $game_map.equal?(p[:src])",
       "p[:target].equal?($game_map) && current_context?(p[:context])":
          "p[:target].equal?($game_map) && map_ok?(DEST.fetch(p[:kind])[1]) && current_context?(p[:context])"
    }
    for old,new in edits.items():
        check(text.count(old)==1,"pinned authored transfer attestation changed")
        text=text.replace(old,new)
    for line in ("Um som vindo de dentro da mata...",
                 "O Wooloo passou pela cerca. Hop: Vamos atrás dele!",
                 "Leon: Encontrei o Wooloo. Ele está são e salvo! Vamos voltar juntos."):
        token='pbMessage(_INTL("'+line+'"))'
        check(text.count(token)==1,"pinned authored chapter dialogue changed")
        text=text.replace(token,token[:-1]+".dup)")
    return patch(text,{
       "def attach!(revision:, verify_map:, appearance:, recover_at:)":
         "def attach!(revision:, verify_map:, appearance:, recover_at:, scope_ready: -> { true })",
       "![verify_map,appearance,recover_at].all?": "![verify_map,appearance,recover_at,scope_ready].all?",
       "    @verify_map,@recover_at=verify_map,recover_at": "    @verify_map,@recover_at,@scope_ready=verify_map,recover_at,scope_ready",
       "return nil unless @verify_map && $player": "return nil unless @scope_ready&.call==true && @verify_map && $player",
       "    @verify_map && $game_map && $game_map.map_id==id":
         "    @scope_ready&.call==true && @verify_map && $game_map && $game_map.map_id==id"
    }).encode("utf8")

def battle_adapter_scoped_home(source):
    text=source.decode("utf8")
    moves='    setBattleRule(*WILD_RULES)\n'
    original='    result=WildBattle.start_core(species,level)'
    secured='''    # Native WildBattle accepts a real Pokemon with exact scripted level.
    foe=Pokemon.new(species,level)
    raise "authored wild constructor altered its fixed roster" unless foe.species==species && foe.level==level
    result=BlueGalarWealdNativeRecovery.with_safe_home(interpreter,ctx,foe) do
      raise "bad instance scope for authored wild opponent" unless
        BlueGalarWealdNativeRecovery.authored_party?([foe]) &&
        !BlueGalarWealdNativeRecovery.authored_party?([foe.clone])
      setBattleRule(*WILD_RULES)
      WildBattle.start_core(foe)
    end
    return :unsafe_home if result==:unsafe_home'''
    check(text.count(moves)==text.count(original)==1,
          "pinned ordinary wild native call changed")
    text=text.replace(moves,"").replace(original,secured)
    fog_constructor="    battle=Battle.new(scene,[starter],[foe],[ctx[0]],nil)"
    check(text.count(fog_constructor)==1,"pinned native fog battle constructor changed")
    text=text.replace(fog_constructor,'''    battle=BlueGalarWealdNativeRecovery.with_fog_appearance(interpreter,ctx,foe) do
      Battle.new(scene,[starter],[foe],[ctx[0]],nil)
    end
    return :not_ready unless battle''')
    fog_render="    pbFadeOutIn { pbSceneStandby { outcome=battle.pbStartBattle } }"
    check(text.count(fog_render)==1,"pinned actual fog frame wrapper changed")
    return text.replace(fog_render,'''    BlueGalarWealdNativeRecovery.during_fog_render(interpreter,ctx,foe,battle) do
      pbFadeOutIn { pbSceneStandby { outcome=battle.pbStartBattle } }
    end''').encode("utf8")

def stage(historical_chapter,historical_recovery,out):
    root=Path(__file__).resolve().parents[2]
    check(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.is_dir() and not out.exists() and
          not out.resolve().is_relative_to(root),"require fresh Actions scratch")
    c=historical_chapter/"scripts/regions"
    r=historical_recovery/"scripts/regions"
    j=historical_recovery/"scripts/battle_polish"
    journey=read(j/"Journey.rb","9807278dab71bfeffbf07966573531fef64628b5")
    stable=read(root/"scripts/battle_polish/Journey.rb","9af632c8b8af1619273d82f2e95e1e3e9f543a34")
    single='      authored_weald=defined?(BlueGalarWealdNativeRecovery) && BlueGalarWealdNativeRecovery.authored_party?(args[2])\n'
    guarded=journey.decode("utf8")
    check(guarded.count(single)==1 and guarded.replace(single,"",1).replace(" && !authored_weald", "",1).encode()==stable,
          "Journey diff is not the single previously validated native exemption")
    port=(root/"scripts/regions/GalarWealdOpeningPortV2.rb").read_bytes()
    data={"GalarWealdChapter.rb":chapter_for_native_frames(read(c/"GalarWealdChapter.rb","d737b580fe6b2878330698d64adea75807120361")),
          "GalarWealdBattleRuntime.rb":battle_adapter_scoped_home(read(c/"GalarWealdBattleRuntime.rb","de1ede5b0d056a618903270f48f16c0cf619ea45")),
          "GalarWealdNativeRecovery.rb":read(r/"GalarWealdNativeRecovery.rb","d2558b4625539b8c9dc3bf76097d7aa70deaf356"),
          "GalarWealdOpeningPortV2.rb":port,"Journey.rb":journey}
    out.mkdir()
    report={}
    for label,blob in data.items():
        p=out/label
        p.write_bytes(blob)
        subprocess.run(["ruby","-c",str(p)],check=True,timeout=10)
        report[label]=sha256(blob).hexdigest()
    (out/"receipt.json").write_text(json.dumps({"files":report,"journey_changes":1,"chapter_callbacks_scoped":True,
          "bound_live":False,"runtime_started":False,"native":False,"installer":False},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G01B_WEALD_RUNTIME_PORT_SOURCE_OK files=5 journey_scope=1 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
