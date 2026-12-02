# Physical Route 14 Toxic gift in an anonymous Windows instance.
module KalosR14ToxicWindowsProof
  MARKER="KALOS_WINDOWS_R14_TOXIC_NATIVE_OK:ORIGINAL_GIFT_COLD_DENIAL_STOCK_TOXIC_TR_ONCE_DRY_RETURN"
  COUNTS={"W"=>52,"N"=>1,"A"=>1,"R"=>1}.freeze
  KEYS=%w[R14].freeze
  def self.check(ok,msg); raise "Kalos R14 Toxic QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R14_TOXIC_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/r14-toxic-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==1 && ids.keys==KEYS && ids.values.uniq.length==1,"expected one exact R14 endpoint")
    trail=ids.fetch("R14")
    rows=File.readlines("Data/r14-toxic-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"N"=>5,"R"=>5,"A"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ints[0]==trail,"out-of-scope map")
      [op,ints]
    end
    gift=[trail,21,5,3104,8]
    check(rows.reject { |op,_| op=="W" }==[["N",gift],["A",gift],["R",gift]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong original Toxic itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb ].each { |f| load File.join(game,"Data",f) }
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
    north=BlueKalosLumioseNorth; tower=BlueKalosPrismTower; laverre=BlueKalosLaverreTrail
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      !north.ready? && !tower.ready? && !laverre.ready? && !laverre.route_open? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
      !defined?(BlueKalosLaverreServices) && !defined?(BlueKalosLaverreGym) &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_F,"Serena",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RANGER,"Nash",0).nil?,
      "unexpected optional/future story installed")
    flags[gen::GRID]=gen::TRANSMITTING # Prior native console receipt only.
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    check((keys+[win,"prism_tm24_received",laverre::RIVAL_RECEIPT,laverre::TREVOR_COMPARISON]).none? { |k| flags.key?(k) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"fresh Clemont checkpoint required")
    keys.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified regional badge cannot be restored")
    flags[win]=true # Authentic native Clemont receipt. No battle, item or payment replay.
    key="r14_tm06_received"
    stock=GameData::Item.try_get(:TM06)
    move=GameData::Move.get(:TOXIC)
    check(stock && stock.id==:TM06 && stock.real_name=="TM06" && stock.move==move.id &&
      stock.is_machine? && !stock.is_HM? && stock.field_use==5 && stock.consumable==true &&
      stock.pocket==9 && $bag.quantity(:TM06)==0 && $bag.can_add?(:TM06,1) && !flags.key?(key),
      "exact stock field-use-5 Toxic machine or empty bag slot missing")
    baseline=Marshal.dump(flags); claimed=Marshal.dump(flags.merge(key=>true))
    achievements=Marshal.dump(state["achievements"])
    $player.party.replace([Pokemon.new(:CHESPIN,15)])
    party=Marshal.dump($player.party); bag=Marshal.dump($bag); badges=$player.badges.dup
    money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]
    receiver=laverre.method(:pbReceiveItem)
    check(receiver.owner==Object && laverre.method(:pbMessage).owner==Object, "stock receiver binding unavailable")
    laverre.define_singleton_method(:pbMessage) { |message,*| KalosR14ToxicWindowsProof.record(message) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,
           north::READY_FILE=>north::READY_VALUE,tower::READY_FILE=>tower::READY_VALUE}
    all_marks=marks.merge(laverre::READY_FILE=>laverre::READY_VALUE)
    check(all_marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(trail); $game_player.moveto(17,27)
    scene,old=Scene_Map.new,$scene
    enabled=false; awarded=false; denied=false; repeated=false
    receipt=nil
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.voltage_open? && !laverre.ready? && !laverre.route_open?,
        "prior Voltage receipt should not bypass isolated R14 readiness")
      rows.each do |op,row|
        invariants={
          map: at==row[0,3], same_state: state.equal?($PokemonGlobal.blue_regions) &&
            north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags),
          flags: Marshal.dump(flags)==(awarded ? claimed : baseline),
          ready: laverre.ready? ==enabled && laverre.route_open? ==enabled,
          milestones: gen.power_online? && north.north_open? && tower.voltage_open? &&
            Marshal.dump(state["achievements"])==achievements && $player.badges==badges,
          scope: !flags.key?(laverre::TRAINERS.fetch(:nash)[2]) && !flags.key?(laverre::TRAINERS.fetch(:anina)[2]) &&
            !flags.key?(laverre::RIVAL_RECEIPT) && !flags.key?(laverre::TREVOR_COMPARISON) &&
            !defined?(BlueKalosBallFactory) && !defined?(BlueKalosMountainDex) &&
            fly_disabled?(route) && !surf.ready? && !surf.route_open?,
          inventory: bag_matches?(bag,awarded ? 1 : 0) && Marshal.dump($player.party)==party,
          economy: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        bad=invariants.reject { |_,ok| ok }.keys
        check(bad.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{bad.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "N"
          check(!enabled && $game_map.events.keys.sort==[3101,3102,3103,3104],"wrong original cold map")
          native_action(scene,row,"KALOS_R14_HEX_GIFT","toxic")
          check(@dialogue.empty? && bag_matches?(bag,0) && Marshal.dump(flags)==baseline,
            "closed original route permitted Toxic gift")
          trace("KALOS_NATIVE_R14_TOXIC_COLD_ACTION_REFUSED")
          denied=true
          File.open(laverre::READY_FILE,"wx") { |f| f.write(laverre::READY_VALUE) }
          enabled=true
        when "A"
          check(denied && enabled && !awarded,"wrong native claim ordering")
          native_action(scene,row,"KALOS_R14_HEX_GIFT","toxic")
          trace("KALOS_NATIVE_R14_TOXIC_RECEIPT #{@dialogue.inspect.dump} BAG #{$bag.quantity(:TM06)}")
          check(@dialogue.length==2 && @dialogue[0].start_with?("\\me[Machine get]") &&
            @dialogue[0].include?(move.name) && @dialogue[1].include?("<icon=bagPocket#{stock.pocket}>") &&
            bag_matches?(bag,1) && Marshal.dump(flags)==claimed && laverre.method(:pbReceiveItem)==receiver,
            "original stock Toxic receiver, exactly once claim, or isolated receipt missing")
          receipt=@dialogue.dup
          awarded=true
        when "R"
          native_action(scene,row,"KALOS_R14_HEX_GIFT","toxic")
          check(awarded && @dialogue==receipt && bag_matches?(bag,1) && Marshal.dump(flags)==claimed,
            "original Toxic gift repeated")
          repeated=true
        end
      end
      check(denied && awarded && repeated && at==[trail,17,27],"native gift trip incomplete")
    ensure
      all_marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      laverre.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(!laverre.ready? && !laverre.route_open? && !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
      !defined?(BlueKalosBallFactory) && fly_disabled?(route) && $PokemonGlobal.partner.nil? &&
      $game_temp.battle_rules.empty? && $player.money==money && $stats.battle_money_gained==money_stat &&
      bag_matches?(bag,1) && Marshal.dump($player.party)==party && Marshal.dump(flags)==claimed &&
      $player.badges==badges && Marshal.dump(state["achievements"])==achievements,"native return or cleanup failed")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(message); @dialogue<<message; end

  def self.bag_matches?(baseline,wanted)
    return false unless $bag.quantity(:TM06)==wanted
    return Marshal.dump($bag)==baseline if wanted==0
    copy=Marshal.load(Marshal.dump($bag))
    copy.remove(:TM06,wanted) && Marshal.dump(copy)==baseline
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreTrail.#{handler}"]],[0,[]]],"wrong authored R14 Toxic event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native R14 Toxic event did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"R14 Toxic event moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"R14 Toxic event stalled")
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
end
