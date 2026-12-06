module BlueUnovaNimbasaGymGate
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4038 || !$game_player ||
      [$game_player.x,$game_player.y]!=[35,14]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("INSECT") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(BlueUnovaNimbasaFerrisN::WON)
  end
end

module BlueUnovaUN05ComposedB
  QA=BlueMapIDComposedQA
  C=BlueUnovaNimbasaCoaster
  D=BlueUnovaNimbasaDaycare
  N=BlueUnovaNimbasaFerrisN
  E=BlueUnovaNimbasaElesa
  T=BlueUnovaNimbasaCoasterTrainers
  IN={"source"=>4038,"event"=>5,"threshold"=>[35,14],"destination"=>4039,"arrival"=>[7,36]}.freeze
  OUT={"source"=>4039,"event"=>12,"threshold"=>[7,37],"destination"=>4038,"arrival"=>[35,15]}.freeze
  RIDES=[
    [1,[10,30],[16,29]], [4,[22,25],[30,24]], [7,[36,20],[27,14]], [9,[22,11],[14,8]],
    [10,[14,9],[23,11]], [8,[28,14],[35,20]], [5,[29,24],[21,25]], [2,[15,29],[9,30]]
  ].map { |id,pos,land| {"source"=>4039,"event"=>id,"threshold"=>pos,"destination"=>4039,"arrival"=>land}.freeze }.freeze
  def self.inert(trigger,next_direction)
    QA.start_door(trigger)
    it=QA.start_interpreter(trigger.fetch("event"))
    deadline=System.uptime+110
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"inactive fixture triggered a ride")
      Graphics.update if it.running?
    end
    QA.step(next_direction)
  end

  def self.trainer_ride(scene,ride)
    steps=QA.start_door(ride)
    it=QA.start_interpreter(ride.fetch("event"))
    deadline=System.uptime+110
    until $game_temp.player_transferring
      it.update
      break if $game_temp.player_transferring
      QA.require!(it.running? && System.uptime<deadline,
                  "trainer ride didn't transfer after decisions #{$blue_nim_gym_battles.inspect}")
      Graphics.update
    end
    requested=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
    QA.require!(requested==[4039,*ride.fetch("arrival")],"trainer ride requested wrong platform")
    scene.transfer_player
    it.update
    QA.require!(QA.position==requested && !$game_temp.player_transferring,"trainer ride didn't arrive")
    {"steps"=>steps,"to"=>requested}
  end


  def self.talk(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Nimbasa actor didn't start")
    i=QA.start_interpreter(id)
    deadline=System.uptime+110
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Nimbasa actor transferred or battle timed out")
      Graphics.update if i.running?
    end
  end

  def self.party(move=nil)
    if move
      mon=Pokemon.new(:LAPRAS,95)
      mon.moves.replace([Pokemon::Move.new(move)])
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
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-un05b-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-un05b-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4038,4039].all? { |id| infos.key?(id) } &&
      ![4010,4015,4040,4049,4050].any? { |id| infos.key?(id) },"wrong temporary gym scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4038,21,36]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    [D::TYPE,N::TYPE,T::TYPE,E::TYPE].each_with_index do |t,i|
      GameData::TrainerType.register({id:t,real_name:"Nimbasa QA",gender:(i==3 ? 1 : 0),base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(t)
    end
    stock=%i[TM72 TM072 TM048 TM43].map { |id| x=GameData::Item.get(id);[x.move,x.field_use] }
    QA.require!(stock==[[:AVALANCHE,5],[:ELECTROBALL,5],[:VOLTSWITCH,5],[:VOLTSWITCH,5]] &&
      !GameData::Item.exists?(E::ITEM),"stock TR source differs")
    GameData::Item.register({id:E::ITEM,real_name:"TM de Unova - Volt Switch",pocket:9,price:0,
      field_use:3,move: :VOLTSWITCH,consumable:false,real_description:"TM regional de QA."})
    bs=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Nimbasa composition exhausted turn guard" if @rounds>14
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){bs.new}
    end)
    $blue_un05b_battles=[]
    $blue_un05b_lines=[]
    $blue_nim_gym_battles=$blue_un05b_battles
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        name=args.fetch(0).name
        result=super
        $blue_un05b_battles<<[name,result]
        result
      end
    end)
    def BlueUnovaNimbasaDaycare.pbMessage(line); $blue_un05b_lines<<[:daycare,line]; end
    def BlueUnovaNimbasaFerrisN.pbMessage(line); $blue_un05b_lines<<[:n,line]; end
    def BlueUnovaNimbasaElesa.pbMessage(line); $blue_un05b_lines<<[:elesa,line]; end
    s=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=s
    flags=s.fetch("field_events")
    initials=[D::ARRIVED]
    flags["UNOVA"]=initials.dup
    QA.require!(BlueRegions.award(s,"UNOVA","INSECT"),"unable to prepare Castelia prior stage")
    crystals=BlueRegions.crystal_total(s,0)
    talk(2,[23,32])
    talk(3,[34,25])
    QA.require!($bag.quantity(D::ITEM)==0 && $blue_un05b_lines.empty?,"pre-rescue gifts or story")
    QA.start_door(IN)
    i=QA.start_interpreter(5)
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring,"gym opened before N")
    end
    party(:SURF)
    talk(1,[21,31])
    talk(2,[23,32])
    talk(2,[23,32])
    talk(3,[34,25])
    talk(3,[34,25])
    talk(4,[37,25])
    QA.require!($bag.quantity(D::ITEM)==1 && $blue_un05b_lines.count { |x| x[0]==:n }==2 &&
      flags["UNOVA"]==initials+[D::PLASMA,D::BIKE,N::REVEAL,N::WON] &&
      $blue_un05b_battles==[["Recruta Plasma",1],["N",1]],"outside state did not compose")
    gym_trips=[QA.cross(scene,IN)]
    party(:ICEBEAM)
    rides=[trainer_ride(scene,RIDES[0])]
    a={"source"=>4039,"event"=>3,"threshold"=>C::SWITCHES.fetch(:a)}
    b={"source"=>4039,"event"=>6,"threshold"=>C::SWITCHES.fetch(:b)}
    inert(a,2)
    rides<<QA.cross(scene,RIDES[1])
    inert(b,2)
    rides<<QA.cross(scene,RIDES[2])
    rides<<trainer_ride(scene,RIDES[3])
    before_loss=flags["UNOVA"].dup
    party
    talk(11,E::STAND)
    QA.require!($blue_un05b_battles.last==["Elesa",2] && flags["UNOVA"]==before_loss &&
      BlueRegions.crystal_total(s,0)==crystals && $bag.quantity(E::ITEM)==0,"Elesa defeat awarded progress")
    party(:ICEBEAM)
    talk(11,E::STAND)
    talk(11,E::STAND)
    QA.require!($bag.quantity(E::ITEM)==1 && BlueRegions.local_achievements(s,"UNOVA").count("BOLT")==1 &&
      BlueRegions.crystal_total(s,0)==crystals+1 && flags["UNOVA"]==before_loss+[E::WON,E::PAID] &&
      $blue_un05b_battles==[["Recruta Plasma",1],["N",1],["Magnolia",1],["Cody",1],["Rolan",1],
        ["Colette",1],["Elesa",2],["Elesa",1]],"gym state did not compose into exactly one Bolt, crystal and TM")
    RIDES[4..].each { |ride| rides<<QA.cross(scene,ride) }
    gym_trips<<QA.cross(scene,OUT)
    QA.require!(rides.size==8 && gym_trips.size==2 && QA.position==[4038,35,15] &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(0,13,d) } &&
      (Dir.children(saves)-["Game.rxdata"]).empty?,"wrong gym returns or premature Route 5")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1:1:1:1:1:1:2:1|8|2|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaUN05BNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaUN05BNoModal)
  PluginManager.runPlugins
  BlueUnovaUN05ComposedB.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
