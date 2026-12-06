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

module BlueUnovaChargestoneCrystalQA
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
    push
    QA.require!(crystal_position==C::ORIGINAL && !flags["UNOVA"].include?(C::DONE),"crystal moved without Quake")
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"couldn't prepare Quake")
    flags["UNOVA"]=[clay]
    push
    QA.require!(crystal_position==C::ORIGINAL && !flags["UNOVA"].include?(C::DONE),"crystal moved before Clay contact")
    flags["UNOVA"]=[clay,gift]
    state["current"]="KANTO"
    push
    QA.require!(crystal_position==C::ORIGINAL && !flags["UNOVA"].include?(C::DONE),"Kanto borrowed this action")
    state["current"]="UNOVA"
    $game_player.move_generic(8,true)
    QA.require!(QA.position==[4014,*C::STAND] && crystal_position==C::ORIGINAL,"upper gallery already open")
    push
    QA.require!(crystal_position==C::RECESS && flags["UNOVA"]==[clay,gift,C::DONE],"crystal did not settle or stamp")
    path=QA.path_to([19,7])
    QA.require!(path.length==7,"cleared path length changed")
    path.each { |direction| QA.step(direction) }
    QA.require!(QA.position==[4014,19,7] && !$game_player.pbTerrainTag.ice &&
      [2,4,6,8].none? { |dir| $game_map.passableStrict?(19,0,dir) },"wrong dry gallery or open Mistralton exit")
    outward=QA.cross(scene,EXIT)
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    inbound=QA.cross(scene,ENTRY)
    frozen=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!(crystal_position==C::RECESS && frozen.count(C::DONE)==1 &&
      QA.path_to([19,7]).size==21,"crystal or collision reset on reentry")
    back=QA.cross(scene,EXIT)
    QA.require!([outward,inbound,back].all? { |row| row.fetch("steps")>0 } &&
      QA.position==[4051,21,1] && Dir.empty?(saves),"return failed or unexpected native save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1:3:7:21:3")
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
  BlueUnovaChargestoneCrystalQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
