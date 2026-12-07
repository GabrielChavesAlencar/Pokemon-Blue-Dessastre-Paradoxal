module BlueUnova992Walk
  Q = BlueMapIDComposedQA
  module NoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  def self.mark(value)
    File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"),"stage.txt"), value)
  end
  def self.run
    $DEBUG=false
    profile=File.realpath(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
    mark("plugins")
    PluginManager.singleton_class.prepend(NoModal)
    PluginManager.runPlugins
    mark("save_profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    mark("initialize")
    Game.initialize
    Game.set_up_system
    idx=load_data("Data/MapInfos.rxdata")
    Q.require!(idx.keys.sort.size==992 && idx[4078]&.parent_id==4002 && idx.key?(1074) &&
      idx.key?(9077) && !idx.key?(4047) && BlueMapIDRegionalPrologue.exact_world?(idx),"wrong consolidated world")
    mode=ENV.fetch("BLUE_UNOVA_WALK_MODE")
    slot=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(slot))==saves,"unexpected save path")
    if mode=="walk"
      Q.require!(Dir.empty?(saves),"the walk must begin with no save")
      edges=Marshal.load(File.binread(File.join(profile,"doors.dat")))
      forward=edges.find { |e| e["source"]==4002 }
      back=edges.find { |e| e["source"]==4078 }
      $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4002,*back.fetch("arrival")]
      mark("new_game")
      Game.start_new
      Q.require!(Q.position==[4002,*back.fetch("arrival")],"trial spawn failed")
      $game_system.encounter_disabled=true
      scene=Scene_Map.new
      $scene=scene
      mark("scene")
      scene.createSpritesets
      Graphics.transition(0)
      mark("cross_to")
      a=Q.cross(scene,forward)
      mark("cross_back")
      b=Q.cross(scene,back)
      Q.require!(a["steps"]>0 && b["steps"]>0 && Q.position==[4002,*back.fetch("arrival")],
                 "same house roundtrip incomplete")
      mark("save")
      Q.require!(Game.save("File A",safe:true) && File.file?(slot),"disposable save failed")
      File.binwrite(File.join(profile,"position.txt"), Q.position.join(","))
    elsif mode=="cold"
      Q.require!(SaveData.get_newest_save_slot=="File A" && File.file?(slot),"could not resolve the disposable slot")
      saved=SaveData.read_from_file(slot)
      Q.require!(SaveData.valid?(saved),"invalid disposable save")
      SaveData.mark_values_as_unloaded
      mark("load")
      Game.load(saved)
      Q.require!(Q.position.join(",")==File.binread(File.join(profile,"position.txt")),"cold load returned to the wrong tile")
    else
      raise "unknown disposable walk mode"
    end
    File.binwrite(File.join(profile,mode+".txt"),ENV.fetch("BLUE_UNOVA_WALK_NONCE")+"\n"+mode+"\n")
  ensure
    scene.dispose if scene
  end
end

begin
  BlueUnova992Walk.run
rescue Exception => e
  File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  STDERR.flush
  exit! 1
end
