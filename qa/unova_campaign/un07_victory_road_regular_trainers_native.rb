module BlueUnovaVictoryRoadTrainerQA
  DATA=BlueUnovaVictoryRoadBW1::TRAINERS
  EVENTS={
    shanta:[[25,30],7,:UNOVA_QA_KANTO_VICTORY_ACEF],
    dwayne:[[29,30],8,:UNOVA_QA_KANTO_VICTORY_ACEM],
    tiffany:[[32,26],9,:UNOVA_QA_KANTO_VICTORY_VETF],
    tyrone:[[36,27],10,:UNOVA_QA_KANTO_VICTORY_BELT],
    cathy:[[50,24],11,:UNOVA_QA_KANTO_VICTORY_ACEF],
    logan:[[54,23],12,:UNOVA_QA_KANTO_VICTORY_DOCTOR],
    david:[[52,6],13,:UNOVA_QA_KANTO_VICTORY_ACEM],
    martell:[[55,7],14,:UNOVA_QA_KANTO_VICTORY_VETM]
  }.freeze
  def self.stamp(id); "VICTORY_ROAD_#{id.to_s.upcase}_BEATEN"; end
  def self.team(id)
    npc=NPCTrainer.new(id.to_s.capitalize,EVENTS.fetch(id).last)
    npc.party.replace(DATA.fetch(id).last.map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender unless gender==2
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    npc
  end
  def self.rows(t)
    t.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end
  def self.interact(id)
    return false if @busy || $DEBUG || !$game_map || $game_map.map_id!=4074 || !$game_player ||
      [$game_player.x,$game_player.y]!=EVENTS.fetch(id).first || $game_player.direction!=8 ||
      !$player || $player.able_pokemon_count<1
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND")
    f=state.fetch("field_events")
    past=f.fetch("UNOVA",[])
    mark=stamp(id)
    if past.include?(mark)
      $player.party.each(&:heal) if id==:logan
      return false
    end
    kind=DATA.fetch(id)[1]
    return false if kind==:double && $player.able_pokemon_count<2
    @busy=true
    begin
      setBattleRule(kind.to_s,"canlose","nomoney")
      return false unless TrainerBattle.start_core(team(id))==1
      f["UNOVA"]=past+[mark]
      $player.party.each(&:heal) if id==:logan
      true
    ensure
      @busy=false
    end
  end
end

module BlueUnovaVictoryRoadNeutral
  MID=4074
  BADGES=%w[TRIO BASIC INSECT BOLT QUAKE JET FREEZE LEGEND].freeze
  def self.open?(x,y)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MID || !$game_player ||
      [$game_player.x,$game_player.y]!=[x,y]
    state=BlueUnovaFennelCut.regional_state
    state && (BADGES-BlueRegions.local_achievements(state,"UNOVA")).empty?
  end
end

module BlueUnovaVictoryRoadNeutralQA
  QA=BlueMapIDComposedQA
  LINKS=[
    [[16,32],[25,34]],[[24,35],[15,32]],[[35,24],[46,25]],
    [[45,26],[34,24]],[[57,13],[47,7]],[[46,8],[56,13]]
  ].each_with_index.map { |(at,to),i|
    {"source"=>4074,"destination"=>4074,"event"=>i+1,"threshold"=>at,"arrival"=>to}
  }.freeze
  def self.closed
    QA.start_door(LINKS[0])
    it=QA.start_interpreter(1)
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Victory Road accepted an unearned badge path")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4074,16,32],"unqualified entrance moved the player")
    QA.step(4)
  end
  T=BlueUnovaVictoryRoadTrainerQA
  def self.interact(who)
    point,id,_=T::EVENTS.fetch(who)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Victory Road actor could not be faced: #{who}")
    it=QA.start_interpreter(id)
    limit=System.uptime+120
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"trainer unexpectedly stalled or transferred")
      Graphics.update if it.running?
    end
  end
  def self.prepare
    T::EVENTS.values.map(&:last).uniq.each do |type|
      gender=type.to_s.end_with?("F") ? 1 : 0
      GameData::TrainerType.register({id:type,real_name:"Victory Road QA",gender:gender,base_money:0,skill_level:32})
    end
    T::EVENTS.each_key { |n| QA.require!(T.rows(T.team(n))==T::DATA.fetch(n).last,"stock party did not compile: #{n}") }
    klass=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        $vr_double_created=@battle.sideSizes==[2,2] if $vr_current_opponent==:logan
        @rounds=(@rounds || 0)+1
        raise "Victory Road battle stalled" if @rounds>28
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(index,*)
        living=@battle.battlers.compact.select { |b| b.index%2!=index%2 && !b.fainted? }
        living.first&.index || 1
      end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new { define_method(:create_battle_scene){klass.new} })
    $vr_decisions=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        t=args.fetch(0)
        who=t.name.downcase.to_sym
        raise "wrong BW1 opponent" unless BlueUnovaVictoryRoadTrainerQA.rows(t)==BlueUnovaVictoryRoadTrainerQA::DATA.fetch(who).last
        result=super
        $vr_decisions<<[who,result]
        result
      end
    end)
  end
  def self.win(who,state)
    team=(who==:logan ? [:MEWTWO,:GARDEVOIR] : [:MEWTWO]).map do |species|
      mon=Pokemon.new(species,96)
      mon.moves.replace([Pokemon::Move.new(who==:logan ? :SHADOWBALL : :FLAMETHROWER)])
      mon.hp=mon.totalhp-1
      mon
    end
    $player.party.replace(team)
    $vr_current_opponent=who
    interact(who)
    $vr_current_opponent=nil
    QA.require!($vr_decisions.last==[who,1] && state.fetch("field_events").fetch("UNOVA",[]).include?(T.stamp(who)),
      "native victory missing: #{who}")
    if who==:logan
      QA.require!($player.party.all? { |mon| mon.hp==mon.totalhp },"Logan did not heal both active Pokémon")
      $player.party.first.hp-=2
      interact(who)
      QA.require!($player.party.first.hp==$player.party.first.totalhp,"repeat doctor visit did not heal")
    end
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-victory-road-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-victory-road-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4074) && ![4040,4041,4045,4055].any? { |n| infos.key?(n) },
      "fixture mounted more than Victory Road")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4074,8,44]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    badges=BlueUnovaVictoryRoadNeutral::BADGES
    badges.first(7).each { |badge| QA.require!(BlueRegions.award(state,"UNOVA",badge),"missing antecendent badge") }
    closed
    QA.require!(BlueRegions.award(state,"UNOVA","LEGEND"),"couldn't prepare final badge")
    state["current"]="SINNOH"
    closed
    state["current"]="UNOVA"
    prepare
    traversals=[QA.cross(scene,LINKS.fetch(0))]
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    interact(:shanta)
    QA.require!($vr_decisions==[[:shanta,2]] &&
      !state.fetch("field_events").fetch("UNOVA",[]).include?(T.stamp(:shanta)),"defeat cleared a trainer")
    %i[shanta dwayne tiffany tyrone].each { |n| win(n,state) }
    traversals<<QA.cross(scene,LINKS.fetch(2))
    %i[cathy logan].each { |n| win(n,state) }
    traversals<<QA.cross(scene,LINKS.fetch(4))
    %i[david martell].each { |n| win(n,state) }
    QA.require!($vr_decisions==[[:shanta,2]]+T::EVENTS.keys.map { |n| [n,1] } && $vr_double_created,
      "eight real wins or Logan native double not proved")
    QA.path_to([55,1]).each { |move| QA.step(move) }
    QA.require!(QA.position==[4074,55,1] && [2,4,6,8].none? { |m| $game_map.passableStrict?(55,0,m) },
      "an actual League doorway opened prematurely")
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    [5,3,1].each { |i| traversals<<QA.cross(scene,LINKS.fetch(i)) }
    QA.path_to([8,44]).each { |move| QA.step(move) }
    QA.require!(traversals.size==6 && traversals.all? { |proof| proof.fetch("steps")>0 } &&
      QA.position==[4074,8,44] && (Dir.children(saves)-["Auto 1.rxdata"]).empty?,"missing safe return in Victory Road")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n8:1:1|6|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaVictoryRoadNeutralQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaVictoryRoadNeutralQANoModal)
  PluginManager.runPlugins
  BlueUnovaVictoryRoadNeutralQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
