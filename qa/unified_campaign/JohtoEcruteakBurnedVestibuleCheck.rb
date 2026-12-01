# Genuine source intro in a narrow clean-room entrance, not an imported Tower.
module JohtoEcruteakBurnedVestibuleCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  GUARD='BlueJohtoEcruteak.progress&.fetch("ecruteak_visited",false)==true'.freeze
  CITY="ecruteak_visited".freeze
  TOWER="burned_tower_entered".freeze

  def self.need(ok,msg); O.require!(ok,"Burned Tower entrance QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.active?; @active==true; end
  def self.intros; @intros; end
  def self.messages; @messages; end
  def self.bits(values); values.map { |x| x ? 1 : 0 }; end

  module StoryWitness
    def burned_tower
      q=JohtoEcruteakBurnedVestibuleCheck
      result=super
      q.intros << [result,progress[TOWER]==true] if q.active?
      result
    end
    def pbMessage(text,*args)
      q=JohtoEcruteakBurnedVestibuleCheck
      return super unless q.active?
      q.need(args.empty?,"Diálogo criou menu inesperado")
      q.messages << text
      nil
    end
  end

  module RejectUnexpectedFight
    def create_battle_scene
      q=JohtoEcruteakBurnedVestibuleCheck
      q.need(false,"Um combate foi instalado sem verificar seu backend") if q.active?
      super
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_ECR_BURNED_VESTIBULE_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.length==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora da fixture")
    [lines[1],ids]
  end

  def self.assert_area(id,room)
    name=room ? "Burned Tower Entrance Vestibule QA" : "Ecruteak South Regional QA"
    coords=room ? [[1,15,26],[2,15,24]] : [[1,25,32]]
    need($game_map.map_id==id && $game_map.name==name && $map_factory.maps.compact.map(&:map_id)==[id] &&
         $game_map.events.sort.map { |i,e| [i,e.x,e.y] }==coords &&
         [$game_map.width,$game_map.height]==(room ? [21,28] : [82,64]),"Mapa ou eventos fora do recorte")
    O.on_foot!
  end

  def self.interpret_without_transfer(ev)
    i=pbMapInterpreter
    need(ev.starting && !i.running?,"Pisada não acionou evento")
    i.setup_starting_event
    need(i.running? && i.instance_variable_get(:@event_id)==ev.id,"Interpretador selecionou evento errado")
    deadline=System.uptime+5
    while i.running?
      i.update
      Graphics.update
      need(System.uptime<deadline && !$game_temp.player_transferring,"Evento ficou parado ou transferiu sem permissão")
    end
    need(!ev.starting && !$game_temp.player_transferring,"Evento deixou transição pendente")
  end

  def self.step_check(dir,target)
    x,y=O.position[1,2]
    need($game_player.passable?(x,y,dir),"Motor recusou o passo")
    O.step(dir)
    O.on_foot!
    need(O.position==target,"Passo físico não chegou ao ponto exato")
    1
  end

  def self.intro_touch(dir,room,expected)
    ev=$game_map.events.fetch(2)
    need(ev.trigger==1 && ev.through && ev.list.map(&:code)==[355,0] &&
         ev.list.first.parameters==["BlueJohtoEcruteak.burned_tower"],"Não é o botão de pisada do roteiro original")
    n=@intros.length; @messages.clear
    k=step_check(dir,[room,15,24])
    interpret_without_transfer(ev)
    need(@intros.length==n+1 && @intros.last==[expected,true] && O.position==[room,15,24],
         "A pisada não chamou o roteiro exatamente uma vez")
    k
  end

  def self.run(cfg,result)
    token,(city,room)=decode_config(File.binread(cfg,241))
    home=[city,37,61]; street=[city,25,33]; doorway=[city,25,32]; inner=[room,15,23]
    phase("BURNED_TOWER_EXACT_CITY_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da prova")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    original=story.method(:burned_tower)
    rival_source=story.method(:tower_rival)
    need([original,rival_source].all? { |m| File.realpath(m.source_location.first)==File.realpath(ECR) },
         "Métodos não vieram do roteiro original")
    story.singleton_class.prepend(StoryWitness)
    need(story.method(:burned_tower).super_method==original && story.method(:tower_rival)==rival_source,
         "Roteiro original foi substituído")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Callback de música inesperado")
    BattleCreationHelperMethods.singleton_class.prepend(RejectUnexpectedFight)
    @active=true; @intros=[]; @messages=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         $player.party.empty? && ($player.autosave_steps||0)==0 && !$game_switches[96] &&
         !File.exist?(story::READY_FILE),"Perfil ou marcador de batalha não está vazio")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty?,"Já havia progresso na torre")
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    badges=$player.badges.dup; cash=$player.money
    distance=$stats.distance_walked
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    assert_area(city,false)
    legs=[O.dry_walk(street)]
    ev=$game_map.events.fetch(1)
    need(ev.trigger==1 && ev.through && ev.list.map(&:code)==[111,201,0,412,0] &&
         ev.list[0].parameters==[12,GUARD] && ev.list[1].parameters==[0,room,15,25,8,0],"Fachada não guarda transferência")

    phase("BURNED_TOWER_BEFORE_ARRIVAL_REFUSAL")
    legs<<step_check(8,doorway)
    interpret_without_transfer(ev)
    need(O.position==doorway && flags.empty? && @intros.empty? && @messages.empty?,
         "Entrou ou registrou visita antes de Ecruteak")
    denied=[*O.position,0]
    legs<<step_check(2,street)

    phase("BURNED_TOWER_NATIVE_VESTIBULE_ENTRY")
    flags[CITY]=true # Only past verified V25 receipt; this is not a new city visit.
    need(BlueRegions.award(state,"JOHTO","PLAIN"),"Fixture de Plain ausente")
    enter=O.cross(scene,{"source"=>city,"event"=>1,"threshold"=>[25,32],"destination"=>room,"arrival"=>[15,25]},dry:true)
    legs<<enter["steps"]
    assert_area(room,true)
    need(@intros.empty? && flags=={CITY=>true} && $game_player.direction==8 &&
         !File.exist?(story::READY_FILE),"A transferência registrou história ou abriu backend cedo")

    phase("BURNED_TOWER_FIRST_ORIGINAL_TOUCH")
    legs<<intro_touch(8,room,true)
    need(flags=={CITY=>true,TOWER=>true} &&
         @messages==["Burned Tower: ha sinais de antigos Pokemon lendarios por aqui."],"Intro original divergente")
    legs<<step_check(8,inner)
    at=O.position
    need(!$game_player.passable?(15,22,8),"O vestíbulo pequeno vaza para cômodos não apoiados")

    phase("BURNED_TOWER_BACKEND_STAYS_FAIL_CLOSED")
    @messages.clear
    # Backend probe, not dialogue with an installed rival (there is no actor).
    ready=story.trainers_ready?
    rival=story.tower_rival
    beasts=story.legendary_awakening
    need(!ready && rival==false && beasts==false && flags=={CITY=>true,TOWER=>true} &&
         @messages==["O combate do rival ainda nao esta instalado no piloto."],"Backend não permaneceu fechado")
    unsupported=bits([ready,rival,beasts,flags["burned_tower_rival_defeated"]])

    phase("BURNED_TOWER_TOUCH_DOES_NOT_REPEAT")
    legs<<intro_touch(2,room,false)
    need(@messages.empty? && @intros==[[true,true],[false,true]],"Intro repetiu diálogo ou prêmio")

    phase("BURNED_TOWER_EXACT_EXIT_AND_RETURN")
    out_ev=$game_map.events.fetch(1)
    need(out_ev.list.map(&:code)==[201,0] && out_ev.list.first.parameters==[0,city,25,33,2,0],
         "Soleira documentada não possui retorno exato")
    back=O.cross(scene,{"source"=>room,"event"=>1,"threshold"=>[15,26],"destination"=>city,"arrival"=>[25,33]},dry:true)
    legs<<back["steps"]
    assert_area(city,false)
    need(O.position==street && $game_player.direction==2,"Saída não retornou à fachada")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]
    need(legs==[40,1,1,1,1,1,1,2,40] && stats==[88,88,88,88] &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Distância nativa fora da revisão")
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count] &&
         flags=={CITY=>true,TOWER=>true} && !story.fog_earned? && Marshal.dump($game_switches)==switches &&
         Marshal.dump($bag)==bag && $player.money==cash && $player.badges==badges && $player.party.empty? &&
         !pbMapInterpreter.running?,"Vestíbulo alterou prêmio, badge, save ou dados globais")
    data=[home,legs,denied,[*enter["touched"],*enter["arrived"]],at,bits(@intros.flatten),unsupported,
          [*back["touched"],*back["arrived"]],[*O.position,audit[:steps],audit[:walk],Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_ECR_BURNED_VESTIBULE_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
