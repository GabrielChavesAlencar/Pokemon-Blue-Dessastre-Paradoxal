# Original Laverre medium, genuine seen-only Pokédex, and stock item receiver.
module KalosLaverreGengariteWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_GENGARITE_NATIVE_OK:NO_DEX_NO_GHOST_DENIED_NATIVE_SEEN_ONLY_HAUNTER_STOCK_GENGARITE_ONCE_RETURN"
  COUNTS={"W"=>74,"T"=>2,"N"=>1,"D"=>1,"A"=>1,"R"=>1}.freeze
  KEYS=%w[LAVERRE_ENTRADA LAVERRE_CENTRO].freeze
  def self.check(ok,msg); raise "Kalos Laverre Gengarite QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_GENGARITE_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-gengarite-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact plaza/district endpoints")
    plaza,district=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-gengarite-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"N"=>5,"D"=>5,"A"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    plaza_to_district=[plaza,12,1,2,8,district,17,23,8]
    medium=[district,10,10,3201,8]
    district_exit=[district,17,23,1,2,plaza,12,1,2]
    check(rows.reject { |op,_| op=="W" }==[["T",plaza_to_district],["N",medium],["D",medium],
      ["A",medium],["R",medium],["T",district_exit]] && COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },
      "wrong authored Laverre medium itinerary")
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
    key="laverre_gengarite_received"
    before=Marshal.dump(flags)
    after=Marshal.dump(flags.merge(key=>true))
    achievements=Marshal.dump(state["achievements"])
    lead=Pokemon.new(:CHESPIN,15)
    $player.party.replace([lead])
    party=Marshal.dump($player.party)
    item=GameData::Item.try_get(:GENGARITE)
    dex=$player.pokedex
    ghost=Pokemon.new(:HAUNTER,31)
    check(item && item.id==:GENGARITE && item.real_name=="Gengarite" && item.has_flag?("MegaStone") &&
      !item.is_machine? && item.field_use==0 && item.pocket==6 && $bag.can_add?(:GENGARITE,1) && $bag.quantity(:GENGARITE)==0,
      "exact native GENGARITE registry or empty fixture slot unavailable")
    check(dex && dex.respond_to?(:register) && %i[GASTLY HAUNTER GENGAR].all? { |id| GameData::Species.try_get(id) } &&
      ghost.species==:HAUNTER && ghost.level==31 && $player.able_pokemon_count==1 &&
      ghost_seen(dex)==[false,false,false] && ghost_owned(dex)==[false,false,false] &&
      !flags.key?(key),"native seen-only eligibility fixture is not fresh")
    @seen_not_owned=false
    # Verify the author's own Pokédex entitlement guard without changing any story receipt.
    $player.has_pokedex=false
    enabled=false
    awarded=false
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]
    receiver=services.method(:pbReceiveItem)
    check(services.method(:pbMessage).owner==Object && receiver.owner==Object,
      "stock service dialogue or native item receiver unavailable")
    trace("KALOS_NATIVE_LAVERRE_GENGARITE_STOCK_RECEIVER #{receiver.source_location.inspect} POCKET #{item.pocket}")
    services.define_singleton_method(:pbMessage) { |text,*| KalosLaverreGengariteWindowsProof.record(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,
           services::READY_FILE=>services::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(plaza); $game_player.moveto(12,16)
    scene,old=Scene_Map.new,$scene
    visits=[]
    award_messages=nil
    denied=_INTL("Médium: Volte depois de encontrar Gastly, Haunter ou Gengar.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.voltage_open? && laverre.route_open? && services.ready?,
        "prior native Laverre arrival does not match actual local claims")
      trace("KALOS_NATIVE_LAVERRE_GENGARITE_PRIOR_JOURNEY_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        invariants={
          map: at==row[0,3], shared: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && services.flags.equal?(flags),
          flags: Marshal.dump(flags)==(awarded ? after : before), readiness: power.ready? && gen.ready? && north.ready? && tower.ready? &&
            laverre.ready? && services.ready?,
          prior: gen.power_online? && north.north_open? && tower.arena_open? && tower.voltage_open? && laverre.route_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          optional_absent: !flags.key?(laverre::RIVAL_RECEIPT) && !flags.key?(laverre::TREVOR_COMPARISON) &&
            !defined?(BlueKalosMountainDex) && !defined?(BlueKalosLaverreGym) &&
            !defined?(BlueKalosBallFactory),
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          inventory: bag_matches?(bag,awarded ? 1 : 0), party: Marshal.dump($player.party)==party,
          pokedex: $player.pokedex.equal?(dex) && $player.has_pokedex==enabled &&
            ghost_seen(dex)==[false,@seen_not_owned,false] && ghost_owned(dex)==[false,false,false],
          payout: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "N"
          check(visits==[district] && $game_map.events.keys.sort==[1,3201,3202] && !enabled && @dialogue.empty?,
            "wrong original medium map or Pokédex entitlement preflight")
          native_action(scene,row,"KALOS_LAVERRE_GENGARITE","gengarite")
          check(@dialogue.empty? && !flags.key?(key) && bag_matches?(bag,0),
            "no-Pokédex event awarded an item or changed its story receipt")
          trace("KALOS_NATIVE_LAVERRE_GENGARITE_WITHOUT_POKEDEX_NO_REWARD")
          $player.has_pokedex=true
          enabled=true
        when "D"
          check(enabled && !@seen_not_owned && @dialogue.empty?,"encounter condition unexpectedly active")
          native_action(scene,row,"KALOS_LAVERRE_GENGARITE","gengarite")
          check(@dialogue==[denied] && Marshal.dump(flags)==before && bag_matches?(bag,0),
            "original medium did not refuse the empty ghost seen records")
          trace("KALOS_NATIVE_LAVERRE_GENGARITE_WITH_POKEDEX_BUT_NO_GHOST_REFUSED")
          # Same stock registration the battle engine calls when a species is
          # seen. Set only the disposable Dex prerequisite; no wild battle,
          # encounter location, capture, party mutation or story is asserted.
          dex.register(ghost)
          check(ghost_seen(dex)==[false,true,false] && ghost_owned(dex)==[false,false,false] &&
            ghost.species==:HAUNTER && Marshal.dump($player.party)==party,"native Dex did not establish Haunter seen only")
          @seen_not_owned=true
        when "A"
          native_action(scene,row,"KALOS_LAVERRE_GENGARITE","gengarite")
          messages=@dialogue[1..]
          trace("KALOS_NATIVE_LAVERRE_GENGARITE_RECEIPT #{messages.inspect.dump} QUANTITY #{$bag.quantity(:GENGARITE)}")
          check(!awarded && @seen_not_owned && @dialogue.first==denied && messages.length==2 &&
            messages.first.start_with?("\\me[Item get]") && messages.first.include?(item.portion_name) &&
            messages.last.include?(item.portion_name) && messages.last.include?("bagPocket#{item.pocket}") &&
            bag_matches?(bag,1) && Marshal.dump(flags)==after && services.method(:pbReceiveItem)==receiver &&
            ghost_seen(dex)==[false,true,false] && ghost_owned(dex)==[false,false,false],
            "exact original stock item claim missing, repeated or affected by ghost ownership")
          award_messages=@dialogue.dup
          awarded=true
          trace("KALOS_NATIVE_LAVERRE_GENGARITE_NATIVE_ITEM_ONCE_FROM_SEEN_ONLY")
        when "R"
          native_action(scene,row,"KALOS_LAVERRE_GENGARITE","gengarite")
          check(awarded && @dialogue==award_messages && bag_matches?(bag,1) && Marshal.dump(flags)==after &&
            $player.money==money && $stats.battle_money_gained==money_stat,"original repeat duplicated or changed Gengarite award")
        when "T"
          expected={
            plaza_to_district=>["LAVERRE_CENTRO",district,17,23,8],
            district_exit=>["LAVERRE_ENTRADA",plaza,12,1,2]
          }.fetch(row)
          verify_direct(row,*expected)
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(awarded && @dialogue==award_messages && bag_matches?(bag,1) && Marshal.dump(flags)==after,
        "native Gengarite roundtrip incomplete")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      services.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[district,plaza] && at==[plaza,12,16] && !services.ready? && !laverre.ready? &&
          !laverre.route_open? && !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          !defined?(BlueKalosBallFactory) && !flags.keys.any? { |key| key.start_with?("kalos_factory_") } &&
          fly_disabled?(route) && ghost_seen(dex)==[false,true,false] && ghost_owned(dex)==[false,false,false] &&
          bag_matches?(bag,1) && Marshal.dump($player.party)==party && Marshal.dump(flags)==after &&
          $PokemonGlobal.partner.nil? && $player.money==money && $stats.battle_money_gained==money_stat &&
          $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          "failed native Gengarite, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue<<text
  end

  def self.ghost_seen(dex)
    %i[GASTLY HAUNTER GENGAR].map { |id| dex.seen?(id) }
  end

  def self.ghost_owned(dex)
    %i[GASTLY HAUNTER GENGAR].map { |id| dex.owned?(id) }
  end

  def self.bag_matches?(baseline,expected)
    return false unless $bag.quantity(:GENGARITE)==expected
    return Marshal.dump($bag)==baseline if expected==0
    detached=Marshal.load(Marshal.dump($bag))
    detached.remove(:GENGARITE,expected) && Marshal.dump(detached)==baseline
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
          [[355,["BlueKalosLaverreServices.#{handler}"]],[0,[]]],"wrong authored Laverre medium")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Laverre medium did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Laverre medium moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Laverre medium stalled")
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
