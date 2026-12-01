# Actual Sycamore HM02 reward, no field Fly.
module KalosCoumarineFlyHmWindowsProof
  MARKER="KALOS_WINDOWS_COUMARINE_FLY_HM_NATIVE_OK:AUTHORED_SYCAMORE_HM02_ONCE_NO_FIELD_FLY"
  COUNTS={"W"=>38,"T"=>2,"N"=>1,"F"=>1,"R"=>1}.freeze
  KEYS=%w[COUMARINE_MARINA COUMARINE_ESTACAO_MARINA].freeze
  def self.check(ok,msg); raise "Kalos Coumarine Fly HM QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_COUMARINE_FLY_HM_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/coumarine-fly-hm-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected two native Coumarine maps")
    marina,lower=ids.values_at(*KEYS)
    rows=File.readlines("Data/coumarine-fly-hm-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"N"=>5,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    npc=[lower,5,8,2001,8]
    check(rows.reject { |op,_| op=="W" }==[["T",[marina,23,8,2,8,lower,9,13,8]],
          ["N",npc],["F",npc],["R",npc],["T",[lower,9,13,1,2,marina,23,8,2]]] &&
          COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Sycamore itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosShalourTower.rb KalosTowerMega.rb KalosCoumarineGym.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    Game.start_new
    check(!Input.press?(Input::CTRL) && $PokemonGlobal.blue_regions.nil? && !rail.ready? &&
          !File.exist?("Data/blue-kanto-install.json") && !File.exist?("Data/blue-kalos-r12-surf-ready.txt"),"fresh isolated local checkpoint required")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags && flags.empty? && rail.flags.nil?,"wrong fresh Coumarine checkpoint")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior Sycamore/Route 7 checkpoint rejected")
    %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior fossil/Cyllage checkpoint rejected")
    BlueKalosGeosenge::FLARE_KEYS.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    surf=BlueKalosRoute12Surf
    check(BlueKalosGeosenge.r11_open? && rail.flags.equal?(flags) && !surf.ready? && !surf.route_open?,"prior checkpoint did not expose native rail record or improperly opened Route 12")
    tower=BlueKalosTowerMega; gym=BlueKalosCoumarineGym
    check(BlueRegions.award(state,"KALOS","RUMBLE") && BlueRegions.award(state,"KALOS","PLANT"),"prior hosted badges rejected")
    # Only earlier native receipts (Shalour rival/Korrina and Coumarine rival, latches and Ramos).
    flags.merge!(BlueKalosShalourTower::RIVAL_WIN=>true,"shalour_korrina_won"=>true,"coumarine_rival_won"=>true,
                 "coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true,"coumarine_ramos_won"=>true)
    check(tower.flags.equal?(flags) && tower.stairs_open? && !tower.tutorial_complete? && !tower.ready? &&
          gym.plant_open? && !gym.ready? && !flags.key?(rail::FLY_KEY),"wrong post-Ramos checkpoint")
    trace("COUMARINE_NATIVE_PLANT_RECEIPT_RESTORED_NOT_REPLAYED")
    hm=GameData::Item.get(:HM02)
    check(hm.id==:HM02 && hm.move==:FLY && hm.is_machine? && hm.is_HM? && hm.field_use==4 &&
          hm.consumable==false && rail.fly_item?(:HM02) && !rail.fly_item?(:HMFLY) &&
          $bag.quantity(:HM02)==0,"stock Fly HM identity or bag differs")
    snapshot=Marshal.dump(flags)
    # The authored receipt stores the Symbol ID via to_s (US-ASCII, not a UTF-8 literal).
    received_flags=Marshal.dump(flags.merge(tower::TRIAL_WIN=>true,rail::FLY_KEY=>hm.id.to_s))
    badges=Marshal.dump(state["achievements"]); native_badges=$player.badges.dup
    party=Marshal.dump($player.party); bag=Marshal.dump($bag)
    preview=Marshal.load(bag)
    check(preview.add(:HM02,1),"stock bag copy cannot fit HM02")
    won_bag=Marshal.dump(preview)
    @dialogue=[]; @messages=[]; @receipts=[]; @receiving=false
    check(rail.method(:pbMessage).owner==Object && rail.method(:pbReceiveItem).owner==Object,"stock reward receiver unavailable")
    receiver=rail.method(:pbReceiveItem)
    rail.define_singleton_method(:pbMessage) { |text,*| KalosCoumarineFlyHmWindowsProof.record(text) }
    rail.define_singleton_method(:pbReceiveItem) { |item,qty=1| KalosCoumarineFlyHmWindowsProof.reward(receiver,item,qty) }
    marker=rail::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"local rail marker already exists")
    $map_factory.setup(marina); $game_player.moveto(17,12)
    scene,old=Scene_Map.new,$scene
    visits=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      File.open(marker,"wx") { |f| f.write(rail::READY_VALUE) }
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(flags)==snapshot &&
          gym.plant_open? && !gym.ready? && !tower.ready? && !surf.ready? && !surf.route_open? &&
          Marshal.dump(state["achievements"])==badges && $player.badges==native_badges &&
          Marshal.dump($player.party)==party && Marshal.dump($bag)==bag &&
          $game_temp.battle_rules.empty?,"unexpected map, story or inventory change")
        case op
        when "W"; walk(scene,*row)
        when "T"; transfer(scene,row); visits<<$game_map.map_id
        when "N"
          check(rail.ready? && !tower.tutorial_complete?,"cold tutorial guard not active")
          native_action(scene,row)
          check(@dialogue.empty? && @messages.empty? && @receipts.empty? &&
            !flags.key?(rail::FLY_KEY) && $bag.quantity(:HM02)==0,"Plant alone incorrectly granted Fly")
          trace("COUMARINE_NATIVE_SYCAMORE_REFUSED_WITHOUT_TUTORIAL")
        when "F"
          flags[tower::TRIAL_WIN]=true # Restored native Mega trial receipt, not replayed.
          check(tower.tutorial_complete? && !flags.key?(rail::FLY_KEY),"bad prior trial receipt or HM preloaded")
          native_action(scene,row)
          check(@dialogue==[_INTL("Sycamore: Esta é a MO de Fly. Para voar fora de batalha, ensine o golpe a um Pokémon e conquiste a Insígnia Planta de Ramos.")],
                "wrong authored HM dialogue")
          token=flags[rail::FLY_KEY]
          qty=$bag.quantity(:HM02)
          bag_ok=Marshal.dump($bag)==won_bag
          flags_ok=Marshal.dump(flags)==received_flags
          trace("COUMARINE_NATIVE_HM02_DETAIL #{[@receipts,qty,bag_ok,token,token&.encoding&.name,flags_ok].inspect.dump}")
          check(@receipts==[[:HM02,1,1,true]] && qty==1 && bag_ok,"wrong exact stock one-HM02 inventory")
          check(@messages.length==2 && @messages[0].start_with?("\\me[Machine get]") &&
            @messages[0].include?(GameData::Move.get(:FLY).name) &&
            @messages[1].include?("<icon=bagPocket#{hm.pocket}>"),"wrong original machine receipt dialogue")
          check(token==hm.id.to_s && flags_ok,"wrong authored HM02 flag or unrelated story mutation")
          snapshot=received_flags; bag=won_bag
          trace("COUMARINE_NATIVE_SYCAMORE_HM02_FLY_ONCE")
        when "R"
          native_action(scene,row)
          check(@receipts==[[:HM02,1,1,true]] && @messages.length==2 && @dialogue.length==2 &&
            $bag.quantity(:HM02)==1 && @dialogue.last==_INTL("Sycamore: A Insígnia de Ramos é necessária para usar Fly fora da batalha."),
            "repeat changed inventory or omitted badge instruction")
          File.delete(marker)
          trace("COUMARINE_NATIVE_SYCAMORE_REPEAT_NO_ITEM")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      rail.singleton_class.send(:remove_method,:pbMessage,:pbReceiveItem)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[lower,marina] && at==[marina,17,12] && !rail.ready? && !tower.ready? &&
          !surf.route_open? && gym.plant_open? && tower.tutorial_complete? &&
          Marshal.dump($bag)==won_bag && Marshal.dump(flags)==received_flags &&
          Marshal.dump(state["achievements"])==badges && $player.badges==native_badges &&
          Marshal.dump($player.party)==party,"failed native HM receipt or return")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.reward(receiver,item,qty)
    check(@mode=="F" && item==:HM02 && qty==1 && @receipts.empty? && !@receiving &&
      @messages.empty? && $bag.quantity(:HM02)==0 && BlueKalosTowerMega.tutorial_complete?,
      "wrong or repeated stock HM grant")
    @receiving=true
    begin
      result=receiver.call(item,qty)
    ensure
      @receiving=false
    end
    @receipts<<[item,qty,$bag.quantity(:HM02),result]
    result
  end

  def self.record(text)
    (@receiving ? @messages : @dialogue) << text
  end

  def self.native_action(scene,row)
    e=event(row,0)
    check(e.name=="KALOS_COUMARINE_SYCAMORE" && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosCoumarineRail.fly_hm"]],[0,[]]],"wrong authored Sycamore event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Sycamore action did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Sycamore interaction moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Sycamore action stalled")
    end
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
