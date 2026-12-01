# Exact authored/native entrance context and HGSS-confirmed guide coordinates.
load "Data/blue-johto-burned-b1f-helper.rb"
module JohtoEcruteakGymGuideCheck
  O=JohtoOpeningNativeCheck
  H=JohtoEcruteakBurnedVestibuleCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  SPRITE="NPC_LGPE_Gym_Guide".freeze
  LINE="Os treinadores daqui usam Pokemon do tipo Fantasma. So a forca fisica nao basta.".freeze
  SCRIPT='pbMessage(_INTL("'+LINE+'"))'

  module Dialogue
    def pbMessage(line,*args,&block)
      JohtoEcruteakGymGuideCheck.capture(line,args,block)
    end
  end

  def self.need(ok,msg); O.require!(ok,"Ecruteak Gym guia QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.capture(line,args,block)
    need(args.empty? && !block && line==LINE && @reading,"Guia chamou diálogo ou menu inesperado")
    @messages<<line
    nil
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(raw.bytesize<=240 && ls.size==4 && ls[0]=="JOHTO_ECR_GUIDE_CONFIG_V1" &&
         ls[3]=="" && ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora da fixture")
    [ls[1],ids]
  end

  def self.confirm(ev,stance,n)
    need(!ev.starting && !pbMapInterpreter.running?,"Interpretador ocupado")
    $game_player.turn_generic(6)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não selecionou o guia")
    @reading=true
    H.interpret_without_transfer(ev)
    need(@messages==[LINE]*n && O.position==stance,"Confirmação não entregou exatamente uma fala")
    [*O.position,@messages.size]
  ensure
    @reading=false
  end

  def self.unguarded_step(room,dir)
    ev=$game_map.events.fetch(2)
    n=H.step_check(dir,[room,16,51])
    H.interpret_without_transfer(ev)
    need(!$game_self_switches[[room,2,"A"]],"Percurso pós-despertar ativou expulsão")
    n
  end

  def self.run(cfg,result)
    token,(city,_tower,room)=decode(File.binread(cfg,241))
    home=[room,16,50]; stance=[room,17,51]; street=[city,25,56]
    phase("ECRUTEAK_GYM_GUIDE_FOYER")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    need(File.realpath(story.method(:morty).source_location.first)==File.realpath(ECR),"Fonte regional diverge")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música fora da revisão")
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && !$game_switches[96] && Dir.empty?(SaveData::SAVE_DIR),
         "Instância de teste não iniciou limpa")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","PLAIN"),"Contexto regional incompatível")
    flags.merge!("ecruteak_visited"=>true,"burned_tower_entered"=>true,"burned_tower_rival_defeated"=>true,
                 "burned_tower_beasts_awakened"=>true) # Same prior receipts as positive V30.1.
    original=flags.dup
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badge=$player.badges.dup
    cash=$player.money; distance=$stats.distance_walked; @messages=[]
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    interp=pbMapInterpreter
    interp.singleton_class.prepend(Dialogue)
    e=$game_map.events.fetch(3)
    need([$game_map.width,$game_map.height]==[22,55] && $map_factory.maps.compact.map(&:map_id)==[room] &&
         $game_map.events.sort.map { |i,k| [i,k.x,k.y] }==[[1,16,53],[2,16,51],[3,18,51]] &&
         e.trigger==0 && !e.through && e.list.map(&:code)==[355,0] && e.list[0].parameters==[SCRIPT] &&
         e.character_name==SPRITE && !story.fog_earned? && !story.trainers_ready?,"Ator, posição ou backend mudou")
    gfx=AnimatedBitmap.new("Graphics/Characters/"+SPRITE)
    need(gfx.width==256 && gfx.height==256,"Motor não carregou arte stock do guia")
    gfx.dispose
    O.on_foot!
    phase("ECRUTEAK_GYM_GUIDE_NATIVE_APPROACH")
    legs=[unguarded_step(room,2),H.step_check(6,stance)]
    need(!$game_player.passable?(17,51,6) && !$game_player.passable?(17,51,8),"Ator ou parede não bloqueia")
    phase("ECRUTEAK_GYM_GUIDE_NATIVE_CONFIRM_AND_REPEAT")
    $game_player.turn_generic(8)
    need(!$game_player.check_event_trigger_there([0]) && !e.starting && @messages.empty?,
         "A incorreto ativou o guia por outra direção")
    denied=[*O.position,@messages.size]
    talks=[confirm(e,stance,1),confirm(e,stance,2)]

    phase("ECRUTEAK_GYM_GUIDE_NATIVE_RETURN")
    legs<<unguarded_step(room,4)
    ret=$game_map.events.fetch(1)
    need(ret.list.map(&:code)==[201,0] && ret.list[0].parameters==[0,*street,2,0],"Retorno V30 mudou")
    out=O.cross(scene,{"source"=>room,"event"=>1,"threshold"=>[16,53],"destination"=>city,"arrival"=>[25,56]},dry:true)
    legs<<out["steps"]
    audit=O.autosave_audit
    need(legs==[1,1,1,2] && [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[5]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Passos nativos diferem")
    need(O.position==street && flags==original && !story.fog_earned? && !story.surf_allowed?(true) &&
         !story.trainers_ready? && $game_self_switches.instance_variable_get(:@data)=={} &&
         Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $player.badges==badge && $player.money==cash && $player.party.empty? &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count],"Guia alterou história, item ou save")
    O.on_foot!
    data=[home,legs,denied,*talks,[*out["touched"],*out["arrived"]],[audit[:steps],audit[:walk],Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_ECR_GUIDE_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
