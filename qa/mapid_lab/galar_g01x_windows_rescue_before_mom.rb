# G01W: transfer of the actual authored chapter through the stock save UI.
module BlueGalarG01W
  ANCHOR=[7000,1,30].freeze
  A="File A".freeze
  EARLY="Auto 1".freeze
  ALLOWED=["File A.rxdata","Auto 1.rxdata","Auto 2.rxdata","Auto 3.rxdata"].freeze
  class << self
    attr_accessor :phase,:root,:press,:input,:writes,:loads,:owner,:personal,:decision,:title,:slots,:had,:autos,:early_party,:early_hop,:trace,:deadline,:next_sample
  end
  extend self

  def ok(value,error)
    raise error unless value
  end
  def position
    [$game_map.map_id,$game_player.x,$game_player.y]
  end
  def names
    trees=Dir.children(root).sort
    ok(trees.all?{|name|ALLOWED.include?(name) && File.file?(File.join(root,name)) &&
                                      !File.symlink?(File.join(root,name))},"unexpected scratch save filesystem")
    trees
  end
  def legal_warm_files?
    seen=names
    seen==ALLOWED.drop(1).take(seen.size) && seen==autos.map{|r|r[0]}
  end
  def early_map?(id); [7000,7011,7001,7021,7022].include?(id); end
  def progress(tag)
    return unless phase==:cold && trace
    File.open(trace,"ab"){|f|f.write(tag+"\n")}
  end
  module FrameTrace
    def update(*args)
      w=BlueGalarG01W
      if w.phase==:cold
        t=System.uptime
        if t>=w.next_sample
          w.progress("native-frame "+caller_locations(1,10).map{|f|"#{f.base_label}@#{f.path}:#{f.lineno}"}.join(">"))
          w.next_sample=t+5
        end
        raise "G01W native cold frame deadline" if t>w.deadline
      end
      super
    end
  end
  def watch_stock
    aut=EventHandlers.class_variable_get(:@@events).fetch(:on_player_step_taken)
    proc=aut.instance_variable_get(:@callbacks).fetch(:auto_save)
    ok(proc.is_a?(Proc) && proc.source_location==["[Auto Multi Save] Auto Multi Save.rb",37],
       "stock autosave callback was modified")
    proc
  end
  def save_route?(stack,args,options)
    multi="[Auto Multi Save] Auto Multi Save.rb"
    case phase
    when :walk
      stack.any?{|loc|loc.base_label=="auto_save" && loc.path==multi}
    when :manual
      backup="[Infinite Save Backups] Infinite Save Backups.rb"
      next_write=writes.count("File A.rxdata")
      frames=stack.map{|loc|[loc.path,loc.lineno]}
      picker=frames.include?([multi,418])
      primary=frames[0]==[multi,367] && frames[1]==[backup,50]
      copy=frames[0]==[backup,52]
      target=File.expand_path(SaveData.get_full_path(A))
      rows={
        anchor:position==ANCHOR,empty_kwargs:options.empty?,native_picker_chain:picker,
        isolated_file_a:File.dirname(target).casecmp?(root) && File.basename(target)=="File A.rxdata",
        fits_exact_write:(next_write==0 && primary && args==[A] && !File.exist?(target) && legal_warm_files?) ||
                        (next_write==1 && copy && args==[nil,true] && $player.save_slot==A &&
                         names.last=="File A.rxdata" && File.file?(target))
      }
      authorized=rows.values.all?
      BlueGalarG01R.checkpoint("g01w-native-File-A-call-#{next_write+1} #{rows.inspect} chain=#{frames.take(4).inspect}")
      authorized
    else
      false
    end
  end
  module FilesTap
    def save_to_file(target,*args,**options)
      w=BlueGalarG01W
      path=File.expand_path(target)
      name=File.basename(path)
      w.ok(File.dirname(path).casecmp?(w.root) && w::ALLOWED.include?(name),
           "real save escaped the disposable slot directory")
      manual=w.phase==:manual
      w.ok(manual ? (name=="File A.rxdata" && w.position==w::ANCHOR &&
                      w.writes.count(name)<2) :
                     (w.phase==:walk && name.start_with?("Auto ") && w.writes.size<3),
           "native write was not authorized for this slot/phase")
      result=super
      w.writes<<name
      unless manual
        at=w.position
        s=BlueGalarApprovedOpening.starter_receipt
        h=BlueGalarFirstHopBattle.completion_receipt
        c=BlueGalarWealdChapter
        w.ok(w.early_map?(at[0]) && name==w::ALLOWED[1+w.autos.size],"not a fresh native chronological autosave")
        w.autos<<[name,at,$bag.quantity(:POKEBALL),$player.id,s ? s[:personal_id] : -1,
            h ? h[:decision] : -1,!!c.read_weald($PokemonGlobal),!!c.read_mom($PokemonGlobal)]
        BlueGalarG01R.checkpoint("g01w-stock-#{name}-at-#{at.join('-')}-starter=#{!!s}-hop=#{!!h}")
      end
      w.ok(File.size(path)>0 && !File.symlink?(path),"stock native save did not materialize")
      result
    end
  end
  module InputTap
    def trigger?(key,*args)
      ctx=BlueGalarG01W
      calling=ctx.input && caller_locations(1,12).find{|frame|frame.base_label!="trigger?"}
      if calling && calling.path=="[Auto Multi Save] Auto Multi Save.rb" &&
         [calling.base_label,key]==ctx.input
        ctx.press<<key
        ctx.progress("native-input-#{ctx.press.length}-#{key}")
        ctx.input=nil
        return true
      end
      super
    end
  end
  module PickerTap
    def slotSelectCommands(choices,choice_info,default_cmd=0)
      w=BlueGalarG01W
      w.ok(w.phase==:manual && choices[default_cmd]==w::A && w.press.empty? && w.legal_warm_files?,
           "empty manual slot was not offered in the stock picker")
      w.input=["slotSelectCommands",Input::USE]
      result=super
      w.ok(result==default_cmd && w.press==[Input::USE],"manual picker did not select File A")
      result
    ensure
      w.input=nil
    end
  end
  module GameTap
    def start_new(*args)
      raise "cold proof cannot create a new game"
    end
    def load(data,*args)
      w=BlueGalarG01W
      player=data.is_a?(Hash) && data[:player]
      # This is an observer on actual stock load, not a save mutation or a seeded chapter.
      p_id=(w.title==w::EARLY ? w.early_party : w.personal)
      w.ok(player && w.loads==0 && player.id==w.owner &&
           (p_id<0 ? player.party.empty? : player.party.size==1 && player.party.first.personalID==p_id) &&
           w.title==w.slots.last && w.press.last==Input::USE,"cold loader received the wrong native profile")
      w.loads+=1
      w.progress("stock-game-load-enter")
      result=super
      w.progress("stock-game-load-return")
      result
    end
  end
  module TitleTap
    def pbStartScene(commands,show_continue,trainer,stats,map_id)
      w=BlueGalarG01W
      expect=w.slots[w.had.length]
      w.ok(expect && show_continue && trainer && trainer.id==w.owner &&
           commands.any?{|x|x.include?(expect)} &&
           (expect==w::A ? map_id==7000 : w.early_map?(map_id)),"stock title displayed an unauthenticated Continue card")
      w.title=expect
      w.had<<[expect,map_id]
      w.progress("title-card-#{expect}-#{map_id}-enter")
      result=super
      w.progress("title-card-#{expect}-#{map_id}-rendered")
      result
    end
    def pbChoose(commands,continue_idx)
      w=BlueGalarG01W
      win=@sprites["cmdwindow"]
      w.ok(continue_idx>=0 && commands[continue_idx].include?(w.title) && win &&
           win.index==continue_idx && w.press.size==w.had.size-1,"stock chooser did not rest on Continue")
      nav=w.had.size<w.slots.size
      w.input=["pbChoose",nav ? Input::LEFT : Input::USE]
      w.progress("stock-title-chooser-enter-#{w.title}")
      result=super
      w.progress("stock-title-chooser-return-#{result}")
      w.ok(result==(nav ? -3 : continue_idx) && w.press.size==w.had.size,
           "native Continue card selection did not take effect")
      result
    ensure
      w.input=nil
    end
  end
end

module BlueGalarG01LWindows
  class << self
    alias g01w_warm run
  end

  def self.g01w_begin_walk
    w=BlueGalarG01W
    w.root,w.phase,w.writes,w.press,w.autos=@saves,:walk,[],[],[]
    @g01w_watch=w.watch_stock
    SaveData.singleton_class.prepend(w::FilesTap)
  end

  def self.g01x_native_save(hop,before)
    w=BlueGalarG01W
    c=BlueGalarWealdChapter
    finish=c.read_weald($PokemonGlobal)
    gift=c.read_mom($PokemonGlobal)
    starter=BlueGalarApprovedOpening.starter_receipt
    n=$bag.quantity(:POKEBALL)
    auto=w.writes.dup
    early=w.autos.first
    need(pos==w::ANCHOR && starter && hop && finish && gift.nil? &&
         BlueGalarRoute01PostWealdSourceGate.weald_after_mom($PokemonGlobal).nil? &&
         BlueGalarRoute01PostWealdSourceGate.wooloo_state($PokemonGlobal)==:not_started &&
         [starter[:owner_id],starter[:personal_id]]==finish.values_at(:owner_id,:starter_personal_id) &&
         n==before && auto.size.between?(1,3) && w.legal_warm_files? &&
         early && early[0]=="Auto 1.rxdata" && early[2]==before && early[3]==starter[:owner_id] &&
         [-1,starter[:personal_id]].include?(early[4]) && [-1,hop[:decision]].include?(early[5]) &&
         !early[6] && !early[7] &&
         !$player.save_slot && w.watch_stock.equal?(@g01w_watch),
         "completed chapter or authentic pre-completion autosave missing")
    w.phase=:manual
    Input.singleton_class.prepend(w::InputTap)
    PokemonSaveScreen.prepend(w::PickerTap)
    need(PokemonSaveScreen.new(PokemonSave_Scene.new).pbSaveScreen &&
         w.press==[Input::USE] && w.writes==auto+["File A.rxdata","File A.rxdata"] &&
         w.names==auto+["File A.rxdata"] && $player.save_slot==w::A &&
         w.watch_stock.equal?(@g01w_watch) && c.read_weald($PokemonGlobal)==finish && c.read_mom($PokemonGlobal)==gift,
         "stock manual menu did not complete its authentic same-slot writes")
    nonce=ENV.fetch("BLUE_GALAR_L_NONCE")
    File.binwrite(File.join(@profile,"weald-saved.json"),
      "{\"nonce\":\"#{nonce}\",\"owner\":#{starter[:owner_id]},\"personal\":#{starter[:personal_id]},"+
      "\"hop\":#{hop[:decision]},\"balls_before\":#{before},\"balls_after\":#{n},"+
      "\"position\":[7000,1,30],\"native_autosaves\":#{auto.size},\"native_manual_writes\":2,\"native_save_inputs\":1,"+
      "\"early_position\":#{early[1].inspect.gsub(' ','')},\"early_personal\":#{early[4]},\"early_hop\":#{early[5]}}\n")
    BlueGalarG01R.checkpoint("g01x-stock-real-File-A-after-Leon-before-Mom")
  ensure
    w.phase=nil if w
  end

  def self.run
    mode=ENV.fetch("BLUE_GALAR_L_MODE")
    return g01w_warm unless ["weald_continue","weald_alt_slot"].include?(mode)
    w=BlueGalarG01W
    @profile=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    nonce=ENV.fetch("BLUE_GALAR_L_NONCE")
    expected=%w[OWNER PERSONAL HOP BALLS_BEFORE BALLS_AFTER NATIVE_AUTOSAVES EARLY_PERSONAL EARLY_HOP EARLY_MAP EARLY_X EARLY_Y].map do |key|
      raw=ENV.fetch("BLUE_GALAR_W_"+key)
      need(raw.match?(/\A(?:-1|[0-9]{1,12})\z/),"invalid cold profile expectation")
      Integer(raw)
    end
    w.owner,w.personal,w.decision,before,after,auto_count,w.early_party,w.early_hop,*early_position=*expected
    w.root,w.phase,w.writes,w.press,w.loads,w.had,w.title=@saves,:cold,[],[],0,[],nil
    w.trace=File.join(@profile,mode+"-frames.txt")
    need(!File.exist?(w.trace),"cold checkpoint path was not fresh")
    w.deadline=System.uptime+100
    w.next_sample=0
    w.progress("cold-observer-enter")
    Graphics.singleton_class.prepend(w::FrameTrace)
    alternate=mode=="weald_alt_slot"
    autos=w::ALLOWED.drop(1).take(auto_count)
    w.slots=alternate ? [w::A,*autos.reverse.map{|f|File.basename(f,".rxdata")}] : [w::A]
    need(File.basename(@profile).casecmp?("blue-galar-l-profile") && File.dirname(@saves).casecmp?(@profile) &&
         nonce.match?(/\A[0-9a-f]{24}\z/) && [1,2,5].include?(w.decision) && after==before &&
         auto_count.between?(1,3) && w.early_map?(early_position[0]) && early_position[1..].all?{|v|v.between?(0,120)} &&
         [-1,w.personal].include?(w.early_party) && [-1,w.decision].include?(w.early_hop) &&
         w.names==autos+["File A.rxdata"],"wrong isolated native save roots")
    BlueGalarG01R.checkpoint_dir=@profile
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,@saves.freeze)
    native=w.watch_stock
    SaveData.singleton_class.prepend(w::FilesTap)
    Game.singleton_class.prepend(w::GameTap)
    PokemonLoad_Scene.prepend(w::TitleTap)
    $DEBUG=false
    files=%w[Data/Map7000.rxdata Data/Map7021.rxdata Data/Map7001.rxdata Data/Map7022.rxdata]
    originals=files.to_h{|p|[p,File.binread(p)]}
    begin
      town,home,station,forest=files.map{|f|load_data(f)}
      need([town,home,station,forest].all?{|m|m.events.empty? && m.encounter_list.empty?},
           "unexpected cold map preimage")
      make_action(town,"Postwick: porta da casa",9,17,BlueGalarG01R::IN)
      make_action(home,"Casa de Postwick: saida sul",14,13,BlueGalarG01R::OUT)
      add_leon(station,:meeting,BlueGalarG01R::STATION)
      add_leon(town,:yard,BlueGalarG01R::YARD)
      add_hop(town)
      make_weald_action(town,:postwick)
      make_weald_action(forest,:weald)
      town,home,forest=g01u_stage_blueprint(town,home,forest,load_data("Data/Tilesets.rxdata"))
      # Authored CueTap/forest button modules were just prepended. Install
      # this one-shot only now so the observed parent is the stock chooser.
      Input.singleton_class.prepend(w::InputTap)
      [town,home,station,forest].zip(files).each{|m,f|save_data(m,f)}
      MapFactoryHelper.clear
      w.progress("authored-maps-and-receipt-reader-mounted")
      Game.set_up_system
      w.progress("stock-system-ready")
      Graphics.update
      PokemonLoadScreen.new(PokemonLoad_Scene.new).pbStartLoadScreen
      w.progress("native-continue-menu-return")
      p=$player
      starter=BlueGalarApprovedOpening.starter_receipt
      hop=BlueGalarFirstHopBattle.completion_receipt
      p_id=alternate ? w.early_party : w.personal
      result=alternate ? w.early_hop : w.decision
      starter_ok=(p_id<0 ? starter.nil? && p.party.empty? :
         p.party.size==1 && p.party.first.personalID==p_id && p.party.first.owner.id==w.owner &&
         starter && starter.values_at(:owner_id,:personal_id)==[w.owner,p_id])
      hop_ok=(result<0 ? hop.nil? :
         hop && hop.values_at(:owner_id,:starter_personal_id,:decision)==[w.owner,p_id,result])
      need(w.press==[Input::LEFT]*(alternate ? auto_count : 0)+[Input::USE] && w.loads==1 &&
           $scene.is_a?(Scene_Map) && p.id==w.owner && starter_ok && hop_ok,
           "actual stock Continue did not load the same starter and Hop receipt")
      @factory=$map_factory
      @moves=@blocked=0
      @crossings=[]
      @door_transfers=[]
      @actions=[]
      @denials=[]
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      Graphics.update
      c=BlueGalarWealdChapter
      rescue_token=c.read_weald($PokemonGlobal)
      mother_token=c.read_mom($PokemonGlobal)
      current=$bag.quantity(:POKEBALL)
      gate=BlueGalarRoute01PostWealdSourceGate
      need(!alternate && p.save_slot==w::A && pos==w::ANCHOR && w.had==[[w::A,7000]] && idle? && native_colors>4 &&
           current==before &&
           rescue_token=={schema:1,milestone:c::RETURN,owner_id:w.owner,starter_personal_id:w.personal} &&
           mother_token.nil? && gate.weald_after_mom($PokemonGlobal).nil? && gate.wooloo_state($PokemonGlobal)==:not_started &&
           c.read_weald(Object.new).nil? && c.read_mom(Object.new).nil?,
           "cold stock File A did not preserve rescue without prematurely granting Mom or opening Route 1")
      w.progress("verified-cold-stock-File-A-rescue-only")
      walk(9,18)
      door_action(8,[9,17],BlueGalarG01R::IN,[7021,14,12])
      walk(24,7)
      need(pos==[7021,24,7] && @door_transfers==[[7000,7021,14,12]] &&
           $bag.quantity(:POKEBALL)==before && native_colors>4 &&
           c.read_mom($PokemonGlobal).nil? && gate.wooloo_state($PokemonGlobal)==:not_started,
           "native approach incorrectly advanced Mom or lost her rendered map")
      w.progress("native-first-cold-Mom-Action-enter")
      g01u_event(:mom,false)
      mother_token=c.read_mom($PokemonGlobal)
      need($bag.quantity(:POKEBALL)==before+5 &&
           mother_token=={schema:1,milestone:c::MOM,owner_id:w.owner,starter_personal_id:w.personal} &&
           gate.wooloo_state($PokemonGlobal)==:detour && gate.weald_after_mom($PokemonGlobal)==rescue_token,
           "cold Mom did not issue the exact same-owner dual receipt/5 gain")
      g01u_event(:mom,false)
      need($bag.quantity(:POKEBALL)==before+5 && c.read_mom($PokemonGlobal)==mother_token &&
           c.read_weald($PokemonGlobal)==rescue_token && gate.weald_after_mom(Object.new).nil?,
           "first-cold Mom repeated the gift or detached her from the same real slot")
      BlueGalarG01R.checkpoint("g01x-stock-Continue-rescue-before-Mom-first-grant-and-dual-gate")
      need(w.writes.empty? && w.watch_stock.equal?(native) &&
           w.names==autos+["File A.rxdata"],"cold stock Continue wrote or moved a verified slot")
      ball_count=$bag.quantity(:POKEBALL)
      w.progress("cold-receipt-checked-writing")
      File.binwrite(File.join(@profile,mode+".json"),
        "{\"nonce\":\"#{nonce}\",\"mode\":\"#{mode}\",\"same_owner\":true,\"same_individual\":#{p_id>=0},\"hop_present_as_saved\":#{result>=0},"+
        "\"stock_title_loads\":1,\"use_inputs\":1,\"left_inputs\":#{alternate ? auto_count : 0},\"writes\":0,"+
        "\"chapter_return\":#{!rescue_token.nil?},\"mom_receipt\":#{!mother_token.nil?},\"balls\":#{ball_count},"+
        "\"rescue_only_on_load\":true,\"post_mom_gate_eligible\":true,\"route_pages_mounted\":false,"+
        "\"duplicate_mom_denied\":true,\"position\":#{pos.inspect.gsub(' ','')},\"autosave_untouched\":true}\n")
    ensure
      originals.each{|path,bytes|File.binwrite(path,bytes)}
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    end
  end
end
