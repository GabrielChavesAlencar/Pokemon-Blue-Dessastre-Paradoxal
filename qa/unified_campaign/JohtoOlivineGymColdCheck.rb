# Cold precondition check on the original Olivine Gym exterior. No interior.
module JohtoOlivineGymColdCheck
  O=JohtoOpeningNativeCheck
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  SCRIPT="Data/blue-johto-olivine-jasmine-qa.rb".freeze
  CALL="BlueJohtoJasmine.gym_entrance".freeze
  MESSAGE="Jasmine espera que Ampharos se recupere e que voce conclua Cianwood.".freeze

  def self.need(ok,msg); O.require!(ok,"Ginásio Olivine QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.original; @original; end
  def self.calls; @calls; end
  def self.messages; @messages; end

  module Watch
    def gym_entrance
      q=JohtoOlivineGymColdCheck
      result=q.original.call
      q.calls<<result
      result
    end
    def pbMessage(text,*args)
      q=JohtoOlivineGymColdCheck
      q.need(text==q::MESSAGE && args.empty?,"Recusa não equivale à mensagem da fonte")
      q.messages<<text
      nil
    end
  end

  def self.decode(raw)
    lines=raw.split(LF,-1)
    need(lines.size==4 && lines[0]=="JOHTO_OLIVINE_GYM_COLD_CONFIG_V1" && lines[3]=="" &&
      lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    id=O.integers(lines[2],1).first
    need((800...1000).cover?(id),"ID fora de QA")
    [lines[1],id]
  end

  def self.refusal(door,ev,state,snapshot,expected)
    need(!ev.starting && !pbMapInterpreter.running?,"Gatilho iniciou fora da soleira")
    O.step(8)
    need(O.position==door && ev.starting && !pbMapInterpreter.running?,"Pisada não iniciou o PlayerTouch original do motor")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==1,
      "O motor não selecionou o único evento exterior")
    deadline=System.uptime+5
    while interpreter.running?
      interpreter.update
      need(!$game_temp.player_transferring && System.uptime<deadline,"Recusa tentou transferir ou não terminou")
      Graphics.update
    end
    need(@calls==[false]*expected && @messages==[MESSAGE]*expected &&
      O.position==door && !ev.starting && !interpreter.running? && !$game_temp.player_transferring &&
      Marshal.dump(state)==snapshot && !BlueJohtoJasmine.ampharos_healed? &&
      !BlueJohtoJasmine.earned?("STORM") && !BlueJohtoJasmine.mineral_earned?,
      "Recusa não preservou Ampharos, Storm e progresso")
    O.on_foot!
    [*O.position,($game_temp.player_transferring ? 1 : 0)]
  end

  def self.run(cfg,result)
    token,city=decode(File.binread(cfg,221))
    home=[city,22,16]; porch=[city,12,13]; door=[city,12,12]
    phase("OLIVINE_GYM_NATIVE_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
       !defined?(BlueRegions) && !defined?(BlueJohtoJasmine) && !$DEBUG,"Início fora do fixture")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    j=BlueJohtoJasmine
    @original=j.method(:gym_entrance)
    need(@original.owner==j.singleton_class && @original.parameters.empty? &&
        File.realpath(@original.source_location[0])==File.realpath(SCRIPT),"Guarda deve vir da fonte pinada")
    @calls=[]; @messages=[]
    j.singleton_class.prepend(Watch)
    need(j.method(:gym_entrance).owner==Watch,"Observador local inativo")
    O.start_new
    need(O.position==home && $game_map.name=="Olivine North Regional QA" &&
      $PokemonGlobal.blue_regions.nil? && $player.party.empty? && ($player.autosave_steps||0)==0 &&
      Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97] &&
      [$game_map.width,$game_map.height]==[72,70] && $game_map.events.keys==[1],"Novo jogo não está isolado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    need(j.progress.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio esperado")
    snapshot=Marshal.dump(state)
    old_bag=Marshal.dump($bag); old_switches=Marshal.dump($game_switches); badges=$player.badges.dup
    distance=$stats.distance_walked; map=$game_map
    ev=map.events.fetch(1)
    need([ev.x,ev.y,ev.trigger]==[12,12,1] && ev.list.map(&:code)==[355,0] &&
      ev.list.first.parameters==[CALL] && ev.over_trigger?,"Soleira não corresponde ao único callback de QA")
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(porch)]
    need(legs==[13] && @calls.empty? && @messages.empty? && !ev.starting,"Rota acionou algo na calçada")

    phase("OLIVINE_GYM_NATIVE_COLD_GATE")
    observations=refusal(door,ev,state,snapshot,1)
    legs<<1
    O.step(2); legs<<1
    need(O.position==porch && !ev.starting,"Saída da soleira não voltou à calçada")
    observations.concat(refusal(door,ev,state,snapshot,2))
    legs<<1
    O.step(2); legs<<1

    phase("OLIVINE_GYM_NATIVE_DRY_RETURN")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[13,1,1,1,1,13] && O.position==home && stats==[30,30,0,0] &&
      $player.autosave_steps==30 && $stats.distance_walked-distance==30 && audit[:bumps].empty? &&
      audit[:landings].empty? && $game_system.save_count==audit[:save_count] &&
      $game_map.equal?(map) && $map_factory.maps.compact.map(&:map_id)==[city] &&
      !$game_temp.player_transferring && !pbMapInterpreter.running? &&
      $PokemonGlobal.blue_regions.equal?(state) && Marshal.dump(state)==snapshot && j.progress.empty? &&
      $player.party.empty? && $player.badges==badges && Marshal.dump($bag)==old_bag &&
      Marshal.dump($game_switches)==old_switches,"Retorno ou ausência de história/saves divergiu")
    O.on_foot!
    data=[home,legs,observations,[@calls.size,@messages.size,j.progress.size,
        BlueRegions.local_achievements(state,"JOHTO").size],O.position,stats]
    File.binwrite(result,(["JOHTO_OLIVINE_GYM_COLD_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
