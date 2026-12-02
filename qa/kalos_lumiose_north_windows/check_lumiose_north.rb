# Original city threshold: cold denial, then rehydrate prior transmitted state and cross on foot.
module KalosLumioseNorthWindowsProof
  MARKER="KALOS_WINDOWS_LUMIOSE_NORTH_NATIVE_OK:COLD_PORT_DENIED_POWER_RECEIPT_PHYSICAL_CITY_ROUNDTRIP"
  COUNTS={"W"=>70,"T"=>2,"C"=>1,"D"=>1,"S"=>1}.freeze
  KEYS=%w[R13_SUL LUMIOSE_NORTE].freeze
  def self.check(ok,msg); raise "Kalos Lumiose North QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LUMIOSE_NORTH_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/lumiose-north-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact R13/Lumiose endpoints")
    south,city=ids.values_at(*KEYS)
    rows=File.readlines("Data/lumiose-north-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"C"=>5,"D"=>9,"S"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (!%w[T D].include?(op) || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    sign=[south,23,12,2603,8]
    entry=[south,27,21,3,2,city,4,1,2]
    exit_route=[city,4,1,1,8,south,27,21,8]
    check(rows.reject { |op,_| op=="W" }==[["C",sign],["D",entry],["S",sign],["T",entry],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Lumiose itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb].each { |f| load File.join(game,"Data",f) }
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
    route=BlueKalosRoute13Fly
    power=BlueKalosPowerPlant; gen=BlueKalosPowerGenerator
    check(BlueRegions.award(state,"KALOS","RUMBLE") && BlueRegions.award(state,"KALOS","PLANT"),"previous badges rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true,
      "coumarine_ramos_won"=>true,"r13_north_burn_heal"=>true,
      power::TRAINERS[:bridge][2]=>true,power::PASS=>true,power::TRAINERS[:entrance][2]=>true,
      power::TRAINERS[:corridor][2]=>true)
    gen::WING.each { |key| flags[gen::TRAINERS.fetch(key)[3]]=true }
    admin_key=gen::TRAINERS.fetch(:admin)[3]; aliana_key=gen::TRAINERS.fetch(:aliana)[3]
    flags[admin_key]=true; flags[aliana_key]=true # Only prior hosted receipts, not replayed here.
    check(power.flags.equal?(flags) && gen.flags.equal?(flags) && route.route_open? &&
      !gen.ready? && !power.ready? && gen::WING.all? { |key| gen.won?(flags,key) } &&
      gen.won?(flags,:admin) && gen.won?(flags,:aliana) && !gen.power_online?,"previous gallery and command receipts are wrong")
    north=BlueKalosLumioseNorth
    check(north.state.equal?(state) && !north.ready? && !north.north_open? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosPrismTower) && !north.line(:north) && !north.line(:south),
      "native Lumiose checkpoint leaked before test composition")
    snapshot=Marshal.dump(flags)
    powered=Marshal.dump(flags.merge(gen::GRID=>gen::TRANSMITTING))
    party=Marshal.dump($player.party)
    bag=Marshal.dump($bag); badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"]); money=$player.money
    @dialogue=[]
    check(north.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    north.define_singleton_method(:pbMessage) { |text,*| KalosLumioseNorthWindowsProof.record(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(south); $game_player.moveto(23,12)
    scene,old=Scene_Map.new,$scene
    visits=[]; city_walked=false
    blackout=_INTL("A Avenida Norte está interditada enquanto a usina estiver sem transmissão.")
    unlocked=_INTL("A energia voltou. A Avenida Norte de Lumiose está aberta ao sul.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && !gen.power_online? && !north.north_open? && !flags.key?(gen::GRID),
        "all prior combats are verified but not actual transmission")
      rows.each do |op,row|
        online=snapshot==powered
        check(at==row[0,3] && state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
          Marshal.dump(flags)==snapshot && power.ready? && gen.ready? && north.ready? && gen.combat_complete? &&
          gen.power_online? == online && north.north_open? == online && fly_disabled?(route) &&
          !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosPrismTower) &&
          !route.ready? && !surf.ready? && !surf.route_open? &&
          $player.badges==badges && $player.money==money && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump($bag)==bag && Marshal.dump($player.party)==party && $PokemonGlobal.partner.nil? &&
          $game_temp.battle_rules.empty?,"unexpected local map, money, inventory or late-game progression")
        case op
        when "W"
          walk(scene,*row)
          city_walked=true if at==[city,4,10]
        when "C"
          native_action(scene,row,"KALOS_POWER_BLACKOUT_GATE","road_sign")
          check(@dialogue==[blackout] && !north.north_open?,"authored road sign should report cold grid")
        when "D"
          gate(row,"LUMIOSE_NORTE",city,4,1,2)
          blocked_port(scene,row,blackout)
          check(@dialogue==[blackout,blackout] && at==[south,27,21] && !gen.power_online? &&
            !north.north_open? && Marshal.dump(flags)==snapshot,"cold native portal did not deny and stay on R13")
          trace("KALOS_NATIVE_LUMIOSE_COLD_PORT_DENIED")
          # Restore exactly the canonical transmission value proven in prior hosted QA.
          # The power console and its separate reward are not replayed in this fixture.
          flags[gen::GRID]=gen::TRANSMITTING
          snapshot=powered
          check(gen.power_online? && north.north_open? && Marshal.dump(flags)==powered,"prior genuine transmission receipt rejected")
          trace("KALOS_NATIVE_LUMIOSE_TRANSMISSION_RECEIPT_RESTORED_NOT_REPLAYED")
        when "S"
          native_action(scene,row,"KALOS_POWER_BLACKOUT_GATE","road_sign")
          check(@dialogue==[blackout,blackout,unlocked] && north.north_open?,"author sign did not reflect real transmission")
        when "T"
          if row[5]==city
            gate(row,"LUMIOSE_NORTE",city,4,1,2)
          else
            e=event(row,1)
            check(city_walked && e.name=="Kalos Portal R13_SUL" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
              [[201,0,[0,south,27,21,8,0]],[0,0,[]]],"city walk or authored Route 13 return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(city_walked && north.north_open? && flags[gen::GRID]==gen::TRANSMITTING,
        "author's North Boulevard movement or native admission missing")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      north.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[city,south] && at==[south,23,12] && !north.ready? && !north.north_open? &&
          !gen.ready? && !power.ready? && fly_disabled?(route) && Marshal.dump($bag)==bag &&
          Marshal.dump(flags)==powered && $player.money==money && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,
          "failed native city visit/return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue << text
  end

  def self.blocked_port(scene,row,expected)
    map,x,y,_,d=row
    e=event(row,1)
    count=@dialogue.length
    dx,dy=DIR.fetch(d)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+8
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"native cold portal never activated")
    loop do
      frame(scene)
      check([ [map,x,y], [map,x+dx,y+dy] ].include?(at),"blackout portal transferred or displaced player")
      break unless e.starting || $game_player.moving? || $game_player.jumping? || $game_system.map_interpreter.running?
      check(System.uptime<due,"cold portal interpreter stalled")
    end
    check(@dialogue[count..]==[expected] && !$game_temp.player_transferring,
      "cold portal did not run authored blackout and finish without transfer")
    walk(scene,map,x+dx,y+dy,8) if at==[map,x+dx,y+dy]
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosLumioseNorth.north_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosLumioseNorth.blackout"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored gated north port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLumioseNorth.#{handler}"]],[0,[]]],"wrong authored Lumiose road sign")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Lumiose sign action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Lumiose sign interaction moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Lumiose sign action stalled")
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
