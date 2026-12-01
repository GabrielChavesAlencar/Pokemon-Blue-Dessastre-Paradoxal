# Physical north Route 13 only, without shared field-move policy.
module KalosRoute13NorthWindowsProof
  MARKER="KALOS_WINDOWS_ROUTE13_NORTH_NATIVE_OK:PLANT_GATE_WARN_BURNHEAL_ONCE_ROUNDTRIP"
  COUNTS={"W"=>71,"T"=>2,"D"=>1,"S"=>1,"F"=>1,"R"=>1}.freeze
  KEYS=%w[COUMARINE_ALTA R13_NORTE].freeze
  def self.check(ok,msg); raise "Kalos Route 13 North QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_ROUTE13_NORTH_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/route13-north-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected two native Coumarine maps")
    hill,north=ids.values_at(*KEYS)
    rows=File.readlines("Data/route13-north-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"S"=>5,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    parcel=[north,7,14,2203,4]
    check(rows.reject { |op,_| op=="W" }==[["D",[hill,18,22,4,2]],
      ["T",[hill,18,22,4,2,north,13,1,2]],["S",[north,18,13,2202,8]],["F",parcel],["R",parcel],
      ["T",[north,13,1,1,8,hill,18,22,8]]] && COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },
      "wrong original Route 13 itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb].each { |f| load File.join(game,"Data",f) }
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
    gym=BlueKalosCoumarineGym; route=BlueKalosRoute13Fly
    check(BlueRegions.award(state,"KALOS","RUMBLE"),"prior Rumble receipt rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true)
    marker=route::READY_FILE
    check(gym.flags.equal?(flags) && route.flags.equal?(flags) && !gym.plant_open? && !route.route_open? &&
      !route.ready? && !File.exist?(marker) && !File.symlink?(marker) && fly_disabled?(route),
      "cold Route 13 must deny without Plant; no shared Fly policy or bindings")
    item=GameData::Item.get(:BURNHEAL)
    check(item.id==:BURNHEAL && !item.is_machine? && item.pocket==2 && item.consumable==true &&
          $bag.quantity(:BURNHEAL)==0,"stock Burn Heal changed or preloaded")
    snapshot=Marshal.dump(flags); achievements=Marshal.dump(state["achievements"])
    native_badges=$player.badges.dup
    party=Marshal.dump($player.party); bag=Marshal.dump($bag)
    preview=Marshal.load(bag)
    check(preview.add(:BURNHEAL,1),"stock bag copy cannot fit Burn Heal")
    won_bag=Marshal.dump(preview)
    @dialogue=[]; @messages=[]; @receipts=[]; @receiving=false
    check(route.method(:pbMessage).owner==Object && route.method(:pbReceiveItem).owner==Object,"stock reward receiver unavailable")
    receiver=route.method(:pbReceiveItem)
    route.define_singleton_method(:pbMessage) { |text,*| KalosRoute13NorthWindowsProof.record(text) }
    route.define_singleton_method(:pbReceiveItem) { |id,qty=1| KalosRoute13NorthWindowsProof.reward(receiver,id,qty) }
    $map_factory.setup(hill); $game_player.moveto(19,12)
    scene,old=Scene_Map.new,$scene
    visits=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(flags)==snapshot &&
          fly_disabled?(route) && !gym.ready? && !surf.ready? && !surf.route_open? &&
          Marshal.dump(state["achievements"])==achievements && $player.badges==native_badges &&
          Marshal.dump($player.party)==party && Marshal.dump($bag)==bag &&
          $game_temp.battle_rules.empty?,"unexpected map, story or inventory change")
        case op
        when "W"; walk(scene,*row)
        when "D"
          check(!route.ready? && !route.route_open? && !gym.plant_open?,"Plant gate not cold")
          closed(scene,row,north)
          check(@dialogue==[_INTL("A saída para a Rota 13 exige a Insígnia Planta de Ramos.")],
            "closed real doorway omitted required Plant message")
          trace("KALOS_NATIVE_R13_GATE_DENIED_WITHOUT_PLANT")
          # Separate previously proven native Ramos receipt, not a replay or forged Type/Badge condition.
          check(BlueRegions.award(state,"KALOS","PLANT"),"prior actual Plant receipt rejected")
          flags["coumarine_ramos_won"]=true
          check(gym.plant_open? && route.route_open? && !route.ready? && $bag.quantity(:HM02)==0,
            "actual authored gate must depend on Plant, not Fly/HM or the readiness marker")
          snapshot=Marshal.dump(flags); achievements=Marshal.dump(state["achievements"])
        when "T"
          gate(row,north) if row[5]==north
          check(route.route_open? && !route.ready?,"physical route may not depend on item readiness")
          transfer(scene,row); visits<<$game_map.map_id
          trace(row[5]==north ? "KALOS_NATIVE_R13_ENTERED_AFTER_PLANT" : "KALOS_NATIVE_R13_RETURNED_COUMARINE")
        when "S"
          native_action(scene,row,"KALOS_R13_POWER_SIGN","trail_sign")
          check(@dialogue.length==2 &&
            @dialogue.last==_INTL("Terras Áridas. O caminho para a usina continua fechado; Coumarine fica ao norte."),
            "missing original northern badlands sign")
        when "F"
          check(route.route_open? && !flags.key?("r13_north_burn_heal"),"stock reward already claimed or route closed")
          File.open(marker,"wx") { |f| f.write(route::READY_VALUE) }
          check(route.ready? && fly_disabled?(route),"readiness of item fixture activated Fly")
          native_action(scene,row,"KALOS_R13_BURN_HEAL","burn_heal")
          check(@receipts==[[:BURNHEAL,1,1,true]] && @messages.length==2 &&
             @messages[0].start_with?("\\me[Item get]") && @messages[0].include?(item.portion_name) &&
             @messages[1].include?("<icon=bagPocket#{item.pocket}>") &&
             flags["r13_north_burn_heal"]==true && Marshal.dump($bag)==won_bag,
             "wrong native Burn Heal receipt: #{[@receipts,@messages,flags["r13_north_burn_heal"]].inspect}")
          snapshot=Marshal.dump(flags); bag=won_bag
          trace("KALOS_NATIVE_R13_BURNHEAL_ONCE")
        when "R"
          native_action(scene,row,"KALOS_R13_BURN_HEAL","burn_heal")
          check(@dialogue.length==2 && @receipts==[[:BURNHEAL,1,1,true]] && @messages.length==2 &&
            $bag.quantity(:BURNHEAL)==1,"repeat duplicated original R13 healing item")
          File.delete(marker)
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      route.singleton_class.send(:remove_method,:pbMessage,:pbReceiveItem)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[north,hill] && at==[hill,19,12] && !route.ready? && route.route_open? &&
          fly_disabled?(route) && !surf.route_open? &&
          Marshal.dump($bag)==won_bag && Marshal.dump(flags)==snapshot &&
          Marshal.dump(state["achievements"])==achievements && $player.badges==native_badges &&
          Marshal.dump($player.party)==party,"failed native R13 return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,north)
    e=event(row,1)
    check(e.name=="Kalos Portal R13_NORTE" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosRoute13Fly.route_open?"]],[201,1,[0,north,13,1,2,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosRoute13Fly.route_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
       "wrong original Plant-only route gate")
    e
  end

  def self.closed(scene,row,north)
    map,x,y,_id,d=row
    e=gate(row,north)
    $game_map.events.each_value(&:clear_starting)
    check($game_player.passable?(x,y,d),"authored gate not approachable")
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update; $game_player.update
    end
    check(e.starting,"cannot touch actual gate")
    due=System.uptime+8
    loop do
      frame(scene)
      check($game_map.map_id==map,"gate moved player to R13 without Plant")
      break if !e.starting && !$game_system.map_interpreter.running? && !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"denial did not settle")
    end
    check(at==[map,18,23],"denial did not settle at original threshold")
  end

  def self.reward(receiver,item,qty)
    check(@mode=="F" && item==:BURNHEAL && qty==1 && @receipts.empty? && !@receiving &&
      @messages.empty? && $bag.quantity(:BURNHEAL)==0 && BlueKalosRoute13Fly.route_open?,
      "wrong or repeated stock Burn Heal grant")
    @receiving=true
    begin
      result=receiver.call(item,qty)
    ensure
      @receiving=false
    end
    @receipts<<[item,qty,$bag.quantity(:BURNHEAL),result]
    result
  end

  def self.record(text)
    (@receiving ? @messages : @dialogue) << text
  end

  def self.native_action(scene,row,name,handler)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosRoute13Fly.#{handler}"]],[0,[]]],"wrong authored Route 13 event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Route 13 action did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Route 13 interaction moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Route 13 action stalled")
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
