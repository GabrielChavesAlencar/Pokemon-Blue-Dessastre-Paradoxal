module BlueUnovaUN05ComposedD
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaDriftveilPlasmaClimax
  PORT=BlueUnovaDriftveilColdGate
  FIGHT=BlueUnovaColdStorageContainer
  ENTRY={"source"=>4019,"event"=>1,"threshold"=>[15,31],"destination"=>4015,"arrival"=>[17,27]}.freeze
  CONFIRM={"source"=>4015,"event"=>2,"threshold"=>[17,27]}.freeze
  ESCAPE={"source"=>4015,"event"=>1,"threshold"=>[17,28],"destination"=>4019,"arrival"=>[15,30]}.freeze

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
    QA.require!($game_map.events.fetch(id).starting,"scripted Driftveil actor didn't react")
    i=QA.start_interpreter(id)
    until_at=System.uptime+120
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"scene caused unexpected transfer")
      Graphics.update if i.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-driftveil-storage-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-driftveil-storage-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4015,4019].all? { |id| infos.key?(id) } &&
      ![4020,4021,4039,4040,4050,4065].any? { |id| infos.key?(id) },"unexpected maps for Driftveil event QA")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4019,40,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    marks=state.fetch("field_events")
    $blue_unova_prison_lines=[]
    $blue_unova_d_lines=[]
    $blue_unova_d_results=[]
    def BlueUnovaDriftveilPlasmaClimax.pbMessage(line); $blue_unova_prison_lines<<line; end
    def BlueUnovaDriftveilColdGate.pbMessage(line); $blue_unova_d_lines<<[:assignment,line]; end
    def BlueUnovaColdStorageContainer.pbMessage(line); $blue_unova_d_lines<<[:container,line]; end
    FIGHT::TYPES.each_with_index do |(_label,type),gender|
      GameData::TrainerType.register({id:type,real_name:"Plasma QA",gender:gender,base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(type)
    end
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "composed Cold Storage fight stalled" if @rounds>12
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){battle_scene.new}
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        rows=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        t=BlueUnovaColdStorageBW1::PARTIES
        key=t.keys.find { |k| t[k]==rows }
        raise "wrong BW1 recruit roster" unless key && foe.party.all? { |m| m.item_id.nil? }
        result=super
        $blue_unova_d_results<<[key,result]
        result
      end
    end)
    QA.require!(BlueRegions.award(state,"UNOVA","BOLT"),"failed to prepare Bolt")
    marks["UNOVA"]=[PORT::ARRIVED]
    QA.start_door(ENTRY)
    j=QA.start_interpreter(1)
    until_at=System.uptime+4
    while j.running?
      j.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"cold gate bypassed assignment")
      Graphics.update if j.running?
    end
    talk(2,PORT::CLAY_STAND)
    QA.require!(marks["UNOVA"]==[PORT::ARRIVED,PORT::ASSIGNED],"Clay assignment missing")
    inbound=QA.cross(scene,ENTRY)
    QA.require!(!marks["UNOVA"].include?(PORT::ENTERED),"arrival advanced on warp request")
    unless $game_map.events.fetch(2).starting
      QA.step(8)
      QA.start_door(CONFIRM)
    end
    j=QA.start_interpreter(2)
    deadline=System.uptime+4
    while j.running?
      j.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"arrival unexpectedly transferred")
      Graphics.update if j.running?
    end
    QA.require!(marks["UNOVA"]==[PORT::ARRIVED,PORT::ASSIGNED,PORT::ENTERED],"cold arrival didn't carry real assignment")
    QA.path_to([9,24]).each { |v| QA.step(v) }
    slide(scene,[[9,24],8,[9,8],16])
    slide(scene,[[9,8],6,[24,8],15])
    party=Pokemon.new(:MAGIKARP,2)
    party.moves.replace([Pokemon::Move.new(:SPLASH)])
    party.hp=1
    $player.party.replace([party])
    first=FIGHT::ACTORS.keys.first
    talk(6,FIGHT::ACTORS.fetch(first))
    QA.require!($blue_unova_d_results.empty?,"grunt started before Zinzolin")
    talk(5,[24,4])
    talk(6,FIGHT::ACTORS.fetch(first))
    QA.require!($blue_unova_d_results==[[first,2]] && !marks["UNOVA"].include?(FIGHT.flag(first)),"loss counted")
    FIGHT::ACTORS.each_with_index do |(key,point),index|
      if index==3
        talk(3,EVENT::CHEREN_POINT)
        talk(4,EVENT::CLAY_POINT)
        QA.require!($blue_unova_prison_lines.empty?,"report or custody before four player wins")
      end
      party=Pokemon.new(:LAPRAS,95)
      party.moves.replace([Pokemon::Move.new(:SURF)])
      $player.party.replace([party])
      talk(6+index,point)
      QA.require!(marks["UNOVA"].include?(FIGHT.flag(key)),"real recruit win did not advance")
    end
    QA.require!(marks["UNOVA"].include?(FIGHT::CLEARED) &&
      $blue_unova_d_results==[[first,2]]+FIGHT::ACTORS.keys.map { |k| [k,1] } &&
      $blue_unova_d_lines.map(&:first)==[:assignment,:container,:container],"Cold Storage didn't compose")
    talk(3,EVENT::CHEREN_POINT)
    talk(4,EVENT::CLAY_POINT)
    QA.require!(marks["UNOVA"].last(2)==[EVENT::REPORTED,EVENT::CUSTODY] && $blue_unova_prison_lines.length==2,
      "Cheren report and Clay custody did not use actual recruit wins")
    QA.path_to([24,8]).each { |d| QA.step(d) }
    slide(scene,[[24,8],4,[9,8],15])
    slide(scene,[[9,8],2,[9,24],16])
    # The generic search excludes event tiles; the arrival marker is a through event.
    QA.path_to([17,26]).each { |d| QA.step(d) }
    previous=marks["UNOVA"].dup
    QA.step(2)
    if $game_map.events.fetch(2).starting
      i=QA.start_interpreter(2)
      until_at=System.uptime+3
      while i.running?
        i.update
        QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"arrival marker unexpectedly transferred")
        Graphics.update if i.running?
      end
    end
    QA.require!(QA.position==[4015,17,27] && marks["UNOVA"]==previous,"reverse walk repeated the arrival marker")
    outbound=QA.cross(scene,ESCAPE)
    later=marks["UNOVA"].dup
    marks["UNOVA"]=later-[EVENT::CUSTODY]
    talk(3,EVENT::GHETSIS_POINT)
    QA.require!($blue_unova_prison_lines.length==2 && !marks["UNOVA"].include?(EVENT::RELEASED),
      "Ghetsis release bypassed custody")
    marks["UNOVA"]=later
    talk(3,EVENT::GHETSIS_POINT)
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk(3,EVENT::GHETSIS_POINT)
    replayed=$PokemonGlobal.blue_regions
    QA.require!($blue_unova_prison_lines.length==4 &&
       replayed.fetch("field_events").fetch("UNOVA")==later+[EVENT::RELEASED] &&
       !BlueRegions.local_achievements(replayed,"UNOVA").include?("QUAKE") &&
       inbound.fetch("steps")>0 && outbound.fetch("steps")>0 && (Dir.children(saves)-["Game.rxdata"]).empty?,
       "release replayed or sandbox changed the badge")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:1:1|2|16:15:15:16|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaDriftveilPlasmaNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaDriftveilPlasmaNoModal)
  PluginManager.runPlugins
  BlueUnovaUN05ComposedD.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
