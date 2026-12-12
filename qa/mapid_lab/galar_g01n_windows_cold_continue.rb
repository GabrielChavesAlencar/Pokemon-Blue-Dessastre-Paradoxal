# G01N: real native Save UI, then title Continue in a different Game.exe.
module BlueGalarColdContinue
  SLOT="File A".freeze
  ANCHOR=[7001,14,42].freeze
  OUTWARD=[[7000,7011,14,25],[7011,7001,16,46]].freeze
  RETURNING=[[7001,7011,17,0],[7011,7000,32,0]].freeze
  class << self
    attr_accessor :phase,:input_key,:press_count,:save_calls,:load_calls,:menu_map,:owner,:root
  end

  def self.ok(test,why)
    raise why unless test
  end

  def self.named_slot
    p=File.expand_path(SaveData.get_full_path(SLOT))
    ok(File.dirname(p).casecmp?(root) && File.basename(p)=="File A.rxdata","save slot outside isolated profile")
    p
  end

  def self.actual_position
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  # The program injects a one-shot USE response only at the exact stock menu
  # loop. Graphics/Input updates, selection, SaveData and load handler are real.
  module InputTap
    def trigger?(key,*args)
      ctx=BlueGalarColdContinue
      if ctx.input_key && key==Input::USE &&
         caller_locations(1,1).first.base_label==ctx.input_key
        ctx.press_count+=1
        ctx.input_key=nil
        return true
      end
      super
    end
  end

  module GameTap
    def save(slot=nil,*args,**opts)
      ctx=BlueGalarColdContinue
      ctx.ok(ctx.phase=="save" && ctx.actual_position==ctx::ANCHOR,"unexpected native save phase/location")
      target=ctx.named_slot
      if ctx.save_calls==0
        ctx.ok(slot==ctx::SLOT && args.empty? && opts.empty? &&
               !File.exist?(target) && Dir.empty?(ctx.root),"first Save was not the empty QA slot")
      elsif ctx.save_calls==1
        # Pinned Infinite Save Backups calls Game.save(nil,true) even on the
        # first-ever save. Auto Multi Save resolves nil to the now-current
        # File A; preserve real behavior, but admit no alternate path or slot.
        ctx.ok(slot.nil? && args==[true] && opts.empty? && $player.save_slot==ctx::SLOT &&
               File.file?(target) && Dir.children(ctx.root)==["File A.rxdata"],
               "native first-slot backup was not the certified same-slot write")
      else
        raise "unexpected third native save write"
      end
      ctx.save_calls+=1
      super
    end
    def load(data,*args)
      ctx=BlueGalarColdContinue
      ctx.ok(ctx.phase=="continue" && data.is_a?(Hash) && data[:player] &&
             data[:player].id==ctx.owner && ctx.menu_map==ctx::ANCHOR[0],
             "native load wasn't the certified title selection")
      ctx.load_calls+=1
      super
    end
    def start_new(*args)
      ctx=BlueGalarColdContinue
      ctx.ok(ctx.phase=="save","the cold session attempted New Game rather than Continue")
      super
    end
  end

  module PickerTap
    def slotSelectCommands(choices,choice_info,default_cmd=0)
      ctx=BlueGalarColdContinue
      ctx.ok(ctx.phase=="save" && choices[default_cmd]==ctx::SLOT && ctx.press_count==0 &&
             Dir.empty?(ctx.root),"native save menu is not showing the empty QA slot")
      ctx.input_key="slotSelectCommands"
      result=super
      ctx.ok(result==default_cmd && ctx.press_count==1,"genuine Save slot menu input did not yield File A")
      result
    ensure
      ctx.input_key=nil
    end
  end

  module TitleTap
    def pbStartScene(commands,show_continue,trainer,stats,map_id)
      ctx=BlueGalarColdContinue
      ctx.ok(ctx.phase=="continue" && show_continue && trainer && trainer.id==ctx.owner &&
             map_id==ctx::ANCHOR[0] && commands.any?{|x| x.include?(ctx::SLOT)},
             "native title did not show the authenticated Continue card")
      ctx.menu_map=map_id
      super
    end
    def pbChoose(commands,continue_idx)
      ctx=BlueGalarColdContinue
      window=@sprites["cmdwindow"]
      ctx.ok(ctx.phase=="continue" && continue_idx>=0 && commands[continue_idx].include?(ctx::SLOT) &&
             window && window.index==continue_idx && ctx.press_count==0,"title did not default to the safe Continue panel")
      ctx.input_key="pbChoose"
      result=super
      ctx.ok(result==continue_idx && ctx.press_count==1,"native title input selected another command")
      result
    ensure
      ctx.input_key=nil
    end
  end
end

module BlueGalarG01LWindows
  class << self
    alias g01l_compile_with_no_peer_saves run
  end
  SAVE_MARKER="MAPID_GALAR_G01N_NATIVE_MENU_SAVE_OK"
  CONTINUE_MARKER="MAPID_GALAR_G01N_NATIVE_COLD_TITLE_CONTINUE_OK"
  COLD_ANCHOR=BlueGalarColdContinue::ANCHOR
  def self.probe_hooks(phase)
    x=BlueGalarColdContinue
    x.phase,x.root,x.input_key,x.press_count,x.save_calls,x.load_calls,x.menu_map=phase,@saves,nil,0,0,0,nil
    Input.singleton_class.prepend(x::InputTap)
    Game.singleton_class.prepend(x::GameTap)
    if phase=="save"
      PokemonSaveScreen.prepend(x::PickerTap)
    else
      PokemonLoad_Scene.prepend(x::TitleTap)
    end
  end

  def self.closure_sanity
    idx=load_data("Data/MapInfos.rxdata")
    role=load_data("Data/Tilesets.rxdata")
    [7000,7011,7001].each do |id|
      raw=load_data("Data/Map#{id}.rxdata")
      need(idx.key?(id) && role[raw.tileset_id].tileset_name=="QA_Galar_Peer_#{id}" &&
           raw.events.empty? && raw.encounter_list.empty?,"cold fixture loaded an unexpected map or role")
    end
    need([7012,7022,7023,7024].none?{|m|idx.key?(m)},"a sealed map was inserted")
    target=[[7000,"N",32,7011,"S",14],[7011,"N",17,7001,"S",16]]
    c=load_data("Data/map_connections.dat").select{|x|x.values_at(0,3).any?{|id|[7000,7011,7001].include?(id)}}
    need(c==target,"cold fixture reached with changed graph")
  end

  def self.open_world(create=true)
    @factory=$map_factory
    @moves=@blocked=0
    @crossings=[]
    if create
      $scene=Scene_Map.new
    else
      need($scene.is_a?(Scene_Map),"native title did not instantiate Scene_Map")
    end
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    Graphics.update
    need(idle? && Graphics.width>0 && Graphics.height>0,"not a native rendered world")
  end

  def self.render_sample
    # Native frame witness, no pixels are written or published.
    image=Graphics.snap_to_bitmap
    need(image && image.width>0 && image.height>0,"no real title-loaded viewport")
    colors={}
    10.times do |y|
      12.times do |x|
        p=image.get_pixel((x+1)*image.width/13,(y+1)*image.height/11)
        colors[[p.red.to_i,p.green.to_i,p.blue.to_i]]=true
      end
    end
    need(colors.length>2 && colors.keys.any?{|r,g,b| r+g+b>120},"native Continue resulted in a black or empty frame")
    colors.length
  ensure
    image.dispose if image
  end

  def self.runtime_layers_match
    d=$game_map.data
    on_disk=load_data("Data/Map#{$game_map.map_id}.rxdata").data
    need([d.xsize,d.ysize,d.zsize]==[on_disk.xsize,on_disk.ysize,on_disk.zsize],"loaded tile dimensions differ")
    d.zsize.times do |z|
      d.ysize.times do |y|
        d.xsize.times { |x| need(d[x,y,z]==on_disk[x,y,z],"loaded map layers differ at #{x},#{y},#{z}") }
      end
    end
  end

  def self.run
    phase=ENV.fetch("BLUE_GALAR_L_MODE")
    return g01l_compile_with_no_peer_saves if phase=="compile"
    need(["save","continue"].include?(phase),"unrecognized native cold phase")
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") &&
         File.dirname(@saves).casecmp?(@profile) && token.match?(/\A[0-9a-f]{24}\z/),
         "isolated profile provenance mismatch")
    need(SaveData.const_defined?(:SAVE_DIR,false) && SaveData.respond_to?(:get_full_path) &&
         SaveData::MANUAL_SLOTS.first=="File A","the tested Auto Multi Save implementation differed")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,@saves.freeze)
    $DEBUG=false
    closure_sanity
    probe_hooks(phase)
    c=BlueGalarColdContinue
    if phase=="save"
      need(Dir.empty?(@saves),"the synthetic File A already exists")
      SaveData.initialize_bootup_values
      Game.start_new
      $game_system.encounter_disabled=true
      MapFactoryHelper.clear
      $map_factory.setup(7000)
      $game_player.moveto(42,16) # Explicit seed only in the brand-new disposable session.
      open_world
      need($player.party.empty? && !$player.save_slot && pos==[7000,42,16],"not a fresh pre-starter QA session")
      walk(32,0)
      drive(8,[7011,14,25])
      walk(17,0)
      drive(8,[7001,16,46])
      walk(14,42)
      need(@moves==64 && @crossings==c::OUTWARD && pos==COLD_ANCHOR,"did not physically reach the intended save spot")
      snap=render_sample
      trace("Open the actual Save screen and accept the single-use File A without direct Game.save")
      screen=PokemonSaveScreen.new(PokemonSave_Scene.new)
      need(screen.pbSaveScreen && c.press_count==1 && c.save_calls==2 && $player.save_slot=="File A",
           "actual Save UI did not commit one synthetic slot")
      file=c.named_slot
      need(File.file?(file) && File.size(file)>0 && Dir.children(@saves)==["File A.rxdata"],"wrong native save set")
      who=$player.id
      need(who.is_a?(Integer) && who>=0 && c.load_calls==0,"invalid synthetic save owner")
      File.binwrite(File.join(@profile,"saved.json"),
        "{\"nonce\":\"#{token}\",\"mode\":\"save\",\"marker\":\"#{SAVE_MARKER}\","+
        "\"owner\":#{who},\"map\":[7001,14,42],\"save_count\":#{c.save_calls},"+
        "\"steps\":#{@moves},\"visible_colors\":#{snap},\"menu_input\":#{c.press_count}}\n")
    else
      need(Dir.children(@saves)==["File A.rxdata"] && File.file?(c.named_slot),"continue cannot boot another slot")
      owner_text=ENV.fetch("BLUE_GALAR_N_EXPECTED_OWNER")
      need(owner_text.match?(/\A[0-9]{1,12}\z/),"wrong saved trainer identity proof")
      c.owner=Integer(owner_text)
      MapFactoryHelper.clear
      Game.set_up_system
      boot_frames=Graphics.frame_count
      trace("Render the normal title Continue card and press USE through the real load screen")
      native_title=PokemonLoadScreen.new(PokemonLoad_Scene.new)
      native_title.pbStartLoadScreen
      need(c.press_count==1 && c.save_calls==0 && c.load_calls==1 && c.menu_map==7001 &&
           pos==COLD_ANCHOR && $player.id==c.owner && $player.save_slot=="File A" &&
           $player.party.empty?,"actual title Continue did not reload the exact fresh slot and location")
      open_world(false)
      runtime_layers_match
      colors=render_sample
      walk(16,46)
      drive(2,[7011,17,0])
      tags=verify_visible_and_terrain
      need(tags.size==42,"after loading, Route 1 has wrong native terrain tags")
      walk(14,25)
      drive(2,[7000,32,0])
      walk(42,16)
      frames=Graphics.frame_count-boot_frames
      need(@moves==64 && @crossings==c::RETURNING && frames>0 && c.save_calls==0 &&
           Dir.children(@saves)==["File A.rxdata"],"post-Continue native walk did not return without another write")
      File.binwrite(File.join(@profile,"continued.json"),
        "{\"nonce\":\"#{token}\",\"mode\":\"continue\",\"marker\":\"#{CONTINUE_MARKER}\","+
        "\"owner\":#{c.owner},\"map\":[7001,14,42],\"returned_map\":[7000,42,16]," +
        "\"steps\":#{@moves},\"grass_cells\":#{tags.size},\"render_colors\":#{colors},"+
        "\"native_frames\":#{frames},\"load_calls\":#{c.load_calls},\"title_input\":#{c.press_count},\"save_calls\":0}\n")
    end
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
  end
end
