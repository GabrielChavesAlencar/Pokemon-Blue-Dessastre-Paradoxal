module BlueUnovaTwistGate
  SURF_PAID="ROUTE7_ALDER_SURF_HM_DELIVERED".freeze
  ARRIVED="ICIRRUS_ARRIVED_FROM_TWIST".freeze
  def self.at?(mid,point)
    !$DEBUG && $game_map && $game_map.map_id==mid && $game_player && [$game_player.x,$game_player.y]==point
  end
  def self.local
    s=BlueUnovaFennelCut.regional_state
    return nil unless s && BlueRegions.local_achievements(s,"UNOVA").include?("JET")
    marks=s.fetch("field_events")
    marks if marks.fetch("UNOVA",[]).include?(SURF_PAID)
  end
  def self.open?
    at?(4052,[39,15]) && !local.nil?
  end
  def self.arrival
    return false unless at?(4024,[20,32])
    events=local
    return false unless events
    f=events.fetch("UNOVA",[])
    return false if f.include?(ARRIVED)
    events["UNOVA"]=f+[ARRIVED]
    true
  end
end

module BlueUnovaTwistSnowFixture
  def setup(mid)
    value=super
    if mid==4069 && $blue_unova_twist_snow
      s=load_data("Data/blue-unova-twist-snow.rxdata")
      raise "snow fixture changed dimensions" unless s.width==@map.width && s.height==@map.height
      @map.instance_variable_set(:@data,s.data)
    end
    value
  end
end
Game_Map.prepend(BlueUnovaTwistSnowFixture)

module BlueUnovaUN06ComposedC
  QA=BlueMapIDComposedQA
  E=BlueUnovaTwistGate
  D=BlueUnovaRoute7Surf
  LINKS=[
    [4052,1,[39,15],4069,[20,28]],[4069,2,[45,8],4024,[20,32]],
    [4024,1,[20,33],4069,[44,8]],[4069,1,[20,29],4052,[38,15]]
  ].map { |a,id,point,b,arrival|
    {"source"=>a,"event"=>id,"threshold"=>point,"destination"=>b,"arrival"=>arrival}.freeze
  }.freeze
  CONFIRM={"source"=>4024,"event"=>2,"threshold"=>[20,32]}.freeze

  def self.drain(id)
    i=QA.start_interpreter(id)
    until_at=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"unexpected transfer or hung threshold")
      Graphics.update if i.running?
    end
  end
  def self.closed
    QA.start_door(LINKS.first)
    drain(1)
    QA.require!(QA.position==[4052,39,15],"Twist opened before Alder")
    QA.step(4)
  end

  def self.talk(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"west gate Route 7 actor event did not start")
    i=QA.start_interpreter(id)
    deadline=System.uptime+110
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Route 7 actor unexpectedly transferred or timed out")
      Graphics.update if i.running?
    end
  end
  def self.rows(npc)
    npc.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
  end


  def self.earn_surf(flags)
    GameData::TrainerType.register({id:D::TYPE,real_name:"Cheren QA",gender:0,base_money:0,skill_level:32})
    stock=GameData::Item.get(D::ITEM)
    QA.require!(stock.move==:SURF && stock.field_use==4,"wrong stock HM03")
    scene_type=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Route 7 Cheren stalled in composite" if @rounds>18
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){scene_type.new}
    end)
    $blue_unova_twist_battles=[]
    $blue_unova_twist_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        raise "wrong Route 7 Cheren team" unless foe.name=="Cheren" &&
          BlueUnovaUN06ComposedC.rows(foe)==BlueUnovaRoute7CherenBW1.party(:SNIVY)
        result=super
        $blue_unova_twist_battles<<result
        result
      end
    end)
    def BlueUnovaRoute7Surf.pbMessage(line); $blue_unova_twist_lines<<line; end
    talk(3,D::ALDER)
    QA.require!($bag.quantity(D::ITEM)==0,"Alder delivered Surf before Cheren")
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    talk(2,D::CHEREN)
    QA.require!($blue_unova_twist_battles==[2] && !flags["UNOVA"].include?(D::WON),
      "defeat advanced the mountain gate")
    good=Pokemon.new(:STARMIE,95)
    good.moves.replace([Pokemon::Move.new(:ICEBEAM)])
    $player.party.replace([good])
    talk(2,D::CHEREN)
    QA.require!($blue_unova_twist_battles==[2,1] && flags["UNOVA"].include?(D::WON) &&
      !flags["UNOVA"].include?(E::SURF_PAID),"Cheren stamp or premature HM03")
    talk(3,D::ALDER)
    talk(3,D::ALDER)
    QA.require!($bag.quantity(D::ITEM)==1 && $blue_unova_twist_lines.length==1 && flags["UNOVA"].include?(E::SURF_PAID),
      "no real or a repeated Surf grant")
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-twist-icirrus-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-twist-icirrus-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4024,4052,4069].all? { |id| infos.key?(id) } &&
      ![4012,4014,4017,4025,4040,4053].any? { |id| infos.key?(id) },"unexpected active routes")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4052,12,25]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","JET"),"failed to prepare Jet")
    flags=state.fetch("field_events")
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    flags["UNOVA"]=["MISTRALTON_SKYLA_DEFEATED"]
    closed
    earn_surf(flags)
    state["current"]="KANTO"
    closed
    state["current"]="UNOVA"
    proof=[]
    [false,true].each do |snow|
      $blue_unova_twist_snow=snow
      proof<<QA.cross(scene,LINKS[0])
      distance=snow ? 68 : 44
      QA.require!(QA.path_to([44,8]).size==distance && !$game_player.pbTerrainTag.ice,"wrong mountain fixture or auto-ice terrain")
      proof<<QA.cross(scene,LINKS[1])
      unless $game_map.events.fetch(2).starting
        QA.step(8)
        QA.start_door(CONFIRM)
      end
      drain(2)
      QA.require!(flags["UNOVA"].count(E::ARRIVED)==1 &&
        [2,4,6,8].none? { |d| $game_map.passableStrict?(20,0,d) || $game_map.passableStrict?(43,15,d) },
        "Icirrus arrival missing or future exits opened")
      saved=flags["UNOVA"].dup
      flags["UNOVA"]=[]
      proof<<QA.cross(scene,LINKS[2])
      QA.require!(QA.path_to([20,28]).size==distance,"wrong seasonal fixture on return")
      proof<<QA.cross(scene,LINKS[3])
      flags["UNOVA"]=saved
    end
    QA.require!(proof.size==8 && proof.all? { |row| row.fetch("steps")>0 } && QA.position==[4052,38,15] &&
      (Dir.children(saves)-["Game.rxdata"]).empty?,"season routes trapped the player")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n44:68|8:2|2:1|1|"+Dir.children(saves).length.to_s)
  ensure
    $blue_unova_twist_snow=false
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaTwistIcirrusNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaTwistIcirrusNoModal)
  PluginManager.runPlugins
  BlueUnovaUN06ComposedC.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
