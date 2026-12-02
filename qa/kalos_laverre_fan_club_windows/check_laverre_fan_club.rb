# Original Laverre plaza, physical Fan Club and native Effort Ribbon.
module KalosLaverreFanClubWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_FAN_CLUB_NATIVE_OK:PHYSICAL_FAN_CLUB_509_510_511_REFUSED_512_NATIVE_EFFORT_ONCE_RETURN"
  COUNTS={"W"=>92,"T"=>4,"D"=>1,"M"=>1,"B"=>1,"A"=>1,"R"=>1}.freeze
  KEYS=%w[LAVERRE_ENTRADA LAVERRE_CENTRO LAVERRE_CLUBE].freeze
  def self.check(ok,msg); raise "Kalos Laverre Fan Club QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_FAN_CLUB_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-fan-club-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected exact plaza/district/club endpoints")
    plaza,district,club=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-fan-club-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"M"=>5,"B"=>5,"A"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    plaza_to_district=[plaza,12,1,2,8,district,17,23,8]
    club_entry=[district,7,8,2,8,club,7,9,8]
    giver=[club,7,5,3201,8]
    club_exit=[club,7,9,1,2,district,7,8,2]
    district_exit=[district,17,23,1,2,plaza,12,1,2]
    check(rows.reject { |op,_| op=="W" }==[["T",plaza_to_district],["T",club_entry],["D",giver],["M",giver],["B",giver],["A",giver],["R",giver],
      ["T",club_exit],["T",district_exit]] && COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },
      "wrong authored Laverre Fan Club itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosLaverreServices.rb].each { |f| load File.join(game,"Data",f) }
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
    services=BlueKalosLaverreServices
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) && services.flags.equal?(flags) &&
      !north.ready? && !tower.ready? && !laverre.ready? && !laverre.route_open? && !services.ready? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
      !defined?(BlueKalosLaverreGym) && !defined?(BlueKalosBallFactory),
      "unexpected optional or late city payload installed")
    flags[gen::GRID]=gen::TRANSMITTING
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    check((keys+[win,"prism_tm24_received",laverre::RIVAL_RECEIPT,laverre::TREVOR_COMPARISON]).none? { |k| flags.key?(k) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"fresh earlier plot state required")
    keys.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified regional badge cannot be restored")
    flags[win]=true # Restore exact prior progression only.
    snapshot=Marshal.dump(flags)
    achievements=Marshal.dump(state["achievements"])
    lead=Pokemon.new(:CHESPIN,15)
    reserve=Pokemon.new(:FLETCHLING,15)
    $player.party.replace([lead,reserve])
    ribbon=GameData::Ribbon.try_get(:EFFORT)
    stats=[]
    GameData::Stat.each_main { |stat| stats << stat.id }
    telemetry={ribbon: ribbon&.id, real_name: ribbon&.real_name, icon: ribbon&.icon_position,
      total_cap: Pokemon::EV_LIMIT, stat_cap: Pokemon::EV_STAT_LIMIT, purist: Settings::PURIST_MODE,
      stats: stats, lead_initial_ev: lead.ev, able: $player.able_pokemon_count,
      lead_ribbons: lead.ribbons, reserve_ribbons: reserve.ribbons}
    trace("KALOS_NATIVE_LAVERRE_FAN_CLUB_STOCK_PREFLIGHT #{telemetry.inspect}")
    check(ribbon && ribbon.id==:EFFORT && ribbon.real_name=="Effort Ribbon" && ribbon.icon_position==72,
      "exact compiled EFFORT receipt unavailable")
    check(Pokemon::EV_LIMIT==512 && Pokemon::EV_STAT_LIMIT==256 &&
      Pokemon.instance_method(:calc_stats).source_location.first.include?("Fundamentals.rb") &&
      stats.length==6 && %i[HP DEFENSE SPEED ATTACK SPECIAL_ATTACK].all? { |key| stats.include?(key) },
      "exact mixed-EV engine policy not active")
    check(lead.ribbons.empty? && reserve.ribbons.empty? && lead.ev.values.all?(&:zero?) &&
      !lead.egg? && $player.able_pokemon_count==2,"native disposable party not eligible for threshold fixture")
    # Decades mirrors Special Attack to Attack outside Purist mode. Leave both
    # at zero, and use HP/Defense/Speed so calc_stats preserves the exact total.
    base_evs=lead.ev.dup
    expected_evs=(509..512).to_h { |amount| [amount,base_evs.merge(HP:256,DEFENSE:252,SPEED:amount-508)] }
    evs=509
    set_effort_fixture(lead,expected_evs.fetch(evs),evs)
    awarded=false
    scope_ids=[lead.personalID,reserve.personalID]
    untouched_reserve=Marshal.dump(reserve)
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]
    check(services.method(:pbMessage).owner==Object,"stock service dialogue unavailable")
    services.define_singleton_method(:pbMessage) { |text,*| KalosLaverreFanClubWindowsProof.record(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,
           services::READY_FILE=>services::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(plaza); $game_player.moveto(12,16)
    scene,old=Scene_Map.new,$scene
    visits=[]
    denied=_INTL("O primeiro Pokémon da equipe ainda pode ganhar pontos de esforço.")
    award=_INTL("{1} ganhou a Fita de Esforço!",lead.name)
    repeat=_INTL("Seu primeiro Pokémon já tem a Fita de Esforço.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.voltage_open? && laverre.route_open? && services.ready?,
        "prior native Laverre arrival does not match actual local claims")
      trace("KALOS_NATIVE_LAVERRE_FAN_CLUB_PRIOR_JOURNEY_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        invariants={
          map: at==row[0,3], shared: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && services.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshot, readiness: power.ready? && gen.ready? && north.ready? && tower.ready? &&
            laverre.ready? && services.ready?,
          prior: gen.power_online? && north.north_open? && tower.arena_open? && tower.voltage_open? && laverre.route_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          optional_absent: !flags.key?(laverre::RIVAL_RECEIPT) && !flags.key?(laverre::TREVOR_COMPARISON) &&
            !flags.key?("laverre_gengarite_received") && !defined?(BlueKalosMountainDex) && !defined?(BlueKalosLaverreGym) &&
            !defined?(BlueKalosBallFactory),
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead,reserve] &&
            [lead.personalID,reserve.personalID]==scope_ids && Marshal.dump(reserve)==untouched_reserve &&
            lead.ev==expected_evs.fetch(evs) && lead.ribbons==(awarded ? [:EFFORT] : []) && effort_total(lead)==evs,
          payout: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D","M","B"
          claimed={"D"=>509,"M"=>510,"B"=>511}.fetch(op)
          check(visits==[district,club] && $game_map.events.keys.sort==[1,3201] &&
            @dialogue==Array.new(claimed-509,denied) && !lead.hasRibbon?(:EFFORT) &&
            evs==claimed && effort_total(lead)==claimed && lead.ev.values.max==Pokemon::EV_STAT_LIMIT,
            "invalid original ribbon rejection fixture at #{claimed}")
          native_action(scene,row,"KALOS_LAVERRE_EFFORT","effort_ribbon")
          check(@dialogue==Array.new(claimed-508,denied) && !lead.hasRibbon?(:EFFORT) && lead.ribbons.empty? &&
            lead.ev==expected_evs.fetch(claimed) && Marshal.dump(flags)==snapshot && Marshal.dump($bag)==bag,
            "#{claimed} EV must refuse without a ribbon")
          trace("KALOS_NATIVE_LAVERRE_FAN_CLUB_#{claimed}_EV_NO_RIBBON")
          evs=claimed+1
          set_effort_fixture(lead,expected_evs.fetch(evs),evs)
        when "A"
          native_action(scene,row,"KALOS_LAVERRE_EFFORT","effort_ribbon")
          check(evs==512 && !awarded && @dialogue==[denied,denied,denied,award] &&
            lead.hasRibbon?(:EFFORT) && lead.ribbons==[:EFFORT] && !reserve.hasRibbon?(:EFFORT) &&
            lead.ev==expected_evs.fetch(evs) && Marshal.dump(flags)==snapshot && Marshal.dump($bag)==bag,
            "no exact stock ribbon on the lead at native 512 EV, or unrelated effect")
          awarded=true
          trace("KALOS_NATIVE_LAVERRE_FAN_CLUB_512_EV_REAL_EFFORT_ON_LEAD_ONLY")
        when "R"
          native_action(scene,row,"KALOS_LAVERRE_EFFORT","effort_ribbon")
          check(awarded && @dialogue==[denied,denied,denied,award,repeat] && lead.ribbons==[:EFFORT] &&
            !reserve.hasRibbon?(:EFFORT) && Marshal.dump(flags)==snapshot &&
            $player.money==money && $stats.battle_money_gained==money_stat,"duplicate ribbon or reward on original repeat")
        when "T"
          expected={
            plaza_to_district=>["LAVERRE_CENTRO",district,17,23,8],
            club_entry=>["LAVERRE_CLUBE",club,7,9,8],
            club_exit=>["LAVERRE_CENTRO",district,7,8,2],
            district_exit=>["LAVERRE_ENTRADA",plaza,12,1,2]
          }.fetch(row)
          verify_direct(row,*expected)
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(@dialogue==[denied,denied,denied,award,repeat] && awarded && lead.ribbons==[:EFFORT] &&
        Marshal.dump(reserve)==untouched_reserve && Marshal.dump(flags)==snapshot,"native club roundtrip incomplete")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      services.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[district,club,district,plaza] && at==[plaza,12,16] && !services.ready? && !laverre.ready? &&
          !laverre.route_open? && !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          !defined?(BlueKalosBallFactory) && !flags.keys.any? { |key| key.start_with?("kalos_factory_") } &&
          fly_disabled?(route) && lead.ribbons==[:EFFORT] && Marshal.dump(reserve)==untouched_reserve &&
          Marshal.dump($bag)==bag && Marshal.dump(flags)==snapshot && $PokemonGlobal.partner.nil? &&
          $player.money==money && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed native ribbon, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue<<text
  end

  def self.set_effort_fixture(pokemon,expected,amount)
    # Synthetic values belong only to this temporary subject; the real
    # allocator still recalculates and enforces its compiled policy.
    expected.each { |key,value| pokemon.ev[key]=value }
    pokemon.calc_stats
    check(pokemon.ev==expected && effort_total(pokemon)==amount,
      "stock EV recalculation changed #{amount}-EV fixture: #{pokemon.ev.inspect}")
  end

  def self.effort_total(pokemon)
    amount=0
    GameData::Stat.each_main { |stat| amount+=pokemon.ev.fetch(stat.id,0) }
    amount
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.verify_direct(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
          [[201,0,[0,dest,tx,ty,facing,0]],[0,0,[]]],"authored pure walking port changed or requires an optional event")
  end

  def self.native_action(scene,row,name,handler)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreServices.#{handler}"]],[0,[]]],"wrong authored Laverre ribbon NPC")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Laverre ribbon NPC did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Laverre ribbon NPC moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Laverre ribbon NPC stalled")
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
