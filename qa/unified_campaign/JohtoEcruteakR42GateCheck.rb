# Two original exterior thresholds, one reconstructed room, original story guard.
module JohtoEcruteakR42GateCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  SCRIPT="Data/blue-johto-ecruteak-r42-story.rb".freeze
  LF=10.chr.freeze
  GUARD='BlueJohtoMahogany.progress&.fetch("ecruteak_visited",false)==true && BlueJohtoMahogany.earned?("MINERAL")'.freeze
  CALL="BlueJohtoMahogany.route42".freeze
  MSG="Route 42: Mahogany Town fica alem da estrada a leste.".freeze

  def self.need(ok,msg); O.require!(ok,"Ecruteak/R42 QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.original; @original; end
  def self.calls; @calls; end
  def self.mark; @mark; end
  def self.messages; @messages; end

  module Watch
    def route42
      q=JohtoEcruteakR42GateCheck
      i=pbMapInterpreter
      q.need(q::O.position==q.mark && i.running? && i.instance_variable_get(:@event_id)==2,
             "Callback precisa vir da pisada nativa da rota")
      v=q.original.call
      q.calls<<v
      v
    end
    def pbMessage(text,*args)
      q=JohtoEcruteakR42GateCheck
      q.need(text==q::MSG && args.empty?,"Diálogo não é do código original")
      q.messages<<text
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_ECR_R42_GATE_CONFIG_V1" && ls[3]=="" &&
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
    O.step(6)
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
    home=[c,25,56]; porch=[c,67,50]; door=[c,68,50]; rp=[r,14,26]; mark=[r,15,26]; @mark=mark
    phase("ECRUTEAK_R42_AUTHORED_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home && !defined?(BlueRegions) &&
      !defined?(BlueJohtoMahogany) && !$DEBUG,"Início não é a cópia descartável")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    j=BlueJohtoMahogany
    @original=j.method(:route42)
    need(@original.owner==j.singleton_class && @original.parameters.empty? &&
      File.realpath(@original.source_location.first)==File.realpath(SCRIPT),"Roteiro deve vir da fonte pinada")
    @calls=[]; @messages=[]
    j.singleton_class.prepend(Watch)
    need(j.method(:route42).owner==Watch,"Observador local inativo")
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
    ev=gate(1,[68,50],g,[2,7],6)
    legs=[O.dry_walk(porch)]
    need(legs==[48] && @calls.empty? && !ev.starting,"Aproximação não corresponde à fonte")

    phase("ECRUTEAK_R42_COLD_REFUSALS")
    denials=deny(ev,porch,door,state,Marshal.dump(state)); legs<<1
    O.step(4); legs<<1
    need(O.position==porch,"Retorno frio não chegou à calçada")
    flags["ecruteak_visited"]=true # Exact earlier V25 receipt, not a fresh arrival claim.
    denials.concat(deny(ev,porch,door,state,Marshal.dump(state))); legs<<1
    O.step(4); legs<<1
    need(O.position==porch && flags=={"ecruteak_visited"=>true} &&
      !j.earned?("MINERAL"),"Recusa sem Mineral modificou estado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=j.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","MINERAL") && j.earned?("MINERAL") &&
      $player.badges==badges,"Somente recibo Mineral V71 inválido")
    denials.concat(deny(ev,porch,door,state,Marshal.dump(state))); legs<<1
    O.step(4); legs<<1
    need(O.position==porch && flags.empty? && j.earned?("MINERAL"),"Mineral sozinho abriu a porta")
    flags["ecruteak_visited"]=true # Reconstitute only the exact V25 visit.

    phase("ECRUTEAK_R42_NATIVE_GATE_TO_ROUTE")
    enter=cross(scene,1,c,[68,50],g,[2,7],6); legs<<enter["steps"]
    need($game_map.name=="Ecruteak Route 42 Gatehouse Clean-Room QA" &&
      [$game_map.width,$game_map.height]==[12,10] && $game_map.events.keys.sort==[1,2],
      "Conector não é o recorte clean-room esperado")
    depart=cross(scene,1,g,[10,7],r,[14,26],6); legs<<depart["steps"]
    need(O.position==rp && $game_map.name=="Route 42 Regional QA" && $game_map.events.keys.sort==[1,2] &&
      [$game_map.width,$game_map.height]==[82,52] && flags=={"ecruteak_visited"=>true} &&
      @calls.empty? && @messages.empty?,"Saída não chegou ao marco seco R42 ou já alterou roteiro")

    phase("R42_NATIVE_PRIOR_MINERAL_ROUTE_CALLBACK")
    event=actor(2,[15,26],[355,0])
    need(event.list[0].parameters==[CALL],"Marco não dispara o callback original")
    O.step(6); legs<<1
    need(O.position==mark,"Marco R42 divergiu")
    interpret(event)
    expected={"ecruteak_visited"=>true,"route42_visited"=>true}
    need(@calls==[true] && @messages==[MSG] && flags==expected,"Original não registrou R42")
    O.step(4); legs<<1
    O.step(6); legs<<1
    interpret(event)
    need(O.position==mark && @calls==[true,false] && @messages==[MSG] && flags==expected,
      "Callback deveria registrar visita uma única vez")
    witness=[*O.position,flags["route42_visited"] ? 1 : 0,@calls.count(true),@messages.size,@calls.size]
    O.step(4); legs<<1
    need(O.position==rp,"Retorno não chegou à calçada da rota")

    phase("R42_ECRUTEAK_NATIVE_RETURN")
    back=cross(scene,1,r,[13,26],g,[9,7],4); legs<<back["steps"]
    exit_row=cross(scene,2,g,[1,7],c,[67,50],4); legs<<exit_row["steps"]
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    need(legs==[48,1,1,1,1,1,1,1,8,1,1,1,1,1,8,48] && O.position==home &&
      [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[124]*4 &&
      [audit[:thresholds],audit[:bumps],audit[:landings]]==[[],[],[]] &&
      $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $player.party.empty? && $player.badges==badges &&
      flags==expected && !flags.key?("mahogany_visited") && BlueRegions.local_achievements(state,"JOHTO")==["MINERAL"] &&
      !pbMapInterpreter.running? && !$game_temp.player_transferring,
      "Retorno, contadores ou riscos fora do recorte: #{legs.inspect}")
    O.on_foot!
    t=->(x) { [*x["touched"],*x["arrived"]] }
    data=[home,legs,denials,t.call(enter),t.call(depart),witness,t.call(back),t.call(exit_row),
          [*O.position,audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(out,(["JOHTO_ECR_R42_GATE_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
