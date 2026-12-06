module BlueUnovaUN05ComposedC
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaRoute5Bridge
  IDS={route_to_bridge:2,bridge_to_route:1,bridge_to_city:2,city_to_bridge:1}.freeze

  def self.actor(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"actor didn't start")
    interp=QA.start_interpreter(id)
    deadline=System.uptime+110
    while interp.running?
      interp.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"actor requested an unexpected transfer")
      Graphics.update if interp.running?
    end
  end

  def self.edge(key)
    mid,x,y,destination,tx,ty=EVENT::MOVES.fetch(key)
    {"source"=>mid,"event"=>IDS.fetch(key),"threshold"=>[x,y],"destination"=>destination,"arrival"=>[tx,ty]}
  end

  def self.blocked(key)
    d=edge(key)
    QA.start_door(d)
    i=QA.start_interpreter(d.fetch("event"))
    deadline=System.uptime+3
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"closed bridge requested transfer")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[d.fetch("source"),*d.fetch("threshold")],"closed gate moved player")
  end

  def self.journey_setup
    [BlueUnovaR5Cheren::TYPE,*BlueUnovaRoute5Alder::FOE_TYPES.values].each_with_index do |type,i|
      GameData::TrainerType.register({id:type,real_name:"Route 5 QA",gender:(i==1 ? 1 : 0),base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(type)
    end
    QA.require!(GameData::TrainerType.back_sprite_filename(BlueUnovaR5Cheren::TYPE),"no native partner back sprite")
    t=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Route 5 composition stalled in battle" if @rounds>12
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*)
        @battle.battlers.compact.find { |b| b.index.odd? && !b.fainted? }.index
      end
      def pbStartBattle(battle)
        $blue_un05c_sides<<[battle.pbSideSize(0),battle.pbSideSize(1)]
        super
      end
    end
    $blue_un05c_sides=[]
    $blue_un05c_battles=[]
    $blue_un05c_alder=[]
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { t.new }
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*foes)
        names=foes.map(&:name)
        if names==["Cheren"]
          raise "unexpected ally in the rival fight" if $PokemonGlobal.partner
        elsif names==["Sarah","Billy"]
          raise "not the native temporary Cheren partner" unless $PokemonGlobal.partner && $PokemonGlobal.partner[1]=="Cheren"
        else
          raise "wrong battle in Route 5 composition"
        end
        result=super
        $blue_un05c_battles<<[names,result]
        result
      end
    end)
    def BlueUnovaRoute5Alder.pbMessage(line); $blue_un05c_alder<<line; end
  end

  def self.party(strong)
    if strong
      mon=Pokemon.new(:STARMIE,95)
      mon.moves.replace([Pokemon::Move.new(:THUNDERBOLT)])
    else
      mon=Pokemon.new(:MAGIKARP,2)
      mon.moves.replace([Pokemon::Move.new(:SPLASH)])
      mon.hp=1
    end
    $player.party.replace([mon])
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-r5-bridge-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-r5-bridge-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4019,4020,4050].all? { |id| infos.key?(id) } &&
      ![4015,4021,4038,4040,4065].any? { |id| infos.key?(id) },"unexpected temporary maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4020,42,7]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $blue_bridge_lines=[]
    def BlueUnovaRoute5Bridge.pbMessage(line); $blue_bridge_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    events=state.fetch("field_events")
    events["UNOVA"]=["NIMBASA_ELESA_DEFEATED"]
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    journey_setup
    QA.require!(BlueRegions.award(state,"UNOVA","BOLT"),"could not prepare Bolt")
    QA.path_to([23,7]).each { |d| QA.step(d) }
    $game_player.move_generic(4,true)
    QA.require!(QA.position==[4020,23,7] && !EVENT.lowered?,"raised deck let the player through")
    begin
      witness=[QA.cross(scene,edge(:bridge_to_route))]
    rescue RuntimeError=>e
      raise "#{e.message}; eastern reverse from #{QA.position.inspect}, facing=#{$game_player.direction}, lowered=#{EVENT.lowered?.inspect}, debug=#{$DEBUG.inspect}"
    end
    side=[EVENT::ROUTE,1,13]
    QA.require!(QA.position==side,"could not return from raised bridge")
    blocked(:route_to_bridge)
    actor(1,EVENT::LEVER)
    QA.require!($blue_bridge_lines.empty? && !EVENT.lowered?,"lowered before Alder")
    party(true)
    actor(4,BlueUnovaRoute5Alder::ALDER_STAND)
    QA.require!($blue_un05c_alder.empty?,"Alder skipped the Route 5 rival")
    party(false)
    actor(3,BlueUnovaR5Cheren::STAND)
    QA.require!(!events["UNOVA"].include?(BlueUnovaR5Cheren::DONE),"rival loss opened Alder")
    party(true)
    actor(3,BlueUnovaR5Cheren::STAND)
    QA.require!(events["UNOVA"].include?(BlueUnovaR5Cheren::DONE),"rival win did not feed Alder")
    actor(4,BlueUnovaRoute5Alder::ALDER_STAND)
    QA.require!($blue_un05c_alder.size==1 && !EVENT.lowered?,"rival opened the bridge instead of Alder")
    actor(5,BlueUnovaRoute5Alder::FIGHT_STAND)
    QA.require!(events["UNOVA"].include?(BlueUnovaRoute5Alder::DONE) && !$PokemonGlobal.partner &&
      $blue_un05c_sides==[[1,1],[1,1],[2,2]] &&
      $blue_un05c_battles==[[["Cheren"],2],[["Cheren"],1],[["Sarah","Billy"],1]],
      "double battle missing, partner leaked or order changed")
    state["current"]="KANTO"
    actor(1,EVENT::LEVER)
    QA.require!($blue_bridge_lines.empty? && !EVENT.lowered?,"lowered in the wrong region")
    state["current"]="UNOVA"
    actor(1,EVENT::LEVER)
    actor(1,EVENT::LEVER)
    QA.require!(EVENT.lowered? && $blue_bridge_lines==EVENT::LINES && !events["UNOVA"].include?(EVENT::ARRIVED),
      "wrong or duplicated drawbridge dialogue, or premature arrival")
    witness<<QA.cross(scene,edge(:route_to_bridge))
    QA.require!(QA.path_to([1,7]).length==41,"lowered deck didn't furnish a real 41-step crosswalk")
    witness<<QA.cross(scene,edge(:bridge_to_city))
    QA.require!(!events["UNOVA"].include?(EVENT::ARRIVED),"gave arrival mark on warp request instead of conversation")
    actor(2,EVENT::CITY_STAND)
    actor(2,EVENT::CITY_STAND)
    QA.require!(events["UNOVA"].count(EVENT::ARRIVED)==1 && $blue_bridge_lines.length==3,
      "Driftveil arrival missing or duplicated")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    witness<<QA.cross(scene,edge(:city_to_bridge))
    witness<<QA.cross(scene,edge(:bridge_to_route))
    QA.require!(witness.size==5 && QA.position==side && (Dir.children(saves)-["Game.rxdata"]).empty? &&
      $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA").include?(EVENT::ARRIVED),"round trip failed")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n5:41:2:1|2:1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaBridgeNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaBridgeNoModal)
  PluginManager.runPlugins
  BlueUnovaUN05ComposedC.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
