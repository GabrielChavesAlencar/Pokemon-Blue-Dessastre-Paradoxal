module BlueUnovaCoastFieldQA
  Q=BlueMapIDComposedQA
  ITEMS={:SURF=>:HM03,:WATERFALL=>:HM05}.freeze
  class << self
    def step_route(target)
      Q.path_to(target).each { |direction| Q.step(direction) }
      Q.require!(Q.position.drop(1)==target,"failed coastal ground approach")
    end

    def guard(move,mon,show=false)
      state=$PokemonGlobal.blue_regions
      item=ITEMS.fetch(move)
      return false unless state && state["current"]=="UNOVA" &&
        GameData::Item.get(item).move==move && $player.party.include?(mon) && !mon.fainted? &&
        mon.moves.any? { |known| known.id==move } &&
        BlueRegions.field_access(state,"UNOVA",move.to_s,$bag.has?(item))==:allowed
      HiddenMoveHandlers.triggerCanUseMove(move,mon,show)
    end

    def tap(move,mon)
      Q.require!(guard(move,mon),"native and regional checks both must allow #{move}")
      Q.require!(HiddenMoveHandlers.triggerUseMove(move,mon),"engine refused #{move}")
    end

    def tick(scene)
      Graphics.update
      Input.update
      scene.update
    end

    def complete_jump(scene)
      deadline=System.uptime+8
      while $game_player.jumping? || $game_player.moving?
        Q.require!(System.uptime<deadline,"native coastal jump did not settle")
        tick(scene)
      end
    end

    def cross(scene,mon,end_x)
      $game_player.turn_right
      Q.require!($game_player.pbFacingTerrainTag.can_surf_freely,"shore is not facing actual water")
      tap(:SURF,mon)
      complete_jump(scene)
      Q.require!($PokemonGlobal.surfing,"native Surf did not set the vehicle")
      count=end_x-$game_player.x
      Q.require!(count>0,"native board skipped the water segment")
      count.times { Q.step(6) }
      complete_jump(scene)
      Q.require!($game_player.x==end_x && !$PokemonGlobal.surfing &&
        !$game_player.pbTerrainTag.can_surf,"did not finish native landing on dry shore")
    end

    def climb(scene,mon,state)
      step_route([22,19])
      $game_player.turn_up
      Q.require!($game_player.pbFacingTerrainTag.waterfall && !guard(:WATERFALL,mon),
        "regional hold did not block Waterfall")
      state.fetch("field_events").fetch("UNOVA")<<"WATERFALL_LOCAL"
      Q.require!(!guard(:WATERFALL,mon) && $bag.add_all(:HM05,1),"Waterfall gained access without its own HM")
      tap(:WATERFALL,mon)
      ceiling=System.uptime+16
      while $PokemonGlobal.ascending_waterfall || $game_player.moving? || $game_player.jumping?
        Q.require!(System.uptime<ceiling,"native ascent stalled")
        tick(scene)
      end
      Q.require!(Q.position==[4059,22,13] && !$game_player.through && $stats.waterfall_count==1,
        "native ascent did not finish beyond the crest")
      # A stock downward waterfall entrance is approached from the upper pool on Surf.
      $game_player.turn_right
      tap(:SURF,mon)
      complete_jump(scene)
      Q.require!(Q.position==[4059,23,13] && $PokemonGlobal.surfing,"native upper pool boarding did not settle")
      $game_player.turn_down
      Q.require!($game_player.pbFacingTerrainTag.waterfall_crest,"descending lane has no stock crest")
      $game_player.move_generic(2,true)
      ceiling=System.uptime+16
      while $PokemonGlobal.descending_waterfall || $game_player.moving? || $game_player.jumping?
        Q.require!(System.uptime<ceiling,"native descent stalled")
        tick(scene)
      end
      Q.require!(Q.position==[4059,23,19] && !$game_player.through && !$PokemonGlobal.surfing,
        "native descent at #{Q.position.inspect}; through=#{$game_player.through}, Surf=#{$PokemonGlobal.surfing}")
    end

    def prove(profile)
      slot=File.realpath(File.join(profile,"saves"))
      Q.require!(Dir.empty?(slot),"not a fresh disposable field profile")
      SaveData.send(:remove_const,:SAVE_DIR)
      SaveData.const_set(:SAVE_DIR,slot.freeze)
      reg=Module.new
      reg.const_set(:REGISTRY,load_data("Data/blue-unova-alder-neutral-annex-registry.dat"))
      Object.const_set(:BlueRegionData,reg)
      load File.expand_path("Data/blue-unova-alder-neutral-annex-regions.rb",Dir.pwd)
      Game.initialize
      Game.set_up_system
      infos=load_data("Data/MapInfos.rxdata")
      Q.require!(infos.size==209 && [4059,4063].all? { |id| infos.key?(id) } && !infos.key?(4002),
        "wrong isolated coast map index")
      mode=ENV.fetch("BLUE_UNOVA_COAST_FIELD_MODE")
      r14=mode=="R14"
      mid=r14 ? 4059 : 4063
      $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[mid,7,26]
      Game.start_new
      $game_system.encounter_disabled=true
      state=BlueRegions.new_state("UNOVA")
      $PokemonGlobal.blue_regions=state
      state.fetch("field_events")["UNOVA"]=[]
      mon=Pokemon.new(:GOLDUCK,60)
      mon.moves.replace(%i[SURF WATERFALL].map { |id| Pokemon::Move.new(id) })
      $player.party.replace([mon])
      $player.badges.replace(Array.new(16,true))
      scene=Scene_Map.new
      $scene=scene
      scene.createSpritesets
      Graphics.transition(0)
      step_route([15,22])
      $game_player.turn_right
      Q.require!(!guard(:SURF,mon),"Surf available before the regional event")
      state.fetch("field_events").fetch("UNOVA")<<"SURF_LOCAL"
      Q.require!(!guard(:SURF,mon) && $bag.add_all(:HM03,1),"Surf available before the HM is owned")
      cross(scene,mon,r14 ? 21 : 30)
      if r14
        climb(scene,mon,state)
        step_route([24,22])
        cross(scene,mon,30)
      else
        # Return to west directly, then obtain the same physical east shore again.
        # For only two Surf starts, destination 30 is reached by keeping the party on the west
        # approach first, going east once and returning west once in the native engine.
        $game_player.turn_left
        tap(:SURF,mon)
        complete_jump(scene)
        ($game_player.x-15).times { Q.step(4) }
        complete_jump(scene)
        Q.require!(Q.position==[4063,15,22] && !$PokemonGlobal.surfing,"Route 18 return did not land on the west shore")
      end
      Q.require!($stats.surf_count==(r14 ? 3 : 2) && $game_map.events.empty? && Dir.empty?(slot),
        "field movement changed unrelated map or save data")
      File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n#{mode}|#{r14 ? 3 : 2}|#{r14 ? 1 : 0}|#{r14 ? 4 : 2}|1")
    ensure
      scene.dispose if scene
    end
  end
end

module BlueUnovaBayDiveProof
  Q=BlueMapIDComposedQA
  H=BlueUnovaCoastFieldQA
  SITE=4070
  DEEP=[SITE,31,16].freeze
  L=BlueUnovaLateLedger
  def self.receipt
    return false unless $PokemonGlobal.diving && Q.position==[SITE,36,16] && $game_player.direction==8
    L.visit(@book,"ABYSSAL_RUINS",SITE,["DIVE"])
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    Q.require!(Dir.empty?(saves),"not a disposable Bay profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-alder-neutral-annex-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-alder-neutral-annex-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    maps=load_data("Data/MapInfos.rxdata")
    Q.require!(maps.size==208 && maps.key?(SITE) && !maps.key?(4072) && !maps.key?(4002),
      "no new map ID may be used for this optional dive")
    GameData::MapMetadata.register({id:SITE,real_name:"Undella Bay QA",outdoor_map:true,dive_map_id:SITE})
    $blue_unova_depth_data=load_data("Data/blue-unova-undella-depths.dat").data
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[SITE,7,17]
    Game.start_new
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    state.fetch("field_events")["UNOVA"]=["SURF_LOCAL"]
    @book=L.open(state,ENV.fetch("BLUE_MAPID_NONCE"),"fixture-prior-validated-alder",true)
    Q.require!(@book && !L.visit(@book,"ABYSSAL_RUINS",SITE,[]),"early optional ruin receipt without Dive")
    Q.require!($bag.add_all(:HM03,1),"Surf fixture is missing its own HM")
    swimmer=Pokemon.new(:GOLDUCK,60)
    swimmer.moves.replace(%i[SURF DIVE].map { |m| Pokemon::Move.new(m) })
    $player.party.replace([swimmer])
    $player.badges.replace(Array.new(16,true))
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    H.step_route([15,17])
    $game_player.turn_right
    H.tap(:SURF,swimmer)
    H.complete_jump(scene)
    H.step_route([30,16])
    Q.require!(!HiddenMoveHandlers.triggerCanUseMove(:DIVE,swimmer,false),"ordinary water allowed native Dive")
    H.step_route(DEEP.drop(1))
    Q.require!($game_player.pbTerrainTag.can_dive && BlueRegions.field_access(state,"UNOVA","DIVE",false)==:event,
      "native depth terrain or the local event gate is missing")
    state.fetch("field_events").fetch("UNOVA")<<"DIVE_LOCAL"
    Q.require!(BlueRegions.field_access(state,"UNOVA","DIVE",false)==:tool && $bag.add_all(:HM06,1) &&
      GameData::Item.get(:HM06).move==:DIVE,"native Dive tool gate changed")
    Q.require!(HiddenMoveHandlers.triggerCanUseMove(:DIVE,swimmer,false) && pbDive &&
       $PokemonGlobal.diving && !$PokemonGlobal.surfing && Q.position==DEEP,
       "stock Dive did not submerge at the verified Bay depth")
    start=Q.path_to([36,16])
    H.step_route([36,16])
    Q.require!($PokemonGlobal.diving && $game_map.map_id==SITE,"underwater path left the reserved Bay")
    e=RPG::Event.new(36,15)
    e.id=1
    e.name="UN11 QA Abyssal Ruins approach"
    page=e.pages.first
    page.graphic.character_name="BlueUnovaAbyssalStoneQA"
    page.through=false
    page.trigger=0
    page.list=[RPG::EventCommand.new(355,0,["$blue_abyssal_temp_receipt=BlueUnovaBayDiveProof.receipt"]),
      RPG::EventCommand.new(0,0,[])]
    $game_map.events[e.id]=Game_Event.new(SITE,e,$game_map)
    2.times do |attempt|
      $blue_abyssal_temp_receipt=nil
      $game_player.turn_up
      $game_player.check_event_trigger_there([0])
      Q.require!($game_map.events[e.id].starting,"native underwater approach event could not start")
      ip=Q.start_interpreter(e.id)
      end_at=System.uptime+8
      while ip.running?
        ip.update
        Q.require!(!$game_temp.player_transferring && System.uptime<end_at,"native underwater event stalled")
        Graphics.update if ip.running?
      end
      Q.require!($blue_abyssal_temp_receipt==(attempt==0),"native Abyssal approach was not recorded uniquely")
    end
    $game_map.events.delete(e.id)
    stop=Q.path_to([31,16])
    H.step_route([31,16])
    Q.require!(start.size+stop.size==10 && Q.position==DEEP && pbSurfacing &&
      $PokemonGlobal.surfing && !$PokemonGlobal.diving && Q.position==DEEP && Dir.empty?(saves),
      "stock return to the marked surface failed")
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==saves && !File.exist?(file) && Game.save("File A",safe:true),
      "unsafe disposable Abyssal save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\nBAY|1|1|10|1|1")
  ensure
    scene.dispose if scene
  end
end

module BlueUnovaBayAbyssalCold
  def self.prove(profile)
    save=File.realpath(File.join(profile,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save.freeze)
    source=Module.new
    source.const_set(:REGISTRY,load_data("Data/blue-unova-alder-neutral-annex-registry.dat"))
    Object.const_set(:BlueRegionData,source)
    load File.expand_path("Data/blue-unova-alder-neutral-annex-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    GameData::MapMetadata.register({id:4070,real_name:"Undella Bay QA",outdoor_map:true,dive_map_id:4070})
    file=SaveData.get_full_path("File A")
    q=BlueMapIDComposedQA
    q.require!(File.dirname(File.expand_path(file))==save && File.file?(file) && !File.symlink?(file),"unsafe abyssal cold slot")
    data=SaveData.read_from_file(file)
    q.require!(SaveData.valid?(data),"wrong native Bay format")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    l=BlueUnovaLateLedger
    state=$PokemonGlobal.blue_regions
    row=state.fetch(l::LEDGER)
    q.require!(q.position==[4070,31,16] && !$PokemonGlobal.diving && row.fetch("visits")=={"ABYSSAL_RUINS"=>4070} &&
      !l.visit(row,"ABYSSAL_RUINS",4070,["DIVE"]),"native Bay visit or replay gate did not persist")
    File.binwrite(File.join(profile,"abyssal-cold.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4070|1|0")
  end
end

# Keep the two authored planes on the single reserved MapID. The engine, not this selector,
# performs the actual Dive movement state transition and the return.
module BlueUnovaBayFixturePlane
  def data
    if map_id==4070 && $blue_unova_depth_data && $PokemonGlobal && $PokemonGlobal.diving
      return $blue_unova_depth_data
    end
    super
  end
end

module BlueUnovaBayQAPrompts
  def pbMessage(*); nil; end
  def pbConfirmMessage(*); true; end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaBayNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  Object.prepend(BlueUnovaBayQAPrompts)
  Game_Map.prepend(BlueUnovaBayFixturePlane)
  PluginManager.singleton_class.prepend(BlueUnovaBayNoModal)
  PluginManager.runPlugins
  dest=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
  if ENV["BLUE_UNOVA_ABYSSAL_RELOAD"]=="1"
    BlueUnovaBayAbyssalCold.prove(dest)
  else
    BlueUnovaBayDiveProof.prove(dest)
  end
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
