# Actual Echo Gallery stairs and Tierno's one-time reward, isolated Windows.
module KalosReflectionB1WindowsProof
  MARKER="KALOS_WINDOWS_REFLECTION_B1_NATIVE_OK:ECHO_STAIRS_TIERNO_TM70_ONCE_JUNCTION_RETURN"
  COUNTS={"W"=>90,"T"=>2,"N"=>1,"F"=>1,"R"=>1,"J"=>1,"G"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"N"=>5,"F"=>5,"R"=>5,"J"=>3,"G"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  AWARD="reflection_tierno_flash"
  DELIVERIES=[]

  def self.check(ok,msg); raise "Kalos Reflection B1 Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  # Object#pbReceiveItem is bound to the same receiver, so the module
  # witness sees the native machine and bag messages as well as Tierno.
  def self.check_tierno_receipt(messages,deliveries,quantity,claimed)
    check(deliveries==[[:TM70,1,1,true]] && quantity==1 && claimed==true,
      "native Tierno reward mismatch deliveries=#{deliveries.inspect} qty=#{quantity.inspect} claimed=#{claimed.inspect}")
    item=GameData::Item.get(:TM70)
    guide=_INTL("Tierno: Os caminhos aqui se parecem. Flash pode ajudar nas cavernas escuras!")
    machine="\\me[Machine get]"+_INTL("You obtained \\c[1]{1} {2}\\c[0]!",
                                      item.portion_name,GameData::Move.get(item.move).name)+"\\wtnp[70]"
    stored=_INTL("You put the {1} in\\nyour Bag's <icon=bagPocket{2}>\\c[1]{3}\\c[0] pocket.",
                 item.portion_name,item.pocket,PokemonBag.pocket_names[item.pocket-1])
    check(messages==[guide,machine,stored],"native Tierno dialogue mismatch #{messages.inspect}")
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_REFLECTION_B1_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosReflection) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/reflection-b1-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[REFLEXOS_B1 REFLEXOS_ENTRADA] && ids.values.uniq.length==2,
      "not exactly two ephemeral authored cave maps")
    gallery,b1=ids.values_at("REFLEXOS_ENTRADA","REFLEXOS_B1")
    rows=File.readlines("Data/reflection-b1-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    down=[gallery,24,3,2,8,b1,4,21,8]
    up=[b1,4,21,2,2,gallery,24,3,2]
    tierno=[b1,14,16,1401,8]
    check(rows.reject { |op,_| op=="W" }==[
      ["T",down],["N",tierno],["F",tierno],["R",tierno],["J",[b1,17,9]],
      ["G",[b1,17,9,1404,4]],["T",up]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored first-subfloor itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosReflection
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    receive=source.method(:pbReceiveItem)
    check(receive.owner==Object,"native item delivery method not available")
    source.define_singleton_method(:pbReceiveItem) do |item,amount=1|
      KalosReflectionB1WindowsProof.check(KalosReflectionB1WindowsProof.mode=="F" && DELIVERIES.empty? &&
        item==:TM70 && amount==1 && $bag.quantity(:TM70)==0,"unexpected or duplicate item from Tierno")
      result=receive.call(item,amount)
      DELIVERIES<<[item,amount,$bag.quantity(item),result]
      result
    end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.cave_open?,"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior Grant checkpoint rejected")
    flare=BlueKalosGeosenge::FLARE_KEYS
    flare.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    flags[source::R11_DUO_WON]=true # Real native receipt from 46699144832.
    check(BlueKalosGeosenge.r11_open? && source.flags.equal?(flags) && !source.ready? &&
      !flags.key?(AWARD),"prior Echo arrival already granted the untested TM")
    trace("ONLY_PREVIOUSLY_PROVEN_ECHO_GALLERY_CHECKPOINT_SEEDED")
    item=GameData::Item.get(:TM70)
    check(item.id==:TM70 && item.move==:FLASH && item.field_use==5 && item.is_TR? &&
      item.consumable && $bag.quantity(:TM70)==0 && GameData::Move.exists?(:FLASH),
      "stock native TM70 is not the exact authored Flash reward")
    trace("STOCK_TM70_FLASH_TR_CONSUMABLE_VERIFIED_NO_TEACH_CLAIM")
    badge_bits=$player.badges.dup
    rewards=Marshal.dump(state["achievements"])
    bag=$bag
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(gallery)
    $game_player.moveto(13,12)
    scene,old=Scene_Map.new,$scene
    transfers=junction=guide=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==badge_bits && bag.equal?($bag) &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"unrelated route state changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "T"
          transfer(scene,row)
          transfers+=1
          trace(transfers==1 ? "ECHO_STAIRS_24_2_NATIVE_B1_4_21" : "B1_STAIRS_4_22_NATIVE_ECHO_24_3")
        when "N"
          e=event(row,0)
          check(e.name=="KALOS_REFLECT_TIERNO" && $bag.quantity(:TM70)==0 &&
            !source.ready? && !flags.key?(AWARD),"wrong original Tierno precondition")
          before=source.qa_messages.length
          native_action(scene,row)
          check(DELIVERIES.empty? && $bag.quantity(:TM70)==0 && !flags.key?(AWARD) &&
            source.qa_messages.length==before,"native Tierno granted before detached eligibility")
          File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
          check(source.ready? && source.cave_open?,"previously proven Reflection gate did not restore")
          trace("TIERNO_UNREADY_NO_AWARD")
        when "F"
          before=source.qa_messages.length
          native_action(scene,row)
          messages=source.qa_messages[before..]
          check_tierno_receipt(messages,DELIVERIES,$bag.quantity(:TM70),flags[AWARD])
          trace("TIERNO_NATIVE_TM70_FLASH_ONCE")
        when "R"
          before=source.qa_messages.length
          native_action(scene,row)
          check(DELIVERIES==[[:TM70,1,1,true]] && $bag.quantity(:TM70)==1 && flags[AWARD]==true &&
            source.qa_messages.length==before,"Tierno repeat changed native reward state")
          trace("TIERNO_REPEAT_NO_DUPLICATE")
        when "J"
          check(transfers==1 && at==[b1,17,9],"missed original authored junction")
          junction+=1
          trace("B1_JUNCTION_17_9_REACHED_PHYSICALLY")
        when "G"
          e=event(row,0)
          before=source.qa_messages.length
          check(e.name=="KALOS_REFLECT_GUIDE","wrong original junction guide")
          native_action(scene,row)
          check(source.qa_messages.length==before+1 &&
            source.qa_messages.last==_INTL("Para seguir a Shalour, suba pela escada do nordeste. A escada do sudeste desce a uma câmara sem saída."),
            "junction guide did not give distinct NE/SE information")
          guide+=1
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(transfers==2 && junction==1 && guide==1 && at==[gallery,13,12] && !source.ready? &&
      !source.cave_open? && Marshal.dump(state["achievements"])==rewards && $bag.quantity(:TM70)==1 &&
      flags.keys.sort==(PRIOR+WINS+flare+["geosenge_korrina_won",source::R11_DUO_WON,AWARD]).sort,
      "wrong native return, cleanup or unrelated regional progression")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def self.frame(scene); Graphics.update; Input.update; scene.update; end
  def self.walk(scene,map,x,y,d)
    dx,dy=DIR.fetch(d)
    check($game_player.passable?(x,y,d),"authored step blocked at #{map}/#{x},#{y}")
    $game_player.move_generic(d,true)
    due=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      check(System.uptime<due,"footstep stalled")
    end
    check(at==[map,x+dx,y+dy],"ordinary footstep landed elsewhere")
  end
  def self.event(row,trigger)
    map,x,y,id,d=row
    e=$game_map.events[id]
    dx,dy=DIR.fetch(d)
    check(e && [e.x,e.y,e.trigger]==[x+dx,y+dy,trigger],"missing authored #{map}/#{id}")
    e
  end
  def self.native_action(scene,row,seconds=8)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
    check(at==row[0,3],"NPC action moved player")
  end
  def self.transfer(scene,row)
    _map,x,y,_id,d,dest,tx,ty,facing=row
    e=event(row,1)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"did not step on native author portal at #{x},#{y}")
    due=System.uptime+8
    loop do
      frame(scene)
      break if at==[dest,tx,ty] && $game_player.direction==facing &&
        !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native author transition did not settle")
    end
  end
end
