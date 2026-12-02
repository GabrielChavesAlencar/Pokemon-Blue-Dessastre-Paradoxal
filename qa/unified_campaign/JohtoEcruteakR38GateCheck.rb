# Two original exterior thresholds, one reconstructed room, original story guard.
module JohtoEcruteakR38GateCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  SCRIPT="Data/blue-johto-ecruteak-r38-story.rb".freeze
  LF=10.chr.freeze
  GUARD='BlueJohtoOlivineCianwood.progress&.fetch("ecruteak_visited",false)==true && BlueJohtoOlivineCianwood.earned?("FOG")'.freeze
  CALL="BlueJohtoOlivineCianwood.route38".freeze
  MSG="Rota 38: siga para oeste em direcao ao porto de Olivine.".freeze

  def self.need(ok,msg); O.require!(ok,"Ecruteak/R38 QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.original; @original; end
  def self.calls; @calls; end
  def self.messages; @messages; end

  module Watch
    def route38
      q=JohtoEcruteakR38GateCheck
      v=q.original.call
      q.calls<<v
      v
    end
    def pbMessage(text,*args)
      q=JohtoEcruteakR38GateCheck
      q.need(text==q::MSG && args.empty?,"Diálogo não é do código original")
      q.messages<<text
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_ECR_R38_GATE_CONFIG_V1" && ls[3]=="" &&
      ls[1].length==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |x| (800...1000).cover?(x) },"IDs fora do cenário descartável")
    [ls[1],ids]
  end

  def self.actor(id,xy,codes)
    ev=$game_map.events.fetch(id)
    need([ev.x,ev.y]==xy && ev.trigger==1 && ev.over_trigger? &&
      ev.list.map(&:code)==codes && !ev.starting,"Evento não corresponde à soleira")
    ev
  end
  def self.gate(id,xy,destination,arrival,face)
    ev=actor(id,xy,[111,201,0,412,0])
    need(ev.list[0].parameters==[12,GUARD] &&
       ev.list[1].parameters==[0,destination,*arrival,face,0],"Evento tem uma guarda/transferência diferente")
    ev
  end

  def self.interpret(ev)
    i=pbMapInterpreter
    need(ev.starting && !i.running?,"Pisada não iniciou PlayerTouch")
    i.setup_starting_event
    need(i.running? && i.instance_variable_get(:@event_id)==ev.id,"Motor escolheu outro evento")
    deadline=System.uptime+5
    while i.running?
      i.update
      need(!$game_temp.player_transferring && System.uptime<deadline,"Recusa/callback vazou ou travou")
      Graphics.update
    end
    need(!ev.starting && !$game_temp.player_transferring,"Evento não encerrou")
  end

  def self.deny(ev,porch,door,state,frozen)
    need(O.position==porch && !ev.starting,"Guardada fora da calçada")
    O.step(4)
    need(O.position==door,"Recusa não chegou à própria soleira")
    interpret(ev)
    need(O.position==door && Marshal.dump(state)==frozen && @calls.empty? && @messages.empty?,
      "Entrada fria alterou história ou atravessou")
    O.on_foot!
    [*O.position,($game_temp.player_transferring ? 1 : 0)]
  end

  def self.cross(scene,id,source,p,destination,q,facing)
    gate(id,p,destination,q,facing)
    row=O.cross(scene,{"source"=>source,"event"=>id,"threshold"=>p,"destination"=>destination,"arrival"=>q},dry:true)
    need($game_player.direction==facing,"Direção nativa mudou")
    row
  end

  def self.run(cfg,out)
    token,(c,r,g)=decode(File.binread(cfg,241))
    home=[c,25,56]; porch=[c,12,44]; door=[c,11,44]; rp=[r,85,19]; mark=[r,84,19]
    phase("ECRUTEAK_R38_AUTHORED_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home && !defined?(BlueRegions) &&
      !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início não é a cópia descartável")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    j=BlueJohtoOlivineCianwood
    @original=j.method(:route38)
    need(@original.owner==j.singleton_class && @original.parameters.empty? &&
      File.realpath(@original.source_location.first)==File.realpath(SCRIPT),"Roteiro deve vir da fonte pinada")
    @calls=[]; @messages=[]
    j.singleton_class.prepend(Watch)
    need(j.method(:route38).owner==Watch,"Observador local inativo")
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
      !$game_switches[96] && !$game_switches[97] && $game_map.events.keys==[1] &&
      [$game_map.width,$game_map.height]==[82,64],"Novo jogo não está isolado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Pré-requisito apareceu sozinho")
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    distance=$stats.distance_walked
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    ev=gate(1,[11,44],g,[9,7],4)
    legs=[O.dry_walk(porch)]
    need(legs==[25] && @calls.empty? && !ev.starting,"Aproximação não corresponde à fonte")

    phase("ECRUTEAK_R38_COLD_REFUSALS")
    denials=deny(ev,porch,door,state,Marshal.dump(state)); legs<<1
    O.step(6); legs<<1
    need(O.position==porch,"Saída fria deveria voltar à mesma calçada")
    flags["ecruteak_visited"]=true # Prior V25 receipt only.
    denials.concat(deny(ev,porch,door,state,Marshal.dump(state))); legs<<1
    O.step(6); legs<<1
    need(O.position==porch && flags=={"ecruteak_visited"=>true} &&
      !j.earned?("FOG"),"Recusa sem Fog modificou estado")
    need(BlueRegions.award(state,"JOHTO","FOG") && j.earned?("FOG") && $player.badges==badges,
      "Fixture para o recibo Fog V36 inválida")

    phase("ECRUTEAK_R38_NATIVE_GATE_TO_ROUTE")
    enter=cross(scene,1,c,[11,44],g,[9,7],4); legs<<enter["steps"]
    need($game_map.name=="Ecruteak Route 38 Gatehouse Clean-Room QA" &&
      [$game_map.width,$game_map.height]==[12,10] && $game_map.events.keys.sort==[1,2],
      "Conector não é o recorte clean-room esperado")
    depart=cross(scene,1,g,[1,7],r,[85,19],4); legs<<depart["steps"]
    need(O.position==rp && $game_map.name=="Route 38 Regional QA" && $game_map.events.keys.sort==[1,2] &&
      [$game_map.width,$game_map.height]==[98,39] && flags=={"ecruteak_visited"=>true} &&
      @calls.empty? && @messages.empty?,"Saída não chegou ao marco seco R38 ou já alterou roteiro")

    phase("R38_NATIVE_PRIOR_FOG_ROUTE_CALLBACK")
    event=actor(2,[84,19],[355,0])
    need(event.list[0].parameters==[CALL],"Marco não dispara o callback original")
    O.step(4); legs<<1
    need(O.position==mark,"Marco R38 divergiu")
    interpret(event)
    expected={"ecruteak_visited"=>true,"route38_visited"=>true}
    need(@calls==[true] && @messages==[MSG] && flags==expected,"Original não registrou R38")
    O.step(6); legs<<1
    O.step(4); legs<<1
    interpret(event)
    need(O.position==mark && @calls==[true,false] && @messages==[MSG] && flags==expected,
      "Callback deveria registrar visita uma única vez")
    witness=[*O.position,flags["route38_visited"] ? 1 : 0,@calls.count(true),@messages.size,@calls.size]
    O.step(6); legs<<1
    need(O.position==rp,"Retorno não chegou à calçada da rota")

    phase("R38_ECRUTEAK_NATIVE_RETURN")
    back=cross(scene,1,r,[86,19],g,[2,7],6); legs<<back["steps"]
    exit_row=cross(scene,2,g,[10,7],c,[12,44],6); legs<<exit_row["steps"]
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    need(legs==[25,1,1,1,1,1,8,1,1,1,1,1,8,25] && O.position==home &&
      [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[76]*4 &&
      [audit[:thresholds],audit[:bumps],audit[:landings]]==[[],[],[]] &&
      $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $player.party.empty? && $player.badges==badges &&
      flags==expected && BlueRegions.local_achievements(state,"JOHTO")==["FOG"] &&
      !pbMapInterpreter.running? && !$game_temp.player_transferring,
      "Retorno, contadores ou riscos fora do recorte: #{legs.inspect}")
    O.on_foot!
    t=->(x) { [*x["touched"],*x["arrived"]] }
    data=[home,legs,denials,t.call(enter),t.call(depart),witness,t.call(back),t.call(exit_row),
          [*O.position,audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(out,(["JOHTO_ECR_R38_GATE_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
