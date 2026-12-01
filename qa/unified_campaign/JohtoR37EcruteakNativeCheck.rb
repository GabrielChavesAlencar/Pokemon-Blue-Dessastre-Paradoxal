# Actual original route gate, shifted MapFactory seam, Player Touch welcome.
module JohtoR37EcruteakNativeCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  XS=[26,27,28,29].freeze
  PRIOR="route36_opened".freeze
  R37="route37_visited".freeze
  TOWN="ecruteak_visited".freeze

  def self.need(ok,msg); O.require!(ok,"R37/Ecruteak QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.active?; @active==true; end
  def self.gates; @gates; end
  def self.arrivals; @arrivals; end
  def self.messages; @messages; end
  def self.bits(values); values.map { |x| x ? 1 : 0 }; end

  module StoryWitness
    def route37
      q=JohtoR37EcruteakNativeCheck
      result=super
      q.gates << [result,progress[R37]==true,progress[PRIOR]==true] if q.active?
      result
    end
    def ecruteak_arrive
      q=JohtoR37EcruteakNativeCheck
      result=super
      q.arrivals << [result,progress[TOWN]==true] if q.active?
      result
    end
    def pbMessage(text,*args)
      q=JohtoR37EcruteakNativeCheck
      return super unless q.active?
      q.need(args.empty?,"Menu original inesperado")
      q.messages << text
      nil
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_R37_ECRUTEAK_NATIVE_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.length==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture")
    [lines[1],ids]
  end

  def self.paired(route,city)
    [route,city].map { |n| $game_self_switches[[n,2,"A"]]==true }
  end

  def self.borders(route,city)
    factory=$map_factory
    out=XS.map { |x| factory.isPassableFromEdge?(x,-1) }
    back=XS.map { |x| factory.isPassable?(route,x,0) }
    need(O.position==[route,27,1] && !$game_temp.player_transferring &&
         ($map_factory.maps.compact.map(&:map_id)-[route,city]).empty?,"Consulta mudou mapa")
    bits(out+back)
  end

  def self.assert_areas(map,id,town,opened)
    name=town ? "Ecruteak South Regional QA" : "Route 37 Regional QA"
    expected=XS.each_with_index.map { |x,j| [j+1,x+(town ? 10 : 0),town ? 63 : 0] }
    expected << [5,37,62] if town
    need(map.map_id==id && map.name==name && map.events.sort.map { |n,e| [n,e.x,e.y] }==expected,
         "Mapa/portões fora do recorte")
    map.events.each do |n,ev|
      if n==5
        need(town && ev.through && ev.trigger==1 && ev.list.map(&:code)==[355,0] &&
             ev.list.first.parameters==["BlueJohtoEcruteak.ecruteak_arrive"],"Chegada não é o callback físico original")
      elsif n==2 && opened
        need(ev.tile_id==0 && ev.character_name.empty? && ev.through && ev.list.map(&:code)==[0],"Soleira não abriu")
      else
        need(ev.tile_id==1019 && !ev.through,"Uma faixa indevida perdeu colisão")
      end
    end
  end

  def self.interpret(ev)
    interpreter=pbMapInterpreter
    need(ev.starting && !interpreter.running?,"O evento físico não chegou ao interpretador")
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==ev.id,
         "Interpretador selecionou evento errado")
    deadline=System.uptime+5
    while interpreter.running?
      interpreter.update
      Graphics.update
      need(System.uptime<deadline && !$game_temp.player_transferring,"Evento ficou parado ou tentou transferir")
    end
    need(!ev.starting && !$game_temp.player_transferring,"Evento físico deixou transição pendente")
  end

  def self.try_gate(scene,route,city,allowed)
    ev=$game_map.events.fetch(2)
    remote='$game_self_switches[['+city.to_s+',2,"A"]]=true; $map_factory.maps.find { |m| m.map_id=='+city.to_s+' }&.refresh'
    need(O.position==[route,27,1] && ev.trigger==0 && ev.tile_id==1019 && !ev.through &&
         ev.list.map(&:code)==[111,123,355,0,412,0] && ev.list[0].parameters==[12,"BlueJohtoEcruteak.route37"] &&
         ev.list[1].parameters==["A",0] && ev.list[2].parameters==[remote] && paired(route,city)==[false,false],
         "Comandos do guardião original divergiram")
    n=@gates.length
    @messages.clear
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não selecionou a saída")
    interpret(ev)
    scene.updateMaps
    need(O.position==[route,27,1] && @gates.length==n+1 && paired(route,city)==[allowed,allowed],
         "Guardião não delegou a condição original")
  end

  def self.step_check(dir,target)
    x,y=O.position[1,2]
    need($game_player.passable?(x,y,dir),"O motor recusou o passo físico")
    O.step(dir)
    O.on_foot!
    need(O.position==target,"Passo não alcançou posição exata")
    1
  end

  def self.step_arrival(city,dir,expected)
    ev=$game_map.events.fetch(5)
    n=@arrivals.length
    @messages.clear
    k=step_check(dir,[city,37,62])
    interpret(ev)
    need(@arrivals.length==n+1 && @arrivals.last==[expected,true] && O.position==[city,37,62],
         "A chegada tocada não chamou o roteiro original uma vez")
    k
  end

  def self.run(cfg,result)
    token,(route,city)=decode_config(File.binread(cfg,241))
    home=[route,28,12]; a=[route,27,0]; b=[city,37,63]; south=[city,37,61]
    phase("R37_ECRUTEAK_NATIVE_REJECT_ALL_LANES")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn ou região fora da prova")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    names=[:route37,:ecruteak_arrive]
    original=names.map { |n| story.method(n) }
    need(original.all? { |m| File.realpath(m.source_location.first)==File.realpath(ECR) },"Roteiro não é o original")
    story.singleton_class.prepend(StoryWitness)
    need(names.map { |n| story.method(n).super_method }==original,"Callback não delega ao original")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Callback de música inesperado")
    @active=true; @gates=[]; @arrivals=[]; @messages=[]
    O.start_new
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $PokemonGlobal.blue_regions.nil? &&
         $player.party.empty? && ($player.autosave_steps||0)==0 && !$game_switches[96] &&
         paired(route,city)==[false,false],"Novo perfil não isolado")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty?,"Continha visita anterior indevida")
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    badges=$player.badges.dup; cash=$player.money
    distance=$stats.distance_walked
    factory=$map_factory; source_method=factory.method(:setCurrentMap)
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    assert_areas($game_map,route,false,false)
    assert_areas(factory.getMapNoAdd(city),city,true,false)
    legs=[]
    XS.each do |x|
      legs<<O.dry_walk([route,x,1])
      need(!$game_player.passable?(x,1,8),"Faixa x=#{x} permitiu aproximação inicial")
    end
    legs<<O.dry_walk([route,27,1])
    before=borders(route,city)
    need(before==[0]*8,"A consulta direta da fábrica contornou o bloqueio quatro-a-quatro")
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Passo anterior ainda pendente")

    phase("R37_ECRUTEAK_NATIVE_ORIGINAL_ROUTE37_GUARD")
    try_gate(scene,route,city,false)
    need(@gates==[[false,false,false]] && flags.empty? && @messages.empty? &&
         @arrivals.empty? && borders(route,city)==before,"A Rota 37 foi exposta sem a R36 aberta")

    phase("R37_ECRUTEAK_NATIVE_ORIGINAL_GUARD_UNLOCK")
    flags[PRIOR]=true # Reintroduce only the exact V24 native source callback result.
    try_gate(scene,route,city,true)
    need(@gates==[[false,false,false],[true,true,true]] && @arrivals.empty? &&
         flags=={PRIOR=>true,R37=>true} &&
         @messages==["Rota 37: a cidade historica de Ecruteak esta ao norte."],"A visita R37 não veio do roteiro")
    after=borders(route,city)
    need(after==[0,1,0,0,0,1,0,0],"Par deslocado x27/x37 não foi a única soleira aberta")
    assert_areas($game_map,route,false,true)
    assert_areas(factory.getMapNoAdd(city),city,true,true)
    legs<<step_check(8,a)

    phase("R37_ECRUTEAK_NATIVE_SHIFTED_BORDER")
    outbound=O.cross_pbs(scene,a,b,8)
    assert_areas($game_map,city,true,true)
    need(@arrivals.empty? && !flags.key?(TOWN) && O.position==b &&
         !$game_player.passable?(37,63,6) && !$game_player.passable?(37,63,4),"Chegada aconteceu antes de pisar")

    phase("R37_ECRUTEAK_NATIVE_SOUTH_ARRIVAL")
    legs<<step_arrival(city,8,true)
    need(flags=={PRIOR=>true,R37=>true,TOWN=>true} &&
         @messages==["Bem-vindo a Ecruteak. Conheca a Burned Tower e o Dance Theater."],"Boas-vindas original divergente")
    legs<<step_check(8,south)
    at=O.position

    phase("R37_ECRUTEAK_NATIVE_REPEAT_NOT_AWARDED")
    legs<<step_arrival(city,2,false)
    need(@messages.empty? && @arrivals==[[true,true],[false,true]],"Chegada repetiu recompensa/diálogo")
    legs<<step_check(2,b)

    phase("R37_ECRUTEAK_NATIVE_EXACT_SHIFTED_RETURN")
    back=O.cross_pbs(scene,b,a,2)
    assert_areas($game_map,route,false,true)
    need(!$game_player.passable?(27,0,6) && !$game_player.passable?(27,0,4),"Retorno reabriu faixa lateral")
    legs<<step_check(2,[route,27,1])
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]
    need(legs==[13,1,1,1,2,1,1,1,1,1,1,12] && stats==[38,38,38,38] &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Contadores nativos divergentes")
    need(O.position==home && flags=={PRIOR=>true,R37=>true,TOWN=>true} &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count] &&
         Marshal.dump($game_switches)==switches && Marshal.dump($bag)==bag && $player.money==cash &&
         $player.badges==badges && $player.party.empty? && paired(route,city)==[true,true] &&
         $map_factory.equal?(factory) && factory.method(:setCurrentMap)==source_method &&
         ($map_factory.maps.compact.map(&:map_id)-[route,city]).empty? && !pbMapInterpreter.running?,
         "Chegada tocou outras rotas, batalhas, dados ou flags globais")
    data=[home,legs,before,bits(@gates.flatten),after,outbound,at,bits(@arrivals.flatten),back,
          [*O.position,audit[:steps],audit[:walk],Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_R37_ECRUTEAK_NATIVE_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
