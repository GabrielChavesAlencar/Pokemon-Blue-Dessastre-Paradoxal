module BlueUnovaMistraltonRoute7Entrance
  ARRIVED="MISTRALTON_ARRIVED_FROM_CHARGESTONE".freeze
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4032 || !$game_player ||
      [$game_player.x,$game_player.y]!=[43,18]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(ARRIVED)
  end
end

module BlueUnovaRoute7SurfQA
  QA=BlueMapIDComposedQA
  E=BlueUnovaRoute7Surf
  IN={"source"=>4032,"event"=>1,"threshold"=>[43,18],"destination"=>4052,"arrival"=>[1,24]}.freeze
  OUT={"source"=>4052,"event"=>1,"threshold"=>[0,24],"destination"=>4032,"arrival"=>[42,18]}.freeze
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


  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-route7-surf-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-route7-surf-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4032,4052].all? { |id| infos.key?(id) } &&
      ![4012,4014,4033,4040,4069].any? { |id| infos.key?(id) },"wrong Route 7 active maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4032,40,18]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    arrived="MISTRALTON_ARRIVED_FROM_CHARGESTONE"
    done="MISTRALTON_SKYLA_DEFEATED"
    flags=state.fetch("field_events")
    flags["UNOVA"]=[arrived]
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"failed to prepare Quake")
    go=QA.cross(scene,IN)
    GameData::TrainerType.register({id:E::TYPE,real_name:"Cheren QA",gender:0,base_money:0,skill_level:32})
    stock=GameData::Item.get(E::ITEM)
    QA.require!(stock.move==:SURF && stock.field_use==4,"wrong stock HM03")
    %i[SNIVY TEPIG OSHAWOTT].each do |k|
      QA.require!(rows(E.foe(k.to_s))==BlueUnovaRoute7CherenBW1.party(k),"a BW1 roster did not compile")
    end
    cls=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Route 7 Cheren took too many turns" if @rounds>18
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){cls.new}
    end)
    $blue_r7_surf_battles=[]
    $blue_r7_surf_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        raise "wrong BW1 Route 7 Cheren team" unless foe.name=="Cheren" &&
          BlueUnovaRoute7SurfQA.rows(foe)==BlueUnovaRoute7CherenBW1.party(:SNIVY)
        result=super
        $blue_r7_surf_battles<<result
        result
      end
    end)
    def BlueUnovaRoute7Surf.pbMessage(line); $blue_r7_surf_lines<<line; end
    $player.party.replace([Pokemon.new(:STARMIE,95)])
    talk(2,E::CHEREN)
    QA.require!($blue_r7_surf_battles.empty?,"Cheren appeared before Jet")
    QA.require!(BlueRegions.award(state,"UNOVA","JET"),"failed to prepare Jet")
    flags["UNOVA"]=[arrived,done]
    talk(3,E::ALDER)
    QA.require!($bag.quantity(E::ITEM)==0 && $blue_r7_surf_lines.empty?,"Alder gave Surf before Cheren")
    state["current"]="KANTO"
    talk(2,E::CHEREN)
    QA.require!($blue_r7_surf_battles.empty?,"wrong active region")
    state["current"]="UNOVA"
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    talk(2,E::CHEREN)
    talk(3,E::ALDER)
    QA.require!($blue_r7_surf_battles==[2] && $bag.quantity(E::ITEM)==0 &&
      flags["UNOVA"]==[arrived,done],"defeat advanced to Surf")
    good=Pokemon.new(:STARMIE,95)
    good.moves.replace([Pokemon::Move.new(:ICEBEAM)])
    $player.party.replace([good])
    talk(2,E::CHEREN)
    QA.require!($blue_r7_surf_battles==[2,1] && flags["UNOVA"]==[arrived,done,E::WON] &&
      $bag.quantity(E::ITEM)==0,"Cheren delivered Surf instead of Alder")
    talk(3,E::ALDER)
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk(3,E::ALDER)
    QA.require!($bag.quantity(E::ITEM)==1 && $blue_r7_surf_lines.length==1 &&
      $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==[arrived,done,E::WON,E::PAID] &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(39,15,d) },"duplicated Surf or premature Twist Mountain")
    $PokemonGlobal.blue_regions.fetch("field_events")["UNOVA"]=[]
    back=QA.cross(scene,OUT)
    QA.require!(go.fetch("steps")>0 && back.fetch("steps")>0 && QA.position==[4032,42,18] &&
      (Dir.children(saves)-["Game.rxdata"]).empty?,"unsafe Route 7 return or unexpected save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1|4|2|1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute7SurfNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute7SurfNoModal)
  PluginManager.runPlugins
  BlueUnovaRoute7SurfQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
