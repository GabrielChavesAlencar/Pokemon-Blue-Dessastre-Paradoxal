# G01N: real native Save UI, then title Continue in a different Game.exe.
module BlueGalarColdContinue
  SLOT="File A".freeze
  ANCHOR=[7000,1,30].freeze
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

# Exact G01N scoped Save/Continue observers, rebased from the Route 1
# rehearsal to the legal same-owner Hop story and G01S forest entrance.
module BlueGalarG01LWindows
  class << self
    alias g01t_genuine_warm run
  end

  def self.g01t_watch(phase)
    q=BlueGalarColdContinue
    q.phase,q.root,q.input_key,q.press_count,q.save_calls,q.load_calls,q.menu_map=phase,@saves,nil,0,0,0,nil
    Input.singleton_class.prepend(q::InputTap)
    Game.singleton_class.prepend(q::GameTap)
    if phase=="save"
      PokemonSaveScreen.prepend(q::PickerTap)
    else
      PokemonLoad_Scene.prepend(q::TitleTap)
    end
  end

  def self.g01t_watch_stock_autosave
    book=EventHandlers.class_variable_get(:@@events).fetch(:on_player_step_taken)
    slots=book.instance_variable_get(:@callbacks)
    native=slots.fetch(:auto_save)
    need(native.is_a?(Proc) && native.source_location==["[Auto Multi Save] Auto Multi Save.rb",37],
         "real native stock autosave hook was changed")
    native
  end

  def self.g01t_save_after_hop(receipt)
    native=g01t_watch_stock_autosave
    need(pos==[7000,42,16] && receipt && [1,2,5].include?(receipt[:decision]) &&
         BlueGalarFirstHopBattle.completion_receipt==receipt && BlueGalarWealdDoor.legitimate_visit?(:postwick),
         "save action was requested without the genuine Hop outcome")
    walk(1,30)
    need(@moves<270 && $player.autosave_steps.to_i>0 && $player.autosave_steps<280 &&
         Dir.empty?(@saves) && !$player.save_slot && $game_system.save_count==0,
         "warm player reached unplanned autosave or slot state")
    q=BlueGalarColdContinue
    g01t_watch("save")
    q.owner=$player.id
    mode=ENV.fetch("BLUE_GALAR_L_MODE")
    nonce=ENV.fetch("BLUE_GALAR_L_NONCE")
    screen=PokemonSaveScreen.new(PokemonSave_Scene.new)
    need(screen.pbSaveScreen && q.press_count==1 && q.save_calls==2 && q.load_calls==0 &&
         $player.save_slot==q::SLOT && q.owner==receipt[:owner_id] &&
         File.size(q.named_slot)>0 && Dir.children(@saves)==["File A.rxdata"] && g01t_watch_stock_autosave.equal?(native),
         "genuine manual Save did not perform exactly its expected two same-slot writes")
    file=File.join(@profile,"hop-saved.json")
    File.binwrite(file,"{\"nonce\":\"#{nonce}\",\"mode\":\"#{mode}\",\"owner\":#{q.owner},"+
      "\"personal_id\":#{receipt[:starter_personal_id]},\"decision\":#{receipt[:decision]},"+
      "\"save_position\":[7000,1,30],\"warm_steps\":#{@moves},\"native_save_calls\":2,"+
      "\"native_save_use\":1,\"manual_slots\":1,\"autosave_counter\":#{$player.autosave_steps}}\n")
    BlueGalarG01R.checkpoint("actual-File-A-written-by-native-Save-UI")
  ensure
    q.phase=nil if q
  end

  def self.g01t_audit_map
    m=$game_map
    actual=m.data
    disk=load_data("Data/Map#{m.map_id}.rxdata").data
    need([actual.xsize,actual.ysize,actual.zsize]==[disk.xsize,disk.ysize,disk.zsize],"cold native layout dimensions differed")
    actual.zsize.times do |z|
      actual.ysize.times do |y|
        actual.xsize.times {|x|need(disk[x,y,z]==actual[x,y,z],"loaded native layer differs at #{x},#{y},#{z}")}
      end
    end
    prove=native_colors
    need(prove.is_a?(Integer) && prove>2,"cold viewport did not render real colors")
    prove
  end

  def self.run
    return g01t_genuine_warm unless ENV.fetch("BLUE_GALAR_L_MODE")=="continue"
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    expected=%w[OWNER PERSONAL DECISION STEPS].map do |k|
      raw=ENV.fetch("BLUE_GALAR_T_"+k)
      need(raw.match?(/\A[0-9]{1,12}\z/),"bad cold proof field #{k}")
      Integer(raw)
    end
    owner,personal,decision,steps=*expected
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") && File.dirname(@saves).casecmp?(@profile) &&
         token.match?(/\A[0-9a-f]{24}\z/) && [1,2,5].include?(decision) && steps.between?(1,279) &&
         Dir.children(@saves)==["File A.rxdata"],"not exactly the disposable File A")
    BlueGalarG01R.checkpoint_dir=@profile
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,@saves.freeze)
    q=BlueGalarColdContinue
    g01t_watch("continue")
    q.owner=owner
    native=g01t_watch_stock_autosave
    $DEBUG=false
    files=%w[Data/Map7000.rxdata Data/Map7021.rxdata Data/Map7001.rxdata Data/Map7022.rxdata]
    originals=files.to_h{|p|[p,File.binread(p)]}
    begin
      town,home,station,forest=files.map{|f|load_data(f)}
      need([town,home,station,forest].all?{|m|m.events.empty? && m.encounter_list.empty?},
           "unexpected native player-data map preimage")
      make_action(town,"Postwick: porta da casa",9,17,BlueGalarG01R::IN)
      make_action(home,"Casa de Postwick: saida sul",14,13,BlueGalarG01R::OUT)
      add_leon(station,:meeting,BlueGalarG01R::STATION)
      add_leon(town,:yard,BlueGalarG01R::YARD)
      add_hop(town)
      make_weald_action(town,:postwick)
      make_weald_action(forest,:weald)
      [town,home,station,forest].zip(files).each{|m,f|save_data(m,f)}
      MapFactoryHelper.clear
      Game.set_up_system
      Graphics.update
      PokemonLoadScreen.new(PokemonLoad_Scene.new).pbStartLoadScreen
      original=BlueGalarApprovedOpening.starter_receipt
      battled=BlueGalarFirstHopBattle.completion_receipt
      need(q.press_count==1 && q.load_calls==1 && q.save_calls==0 && q.menu_map==7000 &&
           $scene.is_a?(Scene_Map) && pos==q::ANCHOR && $player.id==owner && $player.party.size==1 &&
           $player.save_slot==q::SLOT && $player.autosave_steps==steps &&
           original && original[:owner_id]==owner && original[:species]==:SCORBUNNY && original[:personal_id]==personal &&
           battled && battled[:owner_id]==owner && battled[:decision]==decision && battled[:starter_personal_id]==personal &&
           $player.party.first.personalID==personal && $player.party.first.owner.id==owner && $player.party.first.able?,
           "normal cold title Continue lost native Hop/ownership/slot state")
      @factory=$map_factory
      @moves=@blocked=0
      @crossings=[]
      @actions=[]
      @denials=[]
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      Graphics.update
      need(idle? && BlueGalarWealdDoor.legitimate_visit?(:postwick),
           "true loaded outcome did not open the production gate")
      in_postwick=g01t_audit_map
      weald_action(:postwick,true)
      in_weald=g01t_audit_map
      need(dry_path([24,32]).size==78 && verify_visible_and_terrain.empty?,
           "cold Continue opened a different forest map or active encounters")
      leg=dry_path([24,32]).first
      drive(leg)
      drive(VECS.fetch(leg)[2])
      weald_action(:weald,true)
      need(pos==q::ANCHOR && @actions==[[7000,7022,48,66],[7022,7000,1,30]] && @moves==2 &&
           q.save_calls==0 && $player.autosave_steps==steps+2 && g01t_watch_stock_autosave.equal?(native) &&
           BlueGalarApprovedOpening.starter_receipt==original && BlueGalarFirstHopBattle.completion_receipt==battled &&
           $PokemonGlobal.instance_variables.none?{|s|s.to_s.match?(/weald/i)} &&
           Dir.children(@saves)==["File A.rxdata"],
           "native gate return rewrote File A, removed autosave or completed forest story")
      File.binwrite(File.join(@profile,"hop-continued.json"),
        "{\"mode\":\"continue\",\"nonce\":\"#{token}\",\"owner\":#{owner},\"personal_id\":#{personal},"+
        "\"decision\":#{decision},\"return_pos\":[7000,1,30],\"save_calls\":0,\"actual_title_loads\":1,"+
        "\"actual_continue_input\":1,\"forest_transfers\":[[7000,7022,48,66],[7022,7000,1,30]],"+
        "\"cold_native_maps_rgba\":[#{in_postwick},#{in_weald}],\"stock_autosave_untouched\":true,"+
        "\"weald_story_completed\":false}\n")
    ensure
      originals.each{|p,b|File.binwrite(p,b)}
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    end
  end
end
