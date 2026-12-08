module BlueUnova992Walk
  Q = BlueMapIDComposedQA
  module NoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  def self.mark(value)
    File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"),"stage.txt"), value)
  end
  module ContinueInput
    def trigger?(key)
      if $blue_load_armed && !$blue_load_pressed && key==Input::USE
        $blue_load_pressed=true
        return true
      end
      super
    end
  end
  class RealContinueMenu < PokemonLoad_Scene
    def pbChoose(commands,index)
      raise "stock Continue did not show File A first" unless index==0 && commands[index]==" <- File A -> "
      $blue_load_armed=true
      begin
        selected=super
        raise "stock menu returned the wrong index" unless selected==index && $blue_load_pressed
        $blue_load_selected=true
        selected
      ensure
        $blue_load_armed=false
      end
    end
  end
  def self.run
    $DEBUG=false
    profile=File.realpath(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    Q.require!(Game_Map.ancestors.include?(BlueRegionTravel::DecadesTownAgent) &&
      Scene_Map.ancestors.include?(BlueRegionTravel::VisibleAgentsOnLoad),"ordinary startup did not install travel hooks")
    mark("save_profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    mark("initialize")
    Q.require!(BlueMapIDHoennPhysicalRelease.ready?,"verified Hoenn provider did not bind at native startup")
    idx=load_data("Data/MapInfos.rxdata")
    route2=File.file?(File.join(profile,"route2.dat"))
    Q.require!(idx.size==(route2 ? 993 : 992) && idx[4078]&.parent_id==4002 && idx.key?(1074) &&
      idx.key?(9077) && (route2 ? idx[4047]&.parent_id==4005 : !idx.key?(4047)) &&
      BlueMapIDRegionalPrologue.exact_world?(idx),"wrong consolidated world")
    mode=ENV.fetch("BLUE_UNOVA_WALK_MODE")
    slot=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(slot))==saves,"unexpected save path")
    if mode.start_with?("start_")
      mark(mode)
      BlueUnova992Starts.run(mode.delete_prefix("start_"),saves)
    elsif mode=="route2" && route2
      BlueMapIDComposedQA.run_route2
    elsif mode=="agent"
      BlueUnova992Agent.run(saves)
    elsif mode=="walk"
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
    elsif mode=="continue"
      Q.require!(SaveData.get_newest_save_slot=="File A" && File.file?(slot),"cannot resolve isolated Continue slot")
      $blue_load_pressed=false
      $blue_load_armed=false
      $blue_load_selected=false
      Input.singleton_class.prepend(ContinueInput)
      mark("continue_menu")
      PokemonLoadScreen.new(RealContinueMenu.new).pbStartLoadScreen
      Q.require!($blue_load_selected && Q.position.join(",")==File.binread(File.join(profile,"position.txt")),
                 "actual Continue did not return to saved Nuvema tile")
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
