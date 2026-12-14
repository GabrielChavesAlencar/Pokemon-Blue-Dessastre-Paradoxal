# Exercise the approved Route 2 V2 / Striaton seam without replaying prior battles.
module BlueUnovaApprovedRoute2StriatonSeamQA
  QA=BlueMapIDComposedQA
  GO={"source"=>4047,"event"=>4,"threshold"=>[51,0],"destination"=>4066,"arrival"=>[53,25]}.freeze
  BACK={"source"=>4066,"event"=>2,"threshold"=>[53,26],"destination"=>4047,"arrival"=>[51,1]}.freeze
  GYM={"source"=>4066,"event"=>1,"threshold"=>[54,10],"destination"=>4067,"arrival"=>[8,30]}.freeze
  PLAZA={"source"=>4067,"event"=>10,"threshold"=>[8,31],"destination"=>4066,"arrival"=>[54,11]}.freeze

  def self.deny
    QA.start_door(GO)
    QA.finish_interaction(GO.fetch("event"))
    QA.require!(QA.position==[4047,51,0] && !$game_temp.player_transferring,
                "An incomplete antecedent transferred into Striaton")
    QA.step(2)
    QA.require!(QA.position==[4047,51,1],"Denied gate trapped the player")
  end

  def self.pages(scene,ivar,count)
    sets=scene.instance_variable_get(:@spritesets)
    active=sets.values.find { |ss| ss.instance_variable_get(ivar) }
    pages=active && active.instance_variable_get(ivar)
    QA.require!(pages && pages.size==count &&
      pages.all? { |s,_,_| !s.disposed? && s.bitmap },"An approved raster failed to mount")
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a fresh scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==217 && [4002,4005,4047,4066,4067].all? { |i| infos.key?(i) } &&
      ![4040,4048,4018].any? { |i| infos.key?(i) },"Unrelated route, Dreamyard or Castle mounted")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4047,51,1]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[4047,51,1] && $game_map.events.size==4,"Wrong R2 seam")
    pages(scene,:@unova_route2_qa_chunks,16)
    n=BlueUnovaFirstN::DONE
    b=BlueUnovaRoute2Bianca::DONE
    [{},{b=>true},{n=>true},{n=>true,b=>false}].each do |flags|
      $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,flags)
      deny
    end
    # Antecedent victories were tested independently; for this seam use only their saved flags.
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{n=>true,b=>true})
    forward=QA.cross(scene,GO)
    QA.require!(QA.position==[4066,53,25] && $game_map.events.size==2,"Wrong plaza arrival")
    pages(scene,:@unova_qa_chunks4066,10)
    scene.dispose
    scene=nil
    save=QA.reload_here
    state=BlueUnovaBiancaScene.progress
    QA.require!(save==[4066,53,25] && state[n]==true && state[b]==true,
                "Plaza location or wins disappeared after reopen")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    gym=QA.cross(scene,GYM)
    QA.require!(QA.position==[4067,8,30] && $game_map.events.size==10,"Wrong gym arrival")
    pages(scene,:@unova_qa_chunks4067,4)
    plaza=QA.cross(scene,PLAZA)
    QA.require!(QA.position==[4066,54,11],"Wrong city arrival from gym")
    # Old or incomplete saves must still have an escape from Striaton.
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,nil)
    # The guard requires south-facing travel. A shortest path from the gym may
    # arrive laterally at [53,26], which is intentionally not a departure.
    QA.path_to([53,25]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4066,53,25] && $game_player.passable?(53,25,2),
                "No physical route to the inside of the south entrance")
    begin
      back=QA.cross(scene,BACK)
    rescue RuntimeError=>e
      raise "Striaton return at #{QA.position.inspect} facing #{$game_player.direction}: #{e.message}"
    end
    QA.require!(QA.position==[4047,51,1] && Dir.children(saves).any? { |s| s.start_with?("File A.") },
              "Striaton trapped an incomplete save or returned to the wrong place")
    lines=[ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_APPROVED_ROUTE2_STRIATON_SEAM_NATIVE_OK",
      "deny:4",save.join(",")]
    [forward,gym,plaza,back].each { |p| lines<<[p["from"],*p["to"],p["steps"]].join(",") }
    File.binwrite(File.join(profile,"proof.txt"),lines.join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaApprovedSeamNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaApprovedSeamNoModal)
  PluginManager.runPlugins
  Spriteset_Map.prepend(UnovaApprovedAccumulaRasterQA)
  Spriteset_Map.prepend(UnovaApprovedRoute2RasterQA)
  Spriteset_Map.prepend(UnovaGeometry4066RasterQA)
  Spriteset_Map.prepend(UnovaGeometry4067RasterQA)
  BlueUnovaApprovedRoute2StriatonSeamQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
