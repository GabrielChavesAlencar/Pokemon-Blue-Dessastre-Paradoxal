module BlueUnovaColdStorageContainerQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaColdStorageContainer
  TRIPS=[
    [[9,24],8,[9,8],16], [[9,8],6,[24,8],15],
    [[24,8],4,[9,8],15], [[9,8],2,[9,24],16]
  ].freeze

  def self.slide(scene,trip)
    a,d,b,steps=trip
    QA.require!(QA.position==[4015,*a] && !$game_player.pbTerrainTag.ice &&
      !$PokemonGlobal.ice_sliding,"tried starting a slide on the wrong tile")
    $game_player.move_generic(d,true) # The only commanded direction per lane.
    deadline=System.uptime+20
    moving=false
    positions=[]
    loop do
      Graphics.update
      Input.update
      scene.update
      point=[$game_player.x,$game_player.y]
      positions << point if positions.last!=point
      moving||=$PokemonGlobal.ice_sliding
      break if point==b && !$game_player.moving? && !$PokemonGlobal.ice_sliding
      QA.require!($game_map.map_id==4015 && (a[0]==b[0] ? point[0]==a[0] : point[1]==a[1]) &&
        System.uptime<deadline,"native slide didn't stop at the intended bank: #{trip.inspect} got #{point.inspect}")
    end
    QA.require!(moving && positions.length==steps && !$game_player.pbTerrainTag.ice &&
      $game_player.walk_anime,"slide did not use native automatic movement or restore animation")
    positions.length
  end

  def self.talk(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"container actor was not activated")
    interp=QA.start_interpreter(id)
    until_at=System.uptime+100
    while interp.running?
      interp.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"container caused a transfer or stalled")
      Graphics.update if interp.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "unexpected pre-existing regional service" if defined?(BlueRegions) || defined?(BlueRegionData)
    registry=Module.new
    registry.const_set(:REGISTRY,load_data("Data/blue-unova-cold-storage-registry.dat"))
    Object.const_set(:BlueRegionData,registry)
    load File.expand_path("Data/blue-unova-cold-storage-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4015) && ![4019,4021,4040,4050].any? { |n| infos.key?(n) },
      "expected only a temporary Cold Storage")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4015,17,27]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    dry=QA.path_to([9,24])
    QA.require!(dry.all? { |d| [2,4,6,8].include?(d) } && GameData::TerrainTag.get(12).ice,
      "wrong path or game ice id")
    dry.each { |d| QA.step(d) }
    out=[slide(scene,TRIPS[0]),slide(scene,TRIPS[1])]
    QA.require!($game_map.events.size==5,"missing or extra container events")
    EVENT::TYPES.each_with_index do |(_key,type),gender|
      GameData::TrainerType.register({id:type,real_name:"Plasma QA",gender:gender,base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(type)
    end
    scene_type=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Cold Storage battle did not finish" if @rounds>12
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { scene_type.new }
    end)
    $blue_cold_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        actual=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        table=BlueUnovaColdStorageBW1::PARTIES
        key=table.keys.find { |id| table[id]==actual }
        raise "wrong BW1 grunt team" unless key && foe.party.all? { |m| m.item_id.nil? }
        decision=super
        $blue_cold_results<<[key,decision]
        decision
      end
    end)
    $blue_cold_lines=[]
    def BlueUnovaColdStorageContainer.pbMessage(line); $blue_cold_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    events=state.fetch("field_events")
    events["UNOVA"]=[]
    QA.require!(BlueRegions.award(state,"UNOVA","BOLT"),"cannot prepare Bolt")
    talk(1,[24,4])
    QA.require!($blue_cold_lines.empty?,"opened before Driftveil arrival")
    events["UNOVA"]=[EVENT::ARRIVED]
    talk(2,EVENT::ACTORS.fetch(:sandile_guard))
    QA.require!($blue_cold_results.empty?,"trainer available before finding the container")
    state["current"]="KANTO"
    talk(1,[24,4])
    QA.require!($blue_cold_lines.empty?,"borrowed region opened container")
    state["current"]="UNOVA"
    talk(1,[24,4])
    QA.require!($blue_cold_lines==EVENT::LINES && events["UNOVA"]==[EVENT::ARRIVED,EVENT::FOUND],"wrong container scene")
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    talk(2,EVENT::ACTORS.fetch(:sandile_guard))
    QA.require!($blue_cold_results==[[:sandile_guard,2]] && events["UNOVA"]==[EVENT::ARRIVED,EVENT::FOUND],
      "losing counted as victory")
    battle_order=[:trubbish_guard,:sandile_guard,:scraggy_guard,:liepard_guard]
    ids=EVENT::ACTORS.keys
    battle_order.each_with_index do |key,i|
      strong=Pokemon.new(:LAPRAS,95)
      strong.moves.replace([Pokemon::Move.new(:SURF)])
      $player.party.replace([strong])
      talk(ids.index(key)+2,EVENT::ACTORS.fetch(key))
      QA.require!($blue_cold_results.last==[key,1] &&
        events["UNOVA"].include?(EVENT::CLEARED)==(i==3),"wrong Cold Storage count")
    end
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk(1,[24,4])
    talk(2,EVENT::ACTORS.fetch(:sandile_guard))
    QA.require!($blue_cold_lines==EVENT::LINES && $blue_cold_results==[[:sandile_guard,2]]+battle_order.map { |k| [k,1] },
      "container or recruited fights replayed")
    persisted=$PokemonGlobal.blue_regions
    QA.require!(persisted.fetch("field_events").fetch("UNOVA").grep(/PARTNER|CLAY|QUAKE/).empty? &&
      !BlueRegions.local_achievements(persisted,"UNOVA").include?("QUAKE"),
      "report from Cheren, Clay or Quake appeared without their scenes")
    QA.path_to([24,8]).each { |d| QA.step(d) }
    back=[slide(scene,TRIPS[2]),slide(scene,TRIPS[3])]
    QA.path_to([17,27]).each { |d| QA.step(d) }
    QA.require!([out,back]==[[16,15],[15,16]] && QA.position==[4015,17,27] && (Dir.children(saves)-["Game.rxdata"]).empty?,
      "one of four ice paths failed or profile wrote unexpected files")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n16:15:15:16|2:1:1:1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaColdStorageContainerNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaColdStorageContainerNoModal)
  PluginManager.runPlugins
  BlueUnovaColdStorageContainerQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
