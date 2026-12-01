# Stock MapFactory border in both directions, guarded on both maps.
module JohtoR36R37NativeCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  XS=[26,27,28,29].freeze
  FLAG="route36_opened".freeze
  PRIOR="route36_sudowoodo_cleared".freeze

  def self.need(ok,msg); O.require!(ok,"R36/R37 QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.active?; @active==true; end
  def self.answers; @answers; end
  def self.messages; @messages; end

  module StoryWitness
    def route36
      q=JohtoR36R37NativeCheck
      ans=super
      q.answers << [ans,progress[FLAG]==true,progress[PRIOR]==true] if q.active?
      ans
    end
    def pbMessage(text,*args)
      q=JohtoR36R37NativeCheck
      return super unless q.active?
      q.need(args.empty?,"Menu original inesperado")
      q.messages << text
      nil
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_R36_R37_NATIVE_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.length==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture")
    [lines[1],ids]
  end

  def self.bits(arr); arr.map { |v| v ? 1 : 0 }; end

  def self.paired_open?(r36,r37)
    [r36,r37].map { |n| $game_self_switches[[n,3,"A"]]==true }
  end

  def self.borders(r36,r37)
    factory=$map_factory
    out=XS.map { |x| factory.isPassableFromEdge?(x,-1) }
    back=XS.map { |x| factory.isPassable?(r36,x,0) }
    need($game_map.map_id==r36 && !$game_temp.player_transferring && $map_factory.equal?(factory) &&
         ($map_factory.maps.compact.map(&:map_id)-[r36,r37]).empty?,"Consulta de bordas trocou de mapa")
    bits(out+back)
  end

  def self.assert_border_map(map,id,name,y,opened)
    expected=XS.each_with_index.map { |x,j| [j+1,x,y] }
    expected += [[5,36,8],[6,36,9]] if y==0
    need(map.map_id==id && map.name==name && map.events.sort.map { |n,e| [n,e.x,e.y] }==expected,
         "Mapa/cruzamento fora da revisão")
    map.events.each do |n,ev|
      if n==3 && opened
        need(ev.tile_id==0 && ev.character_name.empty? && ev.through && ev.list.map(&:code)==[0],
             "Par de soleiras não abriu por página nativa")
      else
        need(ev.tile_id==1019 && !ev.through,"Outra faixa perdeu colisão")
      end
    end
  end

  def self.touch(scene,r36,r37,allowed)
    ev=$game_map.events.fetch(3)
    remote='$game_self_switches[['+r37.to_s+',3,"A"]]=true; $map_factory.maps.find { |m| m.map_id=='+r37.to_s+' }&.refresh'
    need(O.position==[r36,28,1] && ev.trigger==0 && ev.tile_id==1019 && !ev.through &&
         ev.list.map(&:code)==[111,123,355,0,412,0] && ev.list[0].parameters==[12,"BlueJohtoEcruteak.route36"] &&
         ev.list[1].parameters==["A",0] && ev.list[2].parameters==[remote] &&
         paired_open?(r36,r37)==[false,false] && !ev.starting && !pbMapInterpreter.running?,
         "Ação não é o guardião físico original da R36")
    n=@answers.size; @messages.clear
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não selecionou o guardião exato")
    deadline=System.uptime+6
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running?
      need(System.uptime<deadline && !$game_temp.player_transferring,"Ação não terminou")
    end
    scene.updateMaps
    need(O.position==[r36,28,1] && @answers.size==n+1 &&
         paired_open?(r36,r37)==[allowed,allowed] && !pbMapInterpreter.running?,
         "A mudou mapa, liberou ostensivamente ou aplicou callback errado")
  end

  def self.mark(path,value)
    File.open(path,File::WRONLY|File::CREAT|File::EXCL|File::BINARY,0600) { |f| f.write(value) }
  end

  def self.step_check(dir,target)
    x,y=O.position[1,2]
    need($game_player.passable?(x,y,dir),"Acesso físico bloqueado")
    O.step(dir)
    O.on_foot!
    need(O.position==target,"Passo físico não chegou ao ponto exato")
    1
  end

  def self.run(cfg,result)
    token,(r36,r37)=decode_config(File.binread(cfg,241))
    home=[r36,18,9]; a=[r36,28,0]; b=[r37,28,22]; target=[r37,28,12]
    phase("R36_R37_NATIVE_NEGATIVE_BORDER_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Base regional ou spawn mudou")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    load ECR
    story=BlueJohtoEcruteak
    original=story.method(:route36)
    need(File.realpath(original.source_location.first)==File.realpath(ECR),"Roteiro original diverge")
    story.singleton_class.prepend(StoryWitness)
    need(story.method(:route36).super_method==original,"Roteiro original não foi delegado")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Callback de música inesperado")
    @active=true; @answers=[]; @messages=[]
    O.start_new
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $PokemonGlobal.blue_regions.nil? &&
         $player.party.empty? && ($player.autosave_steps||0)==0 && !$game_switches[96] &&
         paired_open?(r36,r37)==[false,false],"Perfil iniciou com passagem ou estado")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","PLAIN"),"Plain fixture inválida")
    flags["ilex_passed"]=true   # Via etapa anterior comprovada; não reencenar Ilex.
    need(story.route35==true,"Callback existente R35 não aceitou fixture")
    shop=BlueJohtoGoldenrod
    mark(shop::FLOWER_READY,shop::FLOWER_READY_VALUE)
    # Use the pinned reward, but suppress only its dialogue on the fixture.
    shop.singleton_class.send(:define_method,:pbMessage) { |_,*args| raise "Menu da floricultura" unless args.empty? }
    need(shop.flower_shop==true && $bag.quantity(:SQUIRTBOTTLE)==1 &&
         flags=={"ilex_passed"=>true,"route35_visited"=>true,"goldenrod_squirtbottle_received"=>true},
         "Requisitos originais da R36 não foram atingidos")
    File.unlink(shop::FLOWER_READY)
    before=flags.dup
    bag=Marshal.dump($bag)
    switches=Marshal.dump($game_switches)
    badges=$player.badges.dup
    cash=$player.money
    distance=$stats.distance_walked
    factory=$map_factory
    method=factory.method(:setCurrentMap)
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    assert_border_map($game_map,r36,"Route 36 West Regional QA",0,false)
    assert_border_map(factory.getMapNoAdd(r37),r37,"Route 37 Regional QA",22,false)
    legs=[]
    [26,27,28].each do |x|
      legs<<O.dry_walk([r36,x,1])
      need(!$game_player.passable?(x,1,8),"Faixa R36 x=#{x} permitiu aproximação prematura")
    end
    need(!$game_player.passable?(29,1,8) && !$game_map.passable?(29,1,0,$game_player),
         "Parede natural sob a quarta faixa mudou")
    blocked=borders(r36,r37)
    need(blocked==[0]*8,"MapFactory de borda contornou evento pelo mapa vizinho")
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Passo ficou pendente")

    phase("R36_R37_NATIVE_ONE_SHOT_GUARD")
    touch(scene,r36,r37,false)
    need(@answers==[[false,false,false]] && flags==before &&
         @messages==["A arvore da Rota 36 ainda bloqueia o caminho para Ecruteak."] &&
         borders(r36,r37)==blocked,"Sem vitória, o roteiro abriu a costura")

    phase("R36_R37_NATIVE_GUARD_OPENS_ONE_MIRRORED_PAIR")
    flags[PRIOR]=true # Only previously verified V23.1 result, no battle replay.
    touch(scene,r36,r37,true)
    need(@answers==[[false,false,false],[true,true,true]] && flags==before.merge(PRIOR=>true,FLAG=>true) &&
         @messages==["O caminho da Rota 36 foi liberado."],"Flag não veio do callback original e único")
    after=borders(r36,r37)
    need(after==[0,0,1,0,0,0,1,0],"O acesso nativo não liberou somente o par x28")
    assert_border_map($game_map,r36,"Route 36 West Regional QA",0,true)
    assert_border_map(factory.getMapNoAdd(r37),r37,"Route 37 Regional QA",22,true)
    legs<<step_check(8,a)

    phase("R36_R37_NATIVE_PBS_OUTBOUND")
    outbound=O.cross_pbs(scene,a,b,8)
    assert_border_map($game_map,r37,"Route 37 Regional QA",22,true)
    need($map_factory.equal?(factory) && O.position==b && !$game_player.passable?(28,22,6) &&
         !$game_player.passable?(28,22,4),"Desvio lateral ou fábrica diferente na R37")

    phase("R36_R37_NATIVE_WAYPOINT")
    legs<<O.dry_walk(target)
    at=O.position
    legs<<O.dry_walk(b)
    phase("R36_R37_NATIVE_PBS_RETURN")
    back=O.cross_pbs(scene,b,a,2)
    assert_border_map($game_map,r36,"Route 36 West Regional QA",0,true)
    need(!$game_player.passable?(28,0,6) && !$game_player.passable?(28,0,4),"Desvio lateral reabriu na R36")
    legs<<step_check(2,[r36,28,1])
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]
    need(legs==[40,1,1,1,12,12,1,38] && stats==[108,108,108,108] &&
         audit[:thresholds].empty? && audit[:landings].empty? && audit[:bumps].empty?,
         "Passos da ida/volta fora do esperado #{legs.inspect}/#{stats.inspect}")
    need(O.position==home && flags==before.merge(PRIOR=>true,FLAG=>true) &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count] &&
         Marshal.dump($game_switches)==switches && Marshal.dump($bag)==bag && $player.money==cash &&
         $player.badges==badges && $player.party.empty? && paired_open?(r36,r37)==[true,true] &&
         $map_factory.equal?(factory) && factory.method(:setCurrentMap)==method &&
         ($map_factory.maps.compact.map(&:map_id)-[r36,r37]).empty? && !pbMapInterpreter.running?,
         "Prova alterou save, família de mapas, flags globais ou dados nativos")
    data=[home,legs,blocked,bits(@answers.flatten),after,outbound,at,back,
          [*O.position,audit[:steps],audit[:walk],Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_R36_R37_NATIVE_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
