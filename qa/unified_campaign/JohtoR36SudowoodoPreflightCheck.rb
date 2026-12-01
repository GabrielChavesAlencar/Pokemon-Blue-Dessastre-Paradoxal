# Production callback, genuine stock item and observed missing legacy API, no battle shim.
module JohtoR36SudowoodoPreflightCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ORIGINAL="Data/blue-johto-ilex-goldenrod.rb".freeze
  LF=10.chr.freeze
  ITEM=:SQUIRTBOTTLE
  SPRITE="Followers/SUDOWOODO".freeze
  RECEIVED="goldenrod_squirtbottle_received".freeze
  CLEARED="route36_sudowoodo_cleared".freeze
  REFUSAL="A arvore da Rota 36 ainda nao pode ser enfrentada no piloto.".freeze

  def self.need(ok,msg); O.require!(ok,"R36 Sudowoodo preflight QA: #{msg}"); end
  def self.phase(label); File.binwrite(PHASE,label); end

  def self.original_callback!(callback)
    origin=callback.source_location&.first
    # RMXP may report the absolute D:/... path after loading a relative name.
    # Compare canonical full paths, not basenames. The caller stages Git blob bytes.
    need(origin && File.realpath(origin)==File.realpath(ORIGINAL),"Callback não veio do roteiro original na pasta de QA")
  end
  def self.active?; @active==true; end
  def self.trials; @trials; end
  def self.messages; @messages; end
  def self.battle_seen!
    @battles+=1
    need(false,"Ensaio de recusa iniciou uma batalha inesperada")
  end

  module StoryWitness
    def sudowoodo
      q=JohtoR36SudowoodoPreflightCheck
      return super unless q.active?
      story=BlueJohtoGoldenrod
      ready=marker?(story::SUDOWOODO_READY,story::SUDOWOODO_READY_VALUE)
      input=[plain_earned?,progress[RECEIVED]==true,$bag.has?(ITEM),ready]
      value=super
      q.trials << [*input,value==true]
      value
    end

    def pbMessage(text,*args)
      q=JohtoR36SudowoodoPreflightCheck
      return super unless q.active?
      q.need(args.empty?,"Diálogo inesperado virou menu")
      q.messages << text.to_s
      nil
    end
  end

  module ObserveNoBattle
    def create_battle_scene
      q=JohtoR36SudowoodoPreflightCheck
      q.battle_seen! if q.active?
      super
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_R36_SUDOWOODO_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire do preflight inválido")
    id=O.integers(lines[2],1).first
    need((800...1000).cover?(id),"ID fora do fixture regional")
    [lines[1],id]
  end

  def self.touch(scene,map)
    at=[map,35,9]
    ev=$game_map.events.fetch(1)
    need(O.position==at && [ev.x,ev.y]==[36,9] && ev.trigger==0 && !ev.through &&
         ev.character_name==SPRITE && ev.list.map(&:code)==[355,0] &&
         ev.list.first.parameters==["BlueJohtoGoldenrod.sudowoodo"] &&
         !ev.starting && !pbMapInterpreter.running?,"Não é o evento físico regional pinado")
    @messages=[]
    count=@trials.length
    $game_player.turn_generic(6)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão não selecionou o Sudowoodo")
    deadline=System.uptime+5
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running?
      need(System.uptime<deadline && !$game_temp.player_transferring,"Evento não finalizou")
    end
    need(O.position==at && @trials.length==count+1 && !ev.starting &&
         !ev.through && !$game_temp.player_transferring &&
         !$game_player.passable?(35,9,6),"O toque não recusou uma vez e preservou colisão")
  end

  def self.mark(rel,value)
    mode=File::WRONLY|File::CREAT|File::EXCL|File::BINARY
    File.open(rel,mode,0600) { |f| f.write(value) }
  end

  def self.deny_bump(scene,r36,x,y)
    pos=[r36,x,y]
    need(O.position==pos && !$game_player.passable?(x,y,6),"Caminho adiante abriu antes do combate")
    O.measure_foot_action(:bump,pos) do
      $game_player.move_generic(6,true)
      need(O.position==pos && $game_player.moving? &&
           $game_player.instance_variable_get(:@bumping)==true,"Bloqueio não freou movimento nativo")
      O.finish_foot_animation
    end
    scene.updateMaps
    scene.updateSpritesets
    Graphics.update
    need(O.position==pos && !$game_temp.player_transferring && !pbMapInterpreter.running?,
         "Bloqueio iniciou transferência ou interação")
    [*O.position,6,x+1,y]
  end

  def self.run(cfg,result)
    token,r36=decode_config(File.binread(cfg,241))
    home=[r36,18,9]; stance=[r36,35,9]
    phase("R36_SUDOWOODO_PHYSICAL_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !$DEBUG,
         "O ensaio não começa no oeste da R36 já comprovado")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ORIGINAL
    story=BlueJohtoGoldenrod
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música opcional fora da revisão")
    callback=story.method(:sudowoodo)
    original_callback!(callback)
    story.singleton_class.prepend(StoryWitness)
    BattleCreationHelperMethods.singleton_class.prepend(ObserveNoBattle)
    need(story.method(:sudowoodo).super_method==callback,"Testemunha não usa super")
    @active=true; @trials=[]; @messages=[]; @battles=0
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_map.events.sort.map { |n,e| [n,e.x,e.y] }==[[1,36,9],[2,36,8]] &&
         $map_factory.maps.compact.map(&:map_id)==[r36] && !$game_switches[96] && !$game_switches[97] &&
         ($player.autosave_steps||0)==0 && $player.party.empty? && !$bag.has?(ITEM) &&
         !File.exist?(story::SUDOWOODO_READY) && !File.exist?(story::FLOWER_READY),"Perfil não isolado")
    legacy=story.respond_to?(:pbWildBattle,true) || Object.private_method_defined?(:pbWildBattle) ||
           Object.method_defined?(:pbWildBattle)
    native=defined?(WildBattle) && WildBattle.respond_to?(:start_core)
    species=GameData::Species.exists?(:SUDOWOODO)
    item=GameData::Item.get(ITEM)
    stock_item=item.is_key_item? && item.pocket==8 && !item.consumed_after_use?
    need(!legacy && native && species && stock_item,"A API/espécie/item nativo mudou; reavaliar defeito")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty?,"Fixture começou com progresso")
    badges=$player.badges.dup
    money=$player.money
    distance=$stats.distance_walked
    bumps=$stats.bump_count
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    start=O.position
    legs=[O.dry_walk(stance)]
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Passo ainda pendente antes do diálogo")

    phase("R36_SUDOWOODO_DENY_WITHOUT_PLAIN")
    touch(scene,r36)
    need(@trials.last==[false,false,false,false,false] && @messages.empty? && flags.empty?,
         "Sem Plain, callback não recusou sem efeitos")

    phase("R36_SUDOWOODO_DENY_WITHOUT_FLOWER_FLAG")
    need(BlueRegions.award(state,"JOHTO","PLAIN")==true && story.plain_earned?,"Plain anterior ausente")
    touch(scene,r36)
    need(@trials.last==[true,false,false,false,false] && @messages.empty? && flags.empty?,
         "Sem o passeio pela florista, callback não recusou")

    phase("R36_SUDOWOODO_NATIVE_ITEM_SETUP")
    mark(story::FLOWER_READY,story::FLOWER_READY_VALUE)
    # Only the item is a real reward: directly invoke the previously proven
    # source and receipt, without replaying Flower Shop physical events.
    need(story.flower_shop==true && $bag.quantity(ITEM)==1 && flags=={RECEIVED=>true} &&
         @messages.last=="Florista: cuide desta SquirtBottle e observe a arvore da Rota 36!",
         "O item nativo não foi recebido pelo callback anterior")
    File.unlink(story::FLOWER_READY)
    bag=Marshal.dump($bag)
    candidate=Pokemon.new(:MACHAMP,80)
    $player.party.replace([candidate])
    need($player.able_pokemon_count==1 && candidate.hp==candidate.totalhp &&
         !BattleCreationHelperMethods.skip_battle?, "Amostra do preflight não está apta para batalha")
    party=Marshal.dump($player.party)

    phase("R36_SUDOWOODO_DENY_WITHOUT_READY_MARKER")
    touch(scene,r36)
    need(@trials.last==[true,true,true,false,false] && @messages==[REFUSAL] &&
         flags=={RECEIVED=>true} && Marshal.dump($bag)==bag && @battles==0,"Sem marcador, estado mudou")

    phase("R36_SUDOWOODO_LEGACY_API_MISSING")
    mark(story::SUDOWOODO_READY,story::SUDOWOODO_READY_VALUE)
    touch(scene,r36)
    need(@trials.last==[true,true,true,true,false] && @messages==[REFUSAL] &&
         flags=={RECEIVED=>true} && Marshal.dump($bag)==bag && @battles==0,
         "Sinalizador mascarou a ausência do alias, abriu espaço ou modificou dados")

    phase("R36_SUDOWOODO_BOTH_ROAD_LANES_STAY_CLOSED")
    native_denial=deny_bump(scene,r36,35,9)
    legs<<O.dry_walk([r36,35,8])
    fence=$game_map.events.fetch(2)
    need(fence.tile_id==1019 && !fence.through && fence.list.map(&:code)==[0],"Faixa norte fora do hold")
    fence_denial=deny_bump(scene,r36,35,8)

    phase("R36_SUDOWOODO_WEST_RETURN")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[25,1,26] && stats==[54,52,54,52] && O.position==home &&
         audit[:thresholds].empty? && audit[:landings].empty? && $stats.bump_count-bumps==2 &&
         audit[:bumps]==[[r36,35,9],[r36,35,8]],"Distância ou bloqueio divergiu")
    need($player.badges==badges && Marshal.dump($player.party)==party && $player.money==money && Marshal.dump($bag)==bag &&
         $bag.quantity(ITEM)==1 && !flags.key?(CLEARED) && @battles==0 &&
         BlueRegions.local_achievements(state,"JOHTO")==["PLAIN"] && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count] && !pbMapInterpreter.running?,
         "Mudou progressão, bolsa nativa, mapa ou save")
    bits=@trials.flatten.map { |v| v ? 1 : 0 }
    validation=[legacy,native,species,stock_item].map { |v| v ? 1 : 0 }
    data=[start,legs,stance,bits,validation,[*native_denial,*fence_denial],
          [*O.position,audit[:steps],audit[:walk],audit[:bumps].size,Dir.children(SaveData::SAVE_DIR).size],
          [@battles,flags.key?(CLEARED) ? 1 : 0,$bag.quantity(ITEM)]]
    File.binwrite(result,(["JOHTO_R36_SUDOWOODO_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
