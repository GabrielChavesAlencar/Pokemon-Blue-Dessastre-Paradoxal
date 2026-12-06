module BlueUnovaPinwheelSkullQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaPinwheelSkull
  GATE=BlueUnovaPinwheelGate

  def self.act(index)
    QA.path_to(EVENT::POINTS.fetch(index)).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    id=index+1
    QA.require!($game_map.events.fetch(id).starting,"quest actor not started")
    it=QA.start_interpreter(id)
    deadline=System.uptime+20
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"quest event timed out or transferred")
      Graphics.update if it.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-pinwheel-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-pinwheel-regions.rb",Dir.pwd)
    Game_Map.prepend(GATE::ScratchMapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4044) && ![4010,4035,4040,4048,4065].any? { |n| infos.key?(n) },
      "wrong isolated forest quest")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4044,46,29]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(GameData::Item.exists?(EVENT::MOON) && !GameData::Item.exists?(:DRAGONSKULL) &&
      !GameData::Item.exists?(EVENT::SKULL),"stock item catalog changed")
    GameData::Item.register({id:EVENT::SKULL,real_name:"Caveira de Dragão (QA)",pocket:8,price:0,
                            flags:["KeyItem"],consumable:false,real_description:"Peça do museu de Nacrene."})
    QA.require!(GameData::Item.get(EVENT::SKULL).is_key_item?,"quest item isn't key")
    $blue_skull_lines=[]
    def BlueUnovaPinwheelSkull.pbMessage(line); $blue_skull_lines << line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"Basic state missing")
    events=state.fetch("field_events")
    pre=[GATE::THEFT,GATE::PLAN]+BlueUnovaPinwheelGrunts::STEPS.map { |step| BlueUnovaPinwheelGrunts.flag(step) }
    events["UNOVA"]=pre[0...-1]
    QA.require!(GATE.restore($game_map) && $bag.add_all(EVENT::MOON,2),"failed stage or preexisting Moon Stones")
    act(0)
    QA.require!($bag.quantity(EVENT::SKULL)==0 && $blue_skull_lines.empty?,"skull awarded before final victory")
    events["UNOVA"]=pre.dup
    act(0)
    QA.require!($bag.quantity(EVENT::SKULL)==1 && events["UNOVA"]==pre+[EVENT::HELD],"skull not acquired")
    act(2)
    QA.require!($bag.quantity(EVENT::SKULL)==1 && $bag.quantity(EVENT::MOON)==2 &&
      !events["UNOVA"].include?(EVENT::RETURNED),"handoff skipped Gorm")
    act(1)
    QA.require!($blue_skull_lines.size==3 && events["UNOVA"]==pre+[EVENT::HELD,EVENT::GORM],"Gorm scene missing")
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,quantity=1)
        return false if $blue_pinwheel_refuse_moon && item==:MOONSTONE
        super
      end
    end)
    $blue_pinwheel_refuse_moon=true
    act(2)
    $blue_pinwheel_refuse_moon=false
    QA.require!($bag.quantity(EVENT::SKULL)==1 && $bag.quantity(EVENT::MOON)==2 &&
      events["UNOVA"]==pre+[EVENT::HELD,EVENT::GORM],"capacity failure lost the skull or advanced")
    act(2)
    QA.require!($bag.quantity(EVENT::SKULL)==0 && $bag.quantity(EVENT::MOON)==3 &&
       events["UNOVA"]==pre+[EVENT::HELD,EVENT::GORM,EVENT::RETURNED],"wrong skull and Moon Stone transfer")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    [0,1,2].each { |i| act(i) }
    QA.require!($bag.quantity(EVENT::SKULL)==0 && $bag.quantity(EVENT::MOON)==3 && $blue_skull_lines.size==4 &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(20,0,d) } && Dir.empty?(saves),
      "replay granted item, opened bridge or wrote save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1:1:1:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaPinwheelSkullNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaPinwheelSkullNoModal)
  PluginManager.runPlugins
  BlueUnovaPinwheelSkullQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
