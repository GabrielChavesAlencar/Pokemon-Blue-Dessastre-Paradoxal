module BlueUnovaNeutralAlderAnnexQA
  Q=BlueMapIDComposedQA
  C=BlueUnovaPostgameReturnContract
  ENTRY={"source"=>4045,"event"=>1,"threshold"=>[19,8],"destination"=>4045,"arrival"=>[53,43]}.freeze
  EXIT={"source"=>4045,"event"=>2,"threshold"=>[53,44],"destination"=>4045,"arrival"=>[19,9]}.freeze

  def self.enter?
    return false if $DEBUG || Q.position!=[4045,19,8]
    state=BlueUnovaFennelCut.regional_state
    return false unless state
    row=C.active(state,$blue_annex_adventure,$blue_annex_attempt)
    row && row["wins"].sort==C::MEMBERS.sort
  end

  def self.closed
    Q.start_door(ENTRY)
    it=Q.start_interpreter(1)
    expiry=System.uptime+6
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<expiry,"Alder annex unlocked for an incomplete attempt")
      Graphics.update if it.running?
    end
    Q.require!(Q.position==[4045,19,8],"closed gate moved the player")
    Q.step(2)
  end

  def self.prove(profile)
    slot=File.realpath(File.join(profile,"saves"))
    Q.require!(Dir.empty?(slot),"reuse of disposable save directory")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,slot.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-alder-neutral-annex-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-alder-neutral-annex-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    Q.require!(infos.size==208 && infos.key?(4045) && !infos.key?(4040) && !infos.key?(4022),"wrong isolated annex maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4045,19,25]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    $blue_annex_adventure=ENV.fetch("BLUE_MAPID_NONCE")
    $blue_annex_attempt="dry-annex".freeze
    closed
    # Geometry/control fixture only. No native battle/capture or champion seal is minted.
    state[C::ACTIVE]={"adventure"=>$blue_annex_adventure.dup,"attempt"=>$blue_annex_attempt.dup,
      "first_id"=>-1,"wins"=>C::MEMBERS.first(3)}
    closed
    state[C::ACTIVE]["wins"]=C::MEMBERS.dup
    frozen=Marshal.dump(state)
    outward=Q.cross(scene,ENTRY)
    Q.path_to([53,32]).each { |step| Q.step(step) }
    Q.require!(Q.position==[4045,53,32] && $game_map.events.keys.sort==[1,2],"annex is unreachable or has an installed actor")
    inbound=Q.cross(scene,EXIT)
    Q.require!([outward,inbound].all? { |leg| leg.fetch("steps")>0 } &&
      Q.position==[4045,19,9] && Marshal.dump(state)==frozen && !state.key?(C::SEALED) &&
      !state.key?(C::CLAIM) && Dir.empty?(slot),"annex changed story state or failed to return")
    File.binwrite(File.join(profile,"proof.txt"),$blue_annex_adventure+"\n2:2:0|0")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNeutralAlderAnnexNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNeutralAlderAnnexNoModal)
  PluginManager.runPlugins
  BlueUnovaNeutralAlderAnnexQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
