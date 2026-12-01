# Exact native ladder roundtrip, no beast actor, awakening or roaming.
load "Data/blue-johto-burned-b1f-helper.rb"
module JohtoBurnedB1FLandingCheck
  O=JohtoOpeningNativeCheck
  H=JohtoEcruteakBurnedVestibuleCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  WIN="burned_tower_rival_defeated".freeze
  GUARD='BlueJohtoEcruteak.progress&.fetch("burned_tower_rival_defeated",false)==true'.freeze

  def self.need(ok,msg); O.require!(ok,"Burned Tower B1F QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.size==4 && lines[0]=="JOHTO_BURNED_B1F_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.size==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora da fixture")
    [lines[1],ids]
  end

  def self.area(id,bottom)
    dims=bottom ? [25,19] : [27,28]
    events=bottom ? [[1,23,16]] : [[1,15,26],[2,15,24],[3,23,14],[4,22,16]]
    need($game_map.map_id==id && [$game_map.width,$game_map.height]==dims &&
         $game_map.events.sort.map { |n,e| [n,e.x,e.y] }==events &&
         $map_factory.maps.compact.map(&:map_id)==[id],"Mapa, ator ou saída inesperados")
    O.on_foot!
  end

  def self.run(cfg,result)
    token,(_city,top,down)=decode_config(File.binread(cfg,241))
    home=[top,23,15]; upper=[top,23,16]; stair=[top,22,16]; point=[down,21,17]
    phase("BURNED_B1F_LADDER_BEFORE_SILVER_REFUSED")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn/roteiro fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    need(File.realpath(story.method(:legendary_awakening).source_location.first)==File.realpath(ECR),
         "Roteiro fonte não é o original")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música opcional fora da revisão")
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         $player.party.empty? && ($player.autosave_steps||0)==0 && !$game_switches[96] &&
         !File.exist?(story::READY_FILE),"Fixture não começou isolada")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty?,"Progresso prévio inesperado")
    flags.merge!("ecruteak_visited"=>true,"burned_tower_entered"=>true)
    original=flags.dup
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    badges=$player.badges.dup; cash=$player.money
    distance=$stats.distance_walked
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)

    area(top,false)
    ev=$game_map.events.fetch(4)
    need(ev.trigger==1 && ev.through && ev.list.map(&:code)==[111,201,0,412,0] &&
         ev.list[0].parameters==[12,GUARD] && ev.list[1].parameters==[0,down,23,17,4,0],"Escada não guarda a entrada")
    legs=[H.step_check(2,upper),H.step_check(4,stair)]
    H.interpret_without_transfer(ev)
    need(O.position==stair && flags==original && !story.fog_earned?,"Desceu antes da vitória")
    denied=[*O.position,0]
    legs<<H.step_check(6,upper)

    phase("BURNED_B1F_NATIVE_DESCENT")
    flags[WIN]=true # Reintroduce only the exact hosted V27.1 combat result.
    expected=original.merge(WIN=>true)
    enter=O.cross(scene,{"source"=>top,"event"=>4,"threshold"=>[22,16],"destination"=>down,"arrival"=>[23,17]},dry:true)
    legs<<enter["steps"]
    area(down,true)
    need(flags==expected && $game_player.direction==4,"Descida alterou história ou direção")

    phase("BURNED_B1F_LANDING_WALK")
    legs<<O.dry_walk(point)
    at=O.position
    need(!$game_player.passable?(21,17,4) && !$game_map.passable?(23,15,0,$game_player) &&
         flags==expected,"Vestíbulo vazou para cena ou outra soleira")

    phase("BURNED_B1F_NATIVE_RETURN")
    e=$game_map.events.fetch(1)
    need(e.trigger==1 && e.list.map(&:code)==[201,0] && e.list.first.parameters==[0,top,23,16,6,0],
         "Soleira B1F não é o retorno exato")
    out=O.cross(scene,{"source"=>down,"event"=>1,"threshold"=>[23,16],"destination"=>top,"arrival"=>[23,16]},dry:true)
    legs<<out["steps"]
    area(top,false)
    need($game_player.direction==6,"Direção nativa do retorno mudou")
    legs<<H.step_check(8,home)
    audit=O.autosave_audit
    need(legs==[1,1,1,1,2,3,1] && [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[10]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Passos nativos não batem")
    need(O.position==home && flags==expected && !story.fog_earned? && Marshal.dump($bag)==bag &&
         Marshal.dump($game_switches)==switches && $player.badges==badges && $player.money==cash &&
         $player.party.empty? && Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count],
         "Prova alterou feras, Fog, prêmio, perfil ou save")
    data=[home,legs,denied,[*enter["touched"],*enter["arrived"]],at,[*out["touched"],*out["arrived"]],
          O.position,[audit[:steps],audit[:walk],Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_BURNED_B1F_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
