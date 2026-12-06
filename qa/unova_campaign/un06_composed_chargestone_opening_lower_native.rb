module BlueUnovaChargestoneOpeningStair
  def self.open?
    events=BlueUnovaChargestoneCrystal.local
    return false unless events && $game_map && $game_map.map_id==4014 &&
      $game_player && [$game_player.x,$game_player.y]==[21,6]
    needed=[BlueUnovaChargestoneOpening::INTRO,BlueUnovaChargestoneOpening::GIFT,BlueUnovaChargestoneCrystal::DONE]
    needed.all? { |mark| events.fetch("UNOVA",[]).include?(mark) }
  end
end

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

module BlueUnovaChargestoneOpeningCrystalBinding
  def local
    events=super
    return nil unless events
    marks=events.fetch("UNOVA",[])
    events if [BlueUnovaChargestoneOpening::INTRO,BlueUnovaChargestoneOpening::GIFT].all? { |m| marks.include?(m) }
  end
end
BlueUnovaChargestoneCrystal.singleton_class.prepend(BlueUnovaChargestoneOpeningCrystalBinding)

module BlueUnovaChargestoneOpeningComposedQA
  QA=BlueMapIDComposedQA
  C=BlueUnovaChargestoneCrystal
  ENTRY={"source"=>4051,"event"=>1,"threshold"=>[21,0],"destination"=>4014,"arrival"=>[19,28]}.freeze
  EXIT={"source"=>4014,"event"=>1,"threshold"=>[19,29],"destination"=>4051,"arrival"=>[21,1]}.freeze

  def self.crystal_position
    row=$game_map.events.fetch(C::CRYSTAL)
    [row.x,row.y]
  end
  def self.push
    QA.path_to(C::STAND).each { |direction| QA.step(direction) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(C::CRYSTAL).starting,"no action on the authored crystal")
    i=QA.start_interpreter(C::CRYSTAL)
    deadline=System.uptime+5
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"crystal caused a portal or stalled")
      Graphics.update if i.running?
    end
  end
  def self.opening_action(id,target,touch=false)
    if touch
      QA.start_door({"source"=>4014,"event"=>id,"threshold"=>target})
    else
      QA.path_to(target).each { |d| QA.step(d) }
      $game_player.turn_up
      $game_player.check_event_trigger_there([0])
      QA.require!($game_map.events.fetch(id).starting,"opening actor not triggered")
    end
    i=QA.start_interpreter(id)
    limit=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"opening action caused portal")
      Graphics.update if i.running?
    end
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
      ![4019,4021,4032,4040,4052,4069].any? { |id| infos.key?(id) },"unexpected cave proof maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4014,19,28]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    flags=state.fetch("field_events")
    clay=BlueUnovaDriftveilClay::WON
    gift=BlueUnovaDriftveilClayReward::PAID
    flags["UNOVA"]=[clay,gift]
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"couldn't prepare Quake")
    opening=BlueUnovaChargestoneOpening
    $blue_unova_comp_open_lines=[]
    def BlueUnovaChargestoneOpening.pbMessage(line); $blue_unova_comp_open_lines<<line; end
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*)
        raise "N battle was activated during the opening"
      end
    end)
    before=$bag.quantity(opening::ITEM)
    push
    QA.require!(crystal_position==C::ORIGINAL && !flags["UNOVA"].include?(C::DONE),"crystal before warning or Lucky Egg")
    opening_action(3,[19,17])
    QA.require!($bag.quantity(opening::ITEM)==before,"Lucky Egg before warning")
    opening_action(8,[19,26],true)
    QA.require!(flags["UNOVA"].include?(opening::INTRO) &&
      $blue_unova_comp_open_lines==opening::WARN_LINES,"warning didn't advance true state")
    push
    QA.require!(crystal_position==C::ORIGINAL && !flags["UNOVA"].include?(C::DONE),"first crystal before Juniper")
    opening_action(3,[19,17])
    opening_action(3,[19,17])
    QA.require!($bag.quantity(opening::ITEM)==before+1 && $blue_unova_comp_open_lines.length==3,"Lucky Egg missing or duplicated")
    QA.path_to(C::STAND).each { |direction| QA.step(direction) }
    QA.require!(QA.position==[4014,*C::STAND],"wrong starting point for collision probe")
    $game_player.move_generic(8,true)
    QA.require!(QA.position==[4014,*C::STAND] && crystal_position==C::ORIGINAL,"upper gallery already open")
    push
    QA.require!(crystal_position==C::RECESS && flags["UNOVA"]==[clay,gift,opening::INTRO,opening::GIFT,C::DONE],"crystal did not settle or stamp")
    path=QA.path_to([19,7])
    QA.require!(path.length==7,"cleared path length changed")
    path.each { |direction| QA.step(direction) }
    QA.require!(QA.position==[4014,19,7] && !$game_player.pbTerrainTag.ice &&
      [2,4,6,8].none? { |dir| $game_map.passableStrict?(19,0,dir) },"wrong dry gallery or open Mistralton exit")
    outward=QA.cross(scene,EXIT)
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    inbound=QA.cross(scene,ENTRY)
    frozen=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!(crystal_position==C::RECESS && frozen.count(C::DONE)==1,"crystal position or stamp reset on reentry")
    # With Juniper and the opening cast installed, the walk may detour around NPCs.
    reentry=QA.path_to([19,7])
    QA.require!(reentry.size.between?(21,35),"unexpected reopened gallery route length")
    trace=[]
    reentry.each do |direction|
      QA.step(direction)
      trace<<QA.position
    end
    QA.require!(trace.include?([4014,*C::ORIGINAL]) && QA.position==[4014,19,7],
      "reentered player did not actually step through the moved crystal threshold")
    down={"source"=>4014,"event"=>9,"threshold"=>[21,6],"destination"=>4014,"arrival"=>[47,25]}
    up={"source"=>4014,"event"=>10,"threshold"=>[48,26],"destination"=>4014,"arrival"=>[21,7]}
    lower=QA.cross(scene,down)
    QA.require!(QA.position==[4014,47,25] && !$game_player.pbTerrainTag.ice &&
      frozen.include?(opening::GIFT) && frozen.include?(C::DONE),"landing lost the real surface marks")
    begin
      QA.path_to([19,7])
      raise "surface can be reached without a stair"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
    upper=QA.cross(scene,up)
    back=QA.cross(scene,EXIT)
    QA.require!([outward,inbound,lower,upper,back].all? { |row| row.fetch("steps")>0 } &&
      QA.position==[4051,21,1] && Dir.empty?(saves),"return failed or unexpected native save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:5:reentry")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaChargestoneCrystalNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaChargestoneCrystalNoModal)
  PluginManager.runPlugins
  BlueUnovaChargestoneOpeningComposedQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
