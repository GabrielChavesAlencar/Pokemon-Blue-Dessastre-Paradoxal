module BlueUnovaChargestoneEntry
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4051 || !$game_player ||
      [$game_player.x,$game_player.y]!=[21,0]
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    local=state.fetch("field_events").fetch("UNOVA",[])
    [BlueUnovaDriftveilClay::WON,BlueUnovaDriftveilClayReward::PAID].all? { |mark| local.include?(mark) }
  end
end

module BlueUnovaUN06SeamA1QA
  QA=BlueMapIDComposedQA
  E=BlueUnovaDriftveilBiancaFly
  R=BlueUnovaDriftveilClayReward
  CAVE={"source"=>4051,"event"=>2,"threshold"=>[21,0],"destination"=>4014,"arrival"=>[19,28]}.freeze
  CAVE_OUT={"source"=>4014,"event"=>1,"threshold"=>[19,29],"destination"=>4051,"arrival"=>[21,1]}.freeze
  IN={"source"=>4019,"event"=>1,"threshold"=>[0,14],"destination"=>4051,"arrival"=>[32,23]}.freeze
  OUT={"source"=>4051,"event"=>1,"threshold"=>[33,23],"destination"=>4019,"arrival"=>[1,14]}.freeze

  def self.closed
    QA.start_door(IN)
    i=QA.start_interpreter(1)
    deadline=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Route 6 opened before Bianca's earned gift")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[4019,0,14],"closed boundary moved player")
    QA.step(6)
  end
  def self.talk
    QA.path_to(E::STAND).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(2).starting,"west gate Bianca event did not start")
    i=QA.start_interpreter(2)
    deadline=System.uptime+110
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Bianca unexpectedly transferred or timed out")
      Graphics.update if i.running?
    end
  end
  def self.rows(npc)
    npc.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
  end

  def self.clay
    QA.path_to(R::CONTACT).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(3).starting,"could not talk to Clay on Route 6")
    i=QA.start_interpreter(3)
    until_at=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"Clay item talk caused a transfer")
      Graphics.update if i.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-driftveil-fly-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-driftveil-fly-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4014,4019,4051].all? { |id| infos.key?(id) } &&
      ![4021,4032,4033,4040].any? { |id| infos.key?(id) },"unexpected portal maps for Bianca")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4019,10,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    GameData::TrainerType.register({id:E::TYPE,real_name:"Bianca QA",gender:1,base_money:0,skill_level:32})
    item=GameData::Item.get(E::ITEM)
    QA.require!(item.move==:FLY && item.field_use==4,"wrong stock HM02")
    %i[SNIVY TEPIG OSHAWOTT].each do |k|
      QA.require!(rows(E.foe(k.to_s))==BlueUnovaDriftveilBiancaBW1.party(k),"a BW1 roster did not compile")
    end
    t=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Driftveil Bianca battle exceeded turn guard" if @rounds>16
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){t.new}
    end)
    $blue_unova_fly_results=[]
    $blue_unova_fly_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        raise "wrong BW1 Bianca team at Driftveil" unless foe.name=="Bianca" &&
          BlueUnovaUN06SeamA1QA.rows(foe)==BlueUnovaDriftveilBiancaBW1.party(:SNIVY)
        result=super
        $blue_unova_fly_results<<result
        result
      end
    end)
    def BlueUnovaDriftveilBiancaFly.pbMessage(line); $blue_unova_fly_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    flags=state.fetch("field_events")
    clay=BlueUnovaDriftveilClay::WON
    earned_baseline=[clay,"DRIFTVEIL_GHETSIS_RELEASED_TEAM"]
    flags["UNOVA"]=earned_baseline.dup
    $player.party.replace([Pokemon.new(:STARMIE,95)])
    talk
    QA.require!($blue_unova_fly_results.empty? && $bag.quantity(E::ITEM)==0,"Bianca before Quake")
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"could not prepare Quake")
    state["current"]="KANTO"
    talk
    QA.require!($blue_unova_fly_results.empty?,"borrowed region started Bianca")
    state["current"]="UNOVA"
    closed
    poor=Pokemon.new(:MAGIKARP,2)
    poor.moves.replace([Pokemon::Move.new(:SPLASH)])
    poor.hp=1
    $player.party.replace([poor])
    talk
    QA.require!($blue_unova_fly_results==[2] && flags["UNOVA"]==earned_baseline &&
      $bag.quantity(E::ITEM)==0,"loss granted HM02 or stamped win")
    strong=Pokemon.new(:STARMIE,95)
    strong.moves.replace([Pokemon::Move.new(:THUNDERBOLT)])
    $player.party.replace([strong])
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==BlueUnovaDriftveilBiancaFly::ITEM && $blue_unova_fly_refuse
        super
      end
    end)
    $blue_unova_fly_refuse=true
    talk
    QA.require!($blue_unova_fly_results==[2,1] && flags["UNOVA"]==earned_baseline+[E::WON] &&
      $bag.quantity(E::ITEM)==0,"failed delivery reopened fight or consumed pending reward")
    closed
    $blue_unova_fly_refuse=false
    talk
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    QA.require!($blue_unova_fly_results==[2,1] && $bag.quantity(E::ITEM)==1 &&
      $blue_unova_fly_lines.size==1 && $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==earned_baseline+[E::WON,E::PAID],
      "Fly gift was not unique or missing after retry")
    GameData::Item.register({id:R::ITEM,real_name:"TM de Unova - Bulldoze",pocket:9,price:0,field_use:3,
      move: :BULLDOZE,consumable:false,real_description:"TM regional de QA."})
    $blue_unova_seam_lines=[]
    def BlueUnovaDriftveilClayReward.pbMessage(line); $blue_unova_seam_lines<<line; end
    QA.require!($bag.quantity(R::ITEM)==0,"Bulldoze granted with Fly instead of at Clay")
    go=QA.cross(scene,IN)
    QA.start_door(CAVE)
    i=QA.start_interpreter(2)
    deadline=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"cave bypassed the Clay contact")
      Graphics.update if i.running?
    end
    QA.step(2)
    clay()
    clay()
    s=$PokemonGlobal.blue_regions.fetch("field_events")
    QA.require!($bag.quantity(R::ITEM)==1 && $blue_unova_seam_lines.length==1 &&
      s.fetch("UNOVA")==earned_baseline+[E::WON,E::PAID,R::PAID],"Route 6 gift did not compose into cave readiness")
    cave=QA.cross(scene,CAVE)
    QA.require!(QA.position==[4014,19,28] && $game_map.events.size==1 &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(19,0,d) },"later Chargestone story opened early")
    escape=QA.cross(scene,CAVE_OUT)
    s["UNOVA"]=[]
    back=QA.cross(scene,OUT)
    QA.require!([go,cave,escape,back].all? { |r| r.fetch("steps")>0 } && QA.position==[4019,1,14] &&
      (Dir.children(saves)-["Game.rxdata"]).empty?,"unsafe entry or wrong controlled save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1|4|1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaDriftveilBiancaNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaDriftveilBiancaNoModal)
  PluginManager.runPlugins
  BlueUnovaUN06SeamA1QA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
