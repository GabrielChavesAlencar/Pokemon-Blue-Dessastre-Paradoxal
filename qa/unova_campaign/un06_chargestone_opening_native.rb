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

module BlueUnovaChargestoneOpeningQA
  QA=BlueMapIDComposedQA
  E=BlueUnovaChargestoneOpening
  WARN={"source"=>4014,"event"=>2,"threshold"=>[19,26]}.freeze
  EXIT={"source"=>4014,"event"=>1,"threshold"=>[19,29],"destination"=>4051,"arrival"=>[21,1]}.freeze

  def self.drain(id)
    i=QA.start_interpreter(id)
    limit=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"warning or professor triggered transfer")
      Graphics.update if i.running?
    end
  end
  def self.warning
    QA.step(2) if QA.position==[4014,19,26]
    QA.start_door(WARN)
    drain(2)
  end
  def self.gift
    QA.path_to([19,17]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(3).starting,"Juniper event did not activate")
    drain(3)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-chargestone-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-chargestone-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4014,4051].all? { |id| infos.key?(id) } &&
      ![4019,4032,4040,4052].any? { |id| infos.key?(id) },"too many maps in early cave story")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4014,19,28]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*)
        raise "N's late battle started during his early warning"
      end
    end)
    $blue_unova_opening_lines=[]
    def BlueUnovaChargestoneOpening.pbMessage(line); $blue_unova_opening_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    treat=BlueUnovaDriftveilClayReward::PAID
    previous=[BlueUnovaDriftveilClay::WON,treat]
    flags=state.fetch("field_events")
    flags["UNOVA"]=previous.dup
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE") && GameData::Item.exists?(E::ITEM) &&
      $bag.add_all(E::ITEM,1),"missing Quake fixture or stock Lucky Egg")
    gift
    QA.require!($bag.quantity(E::ITEM)==1 && $blue_unova_opening_lines.empty?,"gift before warning")
    state["current"]="KANTO"
    warning
    QA.require!($blue_unova_opening_lines.empty?,"warning from wrong region")
    state["current"]="UNOVA"
    warning
    warning
    QA.require!($blue_unova_opening_lines==E::WARN_LINES && flags["UNOVA"]==previous+[E::INTRO],"missing unique warning")
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==BlueUnovaChargestoneOpening::ITEM && $blue_unova_opening_busy
        super
      end
    end)
    $blue_unova_opening_busy=true
    gift
    QA.require!($bag.quantity(E::ITEM)==1 && !flags["UNOVA"].include?(E::GIFT),"false delivery after bag rejection")
    $blue_unova_opening_busy=false
    gift
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    gift
    QA.require!($bag.quantity(E::ITEM)==2 && $blue_unova_opening_lines.length==3 &&
      $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==previous+[E::INTRO,E::GIFT],
      "gift missing or duplicated")
    QA.path_to([19,14]).each { |dir| QA.step(dir) }
    $game_player.move_generic(8,true)
    QA.require!(QA.position==[4014,19,14],"first crystal or late cave unexpectedly unlocked")
    back=QA.cross(scene,EXIT)
    QA.require!(back.fetch("steps")>0 && QA.position==[4051,21,1] && Dir.empty?(saves),"unsafe opening return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:3")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaChargestoneOpeningNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaChargestoneOpeningNoModal)
  PluginManager.runPlugins
  BlueUnovaChargestoneOpeningQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
